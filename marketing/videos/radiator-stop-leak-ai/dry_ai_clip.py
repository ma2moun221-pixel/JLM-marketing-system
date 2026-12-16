# Keep the real Higgsfield drip footage, only dry the floor.
#  - the big green puddle is replaced, per frame, with a grain-matched concrete fill under a wide, soft
#    elliptical mask (no visible patch edge)
#  - every other green blob (thin stream, hanging beads) is painted out too, EXCEPT inside KEEP windows,
#    so only two light drops fall (client: product is for very light dripping, no flowing)
# Usage: python3 dry_ai_clip.py <in.mp4> <out.mp4>
import sys, subprocess, numpy as np, cv2
src, out = sys.argv[1:3]
W, H, FPS = 704, 1280, 24
KEEP = [(1.96, 2.50), (5.00, 5.50)]          # source seconds where a single drop falls
rng = np.random.default_rng(3)
noise = np.zeros((H, W), np.float32)
for s, wt in ((0.9, 0.5), (2.2, 0.8), (5.0, 0.5)):
    z = cv2.GaussianBlur(rng.standard_normal((H, W)).astype(np.float32), (0, 0), s); noise += wt * z / z.std()
noise /= noise.std()
pits = cv2.GaussianBlur((rng.random((H, W)) < 0.0015).astype(np.float32), (0, 0), 1.6); pits /= pits.max()
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', src, '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE)
enc = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                        '-i', src, '-map', '0:v', '-map', '1:a?', '-c:v', 'libx264', '-crf', '16', '-pix_fmt', 'yuv420p', '-c:a', 'copy', out],
                       stdin=subprocess.PIPE)
ell = None; amp_s = None; fi = 0
while True:
    buf = dec.stdout.read(W * H * 3)
    if len(buf) < W * H * 3: break
    t = fi / FPS; fi += 1
    im = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
    b, g, r = [im[..., i].astype(np.int16) for i in range(3)]
    raw = ((g > r + 18) & (g > b + 18)).astype(np.uint8)
    m = cv2.morphologyEx(raw, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    big = 1 + np.argmax(st[1:, 4]) if n > 1 and st[1:, 4].max() > 3000 else None
    if big is not None:                                   # smoothed ellipse around the puddle
        (cx, cy), (ew, eh), ang = cv2.fitEllipse(cv2.findNonZero((lab == big).astype(np.uint8)))
        cur = np.array([cx, cy, ew, eh, ang], np.float32)
        ell = cur if ell is None else 0.8 * ell + 0.2 * cur
    pud = np.zeros((H, W), np.float32)
    if ell is not None:
        cx, cy, ew, eh, ang = ell; a = np.deg2rad(ang)
        dx, dy = xx - cx, yy - cy
        u = (dx * np.cos(a) + dy * np.sin(a)) / (ew * 0.5 + 60); v = (-dx * np.sin(a) + dy * np.cos(a)) / (eh * 0.5 + 45)
        d = np.sqrt(u * u + v * v)
        pud = np.clip((1.35 - d) / 0.55, 0, 1)            # 1 inside, long soft falloff outside
        pud = pud * pud * (3 - 2 * pud)
    # small blobs (stream / beads): remove unless a kept drop is falling
    keep = any(a0 <= t < a1 for a0, a1 in KEEP)
    small = raw.copy()
    if big is not None: small[cv2.dilate((lab == big).astype(np.uint8), np.ones((15, 15), np.uint8)) > 0] = 0
    res = im
    if not keep and small.any():
        res = cv2.inpaint(im, cv2.dilate(small, np.ones((9, 9), np.uint8)) * 255, 5, cv2.INPAINT_TELEA)
    hard = (pud > 0.5).astype(np.uint8) * 255
    q = cv2.resize(res, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    qm = cv2.resize(hard, (W // 4, H // 4), interpolation=cv2.INTER_NEAREST)
    low = cv2.GaussianBlur(cv2.inpaint(q, qm, 10, cv2.INPAINT_TELEA), (0, 0), 7)
    low = cv2.resize(low, (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32)
    gray = cv2.cvtColor(res, cv2.COLOR_BGR2GRAY).astype(np.float32)
    hp = gray - cv2.GaussianBlur(gray, (0, 0), 6)
    ok = pud < 0.05
    rs = np.array([hp[y][ok[y]].std() if ok[y].sum() > 40 else 0 for y in range(0, H, 8)], np.float32)
    amp = np.clip(np.repeat(rs, 8)[:H], 0, 14)
    amp = cv2.GaussianBlur(amp.reshape(-1, 1), (1, 61), 0).ravel() * 0.75
    amp_s = amp if amp_s is None else 0.85 * amp_s + 0.15 * amp
    # keep the original grain where the mask is soft; only add synthetic grain where it is opaque
    fill = low + (noise * amp_s[:, None] - pits * 45)[..., None] * np.clip(pud * 2 - 1, 0, 1)[..., None]
    a = pud[..., None]
    base = res.astype(np.float32); base_hp = base - cv2.GaussianBlur(base, (0, 0), 6)
    fill = fill + base_hp * (1 - np.clip(pud * 2 - 1, 0, 1))[..., None]   # carry real texture into the falloff
    if keep and small.any():                             # drop stays on top
        dm = cv2.GaussianBlur(cv2.dilate(small, np.ones((5, 5), np.uint8)).astype(np.float32), (0, 0), 1.2)[..., None]
        a = a * (1 - dm)
    out_f = np.clip(base * (1 - a) + fill * a, 0, 255).astype(np.uint8)
    enc.stdin.write(out_f.tobytes())
enc.stdin.close(); enc.wait(); print('done', out)
