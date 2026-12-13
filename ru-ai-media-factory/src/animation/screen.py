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

from .core import (AMBER, EYE, H, SCREEN_BG, W, clamp, e_back, e_in, e_inout, e_out, fmt_number, mix, rot,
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


# ---- pictograms for 2026-12 Shorts (generic, brand-free; see brand/ANIMATION.md §10)
# Note: ImageDraw on an RGBA layer overwrites pixels (no blending). Translucent shapes are drawn
# first, opaque ones on top; a halo on an opaque body is drawn as an opaque mixed colour.
CREAM = (238, 230, 212)
CUT = (0, 0, 0, 0)                     # punches a transparent hole (keyhole etc.)
_T_PIECE = [(-1, 0), (0, 0), (1, 0), (0, -1)]
# settled cells (col, row) of a 6x8 field: the gap in rows 6-7 is exactly a T pointing down
_SETTLED = [(0, 6), (1, 6), (5, 6), (0, 7), (1, 7), (2, 7), (4, 7), (5, 7)]


def skip_value(v: int, target: float, skip) -> int:
    """Counters never show a forbidden intermediate value (e.g. 91 % that the fact-check removed):
    `"skip": [91]` jumps to the next value toward the target."""
    if not skip:
        return v
    step = 1 if target >= v else -1
    while v in skip and v != int(round(target)):
        v += step
    return v


def _col(c, default):
    return tuple(c) if c else default


def _P(cx, cy, s):
    return lambda x, y: (cx + x * s, cy + y * s)


def _turns(tl: float, every: float, accel: float) -> float:
    """Number of quarter turns done by tl; period shrinks as every / (1 + accel * tl)."""
    return (tl + 0.5 * accel * tl * tl) / max(0.02, every)


def ic_blocks(d, cx, cy, s, t, col, lw, tl: float = 9.0, rotate_every: float = 0.55, accel: float = 0.0,
              freeze_at: float | None = None, sway: float = 0.0, counter: int | None = None,
              counter_dur: float | None = None, piece=None, skip=None, **_):
    """Our own falling-block field (6x8, no walls, flat cells): a T-piece hovers above a matching gap
    and keeps turning in place. accel > 0 speeds the turns up (fast turns leave a short trail);
    freeze_at stops it; sway (deg) = gentle hover rocking; counter = count-up number above the field."""
    c = 0.25 * s * (0.82 if counter is not None else 1.0)       # leave room for the counter on top
    x0, y0 = cx - 3 * c, cy - 4 * c + (0.18 * s if counter is not None else 0.0)
    for i in range(7):                                    # faint dot grid at cell corners
        for j in range(1, 8):
            r = max(1.0, 0.025 * s)
            d.ellipse([x0 + i * c - r, y0 + j * c - r, x0 + i * c + r, y0 + j * c + r], fill=_a(col, 0.22))
    d.line([(x0 - 0.15 * c, y0 + 8 * c + 0.12 * c), (x0 + 6.15 * c, y0 + 8 * c + 0.12 * c)],
           fill=_a(col, 0.7), width=max(1, int(lw * 0.6)))
    dim = mix(col, SCREEN_BG, 0.55)
    for gx, gy in _SETTLED:
        d.rounded_rectangle([x0 + gx * c + 0.06 * c, y0 + gy * c + 0.06 * c, x0 + (gx + 1) * c - 0.06 * c,
                             y0 + (gy + 1) * c - 0.06 * c], 0.14 * c, fill=_a(dim, 1))
    te = tl if freeze_at is None else min(tl, freeze_at)
    n = _turns(te, rotate_every, accel)
    period = rotate_every / (1 + accel * te)
    snap = clamp((n % 1) * period / min(0.16, 0.6 * period))  # each turn snaps in <= 0.16 s with overshoot
    ang = 90 * (math.floor(n) + e_back(snap, 2.0))
    if freeze_at is not None and tl > freeze_at:
        ang = 90 * round(n)
    ang += sway * math.sin(t * 1.7)
    px, py = x0 + 3.5 * c, y0 + 2.5 * c + 0.06 * s * math.sin(t * 1.3)
    pc = _col(piece, col)

    def draw_piece(a, alpha):
        for qx, qy in _T_PIECE:
            ccx, ccy = px + qx * c, py + qy * c
            pts = rrect(ccx - 0.44 * c, ccy - 0.44 * c, ccx + 0.44 * c, ccy + 0.44 * c, 0.14 * c, 3)
            d.polygon(rot(pts, px, py, a), fill=_a(pc, alpha))

    if period < 0.2 and (freeze_at is None or tl <= freeze_at):   # fast spin: short motion trail
        for k, al in ((2, 0.14), (1, 0.3)):
            draw_piece(ang - 28 * k, al)
    draw_piece(ang, 1.0)
    if counter is not None:
        cd = counter_dur or freeze_at or 2.0
        v = skip_value(int(round(counter * e_in(tl / cd) if tl < cd else counter)), counter, skip)
        f = num_font(max(8, int(0.3 * s)))
        land = pulse(tl - cd, 0.22)
        d.text((cx, y0 - 0.2 * s), str(v), font=f, fill=_a(mix(WHITE, AMBER, 0.5 * land), 1), anchor="mm")


def ic_pin(d, cx, cy, s, t, col, lw, tl: float = 9.0, led: str = "on", rec=None, press_at: float | None = None,
           blink_every: float = 1.0, flicker_at: float | None = None, body=None, led_size: float = 1.0, **_):
    """Round wearable badge (neutral cream, one button, amber indicator light; no brand marks).
    led: on | blink | off; flicker_at = one short dip that never goes dark;
    rec: None | "dot" (neutral pulsing dot) | "waves" (sound arcs both sides);
    press_at = button press (s from item start), waves start from it; led_size scales the light (hook shots 1.6)."""
    bc = _col(body, CREAM)
    bob = 0.02 * s * math.sin(t * 1.6)
    y = cy + bob
    pk = pulse(tl - press_at, 0.28) if press_at is not None and tl >= press_at else 0.0
    R = 0.86 * s * (1 - 0.03 * pk)
    if rec == "waves":
        t0 = press_at if press_at is not None else 0.0
        if tl >= t0:
            for i in range(3):
                ph = ((tl - t0) * 0.9 + i / 3) % 1
                rr = R * (1.08 + 0.55 * ph)
                a = 0.85 * (1 - ph) * clamp((tl - t0) / 0.3)
                for a0 in (-38, 142):
                    d.arc([cx - rr, y - rr, cx + rr, y + rr], a0, a0 + 76, fill=_a(col, a), width=max(1, int(lw * 0.8)))
    d.rounded_rectangle([cx - 0.24 * s, y - R - 0.16 * s, cx + 0.24 * s, y - R + 0.2 * s], 0.08 * s,
                        fill=_a(mix(bc, SCREEN_BG, 0.45), 1))                       # clip tab
    d.ellipse([cx - R, y - R, cx + R, y + R], fill=_a(bc, 1))
    d.ellipse([cx - R, y - R, cx + R, y + R], outline=_a(mix(bc, SCREEN_BG, 0.35), 1), width=max(1, int(lw * 0.5)))
    ri = 0.74 * R
    d.ellipse([cx - ri, y - ri, cx + ri, y + ri], outline=_a(mix(bc, SCREEN_BG, 0.12), 1), width=max(1, int(lw * 0.35)))
    br = 0.24 * s * (1 - 0.18 * pk)                       # the one button
    by = y + 0.1 * s
    d.ellipse([cx - br, by - br, cx + br, by + br], fill=_a(mix(bc, SCREEN_BG, 0.12 + 0.2 * pk), 1),
              outline=_a(mix(bc, SCREEN_BG, 0.4), 1), width=max(1, int(lw * 0.4)))
    on = 1.0
    if led == "off":
        on = 0.0
    elif led == "blink":
        on = 1.0 if (t % blink_every) < 0.6 * blink_every else 0.15
    if flicker_at is not None and tl >= flicker_at:
        on *= 1 - 0.7 * pulse(tl - flicker_at, 0.3)
    lx, ly, lr = cx + 0.36 * s, y - 0.4 * s, 0.12 * s * led_size
    if on > 0.05:                                         # opaque halo: mixed over the cream body
        hmax = R - math.hypot(lx - cx, ly - y) - 0.02 * s          # opaque halo must stay on the body
        for k, hr in ((0.22, 2.1), (0.45, 1.55)):
            rr = max(lr, min(lr * hr, hmax))
            d.ellipse([lx - rr, ly - rr, lx + rr, ly + rr], fill=_a(mix(bc, AMBER, k * on), 1))
    d.ellipse([lx - lr, ly - lr, lx + lr, ly + lr], fill=_a(mix((120, 110, 96), AMBER, on), 1))
    if on > 0.5:
        hr = 0.35 * lr
        d.ellipse([lx - 0.3 * lr - hr, ly - 0.3 * lr - hr, lx - 0.3 * lr + hr, ly - 0.3 * lr + hr], fill=_a(WHITE, 0.9 * on))
    if rec == "dot":
        k = 0.5 + 0.5 * math.sin(t * 4.2)
        rr = 0.09 * s * (1 + 0.25 * k)
        dx, dy = cx + 1.02 * s, y - 0.78 * s
        d.ellipse([dx - rr, dy - rr, dx + rr, dy + rr], fill=_a(col, 0.45 + 0.55 * k))


def ic_key(d, cx, cy, s, t, col, lw, tl: float = 9.0, turn_at: float | None = None, shine: bool = True, **_):
    """Key (e.g. "admin key"): gentle swing, glint along the shaft; turn_at = quarter turn as if in a lock."""
    ang = -8 + 6 * math.sin(t * 1.5)
    if turn_at is not None and tl >= turn_at:
        ang += 90 * e_back((tl - turn_at) / 0.4, 1.6)
    th = 0.09 * s
    shaft = [(-0.2, -th / s), (0.98, -th / s), (0.98, th / s), (-0.2, th / s)]
    teeth = [(0.58, th / s), (0.74, th / s), (0.74, 0.42), (0.58, 0.42)]
    teeth2 = [(0.8, th / s), (0.98, th / s), (0.98, 0.32), (0.8, 0.32)]
    Q = lambda pts: rot([(cx + x * s - 0.1 * s, cy + y * s) for x, y in pts], cx, cy, ang)  # noqa: E731
    for p in (shaft, teeth, teeth2):
        d.polygon(Q(p), fill=_a(col, 1))
    bx, by = Q([(-0.55, 0.0)])[0]
    ro, ri = 0.44 * s, 0.17 * s
    d.ellipse([bx - ro, by - ro, bx + ro, by + ro], fill=_a(col, 1))
    d.ellipse([bx - ri, by - ri, bx + ri, by + ri], fill=CUT)
    if shine:
        ph = (t % 2.4) / 0.6
        if ph < 1:
            gx = -0.15 + 1.1 * e_inout(ph)
            d.polygon(Q([(gx, -th / s), (gx + 0.08, -th / s), (gx + 0.02, th / s), (gx - 0.06, th / s)]),
                      fill=_a(mix(col, WHITE, 0.75), 1))


def ic_gamepad(d, cx, cy, s, t, col, lw, **_):
    """Generic game controller: cross pad, two buttons that press in turn."""
    P = _P(cx, cy + 0.03 * s * math.sin(t * 1.8), s)

    def body(k):                                          # k = inset in px
        u = k / s
        d.rounded_rectangle([*P(-0.98 + u, -0.48 + u), *P(0.98 - u, 0.28 - u)], max(1, (0.3 - u) * s), fill=fill)
        for gx in (-0.62, 0.62):
            d.ellipse([*P(gx - 0.36 + u, -0.2 + u), *P(gx + 0.36 - u, 0.72 - u)], fill=fill)

    fill = _a(col, 1)
    body(0)
    fill = _a(col, 0.16)
    body(lw)                                              # inset overwrite -> outline of the union
    ax, ay, a, b = -0.56, -0.12, 0.26, 0.085
    d.rectangle([*P(ax - a, ay - b), *P(ax + a, ay + b)], fill=_a(col, 1))
    d.rectangle([*P(ax - b, ay - a), *P(ax + b, ay + a)], fill=_a(col, 1))
    for i, (bx, by) in enumerate(((0.46, 0.0), (0.7, -0.2))):
        pk = pulse(((t * 1.4) % 1) - i * 0.5, 0.22)
        r = 0.11 * s * (1 - 0.15 * pk)
        x, y = P(bx, by)
        d.ellipse([x - r, y - r, x + r, y + r], fill=_a(mix(col, WHITE, 0.6 * pk), 1))


def _flame(d, x, y, w, h, t, seed: float = 0.0):
    """Flickering flame with its base at (x, y); w = half width, h = height (px)."""
    fl = 1 + 0.12 * math.sin(t * 13 + seed) + 0.07 * math.sin(t * 21 + 2 * seed)
    tip = 0.35 * w * math.sin(t * 7 + seed)
    for k, c in ((1.0, AMBER), (0.55, mix(AMBER, WHITE, 0.65))):
        hh, ww = h * fl * k, w * k
        pts = [(x + ww * math.cos(math.pi * i / 10), y - ww + ww * math.sin(math.pi * i / 10)) for i in range(11)]
        pts += [(x - ww * 0.7, y - ww - hh * 0.25), (x + tip * k, y - hh), (x + ww * 0.7, y - ww - hh * 0.25)]
        d.polygon(pts, fill=_a(c, 1))


def ic_torch(d, cx, cy, s, t, col, lw, **_):
    """Wall torch: handle in the icon colour, flickering amber flame, rising sparks."""
    d.polygon([(cx - 0.2 * s, cy - 0.05 * s), (cx + 0.2 * s, cy - 0.05 * s), (cx + 0.09 * s, cy + 0.95 * s),
               (cx - 0.09 * s, cy + 0.95 * s)], fill=_a(col, 1))
    d.rounded_rectangle([cx - 0.27 * s, cy - 0.12 * s, cx + 0.27 * s, cy + 0.04 * s], 0.04 * s, fill=_a(col, 1))
    for i in range(3):
        ph = (t * 0.8 + i / 3) % 1
        x = cx + 0.18 * s * math.sin(t * 3 + i * 2.1) * ph
        y = cy - 0.55 * s - 0.5 * s * ph
        r = 0.04 * s * (1 - ph)
        if r > 0.5:
            d.ellipse([x - r, y - r, x + r, y + r], fill=_a(AMBER, 1 - ph))
    _flame(d, cx, cy - 0.12 * s, 0.3 * s, 0.85 * s, t)


def ic_sword(d, cx, cy, s, t, col, lw, angle: float = -40, **_):
    """Simple straight sword, tilted; a glint runs up the blade."""
    Q = lambda pts: rot([(cx + x * s, cy + y * s) for x, y in pts], cx, cy, angle + 3 * math.sin(t * 1.4))  # noqa: E731
    d.polygon(Q([(-0.11, 0.35), (-0.11, -0.82), (0.0, -1.05), (0.11, -0.82), (0.11, 0.35)]), fill=_a(col, 1))
    d.line(Q([(0.0, 0.3), (0.0, -0.8)]), fill=_a(mix(col, SCREEN_BG, 0.35), 1), width=max(1, int(lw * 0.35)))
    d.polygon(Q([(-0.42, 0.35), (0.42, 0.35), (0.42, 0.47), (-0.42, 0.47)]), fill=_a(col, 1))
    d.polygon(Q([(-0.07, 0.47), (0.07, 0.47), (0.07, 0.82), (-0.07, 0.82)]), fill=_a(mix(col, SCREEN_BG, 0.25), 1))
    p = Q([(0.0, 0.9)])[0]
    r = 0.11 * s
    d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=_a(col, 1))
    ph = (t % 2.6) / 0.7
    if ph < 1:
        gy = 0.3 - 1.1 * e_inout(ph)
        d.polygon(Q([(-0.1, gy), (0.1, gy - 0.12), (0.1, gy - 0.04), (-0.1, gy + 0.08)]), fill=_a(mix(col, WHITE, 0.8), 1))


