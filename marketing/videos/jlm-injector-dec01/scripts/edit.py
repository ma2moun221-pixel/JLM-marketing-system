"""JLM Injector Cleaner — reel from the client's WhatsApp clip (2026-11-18 11.40.52), usual JLM look:
Clean / Minimal + a Kinetic opening (EDIT_STYLES.md §1 + §5, VIDEO_STYLE.md), on the jump-cut from cut.py.

    python3 scripts/cut.py src/raw.mp4 build/cut.mov
    python3 scripts/edit.py --src build/cut.mov --out out/jlm_injector_cleaner.mp4 [--stills 1,5,...] [--music m.mp3]

- Intro: a yellow JLM drop falls on charcoal and opens the picture with a ripple.
- Kinetic hook: «يكفي!» slams in → «الوقود غالي» → «ليش تخلّي سيارتك / تصرف أكثر؟», with the
  fuel → gauge icon pair drawing itself under it.
- Karaoke captions at 66 % height; linked icon pairs per idea (red = problem, yellow = solution).
- Product shot: punch-in on the can + «JLM Injector Cleaner» tag.
- The source's black end screen is replaced by an animated CTA over the defocused product shot:
  logo · Injector Cleaner · «اطلب المنتج الآن / من خلال الموقع الإلكتروني» · www.jlmstore.com pill ·
  «تسوّق الآن» button tapped by a cursor · «مع توفّر خدمة التوصيل» · «أو تواصل معنا مباشرة».
Shared pieces come from jlm-care-edit/scripts/edit_v3.py and jlm-edit-oct28/scripts/edit.py.
"""
import argparse
import math
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location("oct28_edit", ROOT / "marketing/videos/jlm-edit-oct28/scripts/edit.py")
O = importlib.util.module_from_spec(_spec)   # oct28 GDI injector edit: mixed_line, icons, Pairs, logo
_spec.loader.exec_module(O)

V, E, R = O.V, O.E, O.R
W, H, FPS = 1080, 1920, 30
YEL, WHT, RED, GREY, CHA, SIL = O.YEL, O.WHT, O.RED, O.GREY, O.CHA, O.SIL
ease, back = O.ease, O.back

END_T = 18.01                      # source black screen starts here (cut timeline) → CTA card
HOLD = 1.5
SRC_END = 23.32
DUR = SRC_END + HOLD
CUTS = [0.0, 3.40, 4.10, 6.84, 11.76, END_T]
PRODUCT = (11.76, END_T)
CAN = (0.66 * W, 0.76 * H)         # where the can is in the product shot

SEGMENTS = [
    (0.45, 3.35, "بكفي الوقود غالي ليش تخلّي سيارتك تصرف أكثر؟"),
    (4.19, 6.80, "البخاخ يرش الوقود على شكل رذاذ ناعم"),
    (6.95, 11.70, "الرواسب الكربونية تؤدي لتسكير البخاخ وبالتالي زيادة في استهلاك الوقود"),
    (11.83, 18.01, "Injector Cleaner من JLM بتنضاف لخزان الوقود وبتمنع تراكم الرواسب الكربونية على البخاخات"),
    (18.11, 23.32, "اطلب منتجاتنا من jlmstore.com أو من خلال التواصل معنا"),
]
PHRASES = [
    "#بكفي", "#الوقود غالي", "#ليش تخلّي سيارتك", "#تصرف أكثر؟",
    "*البخاخ يرش الوقود", "على شكل *رذاذ *ناعم",
    "!الرواسب !الكربونية", "تؤدي !لتسكير البخاخ", "وبالتالي !زيادة", "في !استهلاك الوقود",
    "*Injector *Cleaner من *JLM", "بتنضاف لخزان الوقود", "وبتمنع تراكم", "!الرواسب الكربونية", "على البخاخات",
    "#اطلب منتجاتنا من jlmstore.com", "#أو من خلال التواصل معنا",
]
O.SEGMENTS, O.PHRASES, O.END_T = SEGMENTS, PHRASES, END_T


