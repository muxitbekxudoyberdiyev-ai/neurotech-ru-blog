"""Face-screen content: eyes, numbers with count-up, years, typed text, generic pictograms,
progress bars. The same renderer draws on the robot face (small texture), on a floating
panel next to the robot, and full-frame ("zoom into the screen").

Content item (dict), as written in shots.json:
  {"type": "eyes", "expr": "happy"}                       # face only; see EYE_MODES
  {"type": "number", "value": 19, "from": 0, "dur": 1.2, "suffix": "", "prefix": "", "decimals": 0, "label": "секунд"}
  {"type": "year", "value": 2005, "span": 20, "dur": 0.9, "label": "год"}
  {"type": "text", "text": "Коротко", "typed": true, "cps": 16}
  {"type": "icon", "name": "play", "label": "видео"}       # see ICONS
  {"type": "progress", "value": 0.56, "dur": 1.2, "label": "задач", "percent": true}
All pictograms are generic symbols: no brand logos or brand colours.
"""
from __future__ import annotations

import math
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFilter

from .core import (AMBER, EYE, H, SCREEN_BG, W, clamp, e_back, e_inout, e_out, fmt_number, mix, rot,
                   num_font, pulse, rrect, ui_font)

WHITE = (240, 252, 255)
FACE_TEX = (720, 528)               # face texture px (screen is 240x176 world units -> x3)
FULL_BOX = (70, 400, 1010, 1220)    # content box of the full-frame view (above captions at 1290+)
FACE_INSET = 0.88                   # content box = 88 % of the face-screen (zoom transition matches it)
SWITCH = 0.15                       # s: cross-fade of the previous item when content changes


# ---------------------------------------------------------------- helpers
def _a(c, a: float):
    return (*c[:3], int(255 * clamp(a)))


def _text_c(d: ImageDraw.ImageDraw, cx: float, cy: float, s: str, f, fill, anchor: str = "mm"):
    d.text((cx, cy), s, font=f, fill=fill, anchor=anchor)


def _fit(s: str, make_font, size: float, max_w: float, d: ImageDraw.ImageDraw):
    f = make_font(int(size))
    while size > 8 and d.textlength(s, font=f) > max_w:
        size *= 0.94
        f = make_font(int(size))
    return f


def _unit(box) -> float:
    bw, bh = box[2] - box[0], box[3] - box[1]
    return min(bw / 1.36, bh)


# ---------------------------------------------------------------- pictograms
# each: fn(d, cx, cy, s, t, col, lw)  — s = half size in px, t = absolute time (idle motion)
def ic_play(d, cx, cy, s, t, col, lw, **_):
    ph = (t * 0.7) % 1
    d.ellipse([cx - s * (1 + 0.3 * ph), cy - s * (1 + 0.3 * ph), cx + s * (1 + 0.3 * ph), cy + s * (1 + 0.3 * ph)],
              outline=_a(col, 0.5 * (1 - ph)), width=max(1, int(lw * 0.6)))
    d.ellipse([cx - s, cy - s, cx + s, cy + s], outline=_a(col, 1), width=lw)
    k = 1 + 0.05 * math.sin(t * 5)
    d.polygon([(cx - 0.30 * s * k, cy - 0.46 * s * k), (cx - 0.30 * s * k, cy + 0.46 * s * k),
               (cx + 0.50 * s * k, cy)], fill=_a(col, 1))


def ic_camera(d, cx, cy, s, t, col, lw, **_):
    d.polygon(rrect(cx - 0.46 * s, cy - 0.88 * s, cx - 0.02 * s, cy - 0.5 * s, 0.1 * s), fill=_a(col, 1))
    d.polygon(rrect(cx - s, cy - 0.62 * s, cx + s, cy + 0.74 * s, 0.26 * s), outline=_a(col, 1), width=lw)
    d.ellipse([cx - 0.44 * s, cy - 0.32 * s, cx + 0.44 * s, cy + 0.56 * s], outline=_a(col, 1), width=lw)
    r = 0.18 * s * (1 + 0.15 * math.sin(t * 2.2))
    d.ellipse([cx - r, cy + 0.12 * s - r, cx + r, cy + 0.12 * s + r], fill=_a(col, 1))
    fl = pulse((t % 2.4) - 2.0, 0.25)
    rr = 0.08 * s * (1 + 1.2 * fl)
    d.ellipse([cx + 0.7 * s - rr, cy - 0.38 * s - rr, cx + 0.7 * s + rr, cy - 0.38 * s + rr], fill=_a(mix(col, WHITE, fl), 1))


def ic_chat(d, cx, cy, s, t, col, lw, **_):
    d.polygon(rrect(cx - s, cy - 0.78 * s, cx + s, cy + 0.5 * s, 0.34 * s), fill=_a(col, 0.18), outline=_a(col, 1))
    d.line(rrect(cx - s, cy - 0.78 * s, cx + s, cy + 0.5 * s, 0.34 * s) + [(cx + 0.66 * s, cy - 0.78 * s)],
           fill=_a(col, 1), width=lw, joint="curve")
    d.polygon([(cx - 0.52 * s, cy + 0.46 * s), (cx - 0.66 * s, cy + 0.98 * s), (cx - 0.1 * s, cy + 0.48 * s)], fill=_a(col, 1))
    for i in range(3):
        b = pulse(((t * 1.6) % 1) - i * 0.18, 0.35)
        x, y, r = cx + (i - 1) * 0.46 * s, cy - 0.14 * s - 0.14 * s * b, 0.12 * s
        d.ellipse([x - r, y - r, x + r, y + r], fill=_a(col, 0.55 + 0.45 * b))