def ic_dungeon(d, cx, cy, s, t, col, lw, torches: bool = True, **_):
    """Old dungeon doorway built from square stones, steps going down into the dark, two torches."""
    P = _P(cx, cy, s)
    ri, ro, top = 0.52, 0.76, -0.18
    d.rectangle([*P(-ri, top), *P(ri, 0.9)], fill=_a(col, 0.1))
    d.pieslice([*P(-ri, top - ri), *P(ri, top + ri)], 180, 360, fill=_a(col, 0.1))
    for i in range(4):                                    # steps fading into the dark
        y = 0.9 - 0.17 * i
        w = ri * (1 - 0.18 * i)
        d.rectangle([*P(-w, y - 0.05), *P(w, y)], fill=_a(col, 0.55 - 0.12 * i))
    for i in range(7):                                    # arch stones
        a0, a1 = 180 + i * 180 / 7 + 2.5, 180 + (i + 1) * 180 / 7 - 2.5
        pts = [P(math.cos(math.radians(a)) * r, top + math.sin(math.radians(a)) * r)
               for r, rng in ((ro, (a0, a1)), (ri, (a1, a0))) for a in (rng[0] + (rng[1] - rng[0]) * k / 4 for k in range(5))]
        d.polygon(pts, fill=_a(col, 1))
    for side in (-1, 1):                                  # pillar stones
        for j in range(4):
            y0 = top + 0.03 + j * 0.27
            d.rectangle([*P(side * ri if side > 0 else -ro, y0), *P(ro if side > 0 else -ri, y0 + 0.23)], fill=_a(col, 1))
    d.line([P(-1.1, 0.93), P(1.1, 0.93)], fill=_a(col, 0.7), width=max(1, int(lw * 0.6)))
    if torches:
        for side in (-1, 1):
            x, y = P(side * 0.98, 0.0)
            d.polygon([(x - 0.06 * s, y), (x + 0.06 * s, y), (x + 0.03 * s, y + 0.3 * s), (x - 0.03 * s, y + 0.3 * s)],
                      fill=_a(col, 1))
            _flame(d, x, y, 0.1 * s, 0.32 * s, t, seed=side * 1.7)


