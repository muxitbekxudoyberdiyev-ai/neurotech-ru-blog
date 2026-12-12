"""Render a branded 1080x1920 Short from scenes.json + words.json + TTS audio.

Usage:
    python -m src.production.render_short <episode_id> [--preview]

Inputs (storage/episodes/<id>/):
  scenes.json  {"scenes": [{"start": "first words of block", "label": "...", "icon": "lock",
                             "icon_opts": {...}}], "cover": {...}}
  words.json   produced by src.production.tts
  storage/audio/<id>.mp3
Outputs (storage/videos/<id>/): final.mp4, cover.png, frame_<n>.png (preview)
"""
from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]
EPISODES = ROOT / "storage" / "episodes"
AUDIO = ROOT / "storage" / "audio"
VIDEOS = ROOT / "storage" / "videos"

W, H, FPS = 1080, 1920, 30
MIDNIGHT = (9, 13, 24)
NAVY = (23, 37, 84)
BLUE = (59, 130, 246)
VIOLET = (139, 92, 246)
SILVER = (229, 231, 235)
FONTS = Path("C:/Windows/Fonts")


def font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    try:
        f = ImageFont.truetype(str(FONTS / "bahnschrift.ttf"), size)
        f.set_variation_by_name("Bold" if bold else "Regular")
        return f
    except Exception:
        return ImageFont.truetype(str(FONTS / ("segoeuib.ttf" if bold else "segoeui.ttf")), size)


def caption_font(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / "segoeuib.ttf"), size)


def ffbin(name: str) -> str:
    p = shutil.which(name)
    if p:
        return p
    alt = Path.home() / "AppData/Local/Microsoft/WinGet/Links" / f"{name}.exe"
    if alt.exists():
        return str(alt)
    sys.exit(f"{name} not found")


# ---------------------------------------------------------------- background
def background(seed: int = 0) -> Image.Image:
    return background_parts(seed)[0]


def background_parts(seed: int = 0) -> tuple[Image.Image, list[tuple[int, int]]]:
    """Background image plus the neural-grid node positions (for animated pulses)."""
    img = Image.new("RGB", (W, H), MIDNIGHT)
    d = ImageDraw.Draw(img)
    for y in range(H):  # vertical gradient midnight -> navy -> midnight
        t = 1 - abs(y / H - 0.45) / 0.55
        t = max(0.0, min(1.0, t)) ** 1.6
        c = tuple(int(MIDNIGHT[i] + (NAVY[i] - MIDNIGHT[i]) * t * 0.85) for i in range(3))
        d.line([(0, y), (W, y)], fill=c)
    grid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    g = ImageDraw.Draw(grid)
    import random
    rnd = random.Random(seed)
    pts = [(rnd.randint(0, W), rnd.randint(0, H)) for _ in range(46)]
    for i, a in enumerate(pts):
        for b in pts[i + 1:]:
            dist = math.dist(a, b)
            if dist < 260:
                g.line([a, b], fill=(*BLUE, int(55 * (1 - dist / 260))), width=2)
    for p in pts:
        r = rnd.randint(3, 6)
        g.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=(*BLUE, 120))
    # keep the centre calmer so the icon reads
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).ellipse([-200, 300, W + 200, 1500], fill=200)
    mask = mask.filter(ImageFilter.GaussianBlur(160))
    grid.putalpha(Image.eval(grid.getchannel("A"), lambda v: v).point(lambda v: v))
    faded = Image.composite(Image.new("RGBA", (W, H), (0, 0, 0, 0)), grid, mask)
    img.paste(faded, (0, 0), faded)
    return img, pts