def ic_globe(d, cx, cy, s, t, col, lw, **_):
    d.ellipse([cx - s, cy - s, cx + s, cy + s], fill=_a(col, 0.10), outline=_a(col, 1), width=lw)
    thin = max(1, int(lw * 0.55))
    d.line([cx - s, cy, cx + s, cy], fill=_a(col, 0.8), width=thin)
    for k in (-0.5, 0.5):
        hw = s * math.sqrt(1 - k * k)
        d.line([cx - hw, cy + k * s, cx + hw, cy + k * s], fill=_a(col, 0.6), width=thin)
    for i in range(4):
        ph = (t * 0.18 + i / 4) % 1
        w = s * math.cos(math.pi * ph)
        if abs(w) > 2:
            d.ellipse([cx - abs(w), cy - s, cx + abs(w), cy + s], outline=_a(col, 0.35 + 0.5 * abs(math.sin(math.pi * ph))), width=thin)


_NET = [(-0.75, -0.35), (-0.2, -0.8), (0.45, -0.55), (0.8, 0.1), (0.3, 0.7), (-0.4, 0.6), (0.0, 0.0)]
_NET_E = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 0), (6, 0), (6, 2), (6, 4), (6, 1), (6, 3), (6, 5)]


def ic_network(d, cx, cy, s, t, col, lw, **_):
    P = [(cx + x * s, cy + y * s) for x, y in _NET]
    thin = max(1, int(lw * 0.55))
    for a, b in _NET_E:
        d.line([P[a], P[b]], fill=_a(col, 0.45), width=thin)
    for i, (a, b) in enumerate(_NET_E):
        ph = (t * 0.9 + i * 0.37) % 1.6
        if ph <= 1:
            x, y = P[a][0] + (P[b][0] - P[a][0]) * ph, P[a][1] + (P[b][1] - P[a][1]) * ph
            r = 0.06 * s
            d.ellipse([x - r, y - r, x + r, y + r], fill=_a(WHITE, 0.9))
    for i, (x, y) in enumerate(P):
        r = (0.15 if i == 6 else 0.11) * s * (1 + 0.15 * math.sin(t * 3 + i))
        d.ellipse([x - r, y - r, x + r, y + r], fill=_a(col, 1))


def ic_phone(d, cx, cy, s, t, col, lw, **_):
    d.polygon(rrect(cx - 0.56 * s, cy - s, cx + 0.56 * s, cy + s, 0.2 * s), fill=_a(col, 0.12))
    d.line(rrect(cx - 0.56 * s, cy - s, cx + 0.56 * s, cy + s, 0.2 * s) + [(cx, cy - s)], fill=_a(col, 1), width=lw, joint="curve")
    d.line([cx - 0.16 * s, cy + 0.8 * s, cx + 0.16 * s, cy + 0.8 * s], fill=_a(col, 1), width=max(1, int(lw * 0.7)))
    for i in range(3):
        y = cy - 0.55 * s + i * 0.36 * s
        d.rounded_rectangle([cx - 0.36 * s, y, cx + (0.36 - 0.2 * (i % 2)) * s, y + 0.16 * s], 0.08 * s, fill=_a(col, 0.5))
    b = e_back(((t % 2.5) - 0.4) / 0.3) if (t % 2.5) > 0.4 else 0
    r = 0.15 * s * b
    if r > 1:
        d.ellipse([cx + 0.56 * s - r, cy - s - r, cx + 0.56 * s + r, cy - s + r], fill=_a(AMBER, 1))


def ic_heart(d, cx, cy, s, t, col, lw, **_):
    ph = t % 1.1
    k = 1 + 0.08 * pulse(ph, 0.16) + 0.05 * pulse(ph - 0.22, 0.16)
    pts = []
    for i in range(48):
        a = 2 * math.pi * i / 48
        x = 16 * math.sin(a) ** 3
        y = -(13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a))
        pts.append((cx + x * s * k / 16.5, cy + (y + 2) * s * k / 16.5))
    d.polygon(pts, fill=_a(col, 1))


def ic_users(d, cx, cy, s, t, col, lw, **_):
    for dx, sc, a in ((-0.56, 0.72, 0.55), (0.56, 0.72, 0.55), (0.0, 1.0, 1.0)):
        x = cx + dx * s
        bob = 0.03 * s * math.sin(t * 2 + dx * 3)
        hr = 0.26 * s * sc
        hy = cy - 0.34 * s * sc - 0.1 * s * (1 - sc) + bob
        d.ellipse([x - hr, hy - hr, x + hr, hy + hr], fill=_a(col, a))
        bw = 0.48 * s * sc
        top = hy + hr + 0.08 * s
        d.chord([x - bw, top, x + bw, top + 1.6 * bw], 180, 360, fill=_a(col, a))