class Captions(O.Captions):
    def draw(self, f, t):
        y = 0.585 * H if PRODUCT[0] <= t < PRODUCT[1] else 0.66 * H
        for p in self.phrases:
            if p["hidden"] or not (p["t0"] <= t < p["t1"]):
                continue
            active = max(i for i, it in enumerate(p["items"]) if it[2] <= t)
            lay = self.layer((tuple((wd, tone) for wd, tone, _, _ in p["items"]), active))
            R.over(f, lay, (W - lay.shape[1]) / 2, y - lay.shape[0] / 2, min(1.0, (t - p["t0"]) / 0.08))


# ------------------------------------------------------------------ icons ---
def _mist():
    noz = np.array([[-0.16, -0.80], [-0.16, -0.42], [0.16, -0.42], [0.16, -0.80]])
    tip = np.array([[-0.07, -0.42], [-0.07, -0.30], [0.07, -0.30], [0.07, -0.42]])
    rays = [np.array([[0.0, -0.22], [0.52 * math.sin(a), -0.22 + 0.52 * math.cos(a)]]) for a in np.radians([-34, -12, 12, 34])]
    dots = [V._arc(0.80 * math.sin(a), -0.22 + 0.80 * math.cos(a), 0.05, 0.05, 0, 360, 10) for a in np.radians([-40, -20, 0, 20, 40])]
    dots += [V._arc(0.62 * math.sin(a), -0.22 + 0.98 * math.cos(a), 0.04, 0.04, 0, 360, 10) for a in np.radians([-26, 0, 26])]
    return [noz, tip] + rays + dots


def _gauge_hi():
    g = O._gauge()
    g[-3] = np.array([[0, 0.20], [0.50 * math.cos(math.radians(-15)), 0.20 + 0.50 * math.sin(math.radians(-15))]])
    return g


def _cart():
    body = np.array([[-0.86, -0.56], [-0.62, -0.56], [-0.40, 0.26], [0.58, 0.26], [0.76, -0.34], [-0.52, -0.34]])
    w1 = V._arc(-0.26, 0.54, 0.12, 0.12, 0, 360, 16)
    w2 = V._arc(0.44, 0.54, 0.12, 0.12, 0, 360, 16)
    return [body, w1, w2]


def _chat():
    bub = np.concatenate([V._rrect(-0.78, -0.62, 0.78, 0.38, 0.22), [[-0.40, 0.38], [-0.56, 0.70], [-0.12, 0.38]]])
    dots = [V._arc(x, -0.12, 0.07, 0.07, 0, 360, 12) for x in (-0.36, 0.0, 0.36)]
    return [bub] + dots


V.ICONS.update({"mist": _mist, "gauge_hi": _gauge_hi, "cart": _cart, "chat": _chat})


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


# ---------------------------------------------------------------- kinetic hook ---
class Hook:
    def __init__(self, caps):
        at = caps.at
        self.t1, self.t2, self.t3, self.t4 = at("بكفي"), at("الوقود"), at("ليش"), at("تصرف")
        self.t_out = CUTS[1] - 0.05
        self.a = E.T.line([("بكفي!", YEL)], 150, bold=True, shadow=True, pad=34)
        self.b = E.T.line([("الوقود", WHT), ("غالي", RED)], 92, bold=True, shadow=True, pad=26)
        self.c = E.T.line([("ليش تخلّي سيارتك", WHT)], 74, bold=True, shadow=True, pad=22)
        self.d = E.T.line([("تصرف", RED), ("أكثر؟", RED)], 132, bold=True, shadow=True, pad=30)
        yy = np.arange(H, dtype=np.float32)[:, None, None]
        self.band = (0.60 * np.exp(-((yy - 0.62 * H) / (0.17 * H)) ** 2)).astype(np.float32)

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
        if not (0.3 <= t < self.t_out + 0.3):
            return
        out = 1 - ease((t - self.t_out) / 0.3)
        f *= 1 - self.band * min(1.0, (t - 0.3) / 0.3) * out
        first = out * (1 - ease((t - self.t3 + 0.05) / 0.15))
        if first > 0:
            self.put(f, self.a, 0.545 * H, t - self.t1, first, shake=True)
            self.put(f, self.b, 0.635 * H, t - self.t2, first, s0=0.8, bump=1.0)
        self.put(f, self.c, 0.545 * H, t - self.t3, out, s0=0.8, bump=1.0)
        self.put(f, self.d, 0.630 * H, t - self.t4, out, shake=True)


