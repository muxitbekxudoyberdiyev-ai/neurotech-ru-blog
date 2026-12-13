"""Word-timed captions from ElevenLabs alignment (words.json from src.production.tts).

Rules (docs/LESSONS.md): measure the glyphs that are actually drawn ("--" is drawn as "—"),
balanced 2-line wrap, side margins >= 60 px incl. the stroke, active word highlighted by a
12 px hop (never by scaling), last phrase held to the very last frame.
"""
from __future__ import annotations

import math
import re

from PIL import Image, ImageDraw

from .core import BLUE, W, e_out, ui_font

SIZE = 84
MIN_SIZE = 60
STROKE = 8
MARGIN = 60
MAX_W = W - 2 * MARGIN - 2 * STROKE - 4       # glyph width budget per line
Y_ONE, Y_TWO, LINE_H = 1330, 1290, 104


def display(w: str) -> str:
    return w.replace("--", "—").replace("<<", "«").replace(">>", "»")


def is_punct(w: str) -> bool:
    return not re.sub(r"[\W_]+", "", w)


def chunk_words(words: list[dict], max_words: int = 4, max_chars: int = 22) -> list[list[int]]:
    chunks, cur = [], []
    for i, w in enumerate(words):
        if is_punct(w["w"]) and chunks and not cur:
            chunks[-1].append(i)                    # a lone dash/quote joins the previous chunk
            continue
        cur.append(i)
        text = " ".join(display(words[j]["w"]) for j in cur)
        if len(cur) >= max_words or len(text) >= max_chars or re.search(r"[.,!?:;—…]$", w["w"]):
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    return chunks


def layout(d: ImageDraw.ImageDraw, toks: list[str]):
    """Return (font, lines as index lists) — 1 line if it fits, else the most balanced 2-line split."""
    size = SIZE
    while True:
        f = ui_font(size)
        widths = lambda a, b: d.textlength(" ".join(toks[a:b]), font=f)  # noqa: E731
        if widths(0, len(toks)) <= MAX_W:
            return f, [list(range(len(toks)))]
        best = None
        for i in range(1, len(toks)):
            if is_punct(toks[i]):                   # never start a line with a dash/quote
                continue
            m = max(widths(0, i), widths(i, len(toks)))
            if best is None or m < best[0]:
                best = (m, i)
        if best and best[0] <= MAX_W or size <= MIN_SIZE:
            i = best[1] if best else len(toks)
            return f, [list(range(0, i)), list(range(i, len(toks)))]
        size -= 4


class Captions:
    def __init__(self, words: list[dict], duration: float):
        self.words, self.duration = words, duration
        self.chunks = chunk_words(words) if words else []
        self.min_margin = 9999.0

    def active(self, t: float):
        ws = self.words
        a = next((i for i, w in enumerate(ws) if w["start"] <= t < w["end"] + 0.12), None)
        if a is None:
            past = [i for i, w in enumerate(ws) if w["end"] <= t]
            if past and (t - ws[past[-1]]["end"] < 0.35 or past[-1] == len(ws) - 1):
                a = past[-1]                        # hold the last phrase to the end
        return a

    def draw(self, img: Image.Image, t: float, y_shift: float = 0.0):
        a = self.active(t)
        if a is None:
            return
        ws = self.words
        idxs = next(c for c in self.chunks if a in c)
        if is_punct(ws[a]["w"]) and idxs.index(a) > 0:
            a = idxs[idxs.index(a) - 1]
        toks = [display(ws[i]["w"]) for i in idxs]
        d = ImageDraw.Draw(img)
        f, lines = layout(d, toks)
        since_chunk = (t - ws[idxs[0]]["start"]) * 30
        since_word = (t - ws[a]["start"]) * 30
        y = (Y_ONE if len(lines) == 1 else Y_TWO) + 24 * (1 - e_out(since_chunk / 5)) + y_shift
        hop = 12 * math.sin(math.pi * since_word / 6) if 0 <= since_word < 6 else 0.0
        for ln in lines:
            full = " ".join(toks[j] for j in ln)
            lw = d.textlength(full, font=f)
            x = (W - lw) / 2
            self.min_margin = min(self.min_margin, x - STROKE)
            for j in ln:
                i = idxs[j]
                act = i == a
                d.text((x, y - (hop if act else 0)), toks[j], font=f, fill=BLUE if act else (255, 255, 255),
                       stroke_width=STROKE, stroke_fill=(0, 0, 0))
                x += d.textlength(toks[j] + " ", font=f)
            y += LINE_H
