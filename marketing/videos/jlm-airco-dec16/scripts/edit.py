"""JLM AIRCO Foam Cleaner — reel from the client's clip «منظف روائح.mp4» (2026-12-16), 1080×1920.

Usual JLM look (Clean / Minimal + Kinetic hook + Fast-Paced punch-ins), with two changes the user asked for:
captions sit in the LOWER part of the screen (≈ 80 % height, still above the bottom 12 % Reels UI), and the
ProductionCrate transitions downloaded for the project (media-library/productioncrate, branch
claude/optimistic-ramanujan-nkfikj) are used on the shot changes.

    python3 scripts/edit.py --src "src/منظف روائح.mp4" --out out/jlm_airco_foam_cleaner.mp4 \
        [--music launch.mp3] [--stills 1,5,...]

- Intro: yellow JLM drop on charcoal opens the picture; kinetic hook «ريحة غريبة / بالسيارة؟» over the AC panel.
- Cuts: glitch RGB (hook → driver), square-slide matte (car → presenter, product → banner),
  scale-wipe matte (presenter → foam in the vent). The 0.9 s silent gap at the presenter cut is removed.
- One-line karaoke captions at 80 % height; three linked icon pairs (odour, mould, AC fan, foam spray, clock).
- Product tag «JLM AIRCO Foam Cleaner»; push-in on the can in the car.
- CTA end card over the defocused banner shot: logo, product name, «اطلب المنتج الآن», www.jlmstore.com pill,
  «تسوّق الآن» button tapped by a cursor, «مع توفّر خدمة التوصيل لكافة المناطق». Hold 1.6 s.
- Audio: voice untouched, ≈ −40 dBFS ticks, transition sounds at 30 %, music ducked under the voice, −14 LUFS.
Shared pieces come from jlm-care-edit/scripts/edit_v3.py and jlm-edit-oct28/scripts/edit.py
(branch claude/video-editing-montage-skills-8ekh6e; set JLM_ROOT to a checkout of it).
"""
import argparse
import importlib.util
import math
import os
import subprocess
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("JLM_ROOT", HERE.parents[3]))
_spec = importlib.util.spec_from_file_location("oct28_edit", ROOT / "marketing/videos/jlm-edit-oct28/scripts/edit.py")
O = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(O)

V, E, R = O.V, O.E, O.R
W, H, FPS = 1080, 1920, 30
YEL, WHT, RED, GREY, CHA, SIL = O.YEL, O.WHT, O.RED, O.GREY, O.CHA, O.SIL
ease, back = O.ease, O.back
TRANS = HERE.parent / "assets/transitions"

# ------------------------------------------------------------- timeline ---
S0 = 1.0                 # first second is room tone: start on the hand reaching for the AC panel
GAP_A, GAP_B = 13.30, 14.20   # silent head of the presenter shot, removed


def o(src):
    """source time → output time"""
    return src - S0 if src < GAP_A + 1e-6 else src - S0 - (GAP_B - GAP_A)


C1, C2, C3, C4, C5 = o(4.10), o(13.30), o(21.20), o(23.80), o(29.57)
CUTS = [0.0, C1, C2, C3, C4, C5]
END_T = C5 + 3.0          # presenter + banner shown 3 s, then the CTA card
SPEECH_END = o(34.26)
CTA_LEN = 4.6
DUR = END_T + CTA_LEN
CAP_Y = 0.80 * H          # lower part of the screen (user's choice), above the 12 % Reels UI
CAN = (0.215 * W, 0.64 * H)

# (phrase, source start of each word, source end of the phrase)
SCRIPT = [
    ("أوف.. شو !هالريحة؟", [3.55, 4.40, 5.26], 5.98),
    ("ريحة !عفن !بالمكيف!", [6.65, 6.90, 7.16], 7.80),
    ("اهدأ..", [8.25], 9.40),
    ("أول تشغيل لنظام *التدفئة", [9.78, 10.00, 10.40, 10.72], 11.16),
    ("بعد *الصيف", [11.16, 11.32], 11.82),
    ("ممكن تطلع ريحة", [12.16, 12.34, 12.68], 13.20),
    ("إذا اختفت الريحة", [14.36, 14.46, 14.78], 15.14),
    ("خلال *دقائق", [15.14, 15.40], 15.88),
    ("فهذا أمر *طبيعي", [15.88, 16.14, 16.32], 16.76),
    ("بس إذا استمرت", [16.76, 16.94, 17.10], 17.56),
    ("ريحة !العفن !والرطوبة", [17.56, 17.78, 18.08], 18.70),
    ("فهون نظام *التكييف", [19.16, 19.52, 19.88], 20.28),
    ("بحاجة *لتنظيف", [20.28, 20.64], 21.07),
    ("*AIRCO *Foam *Cleaner من *JLM", [21.66, 21.98, 22.16, 22.62, 22.74], 23.14),
    ("بساعدك تتخلص", [23.14, 23.56], 24.02),
    ("من !الروائح !الكريهة", [24.02, 24.16, 24.54], 25.22),
    ("والغير مرغوبة", [25.55, 25.84], 26.36),
    ("!والعفن الموجود", [26.36, 26.86], 27.22),
    ("في نظام *التدفئة", [27.22, 27.32, 27.64], 28.36),
    ("الموجود بالسيارة", [28.36, 28.80], 29.48),
    ("اطلب المنتج من jlmstore.com", [29.60, 30.08, 30.56, 30.70], 31.90),
    ("مع توفر التوصيل لكافة المناطق", [31.90, 32.44, 32.82, 33.28, 33.76], 34.26),
]