def ic_mic(d, cx, cy, s, t, col, lw, live: bool = True, **_):
    """Microphone on a stand; live = level arcs pulse on both sides."""
    if live:
        for i in range(2):
            k = 0.5 + 0.5 * math.sin(t * 6 + i * 1.3)
            rr = (0.62 + 0.24 * i) * s
            for a0 in (-35, 145):
                d.arc([cx - rr, cy - 0.38 * s - rr, cx + rr, cy - 0.38 * s + rr], a0, a0 + 70,
                      fill=_a(col, (0.35 + 0.5 * k) * (1 - 0.35 * i)), width=max(1, int(lw * 0.7)))
    d.rounded_rectangle([cx - 0.3 * s, cy - s, cx + 0.3 * s, cy + 0.2 * s], 0.3 * s, fill=_a(col, 1))
    for j in range(3):
        y = cy - 0.68 * s + j * 0.2 * s
        d.line([cx - 0.18 * s, y, cx + 0.18 * s, y], fill=_a(mix(col, SCREEN_BG, 0.5), 1), width=max(1, int(lw * 0.45)))
    d.arc([cx - 0.5 * s, cy - 0.45 * s, cx + 0.5 * s, cy + 0.45 * s], 0, 180, fill=_a(col, 1), width=lw)
    d.line([cx, cy + 0.45 * s, cx, cy + 0.82 * s], fill=_a(col, 1), width=lw)
    d.rounded_rectangle([cx - 0.36 * s, cy + 0.8 * s, cx + 0.36 * s, cy + 0.8 * s + lw], lw / 2, fill=_a(col, 1))


