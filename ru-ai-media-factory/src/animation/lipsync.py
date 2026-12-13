"""Talking mouth for the robot host: a per-frame "mouth open" value from the narration.

Driven by the narration loudness (RMS per video frame, normalised by the 95th percentile, smoothed with a
fast attack and a slower release) and gated by words.json: outside a word (+-small margins) the target is
0, so the mouth closes smoothly in pauses and at phrase ends. Style "night" = heavier smoothing (the
series clue: the operator moves without jitter).
"""
from __future__ import annotations

import array
import math
import subprocess
from pathlib import Path

from .core import FPS, ffbin

SR = 8000                     # decode rate: plenty for an amplitude envelope, tiny memory


def rms_per_frame(path: Path, offset: float, n_frames: int) -> list[float]:
    raw = subprocess.run([ffbin("ffmpeg"), "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR),
                          "-f", "s16le", "-"], capture_output=True, check=True).stdout
    pcm = array.array("h")
    pcm.frombytes(raw[: len(raw) // 2 * 2])
    hop = SR / FPS
    out = []
    for n in range(n_frames):
        a = int((n / FPS - offset) * SR)
        b = int(a + hop)
        if b <= 0 or a >= len(pcm):
            out.append(0.0)
            continue
        seg = pcm[max(0, a):min(len(pcm), b)]
        out.append(math.sqrt(sum(v * v for v in seg) / max(1, len(seg))) / 32768.0)
    return out


def mouth_track(narration: Path | None, words: list[dict], duration: float, offset: float = 0.0,
                style: str = "day") -> list[float]:
    """Mouth openness 0..1 for every video frame."""
    n = int(math.ceil(duration * FPS)) + 2
    if narration is None or not Path(narration).exists():
        rms = [0.6] * n                      # no audio (preview with estimated words): open on words only
    else:
        rms = rms_per_frame(Path(narration), offset, n)
    voiced = sorted(v for v in rms if v > 1e-4)
    ref = voiced[int(0.95 * (len(voiced) - 1))] if voiced else 1.0
    attack, release = (0.55, 0.30) if style != "night" else (0.30, 0.15)
    wi, out, cur = 0, [], 0.0
    for i in range(n):
        t = i / FPS
        while wi < len(words) and words[wi]["end"] + 0.06 < t:
            wi += 1
        in_word = wi < len(words) and words[wi]["start"] - 0.03 <= t
        target = min(1.0, (rms[i] / ref) ** 0.6) if in_word else 0.0
        if target < 0.08:
            target = 0.0
        k = attack if target > cur else release
        cur += (target - cur) * k
        out.append(cur if cur > 0.02 else 0.0)
    return out


__all__ = ["mouth_track"]