# ------------------------------------------------------------------- pieces ---
def product_tag():
    txt = O.mixed_line((("JLM", YEL), ("Injector", WHT), ("Cleaner", WHT)), 46, shadow=False, pad=0)
    h, w = txt.shape[0] + 26, txt.shape[1] + 56
    s = 3
    img = np.zeros((h * s, w * s, 4), np.uint8)
    rr = h * s // 2
    for fill, inset in [(YEL + (255,), 0), ((14, 15, 16, 230), 3 * s)]:
        cv2.rectangle(img, (rr, inset), (w * s - rr, h * s - inset), fill, -1)
        cv2.circle(img, (rr, rr), rr - inset, fill, -1, cv2.LINE_AA)
        cv2.circle(img, (w * s - rr, rr), rr - inset, fill, -1, cv2.LINE_AA)
    pill = R.to_premul(cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA))
    R.paste_into(pill, txt, (w - txt.shape[1]) // 2, (h - txt.shape[0]) // 2 + 2)
    return pill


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


def url_pill(size=64):
    txt = R.latin_layer("www.jlmstore.com", size, CHA, 800, 0.01)
    h, w = int(size * 1.7), txt.shape[1] + int(size * 0.9)
    pill = rounded_pill(w, h, YEL)
    R.paste_into(pill, txt, (w - txt.shape[1]) // 2, (h - txt.shape[0]) // 2)
    return pill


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


ASSETS = HERE.parent / "assets"


def load_rgba(path, height):
    from PIL import Image
    im = Image.open(path).convert("RGBA")
    im = im.resize((int(im.width * height / im.height), height), Image.LANCZOS)
    return R.to_premul(np.array(im))


class PumpInsert:
    """«الوقود غالي»: cut to a fuel-pump photo (vertical crop, slow push-in, warm dark grade)."""

    def __init__(self, t0, t1):
        self.t0, self.t1 = t0, t1
        im = cv2.cvtColor(cv2.imread(str(ASSETS / "fuel_pump.jpg")), cv2.COLOR_BGR2RGB).astype(np.float32) / 255
        h, w = im.shape[:2]
        cw = int(h * 9 / 16)
        x0 = int(min(max(0.64 * w - cw / 2, 0), w - cw))
        crop = cv2.resize(im[:, x0:x0 + cw], (W, H), interpolation=cv2.INTER_CUBIC)
        self.img = np.clip((np.power(crop, 0.62) - 0.5) * 1.15 + 0.5, 0, 1) * np.array([1.04, 1.0, 0.92], np.float32)

    def draw(self, f, t):
        if not (self.t0 <= t < self.t1):
            return
        u = (t - self.t0) / (self.t1 - self.t0)
        sc = 1.0 + 0.06 * u
        M = np.float32([[sc, 0, W / 2 * (1 - sc)], [0, sc, 0.45 * H * (1 - sc)]])
        f[:] = cv2.warpAffine(self.img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


class Spray:
    """Procedural fine golden mist from the injector tip on the close-up (no stock footage)."""

    def __init__(self, t0, t1, tip, ang):
        self.t0, self.t1, self.tip, self.ang = t0, t1, tip, ang
        rng = np.random.default_rng(4)
        self.p = [(rng.normal(0, 0.26), rng.uniform(220, 720), rng.uniform(0, 0.4), rng.uniform(1.0, 2.6)) for _ in range(900)]

    def draw(self, f, t):
        if not (self.t0 <= t < self.t1 + 0.3):
            return
        out = 1 - ease((t - self.t1) / 0.3)
        m = np.zeros((H, W), np.float32)
        for da, spd, dl, r in self.p:
            u = t - self.t0 - dl
            if u <= 0:
                continue
            d = spd * (1 - math.exp(-u * 2.6))
            a = self.ang + da * (1 + 0.6 * u)
            x, y = self.tip[0] + d * math.cos(a), self.tip[1] + d * math.sin(a)
            al = max(0.0, 1 - u / 1.6)
            cv2.circle(m, (int(x), int(y)), int(r * (1 + u)), al, -1, cv2.LINE_AA)
        m = cv2.GaussianBlur(m, (0, 0), 1.4)
        m += cv2.GaussianBlur(m, (0, 0), 12) * 2.2
        a = np.clip(m, 0, 1)[..., None] * 0.95 * out
        f[:] = f * (1 - a) + a * np.array([1.0, 0.90, 0.62], np.float32)


class EndCard:
    def __init__(self, t0):
        self.t0 = t0
        self.logo = O.logo_layer(440)
        self.name = O.mixed_line((("Injector", SIL), ("Cleaner", SIL)), 62, shadow=False, pad=10)
        self.h1 = E.T.line([("اطلب المنتج", WHT), ("الآن", YEL)], 88, bold=True, shadow=False, pad=10)
        self.h2 = E.T.line([("من خلال الموقع الإلكتروني", WHT)], 58, bold=False, shadow=False, pad=8)
        self.pill = url_pill(62)
        self.btn = shop_button()
        self.cur = cursor_layer()
        self.deliv = E.T.line([("مع توفّر", WHT), ("خدمة التوصيل", YEL)], 52, bold=True, shadow=False, pad=8)
        self.chat_t = E.T.line([("أو تواصل معنا مباشرة", SIL)], 44, bold=True, shadow=False, pad=8)
        self.tr = V.EndCard(t0)
        self.bottles = [load_rgba(ASSETS / "diesel.png", 430), load_rgba(ASSETS / "petrol.png", 430)]
        g = np.zeros((520, 760), np.float32)
        cv2.ellipse(g, (380, 260), (300, 210), 0, 0, 360, 1.0, -1)
        g = cv2.GaussianBlur(g, (0, 0), 60) * 0.45
        self.glow = np.dstack([g[..., None] * (np.array(YEL, np.float32) / 255), g]).astype(np.float32)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        self.vign = (0.06 * np.exp(-(((xx - W / 2) / 520) ** 2 + ((yy - 0.40 * H) / 700) ** 2)))[..., None]
        self.bg = None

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
        bg = bg * (1 - 0.66 * b) + self.vign * np.array([1.0, 0.75, 0.15], np.float32) * b
        f[:] = f * (1 - b) + bg * b
        self.rise(f, self.logo, 0.125 * H, lt - 0.15, 0.45)
        # the two Injector Cleaner bottles (Diesel + Petrol) rise in with a soft yellow glow and float
        q = ease((lt - 0.35) / 0.5)
        if q > 0:
            R.over(f, self.glow, (W - self.glow.shape[1]) / 2, 0.29 * H - self.glow.shape[0] / 2, q)
        for i, (bt, dx, rot) in enumerate(zip(self.bottles, (-120, 120), (-6, 6))):
            q = back((lt - 0.35 - 0.12 * i) / 0.5, 1.2)
            if q <= 0:
                continue
            fl = 6 * math.sin((lt - i * 0.7) * 2 * math.pi / 2.4)
            cx, cy = W / 2 + dx, 0.29 * H + 90 * (1 - min(q, 1.0)) + fl
            sc = 0.85 + 0.15 * q
            M = cv2.getRotationMatrix2D((bt.shape[1] / 2, bt.shape[0] / 2), rot * min(q, 1.0), sc)
            pad = 80
            M[:, 2] += pad
            lay = cv2.warpAffine(bt, M, (bt.shape[1] + 2 * pad, bt.shape[0] + 2 * pad), flags=cv2.INTER_LINEAR)
            R.over(f, lay, cx - lay.shape[1] / 2, cy - lay.shape[0] / 2, min(1.0, (lt - 0.35 - 0.12 * i) / 0.15))
        self.rise(f, self.name, 0.415 * H, lt - 0.6)
        self.rise(f, self.h1, 0.468 * H, lt - 0.85)
        self.rise(f, self.h2, 0.515 * H, lt - 1.05)
        q = back((lt - 1.25) / 0.4, 1.0)
        if q > 0:
            pill = self.pill.copy()
            for sp in ((lt - 1.9) / 0.7, (lt - 4.2) / 0.7):
                if 0 < sp < 1:
                    xs = np.arange(pill.shape[1], dtype=np.float32)
                    band = np.exp(-((xs - (-80 + (pill.shape[1] + 160) * ease(sp))) / 40) ** 2)[None, :, None]
                    pill[..., :3] += band * pill[..., 3:4] * 0.45
            lay, x, y = R.warp_premul(pill, 0.6 + 0.4 * q, W / 2, 0.57 * H, (pill.shape[1] / 2, pill.shape[0] / 2))
            R.over(f, lay, x, y, min(1.0, q))
        # «تسوّق الآن» button: pops, a cursor slides in and taps it (press + ripple), then it breathes
        q = back((lt - 1.75) / 0.4, 1.2)
        if q > 0:
            tap = lt - 2.75
            press = 1 - 0.07 * math.exp(-((tap - 0.05) / 0.09) ** 2)
            breathe = 1 + (0.025 * math.sin((lt - 3.1) * 2 * math.pi / 1.1) if lt > 3.1 else 0)
            by = 0.638 * H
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
                cx = W / 2 + 140 + 260 * (1 - c)
                cy = by + 20 + 300 * (1 - c)
                ca = min(1.0, c * 2) * (1 - ease((lt - 3.3) / 0.3))
                R.over(f, self.cur, cx, cy, ca)
        q = ease((lt - 2.5) / 0.3)
        if q > 0:
            tr = self.tr.truck(ease((lt - 2.5) / 0.8), 130)
            row = self.deliv.shape[1] + tr.shape[1]
            x0, y = (W - row) / 2, 0.70 * H
            R.over(f, tr, x0, y - tr.shape[0] / 2, q)
            R.over(f, self.deliv, x0 + tr.shape[1], y - self.deliv.shape[0] / 2 + 4, q)
        q = ease((lt - 3.1) / 0.35)
        if q > 0:
            ic = line_icon("chat", 70, SIL, ease((lt - 3.1) / 0.7), 4)
            row = self.chat_t.shape[1] + ic.shape[1] + 8
            x0, y = (W - row) / 2, 0.748 * H
            R.over(f, ic, x0, y - ic.shape[0] / 2, q)
            R.over(f, self.chat_t, x0 + ic.shape[1] + 8, y - self.chat_t.shape[0] / 2 + 3, q)


def zoom(f, t):
    k = max(i for i, c in enumerate(CUTS[:-1]) if c <= t)
    s0, s1 = CUTS[k], CUTS[k + 1]
    u = (min(t, s1) - s0) / (s1 - s0)
    if k == 0:                                  # hook: punch-in on «يكفي» then drift
        sc = 1.0 + 0.08 * ease((t - 0.45) / 0.25) + 0.03 * ease(u)
        ax, ay = 0.5 * W, 0.24 * H
    elif k == 4:                                # product: push in towards the can
        sc = 1.0 + 0.10 * ease((t - s0) / 1.4) + 0.03 * ease(u)
        ax, ay = CAN
    else:
        sc = 1.0 + 0.05 * ease(u)
        ax, ay = (0.5 * W, 0.30 * H)
    M = np.float32([[sc, 0, ax * (1 - sc)], [0, sc, ay * (1 - sc)]])
    return cv2.warpAffine(f, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)


def music_bed(path, dur):
    """Placeholder bed (≈ 118 BPM, soft pluck + sub) until the client picks a track; ducked under the voice later."""
    sr = 48000
    n = int(dur * sr)
    t = np.arange(n) / sr
    beat = 60 / 118
    x = np.zeros(n, np.float32)
    prog = [(220.0, 261.6, 329.6), (174.6, 220.0, 261.6), (196.0, 246.9, 293.7), (164.8, 207.7, 246.9)]
    for i in range(int(dur / beat) + 1):
        at = i * beat
        chord = prog[(i // 4) % 4]
        j = int(at * sr)
        L = min(int(0.45 * sr), n - j)
        if L <= 0:
            break
        tt = np.arange(L) / sr
        env = np.exp(-tt * 7)
        f0 = chord[i % 3] * (2 if i % 2 else 1)
        x[j:j + L] += (0.5 * np.sin(2 * np.pi * f0 * tt) * env).astype(np.float32)
        if i % 2 == 0:                          # soft kick
            kf = 55 + 60 * np.exp(-tt * 30)
            x[j:j + L] += (0.9 * np.sin(2 * np.pi * np.cumsum(kf) / sr) * np.exp(-tt * 9)).astype(np.float32)
    env = np.minimum(1, t / 0.4) * np.minimum(1, (dur - t) / 1.2)
    x = x * env * 0.06
    pcm = (np.clip(np.stack([x, x], 1), -1, 1) * 32767).astype(np.int16)
    import wave
    with wave.open(str(path), "wb") as wv:
        wv.setnchannels(2)
        wv.setsampwidth(2)
        wv.setframerate(sr)
        wv.writeframes(pcm.tobytes())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--stills")
    ap.add_argument("--music")
    a = ap.parse_args()
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    caps = Captions(O.word_times(V.voiced_weight(a.src)))
    at = caps.at
    intro, hook = Intro(), Hook(caps)
    pump = PumpInsert(at("الوقود", 0) - 0.04, at("ليش") - 0.03)
    spray = Spray(CUTS[1] + 0.08, CUTS[2] - 0.1, (0.29 * W, 0.627 * H), math.radians(124))
    low = Pairs([
        (at("الوقود", 0), at("تصرف"), CUTS[1] - 0.1, ("fuel", RED, "الوقود غالي"), ("gauge_hi", RED, "صرف أكثر")),
        (at("البخاخ", 0), at("رذاذ"), CUTS[3] - 0.1, ("injector", YEL, "البخاخ"), ("mist", YEL, "رذاذ ناعم")),
        (at("الرواسب", 0), at("لتسكير"), at("وبالتالي") - 0.2, ("dust", RED, "رواسب كربونية"), ("injector", RED, "انسداد البخاخ")),
        (at("زيادة"), at("استهلاك"), CUTS[4] - 0.1, ("gauge_hi", RED, "استهلاك أعلى"), ("coins", RED, "مصروف أكثر")),
    ], 0.765 * H)
    high = Pairs([
        (at("لخزان"), at("وبتمنع"), END_T - 0.1, ("fuel", YEL, "يُضاف لخزان الوقود"), ("shield", YEL, "يمنع الرواسب")),
    ], 0.44 * H)
    tag, tag_t = product_tag(), (PRODUCT[0] + 0.1, at("بتنضاف") + 0.3)
    inj = V.chip([("هذا هو", WHT), ("البخاخ", YEL)])
    logo = O.logo_layer(200)
    end = EndCard(END_T)
    for wd, s, e in caps.all:
        print(f"{s:5.2f}-{e:5.2f} {wd}")

    src = subprocess.Popen(["ffmpeg", "-v", "error", "-i", a.src, "-vf",
                            f"scale={W}:{H}:flags=lanczos,eq=contrast=1.05:saturation=1.06",
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-r", str(FPS), "-"], stdout=subprocess.PIPE)
    want, n_frames = None, int(round(DUR * FPS))
    if a.stills:
        want = {int(round(float(s) * FPS)) for s in a.stills.split(",")}
        n_frames = max(want) + 1
    tmp_v = out.with_name(out.stem + "_video_tmp.mp4")
    enc = None
    if want is None:
        enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                                "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow",
                                "-crf", "17", "-pix_fmt", "yuv420p", str(tmp_v)], stdin=subprocess.PIPE)
    last = None
    for n in range(n_frames):
        t = n / FPS
        if t < END_T - 0.04:
            raw = src.stdout.read(W * H * 3)
            if len(raw) == W * H * 3:
                last = np.frombuffer(raw, np.uint8).reshape(H, W, 3).astype(np.float32) / 255
        f = zoom(last, min(t, END_T - 0.05))
        pump.draw(f, t)
        spray.draw(f, t)
        if t < END_T + 0.3:
            hook.draw(f, t)
            if tag_t[0] <= t < tag_t[1]:
                p = ease((t - tag_t[0]) / 0.25) * (1 - ease((t - tag_t[1] + 0.2) / 0.2))
                R.over(f, tag, (W - tag.shape[1]) / 2, 0.115 * H + 10 * (1 - p), p)
            if CUTS[1] <= t < CUTS[2] + 0.1:
                lt = t - CUTS[1]
                q = back(lt / 0.3, 1.2) * (1 - ease((t - CUTS[2] + 0.1) / 0.2))
                lay, x, y = R.warp_premul(inj, 0.7 + 0.3 * q, W / 2, 0.40 * H, (inj.shape[1] / 2, inj.shape[0] / 2))
                R.over(f, lay, x, y, min(1.0, lt / 0.08) * min(1.0, q))
            low.draw(f, t)
            high.draw(f, t)
            caps.draw(f, t)
            if t > 0.9:
                R.over(f, logo, 30, 0.105 * H, ease((t - 0.9) / 0.4) * (1 - ease((t - END_T) / 0.3)))
        intro.draw(f, t)
        end.draw(f, t)
        img = (np.clip(f, 0, 1) * 255 + 0.5).astype(np.uint8)
        if want is not None:
            if n in want:
                cv2.imwrite(str(out.parent / f"still_{t:05.2f}.png"), cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
            continue
        enc.stdin.write(img.tobytes())
    src.stdout.close()
    src.wait()
    if enc is None:
        return
    enc.stdin.close()
    enc.wait()

    V.DUR = DUR
    ticks = [(x + 0.05, 480.0) for p in (low, high) for it in p.items for x in it[:2]]
    ticks += [(Intro.T_HIT, 380.0), (CUTS[1] + 0.05, 500.0), (hook.t1 + 0.02, 420.0), (hook.t4 + 0.02, 420.0), (tag_t[0] + 0.05, 520.0),
              (END_T + 1.3, 440.0), (END_T + 2.8, 520.0)]
    sfx = out.with_name(out.stem + "_sfx.wav")
    V.sfx_track(sfx, ticks, [END_T + 0.1])
    mus = out.with_name(out.stem + "_mus.wav")
    if a.music == "none":                       # voice + soft ticks only
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
                        "-t", f"{DUR}", str(mus)], check=True)
    elif a.music:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", a.music, "-t", f"{DUR}", "-af",
                        f"afade=t=in:d=0.3,afade=t=out:st={DUR - 1.2}:d=1.2", "-ar", "48000", "-ac", "2", str(mus)], check=True)
    else:
        music_bed(mus, DUR)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(tmp_v), "-i", a.src, "-i", str(sfx), "-i", str(mus),
                    "-filter_complex",
                    f"[1:a]aresample=48000,apad=whole_dur={DUR},asplit[v][vk];"
                    "[3:a]volume=-16dB[m];[m][vk]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=300[md];"
                    "[v][2:a][md]amix=inputs=3:normalize=0:duration=longest,"
                    "volume=-3dB,alimiter=limit=0.63:attack=2:release=60:level=false,loudnorm=I=-14:TP=-2.5:LRA=11[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-t", f"{DUR:.2f}", "-movflags", "+faststart", str(out)], check=True)
    for p in (tmp_v, sfx, mus):
        p.unlink(missing_ok=True)
    print("wrote", out)


if __name__ == "__main__":
    main()
