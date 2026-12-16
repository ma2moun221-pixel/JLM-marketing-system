# Keep the real Higgsfield drip footage, only dry the floor: per frame, the big green puddle
# (largest green blob, convex hull, dilated) is replaced with a grain-matched concrete fill.
# Falling drops are small separate blobs, so they stay.  Usage: python3 dry_ai_clip.py <in.mp4> <out.mp4>
import sys, subprocess, numpy as np, cv2
src, out = sys.argv[1:3]
W, H = 704, 1280
rng = np.random.default_rng(3)
noise = np.zeros((H, W), np.float32)
for s, wt in ((0.9, 0.5), (2.2, 0.8), (5.0, 0.5)):
    z = cv2.GaussianBlur(rng.standard_normal((H, W)).astype(np.float32), (0, 0), s); noise += wt * z / z.std()
noise /= noise.std()
pits = cv2.GaussianBlur((rng.random((H, W)) < 0.0015).astype(np.float32), (0, 0), 1.6); pits /= pits.max()
dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', src, '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE)
enc = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', '30', '-i', '-',
                        '-i', src, '-map', '0:v', '-map', '1:a?', '-c:v', 'libx264', '-crf', '16', '-pix_fmt', 'yuv420p', '-c:a', 'copy', out],
                       stdin=subprocess.PIPE)
prev = None; amp_s = None
while True:
    buf = dec.stdout.read(W * H * 3)
    if len(buf) < W * H * 3: break
    im = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
    b, g, r = [im[..., i].astype(np.int16) for i in range(3)]
    m = ((g > r + 20) & (g > b + 20)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    mask = np.zeros((H, W), np.uint8)
    if n > 1:
        big = 1 + np.argmax(st[1:, 4])
        if st[big, 4] > 3000:
            hull = cv2.convexHull(cv2.findNonZero((lab == big).astype(np.uint8)))
            cv2.fillConvexPoly(mask, hull, 1)
            mask = cv2.dilate(mask, np.ones((45, 45), np.uint8))
    mf = mask.astype(np.float32)
    mf = mf if prev is None else np.maximum(mf, prev * 0.6)       # steadier edge between frames
    prev = mf
    q = cv2.resize(im, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    qm = cv2.resize((mf > 0.5).astype(np.uint8) * 255, (W // 4, H // 4), interpolation=cv2.INTER_NEAREST)
    low = cv2.GaussianBlur(cv2.inpaint(q, qm, 8, cv2.INPAINT_TELEA), (0, 0), 5)
    low = cv2.resize(low, (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32)
    gray = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)
    hp = gray - cv2.GaussianBlur(gray, (0, 0), 6)
    ok = mask == 0
    rs = np.array([hp[y][ok[y]].std() if ok[y].sum() > 40 else 0 for y in range(0, H, 8)], np.float32)
    amp = np.clip(np.repeat(rs, 8)[:H], 0, 14)
    amp = cv2.GaussianBlur(amp.reshape(-1, 1), (1, 61), 0).ravel() * 0.7
    amp_s = amp if amp_s is None else 0.85 * amp_s + 0.15 * amp
    fill = low + (noise * amp_s[:, None] - pits * 50)[..., None]
    a = cv2.GaussianBlur(mf, (0, 0), 9)[..., None]
    res = np.clip(im * (1 - a) + fill * a, 0, 255).astype(np.uint8)
    enc.stdin.write(res.tobytes())
enc.stdin.close(); enc.wait(); print('done', out)
