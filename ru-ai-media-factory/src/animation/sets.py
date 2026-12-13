"""Sets (backgrounds) pre-rendered once at BGS px per world unit and cached as PNG.

Each set: {"img": RGB, "blur": RGB (depth-of-field version for close-ups), "spot": robot base (x, y),
"shadow": RGBA colour of contact shadows, "glow": room glow strength of the face-screen,
"fg": [(sprite RGBA, world_x, world_y, depth)], "calm": camera drift style, "tone": room-tone kind}.
Bump SET_VERSION after changing any builder so caches are rebuilt.
"""
from __future__ import annotations

import math
import random

from PIL import Image, ImageDraw, ImageFilter

from .core import CACHE, WH, WW, lerp, rrect

BGS = 2              # background px per world unit (close-ups use the blurred copy anyway)
SET_VERSION = 4


def _S(pts, S):
    return [(x * S, y * S) for x, y in pts]


# ---------------------------------------------------------------- night apartment (from the POC)
def build_night(S: int = BGS) -> tuple[Image.Image, list]:
    img = Image.new("RGB", (WW * S, WH * S))
    d = ImageDraw.Draw(img)
    for y in range(0, 1360 * S, 4):
        k = y / (1360 * S)
        d.rectangle([0, y, WW * S, y + 4], fill=(int(lerp(16, 30, k)), int(lerp(20, 36, k)), int(lerp(42, 66, k))))
    for yy in range(40, 1340, 90):
        for xx in range((yy // 90) % 2 * 45, WW, 90):
            d.polygon(_S([(xx, yy - 10), (xx + 7, yy), (xx, yy + 10), (xx - 7, yy)], S), fill=(36, 44, 76))
    d.rectangle([0, 1340 * S, WW * S, 1372 * S], fill=(44, 40, 66))
    for y in range(1372 * S, WH * S, 4):
        k = (y - 1372 * S) / ((WH - 1372) * S)
        d.rectangle([0, y, WW * S, y + 4], fill=(int(lerp(34, 22, k)), int(lerp(28, 20, k)), int(lerp(48, 36, k))))
    for i in range(-6, 14):
        x0, x1 = 540 + i * 70, 540 + i * 150
        d.line([(x0 * S, 1372 * S), (x1 * S, WH * S)], fill=(26, 22, 40), width=2 * S)
    wx0, wy0, wx1, wy1 = 600, 260, 960, 900
    sky = Image.new("RGB", ((wx1 - wx0) * S, (wy1 - wy0) * S))
    sd = ImageDraw.Draw(sky)
    for y in range(0, sky.height, 3):
        k = y / sky.height
        sd.rectangle([0, y, sky.width, y + 3], fill=(int(lerp(12, 40, k)), int(lerp(22, 52, k)), int(lerp(56, 96, k))))
    rnd = random.Random(3)
    for _ in range(40):
        x, y = rnd.uniform(0, sky.width), rnd.uniform(0, sky.height * 0.5)
        sd.ellipse([x, y, x + 2 * S, y + 2 * S], fill=(200, 210, 255))
    mx, my = 250 * S, 140 * S
    for r, a in ((110, 18), (80, 30), (60, 50)):
        sd.ellipse([mx - r * S, my - r * S, mx + r * S, my + r * S], fill=(40 + a, 52 + a, 96 + a))
    sd.ellipse([mx - 42 * S, my - 42 * S, mx + 42 * S, my + 42 * S], fill=(236, 232, 208))
    x = 0
    while x < sky.width:
        bw, bh = rnd.randint(50, 110) * S, rnd.randint(150, 330) * S
        sd.rectangle([x, sky.height - bh, x + bw, sky.height], fill=(14, 16, 34))
        for wy in range(sky.height - bh + 14 * S, sky.height - 10 * S, 22 * S):
            for wxx in range(x + 10 * S, x + bw - 10 * S, 18 * S):
                if rnd.random() < 0.18:
                    sd.rectangle([wxx, wy, wxx + 8 * S, wy + 10 * S], fill=(255, 196, 92))
        x += bw + rnd.randint(4, 20) * S
    img.paste(sky, (wx0 * S, wy0 * S))
    fc = (58, 52, 84)
    for box in ((wx0 - 18, wy0 - 18, wx1 + 18, wy0), (wx0 - 18, wy1, wx1 + 18, wy1 + 26), (wx0 - 18, wy0, wx0, wy1),
                (wx1, wy0, wx1 + 18, wy1), (778, wy0, 790, wy1), (wx0, 560, wx1, 572)):
        d.rectangle([v * S for v in box], fill=fc)
    for cx0, cx1, side in ((540, 640, -1), (930, 1030, 1)):
        d.polygon(_S([(cx0, 230), (cx1, 230), (cx1 + side * 10, 960), (cx0 - side * 10, 980)], S), fill=(70, 40, 74))
        for k in range(3):
            xx = cx0 + 20 + k * 28
            d.line([(xx * S, 240 * S), ((xx + side * 6) * S, 960 * S)], fill=(56, 30, 60), width=4 * S)
    d.rectangle([520 * S, 220 * S, 1060 * S, 236 * S], fill=(90, 80, 110))
    cx, cy, r = 200, 860, 56                      # wall clock, no readable time
    d.ellipse([(cx - r - 8) * S, (cy - r - 8) * S, (cx + r + 8) * S, (cy + r + 8) * S], fill=(70, 60, 92))
    d.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], fill=(196, 196, 214))
    for i in range(12):
        a = math.radians(i * 30)
        d.line([((cx + 50 * math.sin(a)) * S, (cy - 50 * math.cos(a)) * S),
                ((cx + 57 * math.sin(a)) * S, (cy - 57 * math.cos(a)) * S)], fill=(40, 36, 60), width=3 * S)
    for ang, ln, wd in ((3 * 30 + 3.5, 30, 6), (7 * 6, 46, 4)):
        a = math.radians(ang)
        d.line([(cx * S, cy * S), ((cx + ln * math.sin(a)) * S, (cy - ln * math.cos(a)) * S)], fill=(30, 26, 48), width=wd * S)
    d.polygon(_S(rrect(600, 1120, 1080, 1300, 40), S), fill=(54, 66, 110))
    d.polygon(_S(rrect(580, 1230, 1080, 1420, 30), S), fill=(64, 78, 126))
    d.polygon(_S(rrect(650, 1150, 830, 1260, 30), S), fill=(150, 70, 80))
    d.polygon(_S([(60, 1240), (150, 1240), (138, 1360), (72, 1360)], S), fill=(120, 70, 60))
    for ang in (-50, -25, 0, 20, 45):
        a = math.radians(ang)
        tip = (105 + 150 * math.sin(a), 1240 - 160 * math.cos(a))
        d.polygon(_S([(100, 1240), tip, (112, 1240)], S), fill=(36, 92, 76))
    d.ellipse([60 * S, 1560 * S, 700 * S, 1740 * S], fill=(92, 34, 52))
    d.ellipse([100 * S, 1580 * S, 660 * S, 1720 * S], outline=(140, 70, 80), width=6 * S)
    img = img.convert("RGBA")
    shaft = Image.new("RGBA", img.size, (0, 0, 0, 0))
    s2 = ImageDraw.Draw(shaft)
    s2.polygon(_S([(600, 260), (960, 260), (760, 1920), (120, 1920)], S), fill=(150, 180, 255, 26))
    shaft = shaft.filter(ImageFilter.GaussianBlur(30 * S))
    img = Image.alpha_composite(img, shaft).convert("RGB")
    # foreground: dark armchair edge bottom-right, out of focus
    fg = Image.new("RGBA", (300 * S, 420 * S), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fg)
    fd.polygon(_S(rrect(40, 40, 360, 460, 70), S), fill=(18, 20, 40, 255))
    fd.polygon(_S(rrect(70, 80, 360, 200, 50), S), fill=(28, 30, 58, 255))
    fg = fg.filter(ImageFilter.GaussianBlur(5 * S))
    return img, [(fg, 860, 1560, 1.3)]