def ic_bulb(d, cx, cy, s, t, col, lw, **_):
    d.ellipse([cx - 0.58 * s, cy - 0.95 * s, cx + 0.58 * s, cy + 0.2 * s], fill=_a(col, 0.2), outline=_a(col, 1), width=lw)
    d.rounded_rectangle([cx - 0.28 * s, cy + 0.26 * s, cx + 0.28 * s, cy + 0.66 * s], 0.08 * s, fill=_a(col, 1))
    for i in range(7):
        a = math.radians(-90 + (i - 3) * 30)
        r0, r1 = 0.78 * s, (0.95 + 0.1 * math.sin(t * 4 + i)) * s
        d.line([cx + r0 * math.cos(a), cy - 0.38 * s + r0 * math.sin(a), cx + r1 * math.cos(a), cy - 0.38 * s + r1 * math.sin(a)],
               fill=_a(col, 0.8), width=max(1, int(lw * 0.6)))


def ic_clock(d, cx, cy, s, t, col, lw, **_):
    d.ellipse([cx - s, cy - s, cx + s, cy + s], outline=_a(col, 1), width=lw)
    for ang, ln, wd in ((t * 40, 0.5, lw), (t * 240, 0.78, max(1, int(lw * 0.6)))):
        a = math.radians(ang)
        d.line([cx, cy, cx + ln * s * math.sin(a), cy - ln * s * math.cos(a)], fill=_a(col, 1), width=wd)
    d.ellipse([cx - 0.08 * s, cy - 0.08 * s, cx + 0.08 * s, cy + 0.08 * s], fill=_a(col, 1))


def ic_check(d, cx, cy, s, t, col, lw, **_):
    d.ellipse([cx - s, cy - s, cx + s, cy + s], fill=_a(col, 0.15), outline=_a(col, 1), width=lw)
    d.line([(cx - 0.45 * s, cy + 0.02 * s), (cx - 0.12 * s, cy + 0.36 * s), (cx + 0.5 * s, cy - 0.34 * s)],
           fill=_a(col, 1), width=int(lw * 1.4), joint="curve")


def ic_send(d, cx, cy, s, t, col, lw, **_):  # generic "send" paper plane (never inside a coloured circle)
    dy = 0.05 * s * math.sin(t * 3)
    p = [(cx - s, cy - 0.1 * s + dy), (cx + s, cy - 0.7 * s + dy), (cx + 0.2 * s, cy + 0.8 * s + dy)]
    d.polygon(p, fill=_a(col, 0.25), outline=_a(col, 1))
    d.line(p + [p[0]], fill=_a(col, 1), width=lw, joint="curve")
    d.line([(cx + s, cy - 0.7 * s + dy), (cx - 0.15 * s, cy + 0.15 * s + dy), (cx + 0.2 * s, cy + 0.8 * s + dy)],
           fill=_a(col, 1), width=max(1, int(lw * 0.7)))


def ic_photo(d, cx, cy, s, t, col, lw, **_):
    d.rounded_rectangle([cx - s, cy - 0.78 * s, cx + s, cy + 0.78 * s], 0.2 * s, outline=_a(col, 1), width=lw)
    d.polygon([(cx - 0.8 * s, cy + 0.6 * s), (cx - 0.25 * s, cy - 0.05 * s), (cx + 0.1 * s, cy + 0.3 * s),
               (cx + 0.4 * s, cy + 0.02 * s), (cx + 0.8 * s, cy + 0.6 * s)], fill=_a(col, 0.9))
    r = 0.16 * s
    sy = cy - 0.38 * s + 0.03 * s * math.sin(t * 2)
    d.ellipse([cx + 0.42 * s - r, sy - r, cx + 0.42 * s + r, sy + r], fill=_a(AMBER, 1))


def ic_chart(d, cx, cy, s, t, col, lw, grow: float = 1.0, **_):
    d.line([(cx - s, cy - s), (cx - s, cy + 0.85 * s), (cx + s, cy + 0.85 * s)], fill=_a(col, 0.8), width=max(1, int(lw * 0.6)))
    for i, h in enumerate((0.45, 0.8, 0.6, 1.25)):
        x = cx - 0.72 * s + i * 0.48 * s
        hh = h * s * grow * (1 + 0.03 * math.sin(t * 3 + i))
        d.rounded_rectangle([x, cy + 0.8 * s - hh, x + 0.3 * s, cy + 0.8 * s], 0.06 * s, fill=_a(col if i < 3 else AMBER, 1))


def ic_triangle(d, cx, cy, s, t, col, lw, **_):   # bare play triangle, always a neutral screen colour
    d.polygon([(cx - 0.62 * s, cy - 0.9 * s), (cx - 0.62 * s, cy + 0.9 * s), (cx + 0.95 * s, cy)], fill=_a(col, 1))