def ic_waveform(d, cx, cy, s, t, col, lw, active: bool = True, bars: int = 11, speed: float = 1.0, **_):
    """Live audio waveform: rounded bars, taller in the middle; active=False -> flat (silence)."""
    n = max(3, int(bars))
    bw = 2.0 * s / (n * 1.6)
    for i in range(n):
        x = cx - s + (i + 0.5) * 2.0 * s / n
        env = 0.35 + 0.65 * math.sin(math.pi * (i + 0.5) / n)
        tt = t * speed
        v = abs(math.sin(tt * 5.1 + i * 1.7) * 0.6 + math.sin(tt * 8.3 + i * 0.9) * 0.4) if active else 0.0
        h = max(bw, (0.18 + 0.82 * v) * env * 1.6 * s) if active else bw
        d.rounded_rectangle([x - bw / 2, cy - h / 2, x + bw / 2, cy + h / 2], bw / 2,
                            fill=_a(col, 1 if i % 4 else 0.85))


def ic_notes(d, cx, cy, s, t, col, lw, tl: float = 9.0, rows: int = 3, checks: bool = True,
             question: bool = False, stagger: float = 0.18, **_):
    """Summary card: a header bar and rows (check marks or dots) appearing one by one;
    question=True adds a last row with an amber "?" (open question)."""
    x0, x1, y0, y1 = cx - 0.8 * s, cx + 0.8 * s, cy - 0.98 * s, cy + 0.98 * s
    d.rounded_rectangle([x0, y0, x1, y1], 0.14 * s, fill=_a(col, 0.14))
    d.rounded_rectangle([x0, y0, x1, y1], 0.14 * s, outline=_a(col, 1), width=lw)
    d.rounded_rectangle([x0 + 0.2 * s, y0 + 0.2 * s, x0 + 0.95 * s, y0 + 0.36 * s], 0.08 * s, fill=_a(col, 1))
    total = int(rows) + (1 if question else 0)
    step = 1.36 * s / max(1, total)
    for i in range(total):
        k = clamp((tl - 0.1 - i * stagger) / 0.25)
        if k <= 0:
            continue
        y = y0 + 0.62 * s + (i + 0.5) * step - 0.06 * s * (1 - e_back(k))
        q = question and i == total - 1
        mc = AMBER if q else col
        r = 0.13 * s
        mx = x0 + 0.33 * s
        if q:
            d.ellipse([mx - r * 1.2, y - r * 1.2, mx + r * 1.2, y + r * 1.2], fill=_a(mc, k))
            d.text((mx, y + 0.01 * s), "?", font=ui_font(max(8, int(0.3 * s))), fill=_a(SCREEN_BG, k), anchor="mm")
        elif checks:
            ck = clamp((tl - 0.25 - i * stagger) / 0.2)
            d.ellipse([mx - r, y - r, mx + r, y + r], outline=_a(mc, k), width=max(1, int(lw * 0.6)))
            if ck > 0:
                d.line([(mx - 0.6 * r, y), (mx - 0.15 * r, y + 0.5 * r), (mx - 0.6 * r + 1.3 * r * ck, y + 0.5 * r - 1.2 * r * ck)],
                       fill=_a(mc, 1), width=max(1, int(lw * 0.7)), joint="curve")
        else:
            d.ellipse([mx - r * 0.5, y - r * 0.5, mx + r * 0.5, y + r * 0.5], fill=_a(mc, k))
        ln = (0.9 if i % 2 == 0 else 0.68) * s * e_out(k)
        d.rounded_rectangle([x0 + 0.58 * s, y - 0.06 * s, x0 + 0.58 * s + ln, y + 0.06 * s], 0.06 * s,
                            fill=_a(mc, 0.85 * k))