# ---------------------------------------------------------------- day studio corner
CREAM, CREAM_DK = (242, 228, 207), (230, 212, 186)
WOOD, WOOD_DK, WOOD_LT = (185, 129, 79), (150, 100, 60), (206, 154, 104)
SAGE, SAGE_DK = (141, 175, 151), (112, 148, 124)
TERRA, MUSTARD = (217, 120, 91), (217, 164, 65)
WIN_SKY, SUN = (191, 217, 242), (255, 231, 176)
SHADOW = (107, 90, 122)


def build_studio(S: int = BGS) -> tuple[Image.Image, list]:
    img = Image.new("RGB", (WW * S, WH * S))
    d = ImageDraw.Draw(img)
    for y in range(0, 1100 * S, 4):                      # wall
        k = y / (1100 * S)
        c = tuple(int(lerp(a, b, k)) for a, b in zip(CREAM_DK, CREAM))
        d.rectangle([0, y, WW * S, y + 4], fill=c)
    d.rectangle([0, 1100 * S, WW * S, 1400 * S], fill=SAGE)            # wainscot
    d.rectangle([0, 1092 * S, WW * S, 1112 * S], fill=SAGE_DK)
    for x in range(30, WW, 150):
        d.rounded_rectangle([x * S, 1140 * S, (x + 120) * S, 1370 * S], 10 * S, outline=SAGE_DK, width=3 * S)
    d.rectangle([0, 1392 * S, WW * S, 1410 * S], fill=(236, 226, 210))  # skirting
    for y in range(1410 * S, WH * S, 4):                 # floor
        k = (y - 1410 * S) / ((WH - 1410) * S)
        d.rectangle([0, y, WW * S, y + 4], fill=tuple(int(lerp(a, b, k)) for a, b in zip(WOOD_LT, WOOD)))
    for i in range(-8, 16):
        x0, x1 = 540 + i * 64, 540 + i * 140
        d.line([(x0 * S, 1410 * S), (x1 * S, WH * S)], fill=WOOD_DK, width=2 * S)
    for yy in (1470, 1560, 1690, 1860):
        d.line([(0, yy * S), (WW * S, yy * S)], fill=(176, 122, 74), width=S)
    # window (left) with daylight
    wx0, wy0, wx1, wy1 = 70, 250, 470, 900
    sky = Image.new("RGB", ((wx1 - wx0) * S, (wy1 - wy0) * S))
    sd = ImageDraw.Draw(sky)
    for y in range(sky.height):
        k = y / sky.height
        sd.line([(0, y), (sky.width, y)], fill=tuple(int(lerp(a, b, k)) for a, b in zip((150, 192, 236), (226, 238, 248))))
    rnd = random.Random(11)
    for _ in range(6):
        cx, cy = rnd.uniform(0, sky.width), rnd.uniform(40 * S, 260 * S)
        for j in range(4):
            r = rnd.uniform(24, 44) * S
            ox = (j - 1.5) * 36 * S
            sd.ellipse([cx + ox - r, cy - r * 0.7, cx + ox + r, cy + r * 0.7], fill=(250, 252, 255))
    for i in range(9):                                   # distant trees / roofs
        cx = i * 52 * S + rnd.uniform(-10, 10) * S
        r = rnd.uniform(50, 80) * S
        sd.ellipse([cx - r, sky.height - 120 * S - r, cx + r, sky.height - 120 * S + r], fill=(122, 168, 132))
    sd.rectangle([0, sky.height - 120 * S, sky.width, sky.height], fill=(122, 168, 132))
    sd.rectangle([40 * S, sky.height - 210 * S, 150 * S, sky.height], fill=(214, 186, 160))
    sd.polygon([(30 * S, sky.height - 210 * S), (95 * S, sky.height - 260 * S), (160 * S, sky.height - 210 * S)], fill=TERRA)
    img.paste(sky.filter(ImageFilter.GaussianBlur(1.5 * S)), (wx0 * S, wy0 * S))
    fr = (251, 246, 238)
    for box in ((wx0 - 22, wy0 - 22, wx1 + 22, wy0), (wx0 - 22, wy1, wx1 + 22, wy1 + 16), (wx0 - 22, wy0, wx0, wy1),
                (wx1, wy0, wx1 + 22, wy1), (262, wy0, 278, wy1), (wx0, 560, wx1, 574)):
        d.rectangle([v * S for v in box], fill=fr)
    d.rectangle([(wx0 - 40) * S, (wy1 + 16) * S, (wx1 + 40) * S, (wy1 + 40) * S], fill=(236, 226, 210))   # sill
    d.rectangle([(wx0 - 40) * S, (wy1 + 40) * S, (wx1 + 40) * S, (wy1 + 50) * S], fill=SHADOW)
    d.polygon(_S([(36, 230), (120, 230), (100, 1060), (20, 1080)], S), fill=(232, 170, 150))           # sheer curtain
    for k in range(3):
        d.line([((48 + k * 22) * S, 240 * S), ((42 + k * 20) * S, 1060 * S)], fill=(214, 148, 128), width=3 * S)
    d.rectangle([10 * S, 214 * S, 520 * S, 230 * S], fill=WOOD_DK)
    # sill plant
    d.polygon(_S([(360, 860), (430, 860), (420, 916), (370, 916)], S), fill=TERRA)
    for ang in (-40, -15, 10, 35):
        a = math.radians(ang)
        tip = (395 + 80 * math.sin(a), 860 - 90 * math.cos(a))
        d.polygon(_S([(388, 862), tip, (402, 862)], S), fill=SAGE_DK)
    # shelves (right)
    books = [TERRA, SAGE_DK, (23, 37, 84), MUSTARD, (139, 92, 246), (236, 226, 210), TERRA, (59, 130, 246)]
    for sy, seed in ((560, 1), (820, 2)):
        r2 = random.Random(seed)
        x = 640
        while x < 900:
            bw, bh = r2.randint(24, 40), r2.randint(110, 165)
            c = books[r2.randrange(len(books))]
            if r2.random() < 0.15:  # leaning book
                d.polygon(_S([(x, sy), (x + bw, sy), (x + bw + 30, sy - bh + 10), (x + 30 - 2, sy - bh + 6)], S), fill=c)
                x += bw + 34
                continue
            d.rectangle([x * S, (sy - bh) * S, (x + bw) * S, sy * S], fill=c)
            d.rectangle([x * S, (sy - bh + 16) * S, (x + bw) * S, (sy - bh + 22) * S], fill=(250, 240, 220))
            x += bw + 3
        d.rectangle([620 * S, sy * S, 1040 * S, (sy + 22) * S], fill=WOOD)
        d.rectangle([620 * S, (sy + 22) * S, 1040 * S, (sy + 34) * S], fill=(196, 170, 160))   # soft shadow
    d.polygon(_S([(930, 500), (1000, 500), (990, 560), (940, 560)], S), fill=SAGE_DK)             # small pot
    for ang in (-50, -20, 10, 40):
        a = math.radians(ang)
        d.ellipse(_S([(965 + 46 * math.sin(a) - 18, 490 - 46 * math.cos(a) - 12),
                      (965 + 46 * math.sin(a) + 18, 490 - 46 * math.cos(a) + 12)], S), fill=(96, 150, 112))
    d.rounded_rectangle([920 * S, 690 * S, 1010 * S, 820 * S], 6 * S, fill=fr, outline=WOOD_DK, width=4 * S)  # framed print
    d.ellipse([940 * S, 720 * S, 990 * S, 770 * S], fill=MUSTARD)
    d.polygon(_S([(930, 810), (965, 760), (1000, 810)], S), fill=SAGE_DK)
    # abstract round wall print between window and shelf
    d.ellipse([520 * S, 330 * S, 610 * S, 420 * S], fill=fr, outline=WOOD_DK, width=4 * S)
    d.pieslice([534 * S, 344 * S, 596 * S, 406 * S], 200, 340, fill=TERRA)
    # desk (right, against the wall) + lamp + mug + notebook
    d.rectangle([640 * S, 1150 * S, 1080 * S, 1182 * S], fill=WOOD_LT)
    d.rectangle([640 * S, 1182 * S, 1080 * S, 1196 * S], fill=WOOD_DK)
    for lx in (660, 1040):
        d.rectangle([lx * S, 1196 * S, (lx + 22) * S, 1430 * S], fill=WOOD_DK)
    d.rectangle([684 * S, 1196 * S, 1036 * S, 1260 * S], fill=WOOD)
    d.rounded_rectangle([830 * S, 1220 * S, 890 * S, 1236 * S], 6 * S, fill=WOOD_DK)
    d.polygon(_S([(980, 1150), (1010, 1150), (1000, 1000), (990, 1000)], S), fill=(70, 66, 92))   # lamp
    d.line([(995 * S, 1000 * S), (930 * S, 930 * S)], fill=(70, 66, 92), width=10 * S)
    d.polygon(_S([(900, 960), (960, 900), (990, 950), (930, 990)], S), fill=MUSTARD)
    d.polygon(_S([(700, 1150), (760, 1150), (756, 1090), (704, 1090)], S), fill=(59, 130, 246))     # mug
    d.arc([750 * S, 1100 * S, 784 * S, 1136 * S], 270, 90, fill=(59, 130, 246), width=6 * S)
    for i, c in enumerate(((236, 226, 210), TERRA, SAGE_DK)):
        d.rectangle([800 * S, (1150 - 14 * (i + 1)) * S, (920 - i * 10) * S, (1150 - 14 * i) * S], fill=c)
    img = img.convert("RGBA")
    light = Image.new("RGBA", img.size, (0, 0, 0, 0))   # sunlight patches + lamp glow
    ld = ImageDraw.Draw(light)
    ld.polygon(_S([(470, 250), (620, 330), (700, 1060), (520, 900)], S), fill=(*SUN, 70))
    ld.polygon(_S([(100, 1460), (520, 1440), (900, 1900), (260, 1920)], S), fill=(*SUN, 80))
    ld.ellipse([860 * S, 920 * S, 1080 * S, 1160 * S], fill=(*SUN, 60))
    light = light.filter(ImageFilter.GaussianBlur(26 * S))
    img = Image.alpha_composite(img, light)
    shade = Image.new("RGBA", img.size, (0, 0, 0, 0))    # corner ambient occlusion
    sh = ImageDraw.Draw(shade)
    sh.rectangle([0, 1380 * S, WW * S, 1440 * S], fill=(*SHADOW, 70))
    sh.rectangle([640 * S, 1196 * S, 1080 * S, 1440 * S], fill=(*SHADOW, 40))
    shade = shade.filter(ImageFilter.GaussianBlur(14 * S))
    img = Image.alpha_composite(img, shade)
    # rug under the robot
    d = ImageDraw.Draw(img)
    d.ellipse([110 * S, 1600 * S, 760 * S, 1760 * S], fill=(196, 104, 80, 255))
    d.ellipse([140 * S, 1614 * S, 730 * S, 1746 * S], outline=(240, 214, 180, 255), width=5 * S)
    img = img.convert("RGB")
    # foreground: big leaves bottom-left, slightly out of focus (parallax 1.3)
    fg = Image.new("RGBA", (360 * S, 520 * S), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fg)
    for ang, ln, c in ((-35, 360, (78, 128, 96)), (-8, 420, (96, 150, 112)), (22, 330, (70, 118, 88)), (48, 260, (96, 150, 112))):
        a = math.radians(ang)
        bx, by = 120, 520
        tx, ty = bx + ln * math.sin(a), by - ln * math.cos(a)
        nx, ny = math.cos(a) * 70, math.sin(a) * 70
        mx, my = (bx + tx) / 2, (by + ty) / 2
        fd.polygon(_S([(bx, by), (mx + nx, my + ny), (tx, ty), (mx - nx, my - ny)], S), fill=(*c, 255))
        fd.line(_S([(bx, by), (tx, ty)], S), fill=(58, 98, 74, 255), width=3 * S)
    fd.polygon(_S([(40, 470), (220, 470), (200, 520), (60, 520)], S), fill=(*TERRA, 255))
    fg = fg.filter(ImageFilter.GaussianBlur(3 * S))
    return img, [(fg, -120, 1500, 1.3)]