def glow_layer(draw_fn, blur: int = 26, strength: float = 1.6) -> Image.Image:
    """Draw shapes with draw_fn(ImageDraw) on a transparent layer and add a soft glow."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(layer))
    glow = layer.filter(ImageFilter.GaussianBlur(blur))
    a = glow.getchannel("A").point(lambda v: min(255, int(v * strength)))
    glow.putalpha(a)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.alpha_composite(glow)
    out.alpha_composite(layer)
    return out


# ---------------------------------------------------------------- icons
CX, CY = W // 2, 860


def icon_lock(d: ImageDraw.ImageDraw, crack: bool = False, **_):
    bw, bh = 420, 340
    x0, y0 = CX - bw // 2, CY - 40
    d.arc([CX - 140, y0 - 250, CX + 140, y0 + 30], 180, 360, fill=SILVER, width=34)
    d.line([CX - 140, y0 - 110, CX - 140, y0 + 10], fill=SILVER, width=34)
    d.line([CX + 140, y0 - 110, CX + 140, y0 + 10], fill=SILVER, width=34)
    d.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], radius=48, fill=(30, 52, 120), outline=SILVER, width=10)
    d.ellipse([CX - 34, y0 + 110, CX + 34, y0 + 178], fill=SILVER)
    d.polygon([(CX - 18, y0 + 160), (CX + 18, y0 + 160), (CX + 10, y0 + 250), (CX - 10, y0 + 250)], fill=SILVER)
    if crack:
        pts = [(x0 + 70, y0 + 8), (x0 + 120, y0 + 90), (x0 + 95, y0 + 140), (x0 + 150, y0 + 220),
               (x0 + 128, y0 + 270), (x0 + 175, y0 + bh - 8)]
        d.line(pts, fill=BLUE, width=7, joint="curve")
        d.line([(x0 + 95, y0 + 140), (x0 + 60, y0 + 175)], fill=BLUE, width=5)


def icon_formula(d: ImageDraw.ImageDraw, **_):
    # deliberately abstract symbols: no recognisable real algorithm (fact-check rule)
    f = ImageFont.truetype(str(FONTS / "cambria.ttc"), 104)
    rows = ["f(x, k) → y", "∑ ∂ π ⊕ λ", "g(y) ≟ x"]
    for i, r in enumerate(rows):
        tw = d.textlength(r, font=f)
        d.text((CX - tw / 2, CY - 230 + i * 170), r, font=f, fill=SILVER if i != 1 else BLUE)
    d.line([CX - 330, CY + 300, CX + 330, CY + 300], fill=(*VIOLET, 255), width=6)


def icon_shield(d: ImageDraw.ImageDraw, label: str = "", **_):
    top, bot = CY - 300, CY + 320
    pts = [(CX, top), (CX + 270, top + 80), (CX + 250, CY + 80), (CX, bot), (CX - 250, CY + 80), (CX - 270, top + 80)]
    d.polygon(pts, fill=(30, 52, 120), outline=SILVER)
    d.line(pts + [pts[0]], fill=SILVER, width=12, joint="curve")
    d.line([(CX - 110, CY), (CX - 25, CY + 90), (CX + 130, CY - 90)], fill=BLUE, width=30, joint="curve")
    if label:
        f = font(54)
        tw = d.textlength(label, font=f)
        d.text((CX - tw / 2, bot + 40), label, font=f, fill=BLUE)


def icon_timeline(d: ImageDraw.ImageDraw, marks=("2026", "2027"), **_):
    y = CY + 40
    d.line([CX - 400, y, CX + 400, y], fill=SILVER, width=10)
    xs = [CX - 280, CX + 280]
    f = font(80)
    for i, (x, m) in enumerate(zip(xs, marks)):
        c = SILVER if i == 0 else BLUE
        d.ellipse([x - 38, y - 38, x + 38, y + 38], fill=c)
        tw = d.textlength(m, font=f)
        d.text((x - tw / 2, y - 170), m, font=f, fill=c)
    d.polygon([(CX + 400, y - 30), (CX + 450, y), (CX + 400, y + 30)], fill=SILVER)


def icon_browser(d: ImageDraw.ImageDraw, **_):
    x0, y0, x1, y1 = CX - 400, CY - 280, CX + 400, CY + 280
    d.rounded_rectangle([x0, y0, x1, y1], radius=36, fill=(20, 30, 70), outline=SILVER, width=10)
    d.line([x0, y0 + 90, x1, y0 + 90], fill=SILVER, width=8)
    for i in range(3):
        d.ellipse([x0 + 40 + i * 60, y0 + 30, x0 + 76 + i * 60, y0 + 66], fill=SILVER)
    d.rounded_rectangle([x0 + 230, y0 + 26, x1 - 40, y0 + 70], radius=20, outline=BLUE, width=5)
    lx = x0 + 262
    d.rounded_rectangle([lx, y0 + 40, lx + 24, y0 + 62], radius=4, fill=BLUE)
    d.arc([lx + 2, y0 + 28, lx + 22, y0 + 50], 180, 360, fill=BLUE, width=4)
    for i in range(4):
        d.rounded_rectangle([x0 + 60, y0 + 150 + i * 90, x1 - 60 - (i % 2) * 200, y0 + 190 + i * 90], radius=18, fill=(45, 70, 140))


def icon_update(d: ImageDraw.ImageDraw, **_):
    r = 260
    d.arc([CX - r, CY - r, CX + r, CY + r], 200, 340, fill=BLUE, width=40)
    d.arc([CX - r, CY - r, CX + r, CY + r], 20, 160, fill=SILVER, width=40)
    d.polygon([(CX + 250, CY - 150), (CX + 330, CY - 40), (CX + 170, CY - 40)], fill=BLUE)
    d.polygon([(CX - 250, CY + 150), (CX - 330, CY + 40), (CX - 170, CY + 40)], fill=SILVER)


def icon_question(d: ImageDraw.ImageDraw, **_):
    d.ellipse([CX - 300, CY - 300, CX + 300, CY + 300], outline=BLUE, width=16)
    f = font(440)
    tw = d.textlength("?", font=f)
    d.text((CX - tw / 2, CY - 300), "?", font=f, fill=SILVER)


def icon_chat(d: ImageDraw.ImageDraw, **_):
    x0, y0, x1, y1 = CX - 380, CY - 260, CX + 380, CY + 180
    d.rounded_rectangle([x0, y0, x1, y1], radius=60, fill=(30, 52, 120), outline=SILVER, width=10)
    d.polygon([(x0 + 120, y1 - 5), (x0 + 120, y1 + 140), (x0 + 260, y1 - 5)], fill=SILVER)
    for i in range(3):
        cx = CX - 180 + i * 180
        d.ellipse([cx - 40, CY - 80, cx + 40, CY], fill=BLUE if i == 1 else SILVER)


def icon_clock24(d: ImageDraw.ImageDraw, text: str = "24 ч", **_):
    r = 300
    d.ellipse([CX - r, CY - r, CX + r, CY + r], fill=(20, 30, 70), outline=SILVER, width=14)
    d.arc([CX - r, CY - r, CX + r, CY + r], -90, 250, fill=BLUE, width=26)
    for k in range(12):
        a = math.radians(k * 30)
        d.line([CX + math.sin(a) * (r - 50), CY - math.cos(a) * (r - 50),
                CX + math.sin(a) * (r - 20), CY - math.cos(a) * (r - 20)], fill=SILVER, width=8)
    f = font(150)
    tw = d.textlength(text, font=f)
    d.text((CX - tw / 2, CY - 100), text, font=f, fill=SILVER)


def icon_waves(d: ImageDraw.ImageDraw, **_):
    for i in range(23):
        x = CX - 440 + i * 40
        h = int(80 + 230 * abs(math.sin(i * 0.55)) * (1 - abs(i - 11) / 14))
        d.rounded_rectangle([x, CY - h, x + 22, CY + h], radius=11, fill=BLUE if i % 3 else VIOLET)


def icon_glasses(d: ImageDraw.ImageDraw, **_):
    y = CY
    for sx in (-1, 1):
        cx = CX + sx * 220
        d.rounded_rectangle([cx - 190, y - 140, cx + 190, y + 140], radius=110, fill=(30, 52, 120), outline=SILVER, width=18)
    d.arc([CX - 70, y - 70, CX + 70, y + 30], 200, 340, fill=SILVER, width=18)
    d.line([CX - 410, y - 90, CX - 500, y - 120], fill=SILVER, width=18)
    d.line([CX + 410, y - 90, CX + 500, y - 120], fill=SILVER, width=18)
    d.ellipse([CX + 385, y - 120, CX + 425, y - 80], fill=BLUE)  # camera dot


def icon_translate(d: ImageDraw.ImageDraw, **_):
    f = font(170)
    d.rounded_rectangle([CX - 420, CY - 260, CX - 40, CY + 40], radius=40, fill=(30, 52, 120), outline=SILVER, width=10)
    d.rounded_rectangle([CX + 40, CY - 40, CX + 420, CY + 260], radius=40, fill=(30, 52, 120), outline=BLUE, width=10)
    d.text((CX - 330, CY - 220), "Aa", font=f, fill=SILVER)
    d.text((CX + 120, CY - 5), "Яя", font=f, fill=BLUE)


def icon_pin(d: ImageDraw.ImageDraw, **_):
    d.ellipse([CX - 200, CY - 330, CX + 200, CY + 70], fill=(30, 52, 120), outline=SILVER, width=14)
    d.polygon([(CX - 170, CY - 40), (CX + 170, CY - 40), (CX, CY + 300)], fill=SILVER)
    d.ellipse([CX - 80, CY - 210, CX + 80, CY - 50], fill=BLUE)
    d.line([CX - 380, CY + 330, CX + 380, CY + 330], fill=BLUE, width=8)


def icon_chip(d: ImageDraw.ImageDraw, text: str = "AI", **_):
    s = 260
    d.rounded_rectangle([CX - s, CY - s, CX + s, CY + s], radius=50, fill=(30, 52, 120), outline=SILVER, width=12)
    for k in range(5):
        o = -200 + k * 100
        for (a, b, c, e) in [(CX + o, CY - s, CX + o, CY - s - 80), (CX + o, CY + s, CX + o, CY + s + 80),
                             (CX - s, CY + o, CX - s - 80, CY + o), (CX + s, CY + o, CX + s + 80, CY + o)]:
            d.line([a, b, c, e], fill=SILVER, width=14)
    f = font(220)
    tw = d.textlength(text, font=f)
    d.text((CX - tw / 2, CY - 150), text, font=f, fill=BLUE)


def icon_eye(d: ImageDraw.ImageDraw, **_):
    d.ellipse([CX - 420, CY - 220, CX + 420, CY + 220], outline=SILVER, width=16)
    d.ellipse([CX - 170, CY - 170, CX + 170, CY + 170], fill=(30, 52, 120), outline=BLUE, width=16)
    d.ellipse([CX - 70, CY - 70, CX + 70, CY + 70], fill=SILVER)


def icon_text(d: ImageDraw.ImageDraw, text: str = "", size: int = 200, **_):
    f = font(size)
    lines = text.split("\n")
    for i, ln in enumerate(lines):
        tw = d.textlength(ln, font=f)
        d.text((CX - tw / 2, CY - size * len(lines) / 2 + i * size * 1.05), ln, font=f,
               fill=BLUE if i == len(lines) - 1 else SILVER)


def icon_battery(d: ImageDraw.ImageDraw, text: str = "до 9 ч", note: str = "", **_):
    x0, y0, x1, y1 = CX - 300, CY - 150, CX + 260, CY + 150
    d.rounded_rectangle([x0, y0, x1, y1], radius=40, outline=SILVER, width=16)
    d.rounded_rectangle([x1 + 10, CY - 60, x1 + 50, CY + 60], radius=12, fill=SILVER)
    for k in range(4):
        d.rounded_rectangle([x0 + 30 + k * 130, y0 + 30, x0 + 140 + k * 130, y1 - 30], radius=16, fill=BLUE)
    f = font(120)
    tw = d.textlength(text, font=f)
    d.text((CX - tw / 2, y1 + 50), text, font=f, fill=SILVER)
    if note:
        fn = font(46, bold=False)
        d.text((CX - d.textlength(note, font=fn) / 2, y1 + 190), note, font=fn, fill=(160, 170, 190))


def icon_globe(d: ImageDraw.ImageDraw, dots=((-180, -60), (210, -40)), **_):
    r = 320
    d.ellipse([CX - r, CY - r, CX + r, CY + r], fill=(20, 30, 70), outline=SILVER, width=12)
    for k in (-2, -1, 1, 2):
        w = int(r * abs(k) / 2.6)
        d.ellipse([CX - w, CY - r, CX + w, CY + r], outline=(*SILVER, 140), width=5)
        y = CY + k * r // 3
        hw = int(math.sqrt(max(0, r * r - (y - CY) ** 2)))
        d.line([CX - hw, y, CX + hw, y], fill=(*SILVER, 140), width=5)
    d.line([CX, CY - r, CX, CY + r], fill=(*SILVER, 140), width=5)
    d.line([CX - r, CY, CX + r, CY], fill=(*SILVER, 140), width=5)
    for dx, dy in dots:
        d.ellipse([CX + dx - 34, CY + dy - 34, CX + dx + 34, CY + dy + 34], fill=BLUE, outline=SILVER, width=6)


def icon_faces(d: ImageDraw.ImageDraw, **_):
    for k, (dx, dy) in enumerate([(-300, 40), (0, -40), (300, 40)]):
        x, y = CX + dx, CY + dy
        d.ellipse([x - 110, y - 260, x + 110, y - 40], fill=(70, 90, 150))  # blurred head
        d.rounded_rectangle([x - 170, y - 10, x + 170, y + 300], radius=150, fill=(45, 60, 120))
    for dx, dy in [(-300, 40), (0, -40), (300, 40)]:
        x, y = CX + dx, CY + dy
        for r in (95, 70, 45):
            d.ellipse([x - r, y - 150 - r, x + r, y - 150 + r], outline=(*BLUE, 120), width=6)


def icon_plans(d: ImageDraw.ImageDraw, items=("Plus", "Pro", "Business", "Edu", "Enterprise"), muted: str = "Free — не упомянут", **_):
    f = font(84)
    y = CY - 330
    for it in items:
        d.rounded_rectangle([CX - 330, y, CX + 330, y + 104], radius=26, fill=(30, 52, 120), outline=BLUE, width=5)
        d.text((CX - d.textlength(it, font=f) / 2, y + 6), it, font=f, fill=SILVER)
        y += 124
    if muted:
        fm = font(64, bold=False)
        d.text((CX - d.textlength(muted, font=fm) / 2, y + 20), muted, font=fm, fill=(120, 130, 150))


ICONS = {n[5:]: f for n, f in globals().items() if n.startswith("icon_")}


# ---------------------------------------------------------------- text helpers
def wrap(text: str, f, max_w: int, d: ImageDraw.ImageDraw) -> list[str]:
    out, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= max_w or not cur:
            cur = t
        else:
            out.append(cur)
            cur = w
    if cur:
        out.append(cur)
    return out


def draw_label(img: Image.Image, text: str, alpha: float):
    if not text or alpha <= 0:
        return
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    f = font(78)
    lines = wrap(text, f, 900, d)
    if len(lines) > 2:
        f = font(62)
        lines = wrap(text, f, 940, d)
    y = 300
    for ln in lines:
        tw = d.textlength(ln, font=f)
        d.text(((W - tw) / 2, y), ln, font=f, fill=(*SILVER, int(255 * alpha)),
               stroke_width=6, stroke_fill=(*MIDNIGHT, int(230 * alpha)))
        y += 92
    img.alpha_composite(layer)


def chunk_words(words: list[dict], max_words: int = 4, max_chars: int = 22) -> list[list[int]]:
    chunks, cur = [], []
    for i, w in enumerate(words):
        if not re.sub(r"[\W_]+", "", w["w"]) and chunks and not cur:
            chunks[-1].append(i)  # lone dash/quote joins the previous chunk
            continue
        cur.append(i)
        text = " ".join(words[j]["w"] for j in cur)
        end_punct = re.search(r"[.,!?:;—…]$", w["w"])
        if len(cur) >= max_words or len(text) >= max_chars or end_punct:
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    return chunks


def draw_caption(img: Image.Image, words: list[dict], idxs: list[int], active: int,
                 since_word: float = 99, since_chunk: float = 99):
    d = ImageDraw.Draw(img)
    f = caption_font(84)
    # measure exactly what is drawn ("--" in words.json is drawn as the wider "—")
    disp = {i: words[i]["w"].replace("--", "—").replace("<<", "«").replace(">>", "»") for i in idxs}
    toks = [disp[i] for i in idxs]
    max_w = 940  # >= 60 px side margins incl. the 8 px stroke (Shorts UI safe zone)
    lines, cur = [], []
    for i, t in zip(idxs, toks):
        trial = " ".join(disp[j] for j in cur + [i])
        is_punct = not re.sub(r"[\W_]+", "", t)  # never start a line with a lone dash/quote
        if cur and not is_punct and d.textlength(trial, font=f) > max_w:
            lines.append(cur)
            cur = []
        cur.append(i)
    lines.append(cur)
    # shrink the font if a line (e.g. word + trailing dash) gets too close to the frame edge
    fs = 84
    while fs > 64 and max(d.textlength(" ".join(disp[i] for i in ln), font=f) for ln in lines) > max_w:
        fs -= 4
        f = caption_font(fs)
    # a dash/quote is never highlighted on its own: keep the highlight on the previous word
    if active in idxs and not re.sub(r"[\W_]+", "", words[active]["w"]) and idxs.index(active) > 0:
        active = idxs[idxs.index(active) - 1]
    # kinetic captions: a new chunk slides up 24 px over 5 frames, the active word pops
    y = (1330 if len(lines) == 1 else 1290) + 24 * (1 - ease_out_cubic(since_chunk / 5))
    # the active word "hops" up 12 px and back over 6 frames (no scaling: scaling overlapped neighbours)
    hop = 12 * math.sin(math.pi * since_word / 6) if 0 <= since_word < 6 else 0.0
    for ln in lines:
        full = " ".join(disp[i] for i in ln)
        x = (W - d.textlength(full, font=f)) / 2
        for i in ln:
            t = disp[i]
            is_act = i == active
            d.text((x, y - (hop if is_act else 0)), t, font=f, fill=BLUE if is_act else (255, 255, 255),
                   stroke_width=8, stroke_fill=(0, 0, 0))
            x += d.textlength(t + " ", font=f)
        y += 104


def draw_brand(img: Image.Image):
    d = ImageDraw.Draw(img)
    f = font(34)
    t = "NEUROTECH RU"
    d.text(((W - d.textlength(t, font=f)) / 2, 236), t, font=f, fill=(*BLUE, 200))


# ---------------------------------------------------------------- scenes
def norm(s: str) -> str:
    return re.sub(r"[^\wё]+", "", s.lower().replace("ё", "е"))


def scene_starts(scenes: list[dict], words: list[dict]) -> list[float]:
    idx = [i for i, w in enumerate(words) if norm(w["w"])]  # skip pure punctuation like "—"
    toks = [norm(words[i]["w"]) for i in idx]
    starts, pos = [], 0
    for sc in scenes:
        target = [t for t in (norm(x) for x in sc["start"].split()) if t][:4]
        found = None
        for j in range(pos, len(toks) - len(target) + 1):
            if toks[j:j + len(target)] == target:
                found = j
                break
        if found is None:
            sys.exit(f"scene start not found in narration: {sc['start']!r}")
        starts.append(0.0 if not starts else words[idx[found]]["start"])
        pos = found + 1
    return starts


def scene_image(sc: dict, seed: int) -> Image.Image:
    base = background(seed).convert("RGBA")
    icon = ICONS[sc["icon"]]
    base.alpha_composite(glow_layer(lambda d: icon(d, **sc.get("icon_opts", {}))))
    draw_brand(base)
    return base


# ---------------------------------------------------------------- motion (see brand/MOTION.md)
BG_SCALE = 1.12      # background rendered larger so the camera can drift
TRANSITION = 10      # frames, zoom-through between scenes


def _clamp(t: float) -> float:
    return 0.0 if t < 0 else 1.0 if t > 1 else t


def ease_out_cubic(t: float) -> float:
    t = _clamp(t)
    return 1 - (1 - t) ** 3


def ease_out_back(t: float, s: float = 1.70158) -> float:
    t = _clamp(t)
    return 1 + (s + 1) * (t - 1) ** 3 + s * (t - 1) ** 2


def ease_in_out_sine(t: float) -> float:
    return -(math.cos(math.pi * _clamp(t)) - 1) / 2


def with_alpha(img: Image.Image, a: float) -> Image.Image:
    if a >= 1:
        return img
    out = img.copy()
    out.putalpha(out.getchannel("A").point(lambda v: int(v * a)))
    return out


def zoom(img: Image.Image, z: float) -> Image.Image:
    cw, ch = int(W / z), int(H / z)
    if z >= 1:
        return img.crop(((W - cw) // 2, (H - ch) // 2, (W + cw) // 2, (H + ch) // 2)).resize((W, H), Image.BILINEAR)
    small = img.resize((int(W * z), int(H * z)), Image.BILINEAR)
    out = Image.new(img.mode, (W, H), (*MIDNIGHT, 255) if img.mode == "RGBA" else MIDNIGHT)
    out.paste(small, ((W - small.width) // 2, (H - small.height) // 2))
    return out


def make_vignette() -> Image.Image:
    sw, sh = W // 10, H // 10
    m = Image.new("L", (sw, sh), 0)
    px = m.load()
    for y in range(sh):
        for x in range(sw):
            r = math.hypot((x - sw / 2) / (sw / 2), (y - sh / 2) / (sh / 2))
            px[x, y] = int(140 * _clamp((r - 0.55) / 0.75) ** 1.5)
    m = m.resize((W, H), Image.BILINEAR)
    v = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    v.putalpha(m)
    return v


def make_grain(n: int = 6) -> list[Image.Image]:
    tiles = []
    alpha = Image.new("L", (W, H), 9)
    for _ in range(n):
        g = Image.effect_noise((W // 2, H // 2), 48).resize((W, H), Image.NEAREST)
        tiles.append(Image.merge("RGBA", (g, g, g, alpha)))
    return tiles


def label_sprite(text: str) -> tuple[Image.Image, tuple[int, int]] | None:
    if not text:
        return None
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_label(layer, text, 1.0)
    bbox = layer.getbbox()
    return (layer.crop(bbox), (bbox[0], bbox[1])) if bbox else None


def scene_layers(sc: dict, seed: int) -> dict:
    """Pre-render everything static for a scene: big background, icon sprite, label sprite, pulses."""
    import random
    bg, pts = background_parts(seed)
    big = bg.resize((int(W * BG_SCALE), int(H * BG_SCALE)), Image.BILINEAR).convert("RGBA")
    icon = ICONS[sc["icon"]]
    layer = glow_layer(lambda d: icon(d, **sc.get("icon_opts", {})))
    bbox = layer.getbbox() or (0, 0, W, H)
    rnd = random.Random(seed * 7 + 3)
    # pulses run along grid edges away from the calm centre (where the icon lives)
    edges = [(a, b) for i, a in enumerate(pts) for b in pts[i + 1:]
             if math.dist(a, b) < 260 and (max(a[1], b[1]) < 430 or min(a[1], b[1]) > 1420)]
    rnd.shuffle(edges)
    pulses = [(a, b, rnd.random(), 0.45 + rnd.random() * 0.35) for a, b in edges[:9]]
    # per-scene accent colour: rotate the hue of the blue elements (whites/silver stay neutral)
    shift = sc.get("hue", HUE_CYCLE[seed % len(HUE_CYCLE)])
    sprite = hue_shift(layer.crop(bbox), shift)
    return {"bg": hue_shift(big, shift), "sprite": sprite,
            "accent": hue_shift(Image.new("RGBA", (1, 1), (*BLUE, 255)), shift).getpixel((0, 0))[:3],
            "center": ((bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2),
            "label": label_sprite(sc.get("label", "")), "pulses": pulses}


# hue offsets in PIL units (255 = 360°): blue, violet, cyan, purple, emerald
HUE_CYCLE = [0, 28, -22, 45, -40]


def hue_shift(img: Image.Image, shift: int) -> Image.Image:
    if not shift:
        return img
    alpha = img.getchannel("A")
    h, s, v = img.convert("RGB").convert("HSV").split()
    h = h.point(lambda x: (x + shift) % 256)
    out = Image.merge("HSV", (h, s, v)).convert("RGB").convert("RGBA")
    out.putalpha(alpha)
    return out


def compose(S: dict, t: float, since: float, local: float, icon: bool = True, first: bool = False) -> Image.Image:
    """Background with camera drift + pulses, and the icon with entry/breathing/push-in."""
    dx = 14 * math.sin(2 * math.pi * t / 7)
    dy = 10 * math.sin(2 * math.pi * t / 9 + 1.3)
    bw, bh = S["bg"].size
    bx = (bw - W) // 2 - int(dx * 0.5)
    by = (bh - H) // 2 - int(dy * 0.5)
    fr = S["bg"].crop((bx, by, bx + W, by + H))
    d = ImageDraw.Draw(fr)
    for a, b, phase, speed in S["pulses"]:
        ph = (t * speed + phase) % 1
        x = (a[0] + (b[0] - a[0]) * ph) * BG_SCALE - bx
        y = (a[1] + (b[1] - a[1]) * ph) * BG_SCALE - by
        k = math.sin(math.pi * ph)
        for r, s in ((14, 0.30), (7, 1.0)):  # soft halo + bright core, blended against the dark bg
            c = tuple(int(MIDNIGHT[i] + (S["accent"][i] - MIDNIGHT[i]) * k * s) for i in range(3))
            d.ellipse([x - r, y - r, x + r, y + r], fill=(*c, 255))
    if not icon:
        return fr
    s0 = 0.6 if first else 0.8
    s = (s0 + (1 - s0) * ease_out_back(since / 14, 2.2)) * (1 + 0.08 * local)
    sp = S["sprite"]
    s = min(s, (W - 70) / sp.width)  # wide icons never touch the frame edges
    sp = sp.resize((max(1, int(sp.width * s)), max(1, int(sp.height * s))), Image.BILINEAR)
    if since < 8 and not first:  # the very first frame already shows the icon (Shorts thumbnail/hook)
        sp = with_alpha(sp, since / 8)
    cx = S["center"][0] + dx * 1.2
    cy = S["center"][1] + dy * 1.2 + 9 * math.sin(2 * math.pi * t / 3.2)
    x, y = int(cx - sp.width / 2), int(cy - sp.height / 2)
    if x < 0 or y < 0:  # alpha_composite needs a non-negative destination
        sp = sp.crop((max(0, -x), max(0, -y), sp.width, sp.height))
        x, y = max(0, x), max(0, y)
    fr.alpha_composite(sp, (x, y))
    return fr


def render_cover(spec: dict, out: Path, size=(W, H)):
    img = scene_image({"icon": spec["icon"], "icon_opts": spec.get("icon_opts", {})}, 7)
    d = ImageDraw.Draw(img)
    fs = 150
    while fs > 60 and max(d.textlength(ln.replace("|", ""), font=font(fs)) for ln in spec["lines"]) > W - 120:
        fs -= 6
    f = font(fs)
    y = 1180
    for ln in spec["lines"]:
        parts = ln.split("|")  # "word|accent" marks the accent part after |
        text = "".join(parts)
        x = (W - d.textlength(text, font=f)) / 2
        for k, p in enumerate(parts):
            d.text((x, y), p, font=f, fill=BLUE if k == 1 else SILVER, stroke_width=10, stroke_fill=MIDNIGHT)
            x += d.textlength(p, font=f)
        y += int(fs * 1.15)
    img.convert("RGB").resize(size).save(out)


# ---------------------------------------------------------------- main render
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("episode_id")
    ap.add_argument("--preview", action="store_true", help="save a few PNG frames only")
    ap.add_argument("--tempo", type=float, default=1.0, help="audio speed-up (atempo); word timings are scaled")
    ap.add_argument("--tail", type=float, default=0.6, help="seconds of silence after the last word")
    ap.add_argument("--at", default="", help="with --preview: comma-separated seconds to save frames at")
    args = ap.parse_args()

    ep = EPISODES / args.episode_id
    spec = json.loads((ep / "scenes.json").read_text(encoding="utf-8"))
    wj = json.loads((ep / "words.json").read_text(encoding="utf-8"))
    words = [dict(w, start=w["start"] / args.tempo, end=w["end"] / args.tempo) for w in wj["words"]]
    audio = AUDIO / f"{args.episode_id}.mp3"
    outdir = VIDEOS / args.episode_id
    outdir.mkdir(parents=True, exist_ok=True)

    scenes = spec["scenes"]
    starts = scene_starts(scenes, words)
    total = words[-1]["end"] + args.tail
    ends = starts[1:] + [total]
    print(f"duration {total:.1f}s, {len(scenes)} scenes")
    layers = [scene_layers(sc, i) for i, sc in enumerate(scenes)]
    vignette = make_vignette()  # film grain dropped: it made files ~6x larger (see MOTION.md)
    chunks = chunk_words(words)

    if "cover" in spec:
        render_cover(spec["cover"], outdir / "cover.png")

    nframes = int(math.ceil(total * FPS))
    ff = ffbin("ffmpeg")
    if not args.preview:
        tmp = outdir / "video_noaudio.mp4"
        proc = subprocess.Popen([ff, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                                 "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
                                 "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", str(tmp)],
                                stdin=subprocess.PIPE)
    preview_at = {int(s * FPS) + 20 for s in starts}
    if args.at:
        preview_at = {int(float(x) * FPS) for x in args.at.split(",")}
    brand = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_brand(brand)
    bb = brand.getbbox()
    brand, brand_xy = brand.crop(bb), (bb[0], bb[1])
    for n in range(nframes):
        if args.preview and n not in preview_at:
            continue
        t = n / FPS
        k = max(i for i, s in enumerate(starts) if s <= t)
        local = (t - starts[k]) / max(0.1, ends[k] - starts[k])
        since = (t - starts[k]) * FPS
        fr = compose(layers[k], t, since, local, first=(k == 0))
        if k > 0 and since < TRANSITION:  # zoom-through: old scene pushes out, new settles in
            e = since / TRANSITION
            old = compose(layers[k - 1], t, 99, 1.0)
            empty = compose(layers[k], t, since, local, icon=False)
            out = Image.blend(zoom(old, 1 + 0.12 * ease_in_out_sine(e)), empty, ease_out_cubic(e / 0.6))
            fr = Image.blend(out, zoom(fr, 1.08 - 0.08 * ease_in_out_sine(e)), ease_out_cubic((e - 0.4) / 0.6))
        fr.alpha_composite(vignette)
        fr.alpha_composite(brand, brand_xy)
        lab = layers[k]["label"]
        if lab:  # label slides up 40 px and fades in, 3 frames after the icon starts entering
            p = ease_out_cubic((since - 3) / 10)
            if p > 0:
                fr.alpha_composite(with_alpha(lab[0], p), (lab[1][0], lab[1][1] + int(40 * (1 - p))))
        active = next((i for i, w in enumerate(words) if w["start"] <= t < w["end"] + 0.12), None)
        if active is None:
            past = [i for i, w in enumerate(words) if w["end"] <= t]
            active = past[-1] if past and (t - words[past[-1]]["end"] < 0.35 or past[-1] == len(words) - 1) else None  # hold the last phrase to the end
        if active is not None:
            ch_idx = next(c for c in chunks if active in c)
            draw_caption(fr, words, ch_idx, active,
                         since_word=(t - words[active]["start"]) * FPS,
                         since_chunk=(t - words[ch_idx[0]]["start"]) * FPS)
        rgb = fr.convert("RGB")
        if args.preview:
            if n in preview_at:
                rgb.save(outdir / f"frame_{n:04d}.png")
        else:
            proc.stdin.write(rgb.tobytes())
        if n % 150 == 0:
            print(f"  frame {n}/{nframes}", flush=True)
    if args.preview:
        print("preview frames saved to", outdir)
        return
    proc.stdin.close()
    proc.wait()

    # loudness: two-pass loudnorm to -14 LUFS / -1.5 dBTP
    pre = f"atempo={args.tempo}," if args.tempo != 1.0 else ""
    meas = subprocess.run([ff, "-hide_banner", "-i", str(audio), "-af",
                           pre + "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                          capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    m = json.loads(meas[meas.rfind("{"):meas.rfind("}") + 1])
    ln = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    final = outdir / "final.mp4"
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", str(tmp), "-i", str(audio),
                    "-af", f"{pre}{ln},apad=pad_dur={args.tail},aresample=48000", "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", str(final)],
                   check=True)
    tmp.unlink(missing_ok=True)
    print("rendered", final)


if __name__ == "__main__":
    main()