def ic_moon(d, cx, cy, s, t, col, lw, stars: bool = True, **_):
    """Crescent moon (evening / night digest) with twinkling stars."""
    R, ox, oy, r2 = 0.8 * s, 0.42 * s, -0.3 * s, 0.7 * s
    mx, my = cx - 0.15 * s, cy + 0.05 * s
    outer = []
    for i in range(121):
        a = 2 * math.pi * i / 120
        x, y = mx + R * math.cos(a), my + R * math.sin(a)
        if math.hypot(x - mx - ox, y - my - oy) > r2:
            outer.append((a, (x, y)))
    inner = []
    for i in range(121):
        a = 2 * math.pi * i / 120
        x, y = mx + ox + r2 * math.cos(a), my + oy + r2 * math.sin(a)
        if math.hypot(x - mx, y - my) < R:
            inner.append((a, (x, y)))
    # order the outer arc as one run (the gap sits near the inner circle) and the inner arc back
    def run(seq):
        if not seq:
            return []
        gaps = [i for i in range(1, len(seq)) if seq[i][0] - seq[i - 1][0] > 0.1]
        if gaps:
            g = gaps[0]
            seq = seq[g:] + seq[:g]
        return [p for _, p in seq]
    o, inn = run(outer), run(inner)
    if o and inn:
        d.polygon(o + inn[::-1] if math.dist(o[-1], inn[-1]) < math.dist(o[-1], inn[0]) else o + inn,
                  fill=_a(col, 1))
    if stars:
        for i, (sx, sy, sz) in enumerate(((0.72, -0.62, 0.16), (0.95, 0.05, 0.1), (0.5, 0.42, 0.12))):
            k = 0.5 + 0.5 * math.sin(t * 2.6 + i * 2.2)
            x, y, z = cx + sx * s, cy + sy * s, sz * s * (0.7 + 0.5 * k)
            w = z * 0.28
            d.polygon([(x, y - z), (x + w, y - w), (x + z, y), (x + w, y + w), (x, y + z), (x - w, y + w), (x - z, y),
                       (x - w, y - w)], fill=_a(col, 0.5 + 0.5 * k))


def _shield_pts(cx, cy, s, k: float = 1.0):
    pts = []
    for i in range(9):                                    # top edge, slightly arched
        u = -1 + 2 * i / 8
        pts.append((cx + 0.8 * s * k * u, cy + (-0.82 - 0.14 * (1 - u * u)) * s * k))
    for i in range(1, 13):                                # right side down to the point
        u = i / 12
        pts.append((cx + 0.8 * s * k * (1 - u ** 2.2), cy + (-0.82 + 1.86 * u) * s * k))
    left = [(2 * cx - x, y) for x, y in pts[9:-1]][::-1]
    return pts + left


def ic_shield(d, cx, cy, s, t, col, lw, tl: float = 9.0, mark: str = "check", hit_at: float | None = None, **_):
    """Defence shield; mark: check | none; hit_at = a blocked hit (flash ring + short shake)."""
    sh = 0.0
    if hit_at is not None and tl >= hit_at:
        hk = tl - hit_at
        sh = 0.06 * s * math.sin(hk * 40) * clamp(1 - hk / 0.35)
        if hk < 0.5:
            rr = s * (1.0 + 0.5 * hk / 0.5)
            d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=_a(col, 0.8 * (1 - hk / 0.5)), width=max(1, int(lw * 0.6)))
    x = cx + sh
    pts = _shield_pts(x, cy, s)
    d.polygon(pts, fill=_a(col, 0.18))
    d.line(pts + [pts[0]], fill=_a(mix(col, WHITE, 0.25 * (0.5 + 0.5 * math.sin(t * 2))), 1), width=lw, joint="curve")
    inner = _shield_pts(x, cy, s, 0.72)
    d.line(inner + [inner[0]], fill=_a(col, 0.45), width=max(1, int(lw * 0.45)), joint="curve")
    if mark == "check":
        d.line([(x - 0.32 * s, cy - 0.04 * s), (x - 0.06 * s, cy + 0.24 * s), (x + 0.36 * s, cy - 0.3 * s)],
               fill=_a(col, 1), width=int(lw * 1.3), joint="curve")


def ic_lock(d, cx, cy, s, t, col, lw, tl: float = 9.0, unlock_at: float | None = None, open: bool = False, **_):
    """Padlock with a keyhole; unlock_at = shackle springs open (or open=True from the start)."""
    k = 1.0 if open else (e_back((tl - unlock_at) / 0.35, 2.0) if unlock_at is not None and tl >= unlock_at else 0.0)
    lift = 0.32 * s * k
    sw = int(lw * 1.4)
    r = 0.4 * s
    top = cy - 0.92 * s - lift
    d.arc([cx - r, top, cx + r, top + 2 * r], 180, 360, fill=_a(col, 1), width=sw)
    d.line([cx - r + sw / 2, top + r, cx - r + sw / 2, cy - 0.05 * s], fill=_a(col, 1), width=sw)
    d.line([cx + r - sw / 2, top + r, cx + r - sw / 2, cy - 0.05 * s - lift * 1.2], fill=_a(col, 1), width=sw)
    d.rounded_rectangle([cx - 0.68 * s, cy - 0.12 * s, cx + 0.68 * s, cy + 0.92 * s], 0.16 * s, fill=_a(col, 1))
    hr = 0.13 * s
    d.ellipse([cx - hr, cy + 0.22 * s, cx + hr, cy + 0.22 * s + 2 * hr], fill=CUT)
    d.polygon([(cx - 0.06 * s, cy + 0.4 * s), (cx + 0.06 * s, cy + 0.4 * s), (cx + 0.09 * s, cy + 0.66 * s),
               (cx - 0.09 * s, cy + 0.66 * s)], fill=CUT)