def words():
    out = []
    for text, starts, end in SCRIPT:
        toks = text.lstrip("#").split()
        assert len(toks) == len(starts), text
        ends = starts[1:] + [end]
        out += [(o(s), o(e), tk.lstrip("!*")) for tk, s, e in zip(toks, starts, ends)]
    return out


O.PHRASES = [p for p, _, _ in SCRIPT]
O.END_T = END_T


class Captions(O.Captions):
    def draw(self, f, t):
        if t >= END_T:
            return
        for p in self.phrases:
            if p["hidden"] or not (p["t0"] <= t < p["t1"]):
                continue
            active = max(i for i, it in enumerate(p["items"]) if it[2] <= t)
            lay = self.layer((tuple((wd, tone) for wd, tone, _, _ in p["items"]), active))
            q = min(1.0, (t - p["t0"]) / 0.10)
            R.over(f, lay, (W - lay.shape[1]) / 2, CAP_Y - lay.shape[0] / 2 + 10 * (1 - ease(q)), q)


# ------------------------------------------------------------------ icons ---
def _smell():
    out = []
    for x0 in (-0.42, 0.0, 0.42):
        ys = np.linspace(0.78, -0.78, 40)
        out.append(np.stack([x0 + 0.13 * np.sin((ys + 0.78) * math.pi * 1.6), ys], 1))
    return out


def _mold():
    body = V._arc(0, 0, 0.42, 0.42, 0, 360, 40)
    spikes = []
    for a in np.radians(np.arange(0, 360, 45)):
        p0 = np.array([0.42 * math.cos(a), 0.42 * math.sin(a)])
        p1 = p0 * 1.62
        spikes += [np.stack([p0, p1]), V._arc(p1[0] * 1.08, p1[1] * 1.08, 0.07, 0.07, 0, 360, 10)]
    dots = [V._arc(x, y, 0.07, 0.07, 0, 360, 10) for x, y in [(-0.14, -0.12), (0.16, 0.06), (-0.04, 0.20)]]
    return [body] + spikes + dots


def _fan():
    ring = V._arc(0, 0, 0.86, 0.86, 0, 360, 56)
    hub = V._arc(0, 0, 0.13, 0.13, 0, 360, 14)
    blades = []
    for k in range(3):
        a = math.radians(90 + 120 * k)
        pts = []
        for u in np.linspace(0, 1, 16):
            r = 0.16 + 0.56 * u
            th = a + 0.9 * u
            pts.append([r * math.cos(th), r * math.sin(th)])
        for u in np.linspace(1, 0, 16):
            r = 0.16 + 0.56 * u
            th = a + 0.9 * u - 0.55 * math.sin(u * math.pi) - 0.05
            pts.append([r * math.cos(th), r * math.sin(th)])
        blades.append(np.array(pts))
    return [ring, hub] + blades


def _spray():
    can = V._rrect(-0.44, -0.30, 0.10, 0.86, 0.10)
    neck = np.array([[-0.32, -0.30], [-0.28, -0.46], [-0.06, -0.46], [-0.02, -0.30]])
    cap = V._rrect(-0.24, -0.66, -0.10, -0.46, 0.03)
    band = np.array([[-0.44, 0.18], [0.10, 0.18]])
    foam = [V._arc(x, y, r, r, 0, 360, 16) for x, y, r in [(0.34, -0.66, 0.10), (0.58, -0.50, 0.13),
                                                             (0.40, -0.36, 0.08), (0.70, -0.78, 0.08)]]
    return [can, neck, cap, band] + foam