def ic_elephant(d, cx, cy, s, t, col, lw, tl: float = 9.0, raise_at: float | None = None, **_):
    """Generic side-view elephant silhouette (faces left); trunk lifts at raise_at (s from item start)."""
    k = e_back((tl - raise_at) / 0.45, 2.0) if raise_at is not None and tl >= raise_at else 0.0
    P = lambda x, y: (cx + x * s, cy + y * s)  # noqa: E731
    for lx in (-0.22, 0.02, 0.36, 0.58):
        d.rounded_rectangle([*P(lx - 0.09, 0.25), *P(lx + 0.09, 0.86)], 0.06 * s, fill=_a(col, 1))
    d.ellipse([*P(-0.45, -0.42), *P(0.78, 0.48)], fill=_a(col, 1))
    d.line([P(0.74, -0.05), P(0.9, 0.25)], fill=_a(col, 1), width=max(1, int(0.05 * s)))
    d.ellipse([*P(-0.86, -0.56), *P(-0.24, 0.1)], fill=_a(col, 1))
    d.ellipse([*P(-0.48, -0.5), *P(-0.08, 0.12)], fill=_a(mix(col, SCREEN_BG, 0.28), 1))   # ear
    tip_down, tip_up = (-1.0, 0.62), (-1.12, -0.62)
    mid_down, mid_up = (-0.98, 0.2), (-1.12, -0.05)
    sway = 0.03 * math.sin(t * 2.4)
    m = (lerp_(mid_down[0], mid_up[0], k) + sway, lerp_(mid_down[1], mid_up[1], k))
    tip = (lerp_(tip_down[0], tip_up[0], k) + sway, lerp_(tip_down[1], tip_up[1], k))
    d.line([P(-0.78, -0.12), P(*m), P(*tip)], fill=_a(col, 1), width=max(2, int(0.17 * s)), joint="curve")
    r = 0.05 * s
    ex, ey = P(-0.62, -0.28)
    d.ellipse([ex - r, ey - r, ex + r, ey + r], fill=_a(SCREEN_BG, 1))


def ic_film(d, cx, cy, s, t, col, lw, **_):
    d.rounded_rectangle([cx - s, cy - 0.72 * s, cx + s, cy + 0.72 * s], 0.1 * s, fill=_a(col, 0.22), outline=_a(col, 1), width=lw)
    step = 0.3 * s
    off = (t * 0.6 * s) % step
    x = cx - s + 0.1 * s - off
    while x < cx + s - 0.2 * s:
        if x > cx - s + 0.04 * s:
            for yy in (cy - 0.6 * s, cy + 0.46 * s):
                d.rounded_rectangle([x, yy, x + 0.14 * s, yy + 0.14 * s], 0.03 * s, fill=_a(col, 1))
        x += step
    for fx in (-0.46, 0.46):
        d.rounded_rectangle([cx + (fx - 0.38) * s, cy - 0.34 * s, cx + (fx + 0.38) * s, cy + 0.34 * s], 0.05 * s,
                            outline=_a(col, 1), width=max(1, int(lw * 0.7)))


def ic_hook(d, cx, cy, s, t, col, lw, **_):
    """Fishing hook swinging from its eye."""
    pts = [(0.0, -0.73), (0.0, 0.35)]
    for i in range(13):                               # bend: bottom half-circle to the left
        a = math.pi * i / 12
        pts.append((-0.3 + 0.3 * math.cos(a), 0.35 + 0.3 * math.sin(a)))
    pts.append((-0.6, 0.05))
    ang = 9 * math.sin(t * 2.1)
    R = lambda q: rot([(cx + x * s, cy + y * s) for x, y in q], cx, cy - 0.95 * s, ang)  # noqa: E731
    d.line(R(pts), fill=_a(col, 1), width=int(lw * 1.3), joint="curve")
    d.polygon(R([(-0.6, -0.08), (-0.75, 0.16), (-0.6, 0.12)]), fill=_a(col, 1))       # barb
    e = R([(0.0, -0.85)])[0]
    r = 0.12 * s
    d.ellipse([e[0] - r, e[1] - r, e[0] + r, e[1] + r], outline=_a(col, 1), width=max(1, int(lw * 0.9)))
    d.line([(e[0], cy - 1.1 * s), (e[0], e[1] - r)], fill=_a(col, 0.5), width=max(1, int(lw * 0.4)))


def ic_calendar(d, cx, cy, s, t, col, lw, tl: float = 9.0, date: str = "", **_):
    """Tear-off calendar page with a date; the previous page flips away on appear."""
    x0, x1, y0, y1 = cx - 1.15 * s, cx + 1.15 * s, cy - 0.8 * s, cy + 0.9 * s
    band = y0 + 0.36 * s
    d.rounded_rectangle([x0, y0, x1, y1], 0.12 * s, fill=_a((235, 245, 250), 1))
    d.rounded_rectangle([x0, y0, x1, band], 0.12 * s, fill=_a(col, 1))
    d.rectangle([x0, band - 0.12 * s, x1, band], fill=_a(col, 1))
    for rx in (-0.55, 0.55):
        d.rounded_rectangle([cx + (rx - 0.06) * s, y0 - 0.16 * s, cx + (rx + 0.06) * s, y0 + 0.12 * s], 0.05 * s,
                            fill=_a(SCREEN_BG, 1))
    if date:
        f = num_font(int(0.9 * s))
        while d.textlength(date, font=f) > 2.0 * s and f.size > 8:
            f = num_font(int(f.size * 0.92))
        d.text((cx, (band + y1) / 2), date, font=f, fill=_a(SCREEN_BG, 1), anchor="mm")
    k = clamp(tl / 0.4)
    if k < 1:                                         # old page flipping up and away
        h = (y1 - band) * (1 - e_inout(k))
        d.rectangle([x0, band, x1, band + h], fill=_a((210, 225, 235), 1 - k))


def lerp_(a, b, k):
    return a + (b - a) * k


