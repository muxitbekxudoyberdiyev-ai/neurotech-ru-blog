"""Audio mix: narration + SFX events + room tone (+ optional ducked music), two-pass loudnorm
to -14 LUFS / -1.5 dBTP (editorial standard §4: TP <= -1). Output: 48 kHz stereo WAV.

Built-in procedural SFX (no licence questions, generated with FFmpeg lavfi and cached):
  blip (screen content change), tick (count-up), pop (panel appears), whoosh (zoom into screen),
  servo (small motor whirr), swish (short scene-change swish on cuts).
Music bed: high-pass 90 Hz, -3 dB at 180 Hz, -4 dB at 2.5 kHz (voice room), fade-in 0.25 s, fade-out at the end.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from .core import CACHE, ROOT, ffbin

BUILTIN = {
    "blip": "sine=f=1320:d=0.07,afade=t=out:st=0.03:d=0.04[a];sine=f=1760:d=0.06,adelay=60,afade=t=out:st=0.08:d=0.04[b];"
            "[a][b]amix=2:normalize=0,volume=0.5",
    "tick": "sine=f=2600:d=0.018,afade=t=out:st=0.004:d=0.014,volume=0.35",
    "pop": "sine=f=520:d=0.12,afade=t=in:d=0.01,afade=t=out:st=0.03:d=0.09,vibrato=f=18:d=0.4,volume=0.6",
    "whoosh": "anoisesrc=d=0.55:c=pink:a=0.5,bandpass=f=1400:w=1800,afade=t=in:d=0.35:curve=exp,"
              "afade=t=out:st=0.38:d=0.17,volume=0.7",
    "heartbeat": "sine=f=62:d=0.12,afade=t=out:st=0.03:d=0.09,volume=1.4[a];sine=f=55:d=0.12,adelay=230,afade=t=out:st=0.26:d=0.09,"
                 "volume=1.1[b];[a][b]amix=2:normalize=0",
    "click": "anoisesrc=d=0.025:c=white:a=0.6,highpass=f=2500,afade=t=out:st=0.004:d=0.02,volume=0.6",
    "shutter": "anoisesrc=d=0.05:c=white:a=0.7,bandpass=f=3000:w=2500,afade=t=out:st=0.01:d=0.04[a];"
               "anoisesrc=d=0.06:c=white:a=0.6,bandpass=f=1800:w=1500,adelay=70,afade=t=out:st=0.08:d=0.05[b];"
               "[a][b]amix=2:normalize=0",
    "ding": "sine=f=1568:d=0.9,afade=t=in:d=0.005,afade=t=out:st=0.02:d=0.88:curve=exp,volume=0.4",
    "beep_q": "sine=f=700:d=0.12,afade=t=out:st=0.08:d=0.04[a];sine=f=1050:d=0.14,adelay=120,afade=t=out:st=0.2:d=0.06[b];"
              "[a][b]amix=2:normalize=0,volume=0.45",
    "boop": "sine=f=440:d=0.16,afade=t=in:d=0.01,afade=t=out:st=0.06:d=0.1,volume=0.5",
    "flip": "anoisesrc=d=0.22:c=pink:a=0.6,bandpass=f=2200:w=2600,afade=t=in:d=0.03,afade=t=out:st=0.06:d=0.16,volume=0.7",
    "crickets": "sine=f=4300:d=0.9,tremolo=f=28:d=1,tremolo=f=3.5:d=0.9,afade=t=in:d=0.1,afade=t=out:st=0.7:d=0.2,volume=0.12",
    "hit": "sine=f=58:d=0.7,afade=t=in:d=0.005,afade=t=out:st=0.05:d=0.65:curve=exp,volume=1.6",
    "morph": "sine=f=600:d=0.3,vibrato=f=12:d=0.3,afade=t=in:d=0.02,afade=t=out:st=0.12:d=0.18,asetrate=48000*1.3,"
             "aresample=48000,volume=0.35",
    "plop": "sine=f=300:d=0.14,vibrato=f=25:d=0.8,afade=t=in:d=0.005,afade=t=out:st=0.03:d=0.11,volume=0.7",
    "swish": "anoisesrc=d=0.3:c=pink:a=0.5,bandpass=f=2200:w=2600,afade=t=in:d=0.12:curve=exp,"
             "afade=t=out:st=0.14:d=0.16,volume=0.6",
    "servo": "sine=f=180:d=0.35,vibrato=f=40:d=0.6,highpass=f=120,afade=t=in:d=0.04,afade=t=out:st=0.22:d=0.13,volume=0.35",
}


def builtin_sfx(name: str) -> Path:
    CACHE.mkdir(parents=True, exist_ok=True)
    p = CACHE / f"sfx_{name}_v1.wav"
    if not p.exists():
        graph = BUILTIN[name]
        if "[a]" in graph:
            cmd = [ffbin("ffmpeg"), "-y", "-loglevel", "error", "-filter_complex", graph + ",aresample=48000[o]",
                   "-map", "[o]", "-ac", "2", str(p)]
        else:
            cmd = [ffbin("ffmpeg"), "-y", "-loglevel", "error", "-f", "lavfi", "-i", graph, "-ar", "48000", "-ac", "2", str(p)]
        subprocess.run(cmd, check=True)
    return p


def resolve_sfx(name: str, library: dict[str, str]) -> Path | None:
    if name in library:
        p = Path(library[name])
        return p if p.is_absolute() else ROOT / p
    if name in BUILTIN:
        return builtin_sfx(name)
    p = Path(name)
    p = p if p.is_absolute() else ROOT / p
    return p if p.exists() else None


def mix(out: Path, duration: float, narration: Path | None, sfx: list[tuple[float, Path, float]],
        room_tone: str | Path | None = "auto", room_gain_db: float = -30.0, narration_offset: float = 0.0,
        music: Path | None = None, music_gain_db: float = -20.0, music_fade_out: float = 1.2) -> dict:
    """sfx = [(time_s, path, gain_db)]. Returns measured loudness of the result."""
    ff = ffbin("ffmpeg")
    inputs: list[str] = []
    chains: list[str] = []
    labels: list[str] = []
    n = 0
    if narration is not None:
        inputs += ["-i", str(narration)]
        ms = int(narration_offset * 1000)
        chains.append(f"[{n}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={ms}|{ms},apad[nar]")
        n += 1
    if room_tone == "auto":
        chains.append(f"anoisesrc=d={duration + 1:.2f}:c=brown:a=0.5,lowpass=f=420,highpass=f=40,"
                      f"aresample=48000,aformat=channel_layouts=stereo,volume={room_gain_db}dB[room]")
        labels.append("[room]")
    elif room_tone:
        inputs += ["-stream_loop", "-1", "-i", str(room_tone)]
        chains.append(f"[{n}:a]aresample=48000,aformat=channel_layouts=stereo,volume={room_gain_db}dB[room]")
        labels.append("[room]")
        n += 1
    for i, (t, p, g) in enumerate(sfx):
        inputs += ["-i", str(p)]
        ms = max(0, int(t * 1000))
        chains.append(f"[{n}:a]aresample=48000,aformat=channel_layouts=stereo,volume={g}dB,adelay={ms}|{ms}[s{i}]")
        labels.append(f"[s{i}]")
        n += 1
    if music is not None:
        inputs += ["-stream_loop", "-1", "-i", str(music)]
        # bed EQ: no sub rumble, a dip in the voice presence band; short fade-in, fade-out at the end
        fo = max(0.0, duration - music_fade_out)
        chains.append(f"[{n}:a]aresample=48000,aformat=channel_layouts=stereo,highpass=f=90,"
                      f"equalizer=f=180:t=q:w=1:g=-3,equalizer=f=2500:t=q:w=1.2:g=-4,volume={music_gain_db}dB,"
                      f"afade=t=in:d=0.25,afade=t=out:st={fo:.3f}:d={music_fade_out:.3f}[mus]")
        n += 1
        if narration is not None:
            chains.append("[nar]asplit=2[nar][key]")
            chains.append("[mus][key]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=300:makeup=1[musd]")
            labels.append("[musd]")
        else:
            labels.append("[mus]")
    if narration is not None:
        labels.insert(0, "[nar]")
    if not labels:
        chains.append(f"anullsrc=r=48000:cl=stereo:d={duration:.3f}[sil]")
        labels.append("[sil]")
    graph = ";".join(chains) + ";" + "".join(labels) + \
        f"amix=inputs={len(labels)}:normalize=0:duration=longest,atrim=0:{duration:.3f},asetpts=N/SR/TB[mix]"
    tmp = out.with_suffix(".pre.wav")
    subprocess.run([ff, "-y", "-loglevel", "error", *inputs, "-filter_complex", graph, "-map", "[mix]",
                    "-ar", "48000", "-ac", "2", str(tmp)], check=True)
    # two-pass loudnorm -> -14 LUFS, TP -1.5
    meas = subprocess.run([ff, "-hide_banner", "-i", str(tmp), "-af",
                           "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                          capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    m = json.loads(meas[meas.rfind("{"):meas.rfind("}") + 1])
    ln = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", str(tmp), "-af", f"{ln},aresample=48000",
                    "-ar", "48000", "-ac", "2", str(out)], check=True)
    tmp.unlink(missing_ok=True)
    return measure(out)


def measure(path: Path) -> dict:
    r = subprocess.run([ffbin("ffmpeg"), "-hide_banner", "-i", str(path), "-af",
                        "loudnorm=I=-14:TP=-1.5:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    m = json.loads(r[r.rfind("{"):r.rfind("}") + 1])
    return {"lufs": float(m["input_i"]), "true_peak": float(m["input_tp"])}
