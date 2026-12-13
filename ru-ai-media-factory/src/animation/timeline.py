"""Shot list (storage/episodes/<id>/shots.json) -> resolved episode timeline.

Format: brand/ANIMATION.md §10. Times inside a shot are seconds from the shot start, or a word
anchor "@слово" (start of that word in words.json, first occurrence at/after the shot start),
"@слово#2" (2nd such occurrence), "@слово+0.2" (offset in seconds).
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from .core import ROOT
from .rig import ACTIONS, GESTURES, POSES, RobotTrack
from .screen import EYE_MODES, ICONS

PANEL_DX = 330          # panel centre offset from the robot spot (world units)
PANEL_DY = -600
PANEL_SIZE = (360, 270)
PANEL_EDGE = 215        # min distance robot centre -> inner panel edge (face-screen is 240 wide + bezel/head turn)


def panel_dx(size) -> float:
    """Panel centre offset from the robot: wide panels move out so they never cover the face-screen."""
    return max(PANEL_DX, PANEL_EDGE + float(size[0]) / 2)
VIEWS = ("set", "fullscreen")
TRANSITIONS = ("cut", "screen_zoom", "fade")
TZ = 0.5                # seconds of the zoom-into-screen transition


def norm(s: str) -> str:
    return re.sub(r"[^\wё]+", "", s.lower().replace("ё", "е"))


@dataclass
class Shot:
    index: int
    start: float
    end: float
    set: str
    view: str
    transition: str
    camera: object
    captions: bool
    raw: dict
    tz: float = TZ


@dataclass
class Episode:
    id: str
    dir: Path
    duration: float
    words: list[dict]
    shots: list[Shot]
    robot: RobotTrack
    face: list[tuple[float, dict]]
    panel: list[tuple[float, dict | None, str]]
    sfx: list[tuple[float, str, float]]
    audio: dict
    overlays: dict
    captions: bool
    warnings: list[str] = field(default_factory=list)
    robot_opts: dict = field(default_factory=dict)     # shots.json "robot" block (style, seed, mouth, ...)

    def shot_at(self, t: float) -> Shot:
        cur = self.shots[0]
        for s in self.shots:
            if s.start <= t:
                cur = s
        return cur

    def face_at(self, t: float):
        idx = 0
        for i, f in enumerate(self.face):
            if f[0] <= t:
                idx = i
        cur = self.face[idx]
        prev = self.face[idx - 1] if idx > 0 else None
        return (cur[1], cur[0]), ((prev[1], prev[0]) if prev else None)

    def panel_at(self, t: float):
        """((item, t0), prev, side, appear 0..1) or None. Panel hides with a 0.25 s shrink."""
        cur = prev = None
        for p in self.panel:
            if p[0] <= t:
                prev, cur = cur, p
        if cur is None:
            return None
        if cur[1] is None:                              # hidden
            if prev is None or prev[1] is None or t - cur[0] > 0.25:
                return None
            return (prev[1], prev[0]), None, prev[2], 1 - (t - cur[0]) / 0.25
        first = prev is None or prev[1] is None
        appear = min(1.0, (t - cur[0]) / 0.35) if first else 1.0
        p_item = (prev[1], prev[0]) if prev is not None and prev[1] is not None else None
        return (cur[1], cur[0]), p_item, cur[2], appear


def load_words(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))["words"]


def _word_time(spec: str, words: list[dict], after: float) -> float:
    # word may contain hyphens ("@ИИ-агенты"); an offset is a sign followed by digits ("@слово-0.2")
    m = re.fullmatch(r"@([^#+]+?)(?:#(\d+))?([+\-]\d+(?:\.\d+)?)?", spec.strip())
    if not m:
        raise ValueError(f"bad word anchor {spec!r}")
    target, nth, off = norm(m.group(1)), int(m.group(2) or 1), float(m.group(3) or 0)
    seen = 0
    for w in words:
        if w["start"] + 1e-6 >= after and norm(w["w"]) == target:
            seen += 1
            if seen == nth:
                return w["start"] + off
    raise ValueError(f"word anchor {spec!r} not found after {after:.2f}s in words.json")


def resolve(spec, shot_start: float, words: list[dict]) -> float:
    if isinstance(spec, (int, float)):
        return shot_start + float(spec)
    return _word_time(spec, words, shot_start - 0.05)


def load(ep_dir: Path, estimate_words: bool = False) -> Episode:
    ep_dir = Path(ep_dir)
    spec = json.loads((ep_dir / "shots.json").read_text(encoding="utf-8"))
    audio = dict(spec.get("audio", {}))
    words = load_words(ep_dir / audio.get("words", "words.json"))
    warnings: list[str] = []
    if not words and estimate_words:
        words = estimated_words(ep_dir, spec)
        warnings.append("words.json missing: ESTIMATED word timings (2.25 words/s) — preview only, not for release")
    off = float(audio.get("narration_offset", 0.0))
    words = [dict(w, start=w["start"] + off, end=w["end"] + off) for w in words]
    duration = spec.get("duration") or ((words[-1]["end"] + spec.get("tail", 0.8)) if words else None)
    if not duration:
        raise ValueError("no duration: give \"duration\" or words.json")
    rs = spec.get("robot", {})
    robot = RobotTrack(seed=rs.get("seed", 7), style=rs.get("style", "day"))
    if rs.get("start_pose"):
        robot.pose(0.0, rs["start_pose"], 0.01)
    if rs.get("start_expr"):
        robot.exprs = [(0.0, rs["start_expr"])]
    face: list[tuple[float, dict]] = [(0.0, {"type": "eyes"})]
    panel: list[tuple[float, dict | None, str]] = []
    sfx: list[tuple[float, str, float]] = []
    auto = audio.get("auto_sfx", True)

    # shot starts
    raw_shots = spec["shots"]
    starts: list[float] = []
    for i, s in enumerate(raw_shots):
        st = s.get("start", 0)
        if i == 0:
            starts.append(0.0)
        elif isinstance(st, (int, float)):
            starts.append(float(st))
        else:
            starts.append(_word_time(st, words, starts[-1] + 0.01))
        if i and starts[-1] <= starts[-2]:
            raise ValueError(f"shot {i} starts before shot {i - 1}")
    ends = starts[1:] + [duration]
    shots: list[Shot] = []
    for i, s in enumerate(raw_shots):
        view = s.get("view", "set")
        tr = s.get("transition", "cut")
        if view not in VIEWS or tr not in TRANSITIONS:
            raise ValueError(f"shot {i}: view must be {VIEWS}, transition {TRANSITIONS}")
        shots.append(Shot(i, starts[i], ends[i], s.get("set", shots[-1].set if shots else "studio"), view, tr,
                          s.get("camera", "medium"), s.get("captions", True), s))
        if ends[i] - starts[i] < 0.8:
            warnings.append(f"shot {i} is only {ends[i] - starts[i]:.2f}s long")
        if tr == "screen_zoom" and auto:
            sfx.append((starts[i] - 0.25, "whoosh", -10))
        elif i and auto and s.get("whoosh", True):          # softer swish on every cut/fade (scene change)
            sfx.append((starts[i] - 0.06, "swish", -15))
        shots[-1].tz = float(s.get("tz", TZ))

    for sh in shots:
        s, t0 = sh.raw, sh.start
        if isinstance(sh.camera, dict):
            sh.camera = dict(sh.camera)
            for key in ("punch", "hits", "moves"):         # camera accents and reframes accept "@word" anchors
                if sh.camera.get(key):
                    sh.camera[key] = [dict(p, at=resolve(p.get("at", 0), t0, words)) for p in sh.camera[key]]
        for a in s.get("robot", []):
            t = resolve(a.get("at", 0), t0, words)
            if "do" in a:
                if a["do"] not in ACTIONS:
                    raise ValueError(f"unknown action {a['do']!r}; known: {sorted(ACTIONS)}")
                robot.action(t, a["do"], a.get("hold"), a.get("dur", 0.45))
                if auto and ACTIONS[a["do"]][0]:
                    sfx.append((t, "servo", -14))
            if "pose" in a:
                if a["pose"] not in POSES:
                    raise ValueError(f"unknown pose {a['pose']!r}; known: {sorted(POSES)}")
                robot.pose(t, a["pose"], a.get("dur", 0.45), a.get("ease"))
                if a.get("hold") is not None:
                    robot.pose(t + a["hold"], "neutral", 0.5)
                if auto:
                    sfx.append((t, "servo", -14))
            if "gesture" in a:
                if a["gesture"] not in GESTURES:
                    raise ValueError(f"unknown gesture {a['gesture']!r}; known: {GESTURES}")
                robot.gesture(t, a["gesture"], a.get("dur", 1.0), a.get("amp", 1.0))
            if "expr" in a:
                if a["expr"] not in EYE_MODES:
                    raise ValueError(f"unknown expression {a['expr']!r}; known: {EYE_MODES}")
                robot.expr(t, a["expr"])
            if "look" in a:
                lx, ly = a["look"]
                robot.pose(t, {"look_x": lx, "look_y": ly, "head_turn": lx * 0.4}, a.get("dur", 0.25), "inout")
            if "move" in a:
                robot.pose(t, {"dx": float(a["move"])}, a.get("dur", 1.0), "inout")
        for f in s.get("face", []):
            t = resolve(f.get("at", 0), t0, words)
            item = {"type": "eyes"} if f["show"] == "eyes" else json.loads(json.dumps(f["show"]))
            _check_item(item)
            _anchor_item(item, t, words, t0)
            face.append((t, item))
            if item["type"] == "eyes" and "expr" in item:
                robot.expr(t, item["expr"])
            if auto and item["type"] != "eyes" and not item.get("quiet"):     # "quiet": true = no auto blip
                sfx.append((t, "blip", -12))
                _ticks(sfx, t, item)
        for p in s.get("panel", []):
            t = resolve(p.get("at", 0), t0, words)
            if p.get("hide"):
                panel.append((t, None, "right"))
                continue
            item = json.loads(json.dumps(p["show"]))
            if "size" in p:
                item["panel_size"] = p["size"]
            _check_item(item)
            _anchor_item(item, t, words, t0)
            if item["type"] == "eyes":
                raise ValueError("panel cannot show eyes")
            panel.append((t, item, p.get("side", "right")))
            if auto and not item.get("quiet"):
                sfx.append((t, "pop", -10))
                _ticks(sfx, t, item)
        shown = [p for p in panel if sh.start <= p[0] < sh.end]
        if shown and shown[-1][1] is not None and not s.get("keep_panel", False):
            panel.append((max(shown[-1][0] + 0.3, sh.end - 0.25), None, "right"))   # panels end with their shot
        for x in s.get("sfx", []):
            sfx.append((resolve(x.get("at", 0), t0, words), x["name"], float(x.get("gain_db", -8))))
    overlays = json.loads(json.dumps(spec.get("overlays", {})))
    ec = overlays.get("endcard")
    if ec:
        if "from_end" in ec:
            ec["at"] = duration - float(ec["from_end"])
        elif isinstance(ec.get("at"), str):
            ec["at"] = _word_time(ec["at"], words, 0.0)
    face.sort(key=lambda f: f[0])
    panel.sort(key=lambda p: p[0])
    if auto:                                                # a click on every visible turn of a `blocks` piece
        for track in (face, panel):
            for i, (t0, item, *_rest) in enumerate(track):
                if item is None:
                    continue
                t_end = track[i + 1][0] if i + 1 < len(track) else duration
                _turn_clicks(sfx, item, t0, t_end, settled=t0 <= 0.0)
    robot.finalize(duration)
    return Episode(spec.get("id", ep_dir.name), ep_dir, float(duration), words, shots, robot, face, panel,
                   sorted(sfx), audio, overlays, spec.get("captions", True), warnings, dict(rs))


# keys that accept "@word" anchors (resolved to seconds from the item start); the icon params
# freeze_at/counter_dur (blocks), press_at/flicker_at (pin), turn_at (key), unlock_at (lock), hit_at (shield)
TIME_KEYS = ("at", "move_at", "fade_at", "raise_at", "freeze_at", "counter_dur", "press_at", "flicker_at",
             "turn_at", "unlock_at", "hit_at", "dur")      # "dur" as "@word" = lands on that word (dial, number)


def _anchor_item(obj, t_item: float, words: list[dict], search_from: float):
    """Replace "@word" times inside an item (group children, params) by seconds from the item start.
    Words are searched from the shot start; times before the item start clamp to 0."""
    if isinstance(obj, dict):
        for k, v in list(obj.items()):
            if k in TIME_KEYS and isinstance(v, str):
                obj[k] = max(0.0, round(_word_time(v, words, search_from - 0.05) - t_item, 3))
            else:
                _anchor_item(v, t_item, words, search_from)
    elif isinstance(obj, list):
        for v in obj:
            _anchor_item(v, t_item, words, search_from)


def _turn_clicks(sfx, item: dict, t0: float, t_end: float, settled: bool = False, child_at: float = 0.0):
    """Clicks synced to the quarter turns of the `blocks` pictogram (same formula as screen._turns:
    n(tl) = (tl + accel*tl^2/2) / rotate_every). Content shown from 0.0 s is drawn settled (+10 s).
    Fast turns (< 0.11 s apart) get a lighter "tick". Params "clicks": false switches it off."""
    if item.get("type") == "group":
        for ch in item.get("items", []):
            _turn_clicks(sfx, ch["show"], t0, t_end, settled, child_at + float(ch.get("at", 0) or 0))
        return
    if item.get("type") != "icon" or item.get("name") != "blocks":
        return
    p = item.get("params", {})
    if p.get("clicks", True) is False:
        return
    every, acc = max(0.02, float(p.get("rotate_every", 0.55))), float(p.get("accel", 0.0))
    freeze = p.get("freeze_at")
    off = 10.0 if settled else 0.0
    t_start = t0 + child_at

    def tl_of(k):                                       # time at which turn k starts
        return k * every if acc == 0 else (-1 + (1 + 2 * acc * k * every) ** 0.5) / acc
    n0 = (off + 0.5 * acc * off * off) / every
    k = int(n0) + 1
    while True:
        tl = tl_of(k)
        t = t_start + tl - off
        if t >= t_end - 0.02 or (freeze is not None and tl > float(freeze) + 1e-6):
            break
        period = every / (1 + acc * tl)
        sfx.append((round(t, 3), "click" if period >= 0.11 else "tick", -14 if period >= 0.11 else -16))
        k += 1


def _ticks(sfx, t: float, item: dict):
    if item["type"] == "group":
        for ch in item["items"]:
            _ticks(sfx, t + float(ch.get("at", 0) if not isinstance(ch.get("at", 0), str) else 0), ch["show"])
        return
    if item["type"] == "timer":
        k = 0.0
        while k < item.get("dur", 1.2):
            sfx.append((t + k, "tick", -20))
            k += 0.1
        return
    if item["type"] in ("number", "year"):
        dur = item.get("dur", 0.9 if item["type"] == "year" else 1.2)
        k = 0.0
        while k < dur * 0.75:
            sfx.append((t + k, "tick", -20))
            k += 0.075


ITEM_TYPES = ("eyes", "number", "year", "text", "icon", "progress", "group", "grid", "cells", "timer")


def _check_item(item: dict, in_group: bool = False):
    typ = item.get("type")
    if typ not in ITEM_TYPES and not (in_group and typ == "dash"):
        raise ValueError(f"unknown screen item type {typ!r}; known: {ITEM_TYPES}")
    if typ == "icon" and item.get("name") not in ICONS:
        raise ValueError(f"unknown pictogram {item.get('name')!r}; known: {sorted(ICONS)}")
    if typ == "grid":
        bad = [n for n in item["icons"] if n not in ICONS]
        if bad:
            raise ValueError(f"unknown pictograms in grid: {bad}")
    if typ == "group":
        for ch in item["items"]:
            _check_item(ch["show"], True)
    if typ == "eyes" and item.get("expr", "neutral") not in EYE_MODES:
        raise ValueError(f"unknown expression {item.get('expr')!r}")


def audio_path(ep: Episode, key: str) -> Path | None:
    v = ep.audio.get(key)
    if not v or v == "auto":
        return None
    p = Path(v)
    return p if p.is_absolute() else ROOT / p


def estimated_words(ep_dir: Path, spec: dict) -> list[dict]:
    """Rough word timings from the narration text (2.25 words/s) for previews before TTS exists."""
    text = spec.get("narration_text")
    if not text:
        sm = (ep_dir / "script.md").read_text(encoding="utf-8")
        m = re.search(r"^## Полный текст для озвучки\s*\n(.*?)(?=^## |\Z)", sm, re.S | re.M)
        text = re.sub(r"\[S\d+\]", "", m.group(1).strip().split("\n\n")[0]) if m else ""   # first paragraph only
    out, t = [], 0.2
    for w in text.split():
        dur = 0.18 + 0.045 * len(w)
        out.append({"w": w, "start": round(t, 3), "end": round(t + dur, 3)})
        t += dur + (0.32 if re.search(r"[.!?:]$", w) else 0.12 if w.endswith(",") else 0.06)
    return out