ICONS = {k[3:]: v for k, v in dict(globals()).items() if k.startswith("ic_")}


# ---------------------------------------------------------------- eyes
EYE_MODES = ("neutral", "happy", "wide", "think", "loading", "squint", "sad", "closed", "lines", "off")


def draw_eyes(d: ImageDraw.ImageDraw, box, eyes: dict, t: float, col=EYE):
    """eyes = {"mode", "open" (0..1.15), "look": (x, y) in -1..1}. Box = screen rect in px."""
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    e = (box[3] - box[1]) / 176.0
    mode = eyes.get("mode", "neutral")
    op = eyes.get("open", 1.0)
    lx, ly = eyes.get("look", (0.0, 0.0))
    if mode == "off" or op <= 0.01:
        return
    for kx in (-1, 1):
        ex, ey = cx + kx * 50 * e + lx * 22 * e, cy + ly * 16 * e
        if mode in ("neutral", "squint", "sad", "wide"):
            hw = (27 if mode == "wide" else 22) * e
            hh = (46 if mode == "wide" else 38) * e * max(0.06, op)
            top, bot = ey - hh, ey + hh
            if mode == "squint":           # flat, narrow: sceptical / "hmm"
                top, bot = ey - hh * 0.28, ey + hh * 0.5
                hw *= 1.12
            pts = rrect(ex - hw, top, ex + hw, bot, min(hw, (bot - top) / 2) if mode != "squint" else 7 * e)
            if mode == "sad":              # inner-top corner slanted down: worried brows
                drop = (bot - top) * 0.42
                pts = [(x, max(y, top + drop * clamp(((x - ex) * -kx / hw + 1) / 2))) if y < ey else (x, y)
                       for x, y in pts]
            d.polygon(pts, fill=_a(col, 1))
            if op > 0.5 and mode in ("neutral", "wide"):
                r = 6 * e
                hx, hy = ex - 9 * e, top + 14 * e
                d.ellipse([hx - r, hy - r * 1.3, hx + r, hy + r * 1.3], fill=_a(WHITE, 0.95))
        elif mode == "happy":
            sy = max(0.15, op)
            bb = [ex - 26 * e, ey - 22 * e * sy, ex + 26 * e, ey + 38 * e * sy]
            d.arc(bb, 200, 340, fill=_a(col, 1), width=max(2, int(13 * e)))
        elif mode == "closed":
            d.rounded_rectangle([ex - 24 * e, ey - 4 * e, ex + 24 * e, ey + 4 * e], 4 * e, fill=_a(col, 1))
        elif mode == "think":
            r = 11 * e
            x, y = ex + 10 * e, ey - 20 * e
            d.ellipse([x - r, y - r, x + r, y + r], fill=_a(col, 1))
        elif mode == "lines":   # night "operator" mode of the series
            scan = 0.5 + 0.5 * math.sin(t * 3 + kx)
            d.rounded_rectangle([ex - 30 * e, ey - 3 * e, ex + 30 * e, ey + 3 * e], 3 * e, fill=_a(col, 0.6 + 0.4 * scan))
    if mode in ("think", "loading"):
        y0 = cy + (34 if mode == "think" else 0) * e
        for i in range(3):
            b = pulse(((t * 1.5) % 1) - i * 0.16, 0.36)
            r = (8 if mode == "think" else 13) * e * (1 + 0.3 * b)
            x = cx + (i - 1) * (26 if mode == "think" else 40) * e
            y = y0 - 8 * e * b
            d.ellipse([x - r, y - r, x + r, y + r], fill=_a(col, 0.45 + 0.55 * b))


