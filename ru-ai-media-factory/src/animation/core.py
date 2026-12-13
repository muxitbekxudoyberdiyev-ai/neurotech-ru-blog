"""Shared constants, easing curves, geometry and font helpers for the cartoon renderer.

World units: every set is a 1080x1920 "world"; the camera maps world -> frame pixels.
All drawing is pure Pillow. Heavy static things (sets, glows, vignette) are cached.
"""
from __future__ import annotations

import math
import shutil
import sys
from functools import lru_cache
from pathlib import Path

from PIL import ImageFont

ROOT = Path(__file__).resolve().parents[2]
EPISODES = ROOT / "storage" / "episodes"
VIDEOS = ROOT / "storage" / "videos"
CACHE = ROOT / "storage" / "cache" / "animation"
FONTS = Path("C:/Windows/Fonts")

W, H, FPS = 1080, 1920, 30
WW, WH = 1080, 1920          # world size (set units)
SS = 2                       # supersampling of the character layer (no polygon AA in Pillow)

# brand palette (brand/BRAND_GUIDE.md)
MIDNIGHT = (9, 13, 24)
NAVY = (23, 37, 84)
BLUE = (59, 130, 246)
VIOLET = (139, 92, 246)
SILVER = (229, 231, 235)
# Domovoy (approved POC design)
OUTL = (24, 18, 44)
BODY, SHADE, LIGHT = (222, 186, 120), (178, 142, 86), (244, 214, 160)
SCARF, SCARF_DARK, SCARF_STRIPE = (196, 48, 62), (160, 32, 46), (236, 224, 204)
SCREEN_BG = (10, 14, 30)
EYE = (110, 240, 255)        # cyan face-screen colour
AMBER = (255, 196, 92)


# ---------------------------------------------------------------- math / easing
def clamp(x: float, a: float = 0.0, b: float = 1.0) -> float:
    return a if x < a else b if x > b else x


def prog(t: float, a: float, b: float) -> float:
    return clamp((t - a) / (b - a)) if b > a else float(t >= a)


def lerp(a: float, b: float, x: float) -> float:
    return a + (b - a) * x


def e_in(x: float) -> float:
    return clamp(x) ** 3


def e_out(x: float) -> float:
    return 1 - (1 - clamp(x)) ** 3


def e_inout(x: float) -> float:
    return 0.5 - 0.5 * math.cos(math.pi * clamp(x))


def e_back(x: float, s: float = 1.70158) -> float:
    """Ease-out with overshoot: s=1.7 -> ~10 % overshoot, s=2.2 -> ~14 %."""
    x = clamp(x) - 1
    return x * x * ((s + 1) * x + s) + 1


def e_antic(x: float, a: float = 0.10, p: float = 0.22, s: float = 1.70158) -> float:
    """Anticipation -> action -> overshoot -> settle (brand/ANIMATION.md §3.1).

    First p of the time moves back by a (wind-up), then eases out with back-overshoot."""
    x = clamp(x)
    if x < p:
        return -a * e_inout(x / p)
    return lerp(-a, 1.0, e_back((x - p) / (1 - p), s))


EASINGS = {"linear": clamp, "in": e_in, "out": e_out, "inout": e_inout, "back": e_back,
           "antic": e_antic, "smooth": e_inout}


def pulse(t: float, dur: float) -> float:
    """0 -> 1 -> 0 bump over dur seconds."""
    return math.sin(math.pi * clamp(t / dur)) if 0 <= t <= dur else 0.0


# ---------------------------------------------------------------- geometry
def rrect(x0: float, y0: float, x1: float, y1: float, r: float, n: int = 7) -> list[tuple[float, float]]:
    r = max(0.0, min(r, (x1 - x0) / 2, (y1 - y0) / 2))
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def ell(cx: float, cy: float, rx: float, ry: float, n: int = 36) -> list[tuple[float, float]]:
    return [(cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n)]


def rot(pts, px: float, py: float, ang: float):
    """Rotate points around (px, py); positive angle = clockwise on screen (y down)."""
    a = math.radians(ang)
    c, s = math.cos(a), math.sin(a)
    return [(px + (x - px) * c - (y - py) * s, py + (x - px) * s + (y - py) * c) for x, y in pts]


def mv(pts, dx: float, dy: float):
    return [(x + dx, y + dy) for x, y in pts]


def mix(c1, c2, k: float):
    return tuple(int(round(a + (b - a) * k)) for a, b in zip(c1, c2))


# ---------------------------------------------------------------- fonts / tools
@lru_cache(maxsize=256)
def font(name: str, size: int, variation: str = "") -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(str(FONTS / name), max(4, int(size)))
    if variation:
        try:
            f.set_variation_by_name(variation)
        except Exception:
            pass
    return f


def num_font(size: int) -> ImageFont.FreeTypeFont:
    """Bahnschrift Bold: compact digits for years and counters."""
    return font("bahnschrift.ttf", size, "Bold")


def ui_font(size: int) -> ImageFont.FreeTypeFont:
    return font("segoeuib.ttf", size)


def ffbin(name: str) -> str:
    p = shutil.which(name)
    if p:
        return p
    alt = Path.home() / "AppData/Local/Microsoft/WinGet/Links" / f"{name}.exe"
    if alt.exists():
        return str(alt)
    sys.exit(f"{name} not found")


def fmt_number(v: float, decimals: int = 0) -> str:
    """Russian number format: space thousands separator (Bahnschrift has no U+202F glyph), comma decimals."""
    s = f"{abs(v):,.{decimals}f}".replace(",", " ").replace(".", ",")
    return ("−" if v < 0 else "") + s
