"""Word-timed captions from ElevenLabs alignment (words.json from src.production.tts).

Rules (docs/LESSONS.md): measure the glyphs that are actually drawn ("--" is drawn as "—"),
balanced 2-line wrap, side margins >= 60 px incl. the stroke, active word highlighted by a
12 px hop plus a capped scale pop (grows into <= 35 % of the
neighbouring spaces, never over the next word), phrase pops in from 90 %, last phrase held to the very last frame.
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
    return merge_singles(words, chunks)


def merge_singles(words: list[dict], chunks: list[list[int]], max_words: int = 5, max_chars: int = 48):
    """Standard §4: 2-5 words per phrase. A one-word phrase ("систему,", "Правда,") joins the previous
    phrase if that one does not end a sentence, else the next one; layout() wraps/shrinks it to fit."""
    def n(c):
        return sum(1 for i in c if not is_punct(words[i]["w"]))

    def chars(c):
        return len(" ".join(display(words[i]["w"]) for i in c))

    out = [list(c) for c in chunks]
    i = 0
    while i < len(out):
        c = out[i]
        if n(c) == 1 and len(out) > 1:
            prev = out[i - 1] if i > 0 else None
            nxt = out[i + 1] if i + 1 < len(out) else None
            if prev and not re.search(r"[.!?…]$", words[prev[-1]]["w"]) and n(prev) + 1 <= max_words \
                    and chars(prev + c) <= max_chars:
                prev.extend(c)
                del out[i]
                continue
            if nxt and not re.search(r"[.!?…]$", words[c[-1]]["w"]) and n(nxt) + 1 <= max_words \
                    and chars(c + nxt) <= max_chars:
                out[i + 1] = c + nxt
                del out[i]
                continue
        i += 1
    return out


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
        """Last word with start <= t (LESSONS: next() over end + 0.12 let the previous word overlap the
        start of the new one); in a pause the phrase stays up 0.35 s, the last phrase to the end."""
        ws = self.words
        a = None
        for i, w in enumerate(ws):
            if w["start"] <= t:
                a = i
            else:
                break
        if a is None:
            return None
        if t < ws[a]["end"] + 0.35 or a == len(ws) - 1:
            return a
        return None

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
        # phrase pop-in: 90 % -> 100 % over 4 frames, never above 100 % (margins are measured at 100 %)
        ph = 0.9 + 0.1 * e_out(since_chunk / 4) if since_chunk >= 0 else 1.0
        fs = ui_font(max(8, round(f.size * ph))) if ph < 0.999 else f
        asc = fs.getmetrics()[0]
        y = (Y_ONE if len(lines) == 1 else Y_TWO) + 24 * (1 - e_out(since_chunk / 5)) + y_shift
        y += (1 - ph) * f.size * 0.5
        pk = math.sin(math.pi * since_word / 6) if 0 <= since_word < 6 else 0.0
        hop = 12 * pk
        space = d.textlength(" ", font=fs)
        for ln in lines:
            full = " ".join(toks[j] for j in ln)
            lw = d.textlength(full, font=fs)
            x = (W - lw) / 2
            self.min_margin = min(self.min_margin, x - STROKE)
            for j in ln:
                i = idxs[j]
                act = i == a
                ww = d.textlength(toks[j], font=fs)
                if act and pk > 0.01:
                    # active-word pop: the scale is capped so the word grows into at most 35 % of the
                    # space on each side (LESSONS: a free scale overlapped the neighbours)
                    cap = min(0.10, 2 * 0.35 * space / max(1.0, ww))
                    fa = ui_font(max(8, round(fs.size * (1 + cap * pk))))
                    d.text((x + ww / 2, y + asc - hop), toks[j], font=fa, fill=BLUE, anchor="ms",
                           stroke_width=STROKE, stroke_fill=(0, 0, 0))
                else:
                    d.text((x, y + asc - (hop if act else 0)), toks[j], font=fs, fill=BLUE if act else (255, 255, 255),
                           anchor="ls", stroke_width=STROKE, stroke_fill=(0, 0, 0))
                x += ww + space
            y += LINE_H * ph
