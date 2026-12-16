# Free fix (no credits): rebuild the opening shot with a DRY floor and only two coolant drops.
# 1) remove the AI puddle + drip from the Higgsfield keyframe (puddle.png) with a grain-matched fill
# 2) animate two drops in code (bead forms under the bumper, falls, leaves a small wet spot)
# Usage: python3 make_dry_puddle.py <puddle.png> <out.mp4>
import sys, subprocess, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
src, out = sys.argv[1:3]
W, H, FPS, DUR = 704, 1280, 30, 6.04
DROPS = [(0.30, 1.30), (2.40, 3.60)]   # (bead starts forming, bead lets go) in seconds
FALL = 0.28
OX, OY, LY = 366, 621, 772                 # drip point under the bumper, landing point on the floor

def dry_floor(path):
    im = cv2.imread(path); h, w = im.shape[:2]; rng = np.random.default_rng(3)
    b, g, r = [im[..., i].astype(int) for i in range(3)]
    m = ((g > r + 20) & (g > b + 20)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    big = 1 + np.argmax(st[1:, 4])
    hull = cv2.convexHull(cv2.findNonZero((lab == big).astype(np.uint8)))
    mask = np.zeros(m.shape, np.uint8); cv2.fillConvexPoly(mask, hull, 1)
    mask = cv2.dilate(mask, np.ones((51, 51), np.uint8))
    drip = cv2.dilate(((lab > 0) & (lab != big)).astype(np.uint8), np.ones((13, 13), np.uint8))
    low = cv2.GaussianBlur(cv2.inpaint(im, mask * 255, 25, cv2.INPAINT_TELEA).astype(np.float32), (81, 81), 0)
    gray = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)
    hp = gray - cv2.GaussianBlur(gray, (31, 31), 0)
    amp = np.zeros(h, np.float32)
    for y in range(h):
        row = hp[max(0, y - 20):y + 20]; ok = mask[max(0, y - 20):y + 20] == 0
        amp[y] = row[ok].std() if ok.sum() > 50 else 0
    amp = cv2.GaussianBlur(np.clip(amp, 0, 14).reshape(-1, 1), (1, 61), 0).ravel() * 0.7
    noise = np.zeros((h, w), np.float32)
    for s, wt in ((0.9, 0.5), (2.2, 0.8), (5.0, 0.5)):
        z = cv2.GaussianBlur(rng.standard_normal((h, w)).astype(np.float32), (0, 0), s); noise += wt * z / z.std()
    noise /= noise.std()
    pits = cv2.GaussianBlur((rng.random((h, w)) < 0.0015).astype(np.float32), (0, 0), 1.6); pits /= pits.max()
    fill = low + (noise * amp[:, None] - pits * 55)[..., None]
    a = cv2.GaussianBlur(mask.astype(np.float32), (51, 51), 0)[..., None]
    res = np.clip(im * (1 - a) + fill * a, 0, 255).astype(np.uint8)
    res = cv2.inpaint(res, drip * 255, 7, cv2.INPAINT_TELEA)
    res = cv2.cvtColor(res, cv2.COLOR_BGR2RGB)
    res = cv2.resize(res, (round(w * H / h), H), interpolation=cv2.INTER_AREA)
    x0 = (res.shape[1] - W) // 2; res = np.ascontiguousarray(res[:, x0:x0 + W])
    # leftover grey streak hanging from the bumper
    sm = np.zeros((H, W), np.uint8); sm[612:700, 358:376] = 255
    return cv2.inpaint(res, sm, 5, cv2.INPAINT_TELEA)

GREEN = (88, 190, 64)
K = 1.7                                    # drop size multiplier (reads on a phone)
def drop_layer(t):
    S = 2; L = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    def ell(cx, cy, rx, ry, col):
        d.ellipse(((cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S), fill=col)
    landed = 0
    for k, (tf, t0) in enumerate(DROPS):
        if tf <= t < t0:                                   # bead swells and stretches under the bumper
            p = (t - tf) / (t0 - tf); r = K * (1.5 + 3.5 * p ** 0.8); s = 1 + 0.6 * p ** 3
            ell(OX, OY + r * s * 0.8, r, r * s, GREEN + (230,)); ell(OX - r * 0.35, OY + r * s * 0.5, r * 0.3, r * 0.4, (235, 255, 225, 220))
        elif t0 <= t < t0 + FALL:                          # free fall with a short motion streak
            p = (t - t0) / FALL; y = OY + 4 + (LY - OY - 4) * p * p; v = 2 * p * (LY - OY) / (FALL * FPS)
            ell(OX, y - v * 0.5, 3.2 * K, 3.6 * K + v * 0.5, GREEN + (205,)); ell(OX - K, y - v * 0.5 - K, 0.9 * K, 1.6 * K, (240, 255, 230, 190))
        if t >= t0 + FALL:
            landed = k + 1; tl = t - t0 - FALL
            if tl < 0.16:                                  # tiny splash
                for dx, dy in ((-9, -5), (8, -6), (-4, -9), (12, -2)):
                    q = tl / 0.16; ell(OX + K * dx * (0.5 + q), LY + K * dy * q * (1 - q) * 4, 1.3 * K, 1.3 * K, GREEN + (int(220 * (1 - q)),))
    L = L.resize((W, H), Image.LANCZOS)
    spot = None
    if landed:                                             # wet spot on the dry concrete, grows a little with each drop
        tl = t - DROPS[landed - 1][1] - FALL
        g = min(1, tl / 0.35)
        rx = K * ((10 + 4 * g) if landed == 1 else 14 + 6 * g); ry = rx * 0.32
        spot = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ds = ImageDraw.Draw(spot)
        ds.ellipse((OX - rx, LY - ry, OX + rx, LY + ry), fill=(18, 26, 16, 135))
        ds.ellipse((OX - rx * 0.7, LY - ry * 0.7, OX + rx * 0.7, LY + ry * 0.7), fill=(60, 130, 45, 95))
        ds.ellipse((OX - rx * 0.55, LY - ry * 0.8, OX - rx * 0.05, LY - ry * 0.35), fill=(215, 235, 205, 70))
        spot = spot.filter(ImageFilter.GaussianBlur(1.2))
    return spot, L

base = Image.fromarray(dry_floor(src))
enc = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                        '-c:v', 'libx264', '-crf', '16', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
for i in range(round(DUR * FPS)):
    t = i / FPS; fr = base.copy().convert('RGBA'); spot, drops = drop_layer(t)
    if spot: fr.alpha_composite(spot)
    fr.alpha_composite(drops)
    enc.stdin.write(fr.convert('RGB').tobytes())
enc.stdin.close(); enc.wait(); print('done', out)