def ic_hourglass(d, cx, cy, s, t, col, lw, tl: float = 9.0, dur: float = 3.0, sand=None, **_):
    """Hourglass: sand runs from top to bottom over dur seconds (from item start)."""
    sc = _col(sand, AMBER)
    k = clamp(tl / dur) if dur > 0 else 1.0
    w, h, nk = 0.6 * s, 0.82 * s, 0.07 * s
    top = [(cx - w, cy - h), (cx + w, cy - h), (cx + nk, cy), (cx - nk, cy)]
    bot = [(cx - nk, cy), (cx + nk, cy), (cx + w, cy + h), (cx - w, cy + h)]
    d.polygon(top, fill=_a(col, 0.12))
    d.polygon(bot, fill=_a(col, 0.12))
    ft = 1 - k                                            # top sand: lower part of the upper cone
    if ft > 0.01:
        yy = cy - h * math.sqrt(ft) * 0.92
        ww = (cy - yy) / h * (w - nk) + nk
        d.polygon([(cx - ww, yy), (cx + ww, yy), (cx + nk, cy - 0.02 * s), (cx - nk, cy - 0.02 * s)], fill=_a(sc, 1))
    if k > 0.01:                                          # bottom pile: a mound growing up
        ph = 0.92 * h * math.sqrt(k)
        d.polygon([(cx - w + 0.04 * s, cy + h - 0.02 * s), (cx + w - 0.04 * s, cy + h - 0.02 * s),
                   (cx + 0.18 * s, cy + h - ph * 0.75), (cx, cy + h - ph), (cx - 0.18 * s, cy + h - ph * 0.75)],
                  fill=_a(sc, 1))
    if 0 < k < 1:
        d.line([cx, cy, cx, cy + h - 0.9 * h * math.sqrt(k)], fill=_a(sc, 1), width=max(1, int(lw * 0.4)))
    d.line(top + [top[0]], fill=_a(col, 1), width=max(1, int(lw * 0.7)), joint="curve")
    d.line(bot + [bot[0]], fill=_a(col, 1), width=max(1, int(lw * 0.7)), joint="curve")
    for yy in (cy - h - 0.06 * s, cy + h + 0.06 * s):
        d.rounded_rectangle([cx - 0.78 * s, yy - 0.08 * s, cx + 0.78 * s, yy + 0.08 * s], 0.05 * s, fill=_a(col, 1))


def ic_bot(d, cx, cy, s, t, col, lw, **_):
    """Tiny generic bot head (an AI agent): antenna light, blinking eyes. Never a person."""
    P = _P(cx, cy + 0.03 * s * math.sin(t * 2.3), s)
    for side in (-1, 1):
        d.rounded_rectangle([*P(side * 0.86 - 0.1, -0.12), *P(side * 0.86 + 0.1, 0.28)], 0.05 * s, fill=_a(col, 1))
    d.rounded_rectangle([*P(-0.76, -0.5), *P(0.76, 0.66)], 0.26 * s, fill=_a(col, 0.16))
    d.rounded_rectangle([*P(-0.76, -0.5), *P(0.76, 0.66)], 0.26 * s, outline=_a(col, 1), width=lw)
    d.line([P(0, -0.5), P(0, -0.82)], fill=_a(col, 1), width=max(1, int(lw * 0.7)))
    k = 0.5 + 0.5 * math.sin(t * 5)
    ar = 0.11 * s
    ax, ay = P(0, -0.88)
    d.ellipse([ax - ar, ay - ar, ax + ar, ay + ar], fill=_a(mix(col, WHITE, 0.5 * k), 1))
    bl = 0.12 if (t % 3.1) < 0.12 else 1.0
    for side in (-1, 1):
        x, y = P(side * 0.33, 0.04)
        hh = 0.16 * s * bl
        d.rounded_rectangle([x - 0.11 * s, y - hh, x + 0.11 * s, y + hh], min(0.11 * s, hh), fill=_a(col, 1))
    d.rounded_rectangle([*P(-0.28, 0.36), *P(0.28, 0.44)], 0.04 * s, fill=_a(col, 0.7))


def ic_cursor(d, cx, cy, s, t, col, lw, click_every: float = 1.6, **_):
    """Pointer arrow (abstract "intruder" marker) that clicks: ring at the tip."""
    tx, ty = cx - 0.45 * s, cy - 0.85 * s
    ph = (t % click_every) / click_every
    pk = pulse(ph, 0.15)
    if ph < 0.4:
        rr = 0.5 * s * ph / 0.4
        d.ellipse([tx - rr, ty - rr, tx + rr, ty + rr], outline=_a(col, 0.8 * (1 - ph / 0.4)), width=max(1, int(lw * 0.6)))
    k = 1 - 0.08 * pk
    pts = [(0, 0), (0, 1.45), (0.36, 1.1), (0.6, 1.62), (0.84, 1.5), (0.6, 1.0), (1.05, 1.0)]
    pts = [(tx + x * s * k, ty + y * s * k) for x, y in pts]
    d.polygon(pts, fill=_a(col, 0.25))
    d.line(pts + [pts[0]], fill=_a(col, 1), width=lw, joint="curve")


def ic_dial(d, cx, cy, s, t, col, lw, tl: float = 9.0, value: float = 1.0, total: float = 1.0, dur: float = 1.2,
            fill=None, number: bool = True, skip=None, **_):
    """Ring clock: track of `total`, amber sector fills to `value` over dur; count-up in the centre."""
    fc = _col(fill, AMBER)
    k = e_out(tl / dur) if dur > 0 else 1.0
    frac = clamp(value / total if total else 0) * k
    ww = max(2, int(0.2 * s))
    r = 0.9 * s
    for i in range(12):
        a = math.radians(i * 30)
        d.line([cx + 1.02 * s * math.sin(a), cy - 1.02 * s * math.cos(a), cx + 1.1 * s * math.sin(a),
                cy - 1.1 * s * math.cos(a)], fill=_a(col, 0.6), width=max(1, int(lw * 0.4)))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=_a(col, 0.28), width=ww)
    if frac > 0.002:
        d.arc([cx - r, cy - r, cx + r, cy + r], -90, -90 + 360 * frac, fill=_a(fc, 1), width=ww)
        a = math.radians(360 * frac)
        ex, ey = cx + (r - ww / 2) * math.sin(a), cy - (r - ww / 2) * math.cos(a)
        land = pulse(tl - dur, 0.25)
        rr = ww * (0.5 + 0.3 * land)
        d.ellipse([ex - rr, ey - rr, ex + rr, ey + rr], fill=_a(mix(fc, WHITE, 0.4 * land), 1))
    if number:
        v = str(skip_value(int(round(value * k)), value, skip))
        f = num_font(max(8, int(0.62 * s)))
        while d.textlength(v, font=f) > 1.2 * s and f.size > 8:
            f = num_font(int(f.size * 0.92))
        d.text((cx, cy), v, font=f, fill=_a(WHITE, 1), anchor="mm")


