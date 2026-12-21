# Code-animated shots from the client's Gemini stills (no credits left for AI video, 2026-12-21).
#   tank.webp : inside the coolant reservoir, the product stream pours in and dark-tinted wisps sink to the outlet
#   tube.webp : inside a radiator tube; the product reaches a tiny crack, a thin dark film forms, the seep stops.
# The product is thin and clear like water with a dark tint (client). The crack never grows.
import os, numpy as np, cv2
from PIL import Image

W, H = 1080, 1920

def _load(path):
    im = cv2.cvtColor(cv2.imread(path), cv2.COLOR_BGR2RGB)
    im = cv2.resize(im, (W, H), interpolation=cv2.INTER_LANCZOS4)
    bl = cv2.GaussianBlur(im, (0, 0), 1.2)
    return cv2.addWeighted(im, 1.5, bl, -0.5, 0)            # light unsharp after the upscale

def _fbm(shape, seed, scales=((64, 1.0), (24, 0.5), (9, 0.25))):
    """smooth tileable-ish fractal noise in [0,1] (float32)"""
    rng = np.random.default_rng(seed); h, w = shape; acc = np.zeros(shape, np.float32)
    for s, a in scales:
        g = rng.standard_normal((h // s + 3, w // s + 3)).astype(np.float32)
        acc += a * cv2.resize(g, (w + 3 * s, h + 3 * s), interpolation=cv2.INTER_CUBIC)[:h, :w]
    acc -= acc.min(); acc /= acc.max(); return acc

def _zoom(im, z, cx, cy):
    w, h = W / z, H / z; x = min(max(cx * W - w / 2, 0), W - w); y = min(max(cy * H - h / 2, 0), H - h)
    M = np.float32([[z, 0, -x * z], [0, z, -y * z]])
    return cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

def _ease(t): t = min(max(t, 0), 1); return t * t * (3 - 2 * t)

YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)

def _droplet(img, cx, cy, r, sy=1.15):
    """refractive, dark-tinted clear droplet (the product) drawn on img (float32 RGB) at (cx, cy)"""
    if r < 1.5: return img
    pad = int(r * 3); x0, y0 = int(cx - pad), int(cy - pad); x1, y1 = int(cx + pad), int(cy + pad)
    reg = img[y0:y1, x0:x1].copy(); yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    u = (xx - cx) / r; v = (yy - cy) / (r * sy); d = np.sqrt(u * u + v * v)
    inside = np.clip((1 - d) * r * 0.8, 0, 1)                       # anti-aliased edge
    # soft contact shadow below/right
    sh = np.exp(-(((xx - cx - r * 0.25) / (r * 1.1)) ** 2 + ((yy - cy - r * 0.55) / (r * 0.7)) ** 2)) * 0.35 * (1 - inside)
    reg = reg * (1 - sh[..., None])
    # refraction: inverted, magnified view of what is behind the drop
    k = np.sqrt(np.clip(1 - d * d, 0, 1))
    sx = cx - (xx - cx) * (0.55 + 0.3 * k); sy_ = cy - (yy - cy) * (0.55 + 0.3 * k)
    refr = cv2.remap(img, sx.astype(np.float32), sy_.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    tint = np.array([0.42, 0.40, 0.37], np.float32)                  # clear liquid with a dark tint
    body = refr * tint * (0.75 + 0.45 * k[..., None])
    rim = np.clip((d - 0.55) / 0.45, 0, 1) ** 2                      # darker edge (fresnel)
    body = body * (1 - 0.6 * rim[..., None])
    spec = np.exp(-(((u + 0.35) / 0.22) ** 2 + ((v + 0.42) / 0.16) ** 2)) * 230
    spec2 = np.exp(-(((u - 0.35) / 0.18) ** 2 + ((v - 0.55) / 0.10) ** 2)) * 60
    edge = np.exp(-((d - 0.93) / 0.06) ** 2) * 35 * (v < 0)           # thin bright rim on top
    body = body + (spec + spec2 + edge)[..., None]
    reg = reg * (1 - inside[..., None]) + body * inside[..., None]
    img = img.copy(); img[y0:y1, x0:x1] = reg; return img

class Tank:
    def __init__(self, path):
        self.im = _load(path).astype(np.float32)
        r, g, b = [self.im[..., i] for i in range(3)]
        liq = ((g > r + 12) & (g > b + 12)).astype(np.float32)
        liq[:int(0.21 * H)] = 0                                 # only below the surface line
        self.liq = cv2.GaussianBlur(cv2.morphologyEx(liq, cv2.MORPH_CLOSE, np.ones((31, 31), np.uint8)), (0, 0), 12)
        self.ink = _fbm((H // 2, W // 2), 7, ((48, 1.0), (18, 0.6), (7, 0.3)))
        self.sx, self.sy = 0.53 * W, 0.225 * H                  # where the stream meets the surface
        self.ox, self.oy = 0.50 * W, 0.83 * H                   # outlet
    def frame(self, k, n):
        t = k / 30.0; im = self.im
        # stream shimmer: fast downward-travelling ripple, only on the falling column
        col = np.exp(-((XX - (0.57 * W - (YY / H) * 0.12 * W)) / 40) ** 2) * (YY < self.sy + 20)
        dx = col * 2.2 * np.sin(YY * 0.09 - t * 28)
        # surface rings around the impact point + slow swirl in the liquid
        r = np.hypot(XX - self.sx, (YY - self.sy) * 2.2)
        ring = np.exp(-r / 260) * np.sin(r * 0.06 - t * 9) * 2.5
        sw = self.liq * 3.0
        dx = dx + ring + sw * np.sin(YY * 0.012 + t * 1.3)
        dy = ring * 0.4 + sw * np.cos(XX * 0.011 - t * 1.1)
        out = cv2.remap(im, XX + dx, YY + dy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        # dark-tinted product: ink plumes sinking from the impact point toward the outlet, growing over the shot
        p = _ease(k / (n * 0.8))
        sh = int(t * 60) % (H // 2)
        ink = np.roll(self.ink, sh // 2, axis=0)
        ink = cv2.resize(ink, (W, H), interpolation=cv2.INTER_LINEAR)
        ink = cv2.remap(ink, XX + 25 * np.sin(YY * 0.01 + t), YY, cv2.INTER_LINEAR)
        # path from impact to outlet (soft band that widens downward)
        u = np.clip((YY - self.sy) / (self.oy - self.sy), 0, 1)
        cx = self.sx + (self.ox - self.sx) * u
        band = np.exp(-((XX - cx) / (90 + 260 * u)) ** 2) * (YY > self.sy) * (u < p * 1.05 + 0.05)
        a = np.clip((ink - 0.45) * 2.2, 0, 1) * band * self.liq * 0.55
        out = out * (1 - a[..., None]) + np.array([12, 24, 14], np.float32) * a[..., None]
        out = np.clip(out, 0, 255).astype(np.uint8)
        z = 1.0 + 0.10 * _ease(k / n)
        return Image.fromarray(_zoom(out, z, 0.52, 0.62))

class Tube:
    CRACK = (0.856, 0.495)                                      # crack centre (fraction of frame)
    def __init__(self, path):
        self.im = _load(path).astype(np.float32)
        cx, cy = int(self.CRACK[0] * W), int(self.CRACK[1] * H)
        g = cv2.cvtColor(self.im.astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
        loc = g - cv2.GaussianBlur(g, (0, 0), 6)
        box = np.zeros_like(g); box[cy - 60:cy + 50, cx - 260:cx + 120] = 1
        crack = ((loc < -14) & (box > 0)).astype(np.uint8)
        n, lab, st, _ = cv2.connectedComponentsWithStats(crack)
        keep = np.zeros_like(crack)
        for j in range(1, n):
            if st[j, 4] > 40: keep[lab == j] = 1
        self.crack = keep
        dil = cv2.dilate(keep, np.ones((7, 7), np.uint8))
        self.filled = cv2.inpaint(self.im.astype(np.uint8), dil * 255, 5, cv2.INPAINT_TELEA).astype(np.float32)
        self.film = cv2.GaussianBlur(cv2.dilate(keep, np.ones((11, 11), np.uint8)).astype(np.float32), (0, 0), 2.5)
        self.cdist = np.hypot(XX - cx, YY - cy)                 # film grows from the centre outward
        self.cx, self.cy = cx, cy
        r, gg, b = [self.im[..., i] for i in range(3)]
        self.liq = cv2.GaussianBlur(((gg > r + 12) & (gg > b + 12)).astype(np.float32), (0, 0), 10)
        self.ink = _fbm((H // 2, W // 2), 11, ((40, 1.0), (16, 0.6), (6, 0.3)))
    def frame(self, k, n, seal_k):
        t = k / 30.0; im = self.im
        # liquid flowing down the tube: travelling shimmer in the green area
        dx = self.liq * 2.0 * np.sin(XX * 0.02 + YY * 0.012 - t * 6)
        dy = self.liq * 2.0 * np.cos(YY * 0.018 - t * 5)
        out = cv2.remap(im, XX + dx, YY + dy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        # dark-tinted product wisps travelling toward the crack
        p = _ease(k / max(seal_k - 10, 1))
        ink = cv2.resize(np.roll(self.ink, int(t * 50) % (H // 2), axis=1), (W, H), interpolation=cv2.INTER_LINEAR)
        d = np.hypot(XX - self.cx, YY - self.cy)
        reach = 120 + 1100 * (1 - p)                            # the front moves toward the crack
        band = np.clip(1 - np.abs(d - reach) / 420, 0, 1) * (self.liq * 0.8 + 0.2)
        a = np.clip((ink - 0.5) * 2.0, 0, 1) * band * 0.45 * (1 - _ease((k - seal_k - 10) / 25))
        out = out * (1 - a[..., None]) + np.array([14, 22, 16], np.float32) * a[..., None]
        # the product arrives as a real-looking clear, dark-tinted droplet at the crack, then is drawn into it
        grow = _ease((k - (seal_k - 38)) / 26); absorb = _ease((k - seal_k + 2) / 16)
        if grow > 0 and absorb < 1:
            out = _droplet(out, self.cx - 6, self.cy + 4, 20 * grow * (1 - 0.65 * absorb), 1.15 - 0.55 * absorb)
        # thin dark film seals the crack: the crack fills in (blend to a crack-free plate) under a faint dark sheen
        fp = _ease((k - seal_k + 6) / 24)
        if fp > 0:
            grow = np.clip((30 + 260 * fp - self.cdist) / 40, 0, 1)
            m = self.film * grow
            out = out * (1 - m[..., None] * 0.8) + self.filled * (m[..., None] * 0.8)
            tint = m * 0.28
            out = out * (1 - tint[..., None]) + np.array([20, 26, 22], np.float32) * tint[..., None]
            sheen = cv2.GaussianBlur(np.roll(m, -2, axis=0), (0, 0), 1.2) * 0.18
            out = out + 90 * sheen[..., None]
        out = np.clip(out, 0, 255).astype(np.uint8)
        z = 1.0 + 0.35 * _ease(k / (seal_k + 10)) + 0.05 * _ease((k - seal_k) / 40)
        return Image.fromarray(_zoom(out, z, 0.80, 0.50))