# ---------------------------------------------------------------- content
def draw_content(d: ImageDraw.ImageDraw, box, item: dict, tl: float, t: float, eyes: dict | None = None):
    """Draw one content item into box (px). tl = seconds since the item appeared."""
    typ = item.get("type", "eyes")
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    bw = box[2] - box[0]
    U = _unit(box)
    sc = 0.55 + 0.45 * e_back(tl / 0.35, 2.0)            # pop-in with overshoot
    col = tuple(item.get("color", EYE))
    label = item.get("label", "")
    if typ == "eyes":
        ev = dict(eyes or {})
        if "expr" in item and not eyes:
            ev["mode"] = item["expr"]
        draw_eyes(d, box, ev, t, col)
        return
    if typ in ("number", "year"):
        if typ == "year":
            v1 = float(item["value"])
            v0 = float(item.get("from", v1 - item.get("span", 20)))
            dur = item.get("dur", 0.9)
        else:
            v1, v0, dur = float(item["value"]), float(item.get("from", 0)), item.get("dur", 1.2)
        k = e_out(tl / dur) if dur > 0 else 1.0
        v = v0 + (v1 - v0) * k
        dec = item.get("decimals", 0)
        s = str(int(round(v))) if typ == "year" else fmt_number(round(v, dec), dec)
        s = item.get("prefix", "") + s + item.get("suffix", "")
        y = cy - (0.13 * U if label else 0)
        f = _fit(s, num_font, 0.56 * U * sc, 0.9 * bw, d)
        land = pulse(tl - dur, 0.22) if dur > 0 else 0       # little "landing" flash when the count stops
        _text_c(d, cx, y, s, f, _a(mix(WHITE, AMBER, 0.35 * land), 1))
        bar = 0.6 * bw * k
        by = y + 0.33 * U
        if bar > 2:
            d.rounded_rectangle([cx - bar / 2, by, cx + bar / 2, by + max(2, 0.03 * U)], 0.015 * U, fill=_a(col, 0.9))
        if label:
            _text_c(d, cx, by + 0.17 * U, label, _fit(label, ui_font, 0.16 * U, 0.9 * bw, d), _a(col, clamp(tl / 0.3)))
        return
    if typ == "text":
        txt = item["text"]
        n = len(txt) if not item.get("typed", True) else int(tl * item.get("cps", 16))
        lines = txt.split("\n")
        # fit_to: size all texts of a group by the same reference string so they match
        f = _fit(item.get("fit_to") or max(lines, key=len), ui_font, 0.26 * U / max(1, len(lines)) ** 0.35, 0.86 * bw, d)
        lh = f.size * 1.15
        y = cy - (len(lines) - 1) * lh / 2 - (0.12 * U if label else 0)
        left = n
        cur_xy = None
        stagger = item.get("stagger")
        for li, ln in enumerate(lines):
            shown = ln[:max(0, left)]
            if stagger is not None:                       # whole lines appear one by one
                shown = ln if tl >= li * stagger else ""
            x0 = cx - d.textlength(ln, font=f) / 2
            d.text((x0, y), shown, font=f, fill=_a(WHITE, 1), anchor="lm")
            if 0 <= left <= len(ln) or cur_xy is None:
                cur_xy = (x0 + d.textlength(shown, font=f) + f.size * 0.08, y)
            left -= len(ln) + 1
            y += lh
        if item.get("typed", True) and stagger is None and cur_xy and (n < len(txt) or (t * 2.2) % 1 < 0.55):      # drawn block cursor (no glyph needed)
            x, yy = cur_xy
            d.rectangle([x, yy - f.size * 0.36, x + f.size * 0.12, yy + f.size * 0.36], fill=_a(col, 1))
        if label:
            _text_c(d, cx, y + 0.06 * U, label, _fit(label, ui_font, 0.15 * U, 0.9 * bw, d), _a(col, 1))
        return
    if typ == "icon":
        fn = ICONS[item["name"]]
        s = 0.34 * U * sc
        y = cy - (0.1 * U if label else 0)
        lw = max(2, int(s * 0.12))
        if item["name"] == "chart":
            fn(d, cx, y, s, t, col, lw, grow=e_out(tl / 0.8))
        else:
            fn(d, cx, y, s, t, col, lw, tl=tl, **item.get("params", {}))
        if label:
            _text_c(d, cx, y + 0.34 * U + 0.16 * U, label, _fit(label, ui_font, 0.16 * U, 0.9 * bw, d),
                    _a(col, clamp(tl / 0.3)))
        return
    if typ == "group":
        _draw_group(d, box, item, tl, t, eyes)
        if label:
            _text_c(d, cx, box[3] - 0.08 * U, label, _fit(label, ui_font, 0.15 * U, 0.9 * bw, d), _a(col, clamp(tl / 0.3)))
        return
    if typ == "grid":
        names = item["icons"]
        cols = item.get("cols", 3)
        rows = math.ceil(len(names) / cols)
        cw, ch = bw / cols, (box[3] - box[1]) / rows
        cs = min(cw, ch) * 0.3
        mid = ((cols - 1) / 2, (rows - 1) / 2)
        for i, n in enumerate(names):
            gx, gy = i % cols, i // cols
            delay = item.get("wave", 0.09) * math.hypot(gx - mid[0], gy - mid[1])
            k = (tl - delay) / 0.3
            if k <= 0:
                continue
            ss = cs * (0.4 + 0.6 * e_back(k, 2.2))
            x, y = box[0] + cw * (gx + 0.5), box[1] + ch * (gy + 0.5)
            ICONS[n](d, x, y, ss, t + i * 0.37, col, max(2, int(ss * 0.12)))
        return
    if typ == "cells":                                   # n cells filling one by one (e.g. 7 days)
        n, dur = item.get("n", 7), item.get("dur", 1.2)
        gap = 0.04 * bw
        cwid = (0.92 * bw - gap * (n - 1)) / n
        x = cx - 0.46 * bw
        for i in range(n):
            on = tl >= dur * (i + 1) / n
            pk = pulse(tl - dur * (i + 1) / n, 0.18)
            d.rounded_rectangle([x, cy - cwid / 2 - pk * 4, x + cwid, cy + cwid / 2 - pk * 4], 0.18 * cwid,
                                fill=_a(col, 0.95 if on else 0.0), outline=_a(col, 1), width=max(2, int(0.06 * cwid)))
            x += cwid + gap
        if label:
            _text_c(d, cx, cy + cwid / 2 + 0.16 * U, label, _fit(label, ui_font, 0.15 * U, 0.9 * bw, d), _a(col, 1))
        return
    if typ == "timer":                                   # 0:00 counting, then an optional final string
        to, dur = float(item.get("to", 19)), item.get("dur", 1.2)
        v = to * e_out(tl / dur)
        txt = item["final"] if tl >= dur and item.get("final") else f"0:{int(v):02d}"
        f = _fit(txt, num_font, 0.5 * U, 0.9 * bw, d)
        _text_c(d, cx, cy, txt, f, _a(WHITE, 1))
        return
    if typ == "progress":
        dur = item.get("dur", 1.2)
        k = e_out(tl / dur)
        v = float(item["value"]) * k
        bwid, bh = 0.84 * bw, 0.13 * U
        x0, y0 = cx - bwid / 2, cy + 0.02 * U
        d.rounded_rectangle([x0, y0, x0 + bwid, y0 + bh], bh / 2, outline=_a(col, 1), width=max(2, int(0.02 * U)))
        if v > 0.01:
            d.rounded_rectangle([x0 + 0.03 * U, y0 + 0.03 * U, x0 + 0.03 * U + (bwid - 0.06 * U) * v, y0 + bh - 0.03 * U],
                                (bh - 0.06 * U) / 2, fill=_a(col, 1))
        if item.get("percent", True):
            s = f"{int(round(v * 100))}%"
            _text_c(d, cx, y0 - 0.22 * U, s, num_font(int(0.36 * U)), _a(WHITE, 1))
        if label:
            _text_c(d, cx, y0 + bh + 0.17 * U, label, _fit(label, ui_font, 0.15 * U, 0.9 * bw, d), _a(col, 1))
        return
    raise ValueError(f"unknown screen item type {typ!r}")