def ic_paddle(d, cx, cy, s, t, col, lw, **_):
    """Generic ball-and-paddles game: two paddles follow a bouncing ball, dashed centre line."""
    for i in range(6):
        y = cy - 0.85 * s + i * 0.32 * s
        d.rectangle([cx - 0.03 * s, y, cx + 0.03 * s, y + 0.16 * s], fill=_a(col, 0.4))
    u = (t * 0.55) % 2
    bx = cx - 0.66 * s * (2 * abs(u - 1) - 1)          # triangle wave between the paddles
    v = (t * 0.83) % 2
    by = cy + 0.75 * s * (2 * abs(v - 1) - 1)
    for side in (-1, 1):
        py = cy + clamp((by - cy) / s * 0.85, -0.6, 0.6) * s if (bx - cx) * side > 0 else cy + 0.2 * s * math.sin(t + side)
        d.rounded_rectangle([cx + side * 0.9 * s - 0.1 * s, py - 0.32 * s, cx + side * 0.9 * s + 0.1 * s, py + 0.32 * s],
                            0.06 * s, fill=_a(col, 1))
    r = 0.12 * s
    d.rectangle([bx - r, by - r, bx + r, by + r], fill=_a(AMBER, 1))
    d.line([(cx - 1.05 * s, cy - s), (cx + 1.05 * s, cy - s)], fill=_a(col, 0.6), width=max(1, int(lw * 0.4)))
    d.line([(cx - 1.05 * s, cy + s), (cx + 1.05 * s, cy + s)], fill=_a(col, 0.6), width=max(1, int(lw * 0.4)))


def lerp_(a, b, k):
    return a + (b - a) * k


ICONS = {k[3:]: v for k, v in dict(globals()).items() if k.startswith("ic_")}


# ---------------------------------------------------------------- eyes
EYE_MODES = ("neutral", "happy", "wide", "think", "loading", "squint", "sad", "closed", "lines", "off", "flat")


def draw_eyes(d: ImageDraw.ImageDraw, box, eyes: dict, t: float, col=EYE):
    """eyes = {"mode", "open" (0..1.15), "look": (x, y) in -1..1}. Box = screen rect in px."""
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    e = (box[3] - box[1]) / 176.0
    mode = eyes.get("mode", "neutral")
    op = eyes.get("open", 1.0)
    lx, ly = eyes.get("look", (0.0, 0.0))
    if mode == "off":
        return
    mouth = eyes.get("mouth")                       # None = no mouth (feature off); 0..1 = openness
    if mouth is not None and mode not in ("think", "loading", "closed"):
        _mouth(d, cx + lx * 14 * e, cy + 50 * e + ly * 8 * e, e, mouth, mode, col)
        cy -= 12 * e                                # eyes move up a little to make room
    if op <= 0.01:
        return
    for kx in (-1, 1):
        ex, ey = cx + kx * 50 * e + lx * 22 * e, cy + ly * 16 * e
        if mode in ("neutral", "squint", "sad", "wide", "flat"):
            hw = (27 if mode == "wide" else 22) * e
            hh = (46 if mode == "wide" else 38) * e * max(0.06, op)
            top, bot = ey - hh, ey + hh
            if mode == "squint":           # flat, narrow: sceptical / "hmm"
                top, bot = ey - hh * 0.28, ey + hh * 0.5
                hw *= 1.12
            elif mode == "flat":           # deadpan: heavy flat upper lid, half-open, unimpressed
                top, bot = ey - hh * 0.05, ey + hh * 0.8
                hw *= 1.05
            pts = rrect(ex - hw, top, ex + hw, bot, min(hw, (bot - top) / 2) if mode not in ("squint", "flat") else 7 * e)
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


def _mouth(d: ImageDraw.ImageDraw, x: float, y: float, e: float, a: float, mode: str, col):
    """Cartoon mouth in the screen colour. a = openness 0..1 (from lipsync.mouth_track).
    Closed: a rounded line (smile when happy, corners down when sad, short when flat/squint, "o" when wide);
    open: a rounded shape with a dark inside, height grows with a."""
    a = clamp(a)
    if mode == "flat":
        a *= 0.35                                    # deadpan barely moves its mouth
    elif mode in ("squint", "lines"):
        a *= 0.7
    lw = max(2, int(6 * e))
    if mode == "wide":                               # surprise: round "o", bigger when talking
        r = (9 + 9 * a) * e
        rr = r * (1.15 + 0.15 * a)
        d.ellipse([x - r, y - rr, x + r, y + rr], outline=_a(col, 1), width=lw)
        return
    if a < 0.06:
        w = {"flat": 15, "squint": 18, "lines": 22}.get(mode, 20) * e
        if mode == "happy":
            d.arc([x - 24 * e, y - 20 * e, x + 24 * e, y + 8 * e], 25, 155, fill=_a(col, 1), width=lw)
        elif mode == "sad":
            d.arc([x - 20 * e, y - 2 * e, x + 20 * e, y + 22 * e], 205, 335, fill=_a(col, 1), width=lw)
        else:
            d.rounded_rectangle([x - w, y - lw / 2, x + w, y + lw / 2], lw / 2, fill=_a(col, 1))
        return
    w = (19 + 8 * a) * e
    h = (6 + 30 * a) * e
    dy = 4 * e if mode == "happy" else 0.0           # happy talks with the corners up a bit
    d.rounded_rectangle([x - w, y - h / 2 - dy, x + w, y + h / 2], min(w, h / 2 + 2 * e), fill=_a(col, 1))
    if h > 12 * e:                                   # open: dark inside, a hint of tongue at the bottom
        i = lw * 0.9
        d.rounded_rectangle([x - w + i, y - h / 2 - dy + i, x + w - i, y + h / 2 - i],
                            max(1, min(w, h / 2) - i), fill=(*SCREEN_BG, 255))
        tw, th = w * 0.55, max(2, (h - 2 * i) * 0.32)
        d.rounded_rectangle([x - tw, y + h / 2 - i - th, x + tw, y + h / 2 - i], th / 2, fill=_a(mix(col, SCREEN_BG, 0.55), 1))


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
        if item.get("skip") and dec == 0:
            v = skip_value(int(round(v)), v1, item["skip"])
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
            s = f"{skip_value(int(round(v * 100)), float(item['value']) * 100, item.get('skip'))}%"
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
    # lay the group out in a box with the face-screen aspect (1.36): the face and the taller full-frame box
    # then hold the same layout, and screen_zoom matches off-centre items too (before, items at y = +-0.86
    # landed ~55 px apart on the dissolve: double text, QC 2026-12-13)
    bh = min(bh, bw / 1.36)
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
        # clip at the canvas edge; clamping the position to 0 shifted the fading copy (text-on-text, QC 2026-12-13)
        x, y = int(round(ox - pad_x)), int(round(oy - pad_y))
        sx0, sy0 = max(0, -x), max(0, -y)
        sx1, sy1 = min(lay.width, img.width - x), min(lay.height, img.height - y)
        if sx1 > sx0 and sy1 > sy0:
            img.alpha_composite(lay.crop((sx0, sy0, sx1, sy1)), (x + sx0, y + sy0))


