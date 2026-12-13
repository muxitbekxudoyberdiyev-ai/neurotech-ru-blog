"""Text-to-speech via ElevenLabs with character timestamps.

Usage:
    python -m src.production.tts <episode_id> [--voice VOICE_ID] [--speed 1.05] [--stability 0.5] [--style 0.15]

Reads the "Полный текст для озвучки" section of storage/episodes/<id>/script.md,
writes storage/audio/<id>.mp3 (raw TTS) and storage/episodes/<id>/words.json
(word-level timings derived from the character alignment).
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EPISODES = ROOT / "storage" / "episodes"
AUDIO = ROOT / "storage" / "audio"
DEFAULT_VOICE = "hU3rD0Yk7DoiYULTX1pD"  # Dmitry (native Russian, library voice; needs a paid plan) — see brand/VOICE.md
DEFAULT_MODEL = "eleven_multilingual_v2"


def load_env() -> dict[str, str]:
    env = {}
    path = ROOT / ".env"
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip()
    env.update({k: v for k, v in os.environ.items() if k.startswith("ELEVENLABS_")})
    return env


def narration_text(episode_id: str) -> str:
    script = (EPISODES / episode_id / "script.md").read_text(encoding="utf-8")
    m = re.search(r"^## Полный текст для озвучки\s*\n(.*?)(?=^#|^\*\*|\Z)", script, re.S | re.M)
    if not m:
        sys.exit("script.md has no '## Полный текст для озвучки' section")
    text = re.sub(r"\[S\d+\]", "", m.group(1))
    return re.sub(r"\s+", " ", text).strip()


def synthesize(text: str, key: str, voice: str, model: str, speed: float,
               stability: float = 0.5, style: float = 0.15) -> dict:
    body = json.dumps({
        "text": text,
        "model_id": model,
        "language_code": "ru",
        "voice_settings": {"stability": stability, "similarity_boost": 0.75, "style": style,
                           "use_speaker_boost": True, "speed": speed},
    }).encode()
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice}/with-timestamps"
        "?output_format=mp3_44100_128",
        data=body, headers={"xi-api-key": key, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"ElevenLabs error {e.code}: {e.read()[:300].decode('utf-8', 'replace')}")


def words_from_alignment(al: dict) -> list[dict]:
    chars, starts, ends = (al["characters"], al["character_start_times_seconds"],
                           al["character_end_times_seconds"])
    words, cur, t0, t1 = [], "", None, None
    for ch, s, e in zip(chars, starts, ends):
        if ch.isspace():
            if cur:
                words.append({"w": cur, "start": round(t0, 3), "end": round(t1, 3)})
            cur, t0 = "", None
            continue
        if t0 is None:
            t0 = s
        cur += ch
        t1 = e
    if cur:
        words.append({"w": cur, "start": round(t0, 3), "end": round(t1, 3)})
    return words


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("episode_id")
    ap.add_argument("--voice")
    ap.add_argument("--speed", type=float, default=1.1)
    ap.add_argument("--stability", type=float, default=0.5)
    ap.add_argument("--style", type=float, default=0.15)
    args = ap.parse_args()

    env = load_env()
    key = env.get("ELEVENLABS_API_KEY")
    if not key:
        sys.exit("ELEVENLABS_API_KEY is empty in .env")
    voice = args.voice or env.get("ELEVENLABS_VOICE_ID") or DEFAULT_VOICE
    model = env.get("ELEVENLABS_MODEL_ID") or DEFAULT_MODEL

    text = narration_text(args.episode_id)
    print(f"{len(text.split())} words, {len(text)} chars -> voice {voice}, speed {args.speed}")
    res = synthesize(text, key, voice, model, args.speed, args.stability, args.style)

    AUDIO.mkdir(parents=True, exist_ok=True)
    mp3 = AUDIO / f"{args.episode_id}.mp3"
    mp3.write_bytes(base64.b64decode(res["audio_base64"]))
    words = words_from_alignment(res.get("normalized_alignment") or res["alignment"])
    out = EPISODES / args.episode_id / "words.json"
    out.write_text(json.dumps({"voice": voice, "model": model, "speed": args.speed,
                               "stability": args.stability, "style": args.style,
                               "text": text, "words": words}, ensure_ascii=False, indent=1),
                   encoding="utf-8")
    print(f"audio: {mp3}  duration~{words[-1]['end']:.1f}s  words: {len(words)}")


if __name__ == "__main__":
    main()