def _clock():
    face = V._arc(0, 0, 0.80, 0.80, 0, 360, 56)
    hands = np.array([[0.0, -0.50], [0.0, 0.0], [0.38, 0.18]])
    ticks = [np.array([[0.80 * math.cos(a), 0.80 * math.sin(a)], [0.64 * math.cos(a), 0.64 * math.sin(a)]])
             for a in np.radians([0, 90, 180, 270])]
    return [face, hands] + ticks


def _check():
    ring = V._arc(0, 0, 0.80, 0.80, -90, 270, 56)
    tick = np.array([[-0.40, 0.02], [-0.10, 0.32], [0.44, -0.30]])
    return [ring, tick]


V.ICONS.update({"smell": _smell, "mold": _mold, "fan": _fan, "spray": _spray, "clock": _clock, "check": _check})


def line_icon(name, size, color, p=1.0, width=5):
    ss = 3
    c = np.zeros((size * ss, size * ss), np.float32)
    sc = size * 0.40 * ss
    for st in V.partial_strokes(V.ICONS[name](), p):
        pts = np.round((st * sc + c.shape[0] / 2) * 4).astype(np.int32)
        cv2.polylines(c, [pts], False, 1.0, width * ss, cv2.LINE_AA, shift=2)
    c = cv2.resize(c, (size, size), interpolation=cv2.INTER_AREA)
    a = np.clip(c + cv2.GaussianBlur(c, (0, 0), 5) * 0.5, 0, 1)
    return np.dstack([a[..., None] * (np.array(color, np.float32) / 255), a]).astype(np.float32)


class Pairs(O.Pairs):
    def __init__(self, items, y):
        super().__init__(items)
        self.Y = y


# ------------------------------------------------------------ transitions ---
def _decode(path, rgb=False, first=0, last=None):
    """ProductionCrate 16:9 ProRes 4444 → 9:16 (scale to 1920 high, centre crop). uint8 frames."""
    hw = int(round(1920 * 16 / 9))
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vf",
                          f"scale={hw}:1920:flags=bicubic,crop={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgba", "-"],
                         capture_output=True, check=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 4)[first:last]
    return fr if rgb else np.ascontiguousarray(fr[..., 3])


class MatteReveal:
    """The next shot shows through the asset's alpha (asset colour not shown), retimed to `dur` seconds."""

    def __init__(self, file, t0, dur, first, last, sharpen=False):
        self.t0, self.dur = t0, dur
        self.a = _decode(TRANS / file, first=first, last=last + 1)
        self.sharpen = sharpen

    def alpha(self, t):
        u = (t - self.t0) / self.dur
        if u <= 0:
            return None
        if u >= 1:
            return 1.0
        i = min(int(u * (len(self.a) - 1) + 0.5), len(self.a) - 1)
        a = self.a[i].astype(np.float32) / 255
        if self.sharpen:              # LQ (480×270) mattes: firm up the upscaled edges
            a = np.clip((a - 0.5) * 3.0 + 0.5, 0, 1)
        return a[..., None]

    def mix(self, out_f, in_f, t):
        a = self.alpha(t)
        if a is None:
            return out_f
        if isinstance(a, float):
            return in_f
        return out_f * (1 - a) + in_f * a