def _glow(layer: Image.Image, radius: float, strength: float = 1.8) -> Image.Image:
    """Cheap glow: blur at 1/4 resolution."""
    g = layer.reduce(4).filter(ImageFilter.GaussianBlur(max(1, radius / 4)))
    a = g.getchannel("A").point(lambda v: min(255, int(v * strength)))
    g.putalpha(a)
    return g.resize(layer.size, Image.BILINEAR)


def _draw_group(d: ImageDraw.ImageDraw, box, item: dict, tl: float, t: float, eyes):
    """Children: {"show": item, "x", "y" (-1..1 of the box), "scale", "at", "move_to": [x, y], "move_at",
    "move_dur", "fade_to", "fade_at", "fade_dur"}; all times in seconds from the group's start."""
    img = d._image
    bw, bh = box[2] - box[0], box[3] - box[1]
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    for ch in item["items"]:
        ctl = tl - ch.get("at", 0.0)
        if ctl < 0:
            continue
        x, y = ch.get("x", 0.0), ch.get("y", 0.0)
        if "move_to" in ch and tl >= ch.get("move_at", 0.0):
            k = e_inout((tl - ch.get("move_at", 0.0)) / ch.get("move_dur", 0.45))
            x, y = x + (ch["move_to"][0] - x) * k, y + (ch["move_to"][1] - y) * k
        sc = ch.get("scale", 1.0)
        w, h = bw * sc, bh * sc
        ox, oy = cx + x * bw / 2 - w / 2, cy + y * bh / 2 - h / 2
        alpha = 1.0
        if "fade_to" in ch and tl >= ch.get("fade_at", 0.0):
            alpha = 1 + (ch["fade_to"] - 1) * e_inout((tl - ch.get("fade_at", 0.0)) / ch.get("fade_dur", 0.8))
        sub = ch["show"]
        if sub.get("type") == "dash":                    # dotted connector, drawn directly
            n = int(sub.get("n", 7) * clamp(ctl / 0.4))
            for i in range(n):
                px = ox + w * (i + 0.5) / sub.get("n", 7)
                r = 0.03 * h
                d.ellipse([px - r, cy + y * bh / 2 - r, px + r, cy + y * bh / 2 + r], fill=_a(tuple(sub.get("color", EYE)), 1))
            continue
        if alpha >= 0.999:
            draw_content(d, (ox, oy, ox + w, oy + h), sub, ctl, t, eyes)
            continue
        lay = Image.new("RGBA", (max(1, int(w * 1.4)), max(1, int(h * 1.4))), (0, 0, 0, 0))
        pad_x, pad_y = (lay.width - w) / 2, (lay.height - h) / 2
        draw_content(ImageDraw.Draw(lay), (pad_x, pad_y, pad_x + w, pad_y + h), sub, ctl, t, eyes)
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * alpha)))
        img.alpha_composite(lay, (max(0, int(ox - pad_x)), max(0, int(oy - pad_y))))


def compose_items(size, box, cur, prev, t: float, eyes: dict | None) -> Image.Image:
    """Transparent layer with the current item (+ fading previous item; item "switch" = cross-fade s,
    e.g. 0.4 for a heart-to-film "morph")."""
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    item, t0 = cur
    since = t - t0
    if t0 <= 0.0:          # content present from frame 0 is drawn settled: frame 0 is the feed thumbnail
        since += 10.0
    sw = item.get("switch", SWITCH)
    if prev is not None and since < sw:
        pl = Image.new("RGBA", size, (0, 0, 0, 0))
        pb = box
        if sw > SWITCH:                                   # morph: previous item shrinks while fading
            k0 = e_inout(since / sw)
            mx, my = (box[2] - box[0]) * 0.25 * k0, (box[3] - box[1]) * 0.25 * k0
            pb = (box[0] + mx, box[1] + my, box[2] - mx, box[3] - my)
        draw_content(ImageDraw.Draw(pl), pb, prev[0], t - prev[1], t, eyes)
        k = 1 - since / sw
        pl.putalpha(pl.getchannel("A").point(lambda v: int(v * k)))
        layer.alpha_composite(pl)
    draw_content(ImageDraw.Draw(layer), box, item, since, t, eyes)
    return layer