SETS = {
    "studio": dict(build=build_studio, spot=(430, 1680), shadow=(*SHADOW, 120), glow=0.35, calm=True, tone="day"),
    "night_apartment": dict(build=build_night, spot=(330, 1600), shadow=(5, 7, 15, 170), glow=1.0, calm=False, tone="night"),
}


def load_set(name: str) -> dict:
    """Build (once) or load from cache."""
    if name not in SETS:
        raise ValueError(f"unknown set {name!r}; known: {sorted(SETS)}")
    meta = SETS[name]
    CACHE.mkdir(parents=True, exist_ok=True)
    stem = CACHE / f"set_{name}_v{SET_VERSION}_s{BGS}"
    p_img, p_blur = stem.with_suffix(".png"), stem.parent / (stem.name + "_blur.png")
    fg_paths = sorted(CACHE.glob(stem.name + "_fg*.png"))
    if p_img.exists() and p_blur.exists():
        img, blur = Image.open(p_img).convert("RGB"), Image.open(p_blur).convert("RGB")
        fgs = []
        for p in fg_paths:
            x, y, dep = p.stem.split("@")[1].split(",")
            fgs.append((Image.open(p).convert("RGBA"), float(x), float(y), float(dep)))
    else:
        img, fgs = meta["build"](BGS)
        blur = img.filter(ImageFilter.GaussianBlur(5 * BGS))
        img.save(p_img)
        blur.save(p_blur)
        for i, (sp, x, y, dep) in enumerate(fgs):
            sp.save(CACHE / f"{stem.name}_fg{i}@{x},{y},{dep}.png")
    img1 = img.resize((WW, WH), Image.LANCZOS)
    return {"name": name, "img": img, "img1": img1, "blur": blur, "fg": fgs, **{k: v for k, v in meta.items() if k != "build"}}