class GlitchOverlay:
    """Glitched Transition RGB played over the hook cut; the cut sits on its fullest frame (frame 10)."""

    def __init__(self, cut):
        self.fr = _decode(TRANS / "glitch_rgb_LQ.mov", rgb=True, first=0, last=23)
        self.t0 = cut - 10 / FPS

    def draw(self, f, t):
        """The asset's alpha drives an RGB split + slice shift of our own frame (its blue/magenta colours
        are off-brand, so they are not painted)."""
        i = int(round((t - self.t0) * FPS))
        if not (0 <= i < len(self.fr)):
            return
        a = cv2.resize(self.fr[i][..., 3], (W // 4, H // 4), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        a = cv2.resize(a, (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
        k = 1 - abs(i - 10) / 12
        sh = int(34 * k)
        g = f.copy()
        g[..., 0] = np.roll(f[..., 0], sh, axis=1)
        g[..., 2] = np.roll(f[..., 2], -sh, axis=1)
        g = np.roll(g, int(18 * k), axis=1)
        g = np.minimum(g * 1.15 + 0.04, 1)
        f[:] = f * (1 - a) + g * a


# --------------------------------------------------------------- intro drop ---
class Intro:
    """A yellow JLM drop falls onto charcoal; on impact a ripple opens a circle onto the video."""
    T_HIT = 0.32

    def __init__(self):
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        self.r = np.hypot(xx - W / 2, yy - 0.42 * H)
        self.cha = np.array(CHA, np.float32) / 255

    def drop(self, f, y, sc=1.0, alpha=1.0):
        s = 3
        hh, ww = int(150 * sc), int(100 * sc)
        img = np.zeros((hh * s, ww * s), np.uint8)
        r = ww * s // 2
        cy = hh * s - r
        cv2.circle(img, (r, cy), r, 255, -1, cv2.LINE_AA)
        pts = np.array([[r, 0], [int(r * 0.05), cy - int(r * 0.25)], [int(r * 1.95), cy - int(r * 0.25)]], np.int32)
        cv2.fillPoly(img, [pts], 255, cv2.LINE_AA)
        a = cv2.resize(img, (ww, hh), interpolation=cv2.INTER_AREA).astype(np.float32) / 255 * alpha
        lay = np.dstack([a[..., None] * (np.array(YEL, np.float32) / 255), a]).astype(np.float32)
        R.over(f, lay, W / 2 - ww / 2, y - hh, 1.0)

    def draw(self, f, t):
        if t >= 0.75:
            return
        if t < self.T_HIT:
            f[:] = self.cha
            q = (t / self.T_HIT) ** 2
            self.drop(f, -40 + (0.42 * H + 40) * q, 1.0 + 0.15 * q)
            return
        u = (t - self.T_HIT) / 0.4
        rad = 1.25 * H * ease(u)
        inside = np.clip((rad - self.r) / 6 + 0.5, 0, 1)[..., None]
        f[:] = f * inside + self.cha * (1 - inside)
        ring = np.exp(-((self.r - rad) / 9) ** 2)[..., None] * (1 - u)
        f[:] = f * (1 - ring) + ring * (np.array(YEL, np.float32) / 255)
        if u < 0.35:
            self.drop(f, 0.42 * H + 30, 1.15 * (1 - u / 0.35), 1 - u / 0.35)


class Hook:
    """«ريحة غريبة» slams in (red, shake) → «بالسيارة؟» over the AC-panel close-up, out at the glitch cut."""

    def __init__(self):
        self.t1, self.t2, self.t_out = 0.62, 1.25, C1 - 0.12
        self.a = E.T.line([("ريحة", WHT), ("غريبة", RED)], 132, bold=True, shadow=True, pad=34)
        self.b = E.T.line([("بالسيارة؟", WHT)], 104, bold=True, shadow=True, pad=28)
        self.ic = None
        yy = np.arange(H, dtype=np.float32)[:, None, None]
        self.band = (0.55 * np.exp(-((yy - 0.47 * H) / (0.15 * H)) ** 2)).astype(np.float32)

    @staticmethod
    def shake(lt):
        k = math.exp(-lt * 9) * 14
        return k * math.sin(lt * 71), k * math.cos(lt * 53)

    def put(self, f, lay, cy, lt, alpha, s0=0.55, bump=1.5, shake=False):
        if lt < 0:
            return
        q = back(lt / 0.28, bump)
        dx, dy = self.shake(lt) if shake else (0, 0)
        l2, lx, ly = R.warp_premul(lay, s0 + (1 - s0) * q, W / 2 + dx, cy + dy, (lay.shape[1] / 2, lay.shape[0] / 2))
        R.over(f, l2, lx, ly, min(1.0, lt / 0.07) * alpha)

    def draw(self, f, t):
        if not (0.4 <= t < self.t_out + 0.25):
            return
        out = 1 - ease((t - self.t_out) / 0.25)
        f *= 1 - self.band * min(1.0, (t - 0.4) / 0.3) * out
        self.put(f, self.a, 0.43 * H, t - self.t1, out, shake=True)
        self.put(f, self.b, 0.515 * H, t - self.t2, out, s0=0.8, bump=1.0)
        # odour lines rising between the two words
        lt = t - self.t1 - 0.2
        if lt > 0:
            ic = line_icon("smell", 120, RED, ease(lt / 0.6), 5)
            R.over(f, ic, W / 2 - 60, 0.43 * H - 215 - 12 * math.sin(lt * 4), out * min(1.0, lt / 0.15))


# ------------------------------------------------------------------- pieces ---
def rounded_pill(w, h, fill, border=None, bw=4):
    s = 3
    img = np.zeros((h * s, w * s, 4), np.uint8)
    rr = h * s // 2
    layers = [(border + (255,), 0), (fill + (255,), bw * s)] if border else [(fill + (255,), 0)]
    for col, inset in layers:
        cv2.rectangle(img, (rr, inset), (w * s - rr, h * s - inset), col, -1)
        cv2.circle(img, (rr, rr), rr - inset, col, -1, cv2.LINE_AA)
        cv2.circle(img, (w * s - rr, rr), rr - inset, col, -1, cv2.LINE_AA)
    return R.to_premul(cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA))


def product_tag():
    txt = O.mixed_line((("JLM", YEL), ("AIRCO", WHT), ("Foam", WHT), ("Cleaner", WHT)), 44, shadow=False, pad=0)
    h, w = txt.shape[0] + 26, txt.shape[1] + 56
    pill = rounded_pill(w, h, (14, 15, 16), YEL, 3)
    R.paste_into(pill, txt, (w - txt.shape[1]) // 2, (h - txt.shape[0]) // 2 + 2)
    return pill


def url_pill(size=64):
    txt = R.latin_layer("www.jlmstore.com", size, CHA, 800, 0.01)
    h, w = int(size * 1.7), txt.shape[1] + int(size * 0.9)
    pill = rounded_pill(w, h, YEL)
    R.paste_into(pill, txt, (w - txt.shape[1]) // 2, (h - txt.shape[0]) // 2)
    return pill


V.ICONS["cart"] = lambda: [np.array([[-0.86, -0.56], [-0.62, -0.56], [-0.40, 0.26], [0.58, 0.26], [0.76, -0.34], [-0.52, -0.34]]),
                           V._arc(-0.26, 0.54, 0.12, 0.12, 0, 360, 16), V._arc(0.44, 0.54, 0.12, 0.12, 0, 360, 16)]


def shop_button():
    txt = E.T.line([("تسوّق الآن", WHT)], 60, bold=True, shadow=False, pad=0)
    ic = line_icon("cart", 76, YEL, 1.0, 5)
    h = 118
    w = txt.shape[1] + ic.shape[1] + 110
    b = rounded_pill(w, h, (20, 21, 22), YEL, 5)
    R.paste_into(b, txt, w - 50 - txt.shape[1], (h - txt.shape[0]) // 2 + 2)
    R.paste_into(b, ic, 40, (h - ic.shape[0]) // 2 + 4)
    return b


def cursor_layer(size=86):
    s = 3
    pts = np.array([[0, 0], [0, 0.78], [0.2, 0.6], [0.34, 0.92], [0.46, 0.86], [0.32, 0.56], [0.58, 0.56]]) * size * s
    img = np.zeros((size * s + 20, size * s + 20, 4), np.uint8)
    p = (pts + 10).astype(np.int32)
    cv2.fillPoly(img, [p], (255, 255, 255, 255), cv2.LINE_AA)
    cv2.polylines(img, [p], True, (20, 21, 22, 255), 4 * s, cv2.LINE_AA)
    return R.to_premul(cv2.resize(img, (img.shape[1] // s, img.shape[0] // s), interpolation=cv2.INTER_AREA))


class EndCard:
    def __init__(self, t0):
        self.t0 = t0
        self.logo = O.logo_layer(460)
        self.name = O.mixed_line((("AIRCO", WHT), ("Foam", WHT), ("Cleaner", YEL)), 70, shadow=False, pad=10)
        self.sub = E.T.line([("منظف", SIL), ("ومعطّر", SIL), ("نظام التكييف", SIL)], 46, bold=True, shadow=False, pad=8)
        self.h1 = E.T.line([("اطلب المنتج", WHT), ("الآن", YEL)], 88, bold=True, shadow=False, pad=10)
        self.h2 = E.T.line([("من خلال الموقع الإلكتروني", WHT)], 56, bold=False, shadow=False, pad=8)
        self.pill = url_pill(62)
        self.btn = shop_button()
        self.cur = cursor_layer()
        self.deliv = E.T.line([("مع توفّر", WHT), ("خدمة التوصيل", YEL), ("لكافة المناطق", WHT)], 48, bold=True, shadow=False, pad=8)
        self.tr = V.EndCard(t0)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        self.vign = (0.06 * np.exp(-(((xx - W / 2) / 520) ** 2 + ((yy - 0.36 * H) / 700) ** 2)))[..., None]
        self.vign = self.vign * np.array([1.0, 0.75, 0.15], np.float32)

    def rise(self, f, lay, y, lt, dur=0.4):
        q = ease(lt / dur)
        if q > 0:
            R.over(f, lay, (W - lay.shape[1]) / 2, y - lay.shape[0] / 2 + 16 * (1 - q), q)

    def draw(self, f, t):
        lt = t - self.t0
        b = ease((lt + 0.1) / 0.4)
        if b <= 0:
            return
        small = cv2.resize(f, (W // 6, H // 6), interpolation=cv2.INTER_AREA)
        bg = cv2.resize(cv2.GaussianBlur(small, (0, 0), 1 + 4 * b), (W, H), interpolation=cv2.INTER_CUBIC)
        bg = bg * (1 - 0.70 * b) + self.vign * b
        f[:] = f * (1 - b) + bg * b
        self.rise(f, self.logo, 0.165 * H, lt - 0.15, 0.45)
        self.rise(f, self.name, 0.300 * H, lt - 0.45)
        self.rise(f, self.sub, 0.345 * H, lt - 0.6)
        self.rise(f, self.h1, 0.425 * H, lt - 0.85)
        self.rise(f, self.h2, 0.473 * H, lt - 1.05)
        q = back((lt - 1.25) / 0.4, 1.0)
        if q > 0:
            pill = self.pill.copy()
            for sp in ((lt - 1.9) / 0.7, (lt - 4.0) / 0.7):
                if 0 < sp < 1:
                    xs = np.arange(pill.shape[1], dtype=np.float32)
                    band = np.exp(-((xs - (-80 + (pill.shape[1] + 160) * ease(sp))) / 40) ** 2)[None, :, None]
                    pill[..., :3] += band * pill[..., 3:4] * 0.45
            lay, x, y = R.warp_premul(pill, 0.6 + 0.4 * q, W / 2, 0.535 * H, (pill.shape[1] / 2, pill.shape[0] / 2))
            R.over(f, lay, x, y, min(1.0, q))
        q = back((lt - 1.75) / 0.4, 1.2)
        if q > 0:
            tap = lt - 2.75
            press = 1 - 0.07 * math.exp(-((tap - 0.05) / 0.09) ** 2)
            breathe = 1 + (0.025 * math.sin((lt - 3.1) * 2 * math.pi / 1.1) if lt > 3.1 else 0)
            by = 0.605 * H
            if tap > 0:
                rr = 60 + 260 * ease(tap / 0.6)
                ring = np.zeros((H, W), np.float32)
                cv2.ellipse(ring, (int(W / 2), int(by)), (int(rr * 1.6), int(rr * 0.55)), 0, 0, 360, 1.0, 4, cv2.LINE_AA)
                ring *= max(0.0, 1 - tap / 0.6)
                a = ring[..., None]
                f[:] = f * (1 - a) + a * (np.array(YEL, np.float32) / 255)
            lay, x, y = R.warp_premul(self.btn, (0.6 + 0.4 * q) * press * breathe, W / 2, by,
                                      (self.btn.shape[1] / 2, self.btn.shape[0] / 2))
            R.over(f, lay, x, y, min(1.0, q))
            c = ease((lt - 2.2) / 0.5)
            if 0 < c and lt < 3.6:
                ca = min(1.0, c * 2) * (1 - ease((lt - 3.3) / 0.3))
                R.over(f, self.cur, W / 2 + 140 + 260 * (1 - c), by + 20 + 300 * (1 - c), ca)
        q = ease((lt - 2.4) / 0.3)
        if q > 0:
            tr = self.tr.truck(ease((lt - 2.4) / 0.8), 120)
            row = self.deliv.shape[1] + tr.shape[1]
            x0, y = (W - row) / 2, 0.675 * H
            R.over(f, tr, x0, y - tr.shape[0] / 2, q)
            R.over(f, self.deliv, x0 + tr.shape[1], y - self.deliv.shape[0] / 2 + 4, q)


def zoom(f, t, k):
    """Soft push per shot + Fast-Paced punch-ins on «اهدأ» and «بس إذا»; push-in to the can in the car."""
    s0 = CUTS[k]
    s1 = CUTS[k + 1] if k + 1 < len(CUTS) else END_T
    u = min(max((t - s0) / (s1 - s0), 0), 1)
    ax, ay = 0.5 * W, 0.36 * H
    if k == 0:
        sc = 1.0 + 0.06 * ease(u)
        ax, ay = 0.5 * W, 0.40 * H
    elif k == 1:
        sc = 1.0 + 0.04 * ease(u) + 0.08 * ease((t - o(8.25)) / 0.18)
        ax, ay = 0.55 * W, 0.40 * H
    elif k == 2:
        p = ease((t - o(16.76)) / 0.22)          # punch-in to a chest-up framing (user's reference frame)
        sc = 1.0 + 0.04 * ease(u) + 0.62 * p
        ax, ay = 0.5 * W + 0.061 * W * p, 0.42 * H - 0.219 * H * p
    elif k == 3:
        sc = 1.0 + 0.08 * ease(u)
        ax, ay = 0.42 * W, 0.45 * H
    elif k == 4:
        sc = 1.0 + 0.10 * ease((t - s0) / 1.6) + 0.03 * ease(u)
        ax, ay = CAN
    else:
        sc = 1.0 + 0.04 * ease(u)
    M = np.float32([[sc, 0, ax * (1 - sc)], [0, sc, ay * (1 - sc)]])
    return cv2.warpAffine(f, M, (W, H), flags=cv2.INTER_CUBIC if sc > 1.2 else cv2.INTER_LINEAR,
                          borderMode=cv2.BORDER_REFLECT)


VF = f"scale={W}:{H}:flags=lanczos,eq=contrast=1.05:saturation=1.06"


def read_frames(src, ss, dur):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{ss}", "-i", src, "-t", f"{dur}", "-vf", VF,
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-r", str(FPS), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--stills")
    ap.add_argument("--music")
    a = ap.parse_args()
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    caps = Captions(words())
    for wd, s, e in caps.all:
        print(f"{s:5.2f}-{e:5.2f} {wd}")
    intro, hook = Intro(), Hook()
    glitch = GlitchOverlay(C1)
    T2 = MatteReveal("matte_square_slide_4K.mov", C2 - 0.40, 0.40, 17, 61)          # car → presenter (ends on the cut)
    T3 = MatteReveal("matte_scale_wipe_LQ.mov", C3, 0.45, 3, 40, sharpen=True)     # presenter → foam in the vent
    T5 = MatteReveal("matte_square_slide_4K.mov", C5, 0.45, 17, 61)                # in the car → banner
    pre2 = read_frames(a.src, GAP_B - 0.40, 0.40)        # presenter shot frames that play under T2
    pA = Pairs([(o(14.46), o(15.88), o(17.50), ("clock", SIL, "تختفي خلال دقائق"), ("check", YEL, "أمر طبيعي"))], 0.655 * H)
    pB = Pairs([(o(17.78), o(19.16), o(21.12), ("mold", RED, "عفن ورطوبة"), ("fan", YEL, "تنظيف المكيف"))], 0.655 * H)
    pC = Pairs([(o(24.16), o(26.36), o(29.40), ("smell", RED, "روائح كريهة"), ("spray", YEL, "تنظيف بالرغوة"))], 0.235 * H)
    tag, tag_t = product_tag(), (o(21.66), C4 + 0.3)
    logo = O.logo_layer(200)
    end = EndCard(END_T)

    filt = (f"[0:v]trim={S0}:{GAP_A},setpts=PTS-STARTPTS[a];[0:v]trim={GAP_B},setpts=PTS-STARTPTS[b];"
            f"[a][b]concat=n=2:v=1:a=0,fps={FPS},{VF}[v]")
    src = subprocess.Popen(["ffmpeg", "-v", "error", "-i", a.src, "-filter_complex", filt, "-map", "[v]",
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    want, n_frames = None, int(round(DUR * FPS))
    if a.stills:
        want = {int(round(float(s) * FPS)) for s in a.stills.split(",")}
        n_frames = max(want) + 1
    tmp_v = out.with_name(out.stem + "_video_tmp.mp4")
    enc = None
    if want is None:
        enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                                "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium",
                                "-crf", "18", "-pix_fmt", "yuv420p", str(tmp_v)], stdin=subprocess.PIPE)
    last, frozen = None, {}
    for n in range(n_frames):
        t = n / FPS
        if t < SPEECH_END + 0.05:
            raw = src.stdout.read(W * H * 3)
            if len(raw) == W * H * 3:
                last = np.frombuffer(raw, np.uint8).reshape(H, W, 3)
        k = max(i for i, c in enumerate(CUTS) if c <= t + 1e-6)
        for c in (C3, C5):                       # keep the last frame of the outgoing shot for mattes after a cut
            if n == int(round(c * FPS)) - 1:
                frozen[c] = last.copy()
        def fl(img):
            return img.astype(np.float32) * (1 / 255)
        f = zoom(fl(last), min(t, END_T + 0.5), k)
        if T2.t0 <= t < C2:                      # presenter shot revealed through the square-slide matte
            j = min(int(round((t - T2.t0) * FPS)), len(pre2) - 1)
            f = T2.mix(f, zoom(fl(pre2[j]), C2, 2), t)
        for T, c, kk in ((T3, C3, 2), (T5, C5, 4)):
            if c <= t < c + T.dur:
                f = T.mix(zoom(fl(frozen[c]), c - 1 / FPS, kk), f, t)
        if t < END_T + 0.3:
            hook.draw(f, t)
            glitch.draw(f, t)
            if tag_t[0] <= t < tag_t[1]:
                p = ease((t - tag_t[0]) / 0.25) * (1 - ease((t - tag_t[1] + 0.2) / 0.2))
                R.over(f, tag, (W - tag.shape[1]) / 2, 0.165 * H + 10 * (1 - p), p)
            pA.draw(f, t)
            pB.draw(f, t)
            pC.draw(f, t)
            caps.draw(f, t)
            if t > 0.9:
                R.over(f, logo, 26, 0.068 * H, ease((t - 0.9) / 0.4) * (1 - ease((t - END_T) / 0.3)))
        intro.draw(f, t)
        end.draw(f, t)
        img = (np.clip(f, 0, 1) * 255 + 0.5).astype(np.uint8)
        if want is not None:
            if n in want:
                cv2.imwrite(str(out.parent / f"still_{t:05.2f}.jpg"), cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
            continue
        enc.stdin.write(img.tobytes())
    src.stdout.close()
    src.kill()
    if enc is None:
        return
    enc.stdin.close()
    enc.wait()

    # ---------------------------------------------------------------- audio ---
    sr = 48000
    nS = int(DUR * sr)
    fx = np.zeros(nS, np.float32)

    def place(sig, at):
        i = int(at * sr)
        m = min(len(sig), nS - i)
        if m > 0:
            fx[i:i + m] += sig[:m]

    ticks = [(x + 0.05, 480.0) for p in (pA, pB, pC) for it in p.items for x in it[:2]]
    ticks += [(Intro.T_HIT, 380.0), (hook.t1 + 0.02, 420.0), (hook.t2 + 0.02, 440.0), (tag_t[0] + 0.05, 520.0),
              (END_T + 1.3, 440.0), (END_T + 2.8, 520.0)]
    for at, f0 in ticks:
        place(V.soft_tick(sr, f0), at)
    place(V.soft_swell(sr), C1 - 0.35)
    place(V.soft_swell(sr), END_T - 0.2)
    fxw = out.with_name(out.stem + "_fx.wav")
    import wave
    with wave.open(str(fxw), "wb") as wv:
        wv.setnchannels(2)
        wv.setsampwidth(2)
        wv.setframerate(sr)
        wv.writeframes((np.clip(np.stack([fx, fx], 1), -1, 1) * 32767).astype(np.int16).tobytes())
    # the transitions' own sounds at 30 %, timed to their retimed visuals
    tr = [("matte_square_slide_4K.mov", C2 - 0.40 - 0.35), ("matte_scale_wipe_LQ.mov", C3 - 0.10),
          ("matte_square_slide_4K.mov", C5 - 0.35)]
    music = a.music if a.music and a.music != "none" else None
    ins = ["-i", str(tmp_v), "-i", a.src, "-i", str(fxw)]
    for fn, _ in tr:
        ins += ["-i", str(TRANS / fn)]
    if music:
        ins += ["-i", music]
    fc = (f"[1:a]atrim={S0}:{GAP_A},asetpts=PTS-STARTPTS[v1];[1:a]atrim={GAP_B},asetpts=PTS-STARTPTS[v2];"
          f"[v1][v2]acrossfade=d=0.015,aresample=48000,aformat=channel_layouts=stereo,apad=whole_dur={DUR},asplit[v][vk];")
    mix = ["[v]", "[2:a]"]
    for i, (_, at) in enumerate(tr):
        fc += f"[{3 + i}:a]aresample=48000,aformat=channel_layouts=stereo,volume=0.3,adelay={int(max(at, 0) * 1000)}:all=1[t{i}];"
        mix.append(f"[t{i}]")
    if music:
        mi = 3 + len(tr)
        fc += (f"[{mi}:a]atrim=0:{DUR},aresample=48000,aformat=channel_layouts=stereo,"
               f"afade=t=in:d=0.3,afade=t=out:st={DUR - 1.4}:d=1.4,volume=-21dB[m];"
               "[m][vk]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=300[md];")
        mix.append("[md]")
    else:
        fc += "[vk]anullsink;"
    fc += ("".join(mix) + f"amix=inputs={len(mix)}:normalize=0:duration=first,"
           "volume=-3dB,alimiter=limit=0.63:attack=2:release=60:level=false,loudnorm=I=-14:TP=-2.5:LRA=11[a]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *ins, "-filter_complex", fc,
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-t", f"{DUR:.2f}", "-movflags", "+faststart", str(out)], check=True)
    for p in (tmp_v, fxw):
        p.unlink(missing_ok=True)
    print("wrote", out)


if __name__ == "__main__":
    main()