# ---------------------------------------------------------------- face texture
@lru_cache(maxsize=4)
def _face_static(size) -> tuple[Image.Image, Image.Image, Image.Image]:
    w, h = size
    bg = Image.new("RGBA", size, (*SCREEN_BG, 255))
    d = ImageDraw.Draw(bg)
    for y in range(h):  # faint vertical gradient
        k = y / h
        d.line([(0, y), (w, y)], fill=(int(10 + 8 * (1 - k)), int(14 + 10 * (1 - k)), int(30 + 16 * (1 - k)), 255))
    over = Image.new("RGBA", size, (0, 0, 0, 0))
    o = ImageDraw.Draw(over)
    step = max(3, h // 60)
    for y in range(0, h, step):
        o.line([(0, y), (w, y)], fill=(6, 10, 24, 70), width=max(1, step // 3))
    o.polygon([(w * 0.06, h * 0.05), (w * 0.24, h * 0.05), (w * 0.08, h * 0.95), (w * 0.02, h * 0.95), (w * 0.02, h * 0.5)],
              fill=(160, 190, 255, 16))
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], int(h * 0.2), fill=255)
    return bg, over, mask


def face_texture(cur, prev, t: float, eyes: dict, size=FACE_TEX, power: float = 1.0) -> Image.Image:
    """RGBA texture of the face-screen (rounded corners already masked)."""
    bg, over, mask = _face_static(size)
    out = bg.copy()
    if power > 0.01:
        m = (1 - FACE_INSET) / 2
        box = (0, 0, size[0], size[1]) if cur[0].get("type", "eyes") == "eyes" else \
            (size[0] * m, size[1] * m, size[0] * (1 - m), size[1] * (1 - m))
        layer = compose_items(size, box, cur, prev, t, eyes)
        if power < 1:
            layer.putalpha(layer.getchannel("A").point(lambda v: int(v * power)))
        out.alpha_composite(_glow(layer, size[1] * 0.07))
        out.alpha_composite(layer)
    out.alpha_composite(over)
    out.putalpha(mask)
    return out


# ---------------------------------------------------------------- panel (floating card next to the robot)
def panel_sprite(cur, prev, t: float, size: tuple[int, int], appear: float) -> Image.Image:
    """Holographic card; appear 0..1 (scale/alpha handled by caller)."""
    w, h = size
    pad = int(h * 0.12)
    out = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    card = Image.new("RGBA", out.size, (0, 0, 0, 0))
    cd = ImageDraw.Draw(card)
    r = int(h * 0.12)
    cd.rounded_rectangle([pad, pad, pad + w, pad + h], r, fill=(12, 20, 44, 215), outline=(*EYE, 230), width=max(2, h // 90))
    out.alpha_composite(_glow(card, h * 0.10, 1.2))
    out.alpha_composite(card)
    box = (pad + w * 0.06, pad + h * 0.08, pad + w * 0.94, pad + h * 0.92)
    layer = compose_items(out.size, box, cur, prev, t, None)
    out.alpha_composite(_glow(layer, h * 0.07))
    out.alpha_composite(layer)
    if appear < 1:
        out.putalpha(out.getchannel("A").point(lambda v: int(v * appear)))
    return out


# ---------------------------------------------------------------- full frame ("inside the screen")
@lru_cache(maxsize=1)
def _full_static() -> tuple[Image.Image, Image.Image]:
    sw, sh = W // 4, H // 4
    small = Image.new("RGB", (sw, sh))
    px = small.load()
    for y in range(sh):
        for x in range(sw):
            r = math.hypot((x - sw / 2) / (sw / 2), (y - sh * 0.43) / (sh / 2))
            k = clamp(1 - r * 0.85)
            px[x, y] = (int(8 + 14 * k), int(12 + 26 * k), int(26 + 52 * k))
    bg = small.resize((W, H), Image.BICUBIC).convert("RGBA")
    d = ImageDraw.Draw(bg)
    for y in range(140, H, 120):          # faint dot grid
        for x in range(60, W, 120):
            d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(40, 70, 120, 255))
    over = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    o = ImageDraw.Draw(over)
    for y in range(0, H, 6):
        o.line([(0, y), (W, y)], fill=(4, 8, 20, 46), width=2)
    return bg, over


def fullscreen_frame(cur, prev, t: float, eyes: dict) -> Image.Image:
    bg, over = _full_static()
    out = bg.copy()
    layer = compose_items((W, H), FULL_BOX, cur, prev, t, eyes)
    out.alpha_composite(_glow(layer, 46, 2.0))
    out.alpha_composite(layer)
    out.alpha_composite(over)
    return out


def item_brightness(item: dict) -> float:
    """Approximate light the screen throws into the room (for the room glow)."""
    if item.get("type", "eyes") == "eyes":
        return 0.0 if item.get("expr") == "off" else 0.8
    return 1.0


__all__ = ["EYE_MODES", "ICONS", "FACE_TEX", "FULL_BOX", "draw_content", "draw_eyes", "face_texture",
           "panel_sprite", "fullscreen_frame", "e_inout"]