def compose_items(size, box, cur, prev, t: float, eyes: dict | None, box_for=None) -> Image.Image:
    """Transparent layer with the current item (+ fading previous item; item "switch" = cross-fade s,
    e.g. 0.4 for a heart-to-film "morph")."""
    # box_for(item) -> box: the face draws eyes edge to edge but content inset; the fading previous item must
    # keep ITS box (it was drawn into the eyes' full box: 14 % too big on every content -> eyes switch, QC 2026-12-13)
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    item, t0 = cur
    if box_for is not None:
        box = box_for(item)
    since = t - t0
    if t0 <= 0.0:          # content present from frame 0 is drawn settled: frame 0 is the feed thumbnail
        since += 10.0
    sw = item.get("switch", SWITCH)
    if prev is not None and prev[0].get("type", "eyes") == "eyes" and item.get("type", "eyes") == "eyes":
        prev = None                          # eyes -> eyes: the eye state is continuous, no cross-fade dip
    if prev is not None and since < sw:
        pl = Image.new("RGBA", size, (0, 0, 0, 0))
        pb = box_for(prev[0]) if box_for is not None else box
        if sw > SWITCH and not item.get("switch_fade"):  # morph: previous item shrinks while fading
            k0 = e_inout(since / sw)
            mx, my = (box[2] - box[0]) * 0.25 * k0, (box[3] - box[1]) * 0.25 * k0
            pb = (box[0] + mx, box[1] + my, box[2] - mx, box[3] - my)
        draw_content(ImageDraw.Draw(pl), pb, prev[0], t - prev[1], t, eyes)
        k = 1 - since / sw
        pl.putalpha(pl.getchannel("A").point(lambda v: int(v * k)))
        layer.alpha_composite(pl)
    if prev is not None and since < sw:      # any switch: the new item fades in on the mirror curve of the old one
        nl = Image.new("RGBA", size, (0, 0, 0, 0))   # (new eyes + mouth never sit opaque on dissolving content, QC 2026-12-13)
        draw_content(ImageDraw.Draw(nl), box, item, since, t, eyes)
        k = since / sw
        nl.putalpha(nl.getchannel("A").point(lambda v: int(v * k)))
        layer.alpha_composite(nl)
        return layer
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

        def box_for(it):
            return (0, 0, size[0], size[1]) if it.get("type", "eyes") == "eyes" else \
                (size[0] * m, size[1] * m, size[0] * (1 - m), size[1] * (1 - m))
        layer = compose_items(size, box_for(cur[0]), cur, prev, t, eyes, box_for)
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


def _cam_crop(img: Image.Image, cam, depth: float = 1.0) -> Image.Image:
    """Zoom a full-frame layer by a FullCam state (fcx, fcy, zf); depth < 1 = background (parallax)."""
    fcx, fcy, zf = cam
    z = 1 + (zf - 1) * depth
    if z < 1.0005 and depth == 1.0 and abs(fcx - W / 2) < 0.5 and abs(fcy - H / 2) < 0.5:
        return img
    cx, cy = W / 2 + (fcx - W / 2) * depth, H / 2 + (fcy - H / 2) * depth
    hw, hh = W / 2 / z, H / 2 / z
    cx, cy = min(max(cx, hw), W - hw), min(max(cy, hh), H - hh)
    return img.resize((W, H), Image.BILINEAR, box=(cx - hw, cy - hh, cx + hw, cy + hh))


def fullscreen_frame(cur, prev, t: float, eyes: dict, cam=None) -> Image.Image:
    """cam = FullCam state (fcx, fcy, zf) or None: content zooms at depth 1, the dot-grid background at 0.4
    (parallax), the scanlines stay fixed (zooming them would beat/moire)."""
    bg, over = _full_static()
    layer = compose_items((W, H), FULL_BOX, cur, prev, t, eyes)
    if cam is None:
        out = bg.copy()
        out.alpha_composite(_glow(layer, 46, 2.0))
        out.alpha_composite(layer)
    else:
        out = _cam_crop(bg, cam, 0.4)
        out = out.copy() if out is bg else out
        fg = _glow(layer, 46, 2.0)
        fg.alpha_composite(layer)
        out.alpha_composite(_cam_crop(fg, cam))
    out.alpha_composite(over)
    return out


def item_brightness(item: dict) -> float:
    """Approximate light the screen throws into the room (for the room glow). Item "glow" (0..1) overrides it:
    light content (e.g. the cream pin) washes out under the additive cyan glow, give it 0.2-0.3."""
    if "glow" in item:
        return float(item["glow"])
    if item.get("type", "eyes") == "eyes":
        return 0.0 if item.get("expr") == "off" else 0.8
    return 1.0


__all__ = ["EYE_MODES", "ICONS", "FACE_TEX", "FULL_BOX", "draw_content", "draw_eyes", "face_texture",
           "panel_sprite", "fullscreen_frame", "e_inout"]
