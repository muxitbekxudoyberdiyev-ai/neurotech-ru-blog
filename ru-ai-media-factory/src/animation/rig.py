"""«Домовой» as a parametric rig: named poses, expressions, gestures and idle life.

Pose parameters (continuous, eased between keyframes):
  dx      horizontal offset from the set's robot spot (world units), rolls the wheels
  lean    body rotation around the base, degrees (+ = top to the right)
  squash  vertical scale of the body (anticipation 0.95, stretch 1.04)
  hop     vertical offset of the whole robot (negative = up)
  head_tilt, head_turn (-1..1 shifts the screen), head_dy
  arm_l, arm_r   shoulder angle from hanging down, degrees (+ = outward/up)
  elb_l, elb_r   elbow angle relative to the upper arm (+ = further outward)
  look_x, look_y eye direction (-1..1)
Discrete: hand_l/hand_r ("mitt", "open", "point"), front_l/front_r (arm drawn over the body).

Timing rules from brand/ANIMATION.md: anticipation -> action -> overshoot -> settle
(easing "antic"), poses on twos, breathing 0.3 Hz, random blinks every 2-5 s, saccades,
follow-through on the forearms, scarf tail on a spring.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

from PIL import Image, ImageDraw

from .core import (BODY, EASINGS, LIGHT, OUTL, SCARF, SCARF_DARK, SCARF_STRIPE, SCREEN_BG, SHADE, clamp,
                   e_back, e_inout, ell, lerp, pulse, rot, rrect)

NEUTRAL = dict(dx=0.0, lean=0.0, squash=1.0, hop=0.0, head_tilt=0.0, head_turn=0.0, head_dy=0.0,
               arm_l=8.0, elb_l=0.0, arm_r=8.0, elb_r=0.0, look_x=0.0, look_y=0.0)
DISCRETE = dict(hand_l="mitt", hand_r="mitt", front_l=False, front_r=False)

POSES: dict[str, dict] = {
    "neutral": {},
    "point_right": dict(arm_r=122, elb_r=-8, hand_r="point", head_turn=0.35, head_tilt=-3, look_x=0.8, look_y=-0.2, lean=1.5),
    "point_left": dict(arm_l=122, elb_l=-8, hand_l="point", head_turn=-0.35, head_tilt=3, look_x=-0.8, look_y=-0.2, lean=-1.5),
    "point_side_right": dict(arm_r=92, elb_r=-4, hand_r="point", head_turn=0.4, look_x=0.9, lean=1.5),
    "point_side_left": dict(arm_l=92, elb_l=-4, hand_l="point", head_turn=-0.4, look_x=-0.9, lean=-1.5),
    "point_up": dict(arm_r=160, elb_r=-6, hand_r="point", head_tilt=-4, look_x=0.4, look_y=-0.8),
    "present": dict(arm_l=52, elb_l=-28, arm_r=52, elb_r=-28, hand_l="open", hand_r="open", look_y=0.1),
    "shrug": dict(arm_l=64, elb_l=-100, arm_r=64, elb_r=-100, hand_l="open", hand_r="open", head_tilt=9,
                  head_dy=6, squash=0.98, look_x=-0.2, look_y=-0.2),
    "think": dict(arm_r=22, elb_r=-150, front_r=True, head_tilt=7, look_x=0.6, look_y=-0.7, arm_l=10),
    "wave": dict(arm_r=150, elb_r=12, hand_r="open", head_tilt=-4, look_y=0.0),
    "celebrate": dict(arm_l=150, elb_l=14, arm_r=150, elb_r=14, hand_l="open", hand_r="open", squash=1.03),
    "surprise": dict(arm_l=38, elb_l=-46, arm_r=38, elb_r=-46, hand_l="open", hand_r="open", squash=1.04, head_dy=-6),
    "sad": dict(arm_l=4, arm_r=4, head_dy=10, head_tilt=-4, look_y=0.6, squash=0.97),
    "look_left": dict(head_turn=-0.6, look_x=-0.9, head_tilt=2),
    "look_right": dict(head_turn=0.6, look_x=0.9, head_tilt=-2),
    "look_camera": dict(head_turn=0.0, look_x=0.0, look_y=0.0),
    # acting poses (2026-12-13, Tetris edit): palm over the right half of the face-screen, hand on hip +
    # head tilt to camera ("I know"), flat stare with dropped shoulders
    "facepalm": dict(arm_r=166, elb_r=80, hand_r="open", front_r=True, head_tilt=-7, head_dy=10, look_y=0.5,
                     squash=0.98, arm_l=4),
    "knowing": dict(arm_l=52, elb_l=-116, hand_l="mitt", head_tilt=9, head_turn=0.0, look_x=0.0, look_y=0.0,
                    lean=-1.5),
    "deadpan": dict(arm_l=3, arm_r=3, head_dy=5, squash=0.985),
}

# composite actions: what one word in shots.json expands to
ACTIONS = {
    #  name: (pose, expression or None, gesture or None)
    "wave": ("wave", "happy", "wave"),
    "point_right": ("point_right", None, None),
    "point_left": ("point_left", None, None),
    "point_up": ("point_up", None, None),
    "present": ("present", None, None),
    "shrug": ("shrug", "squint", "shrug"),
    "think": ("think", "think", None),
    "nod": (None, None, "nod"),
    "shake": (None, None, "shake"),
    "hop": (None, None, "hop"),
    "surprise": ("surprise", "wide", "hop"),
    "celebrate": ("celebrate", "happy", "hop"),
    "sad": ("sad", "sad", None),
    "facepalm": ("facepalm", "closed", None),
    "knowing": ("knowing", "squint", "nod"),
    "deadpan": ("deadpan", "flat", None),
}

GESTURES = ("wave", "nod", "shake", "hop", "shrug", "wiggle")


@dataclass
class Key:
    t: float
    dur: float
    target: dict
    ease: str = "antic"


@dataclass
class RobotTrack:
    """All robot animation for an episode in absolute seconds."""
    keys: list[Key] = field(default_factory=list)
    gestures: list[tuple[float, float, str, float]] = field(default_factory=list)   # (t, dur, kind, amp)
    exprs: list[tuple[float, str]] = field(default_factory=lambda: [(0.0, "neutral")])
    seed: int = 7
    style: str = "day"          # "day" = antic/overshoot, "night" = smooth, no overshoot (series clue)
    _starts: list[dict] = field(default_factory=list, repr=False)
    _blinks: list[float] = field(default_factory=list, repr=False)
    _sacc: list[tuple[float, float, float]] = field(default_factory=list, repr=False)

    # ------------------------------------------------------------ authoring
    def pose(self, t: float, name_or_params, dur: float = 0.45, ease: str | None = None):
        target = dict(POSES[name_or_params]) if isinstance(name_or_params, str) else dict(name_or_params)
        if isinstance(name_or_params, str):  # a named pose is complete: unspecified params return to neutral
            target = {**NEUTRAL, **DISCRETE, **{k: v for k, v in target.items()}}
            target.pop("dx")                  # but never teleports the robot
        self.keys.append(Key(t, dur, target, ease or ("antic" if self.style == "day" else "smooth")))

    def gesture(self, t: float, kind: str, dur: float = 1.2, amp: float = 1.0):
        if kind not in GESTURES:
            raise ValueError(f"unknown gesture {kind!r}; known: {GESTURES}")
        self.gestures.append((t, dur, kind, amp))

    def expr(self, t: float, mode: str):
        self.exprs.append((t, mode))

    def action(self, t: float, name: str, hold: float | None = None, dur: float = 0.45):
        """Composite action, e.g. "wave": pose + expression + gesture; returns to neutral after hold."""
        pose, ex, ge = ACTIONS[name]
        if pose:
            self.pose(t, pose, dur)
        if ex:
            self.expr(t + 0.05, ex)
        if ge:
            gdur = {"hop": 0.5, "nod": 0.9, "shake": 0.9, "shrug": 0.6}.get(ge, hold or 1.4)
            self.gesture(t + (0.12 if pose else 0.0), ge, gdur, 0.6 if name == "knowing" else 1.0)
        if hold is not None:
            if pose:
                self.pose(t + hold, "neutral", 0.5)
            if ex:
                self.expr(t + hold, "neutral")

    # ------------------------------------------------------------ evaluation
    def finalize(self, duration: float):
        self.keys.sort(key=lambda k: k.t)
        self.exprs.sort(key=lambda e: e[0])
        self._starts = []
        for i, k in enumerate(self.keys):
            self._starts.append(self._eval_keys(k.t, i))
        rnd = random.Random(self.seed)
        t, self._blinks = rnd.uniform(1.2, 2.5), []
        while t < duration:
            self._blinks.append(t)
            t += rnd.uniform(2.0, 5.0)
        t, self._sacc = 0.8, []
        while t < duration:
            self._sacc.append((t, rnd.uniform(-0.18, 0.18), rnd.uniform(-0.1, 0.1)))
            t += rnd.uniform(1.4, 3.2)

    def _eval_keys(self, t: float, upto: int | None = None) -> dict:
        keys = self.keys if upto is None else self.keys[:upto]
        idx = None
        for i, k in enumerate(keys):
            if k.t <= t:
                idx = i
        if idx is None:
            return {**NEUTRAL, **DISCRETE}
        k, start = keys[idx], self._starts[idx]
        u = clamp((t - k.t) / max(1e-3, k.dur))
        e = EASINGS[k.ease](u)
        out = dict(start)
        for name, v in k.target.items():
            if name in DISCRETE:
                out[name] = v if u >= 0.35 else start[name]
            else:
                out[name] = start[name] + (v - start[name]) * e
        return out

    def state(self, t: float) -> dict:
        s = self._eval_keys(t)
        lag = self._eval_keys(t - 0.08)
        # follow-through: forearms trail the upper arm
        s["elb_l"] += 0.35 * (lag["arm_l"] - s["arm_l"])
        s["elb_r"] += 0.35 * (lag["arm_r"] - s["arm_r"])
        vx = (s["dx"] - lag["dx"]) / 0.08
        s["lean"] += clamp(vx * 0.015, -8, 8)
        # gestures
        for g0, gd, kind, amp in self.gestures:
            u = t - g0
            if not 0 <= u <= gd:
                continue
            env = clamp(u / 0.15) * clamp((gd - u) / 0.2) * amp
            if kind == "wave":
                s["elb_r"] += 30 * math.sin(2 * math.pi * 2.4 * u) * env
                s["arm_r"] += 6 * math.sin(2 * math.pi * 2.4 * u + 0.8) * env
                s["head_tilt"] += 2.5 * math.sin(2 * math.pi * 1.2 * u) * env
            elif kind == "nod":
                b = abs(math.sin(math.pi * 2.2 * u)) * env
                s["head_dy"] += 11 * b
                s["look_y"] += 0.35 * b
            elif kind == "shake":
                s["head_turn"] += 0.45 * math.sin(2 * math.pi * 2.6 * u) * env
                s["head_tilt"] += 2 * math.sin(2 * math.pi * 2.6 * u) * env
            elif kind == "hop":       # squash (anticipation) -> jump -> land squash
                s["squash"] *= 1 - 0.07 * pulse(u, 0.12) - 0.05 * pulse(u - 0.38, 0.12)
                s["hop"] -= 34 * pulse(u - 0.1, 0.3)
            elif kind == "shrug":
                b = pulse(u, 0.35)
                s["arm_l"] += 8 * b
                s["arm_r"] += 8 * b
                s["head_dy"] += 5 * b
            elif kind == "wiggle":
                s["lean"] += 4 * math.sin(2 * math.pi * 2 * u) * env
        # idle life
        s["bob"] = 3.0 * math.sin(2 * math.pi * 0.3 * t)
        s["head_dy"] += 1.6 * math.sin(2 * math.pi * 0.3 * t - 0.7)
        s["sway"] = 5 * math.sin(1.7 * t) - clamp(vx * 0.05, -14, 14) - 0.6 * s["lean"]
        s["wheel"] = s["dx"] / 26.0
        for st, sx, sy in self._sacc:
            if st <= t:
                k = e_inout((t - st) / 0.08)
                s["sacc"] = (sx * k, sy * k)
        s.setdefault("sacc", (0.0, 0.0))
        s["eyes"] = self._eyes(t, s)
        return s

    def _eyes(self, t: float, s: dict) -> dict:
        mode = prev = self.exprs[0][1] if self.exprs else "neutral"
        t_sw = -9.0
        for et, m in self.exprs:
            if m == mode:
                continue
            if et <= t:
                prev, mode, t_sw = mode, m, et
        op = 1.0
        u = t - t_sw
        if prev != mode and u < 0.18:          # expression change reads as a quick squeeze-blink
            k = u / 0.18
            op = abs(math.cos(math.pi * k))
            if k < 0.5:
                mode = prev
        elif mode == "wide":
            op = 0.75 + 0.4 * e_back(u / 0.3, 2.6) if u < 0.6 else 1.08
        if mode in ("neutral", "wide", "sad", "squint", "flat") and u > 0.4:
            for b in self._blinks:
                if b <= t < b + 0.14:
                    op *= abs(math.cos(math.pi * (t - b) / 0.14))
        lx = clamp(s["look_x"] + s["sacc"][0], -1.2, 1.2)
        ly = clamp(s["look_y"] + s["sacc"][1], -1.2, 1.2)
        return {"mode": mode, "open": op, "look": (lx, ly)}


# ---------------------------------------------------------------- drawing
HEAD_PIVOT = (0.0, -362.0)
SCREEN_RECT = (-120.0, -222.0, 120.0, -46.0)     # relative to the head pivot
SHOULDER = (118.0, -310.0)
UPPER, FORE = 118.0, 112.0
BBOX = (-420.0, -720.0, 420.0, 40.0)             # local bbox incl. raised arms


class Painter:
    """Maps robot-local coords -> canvas pixels through body/head transforms."""

    def __init__(self, s: dict, base_xy, to_px, scale_px: float):
        self.s, self.bx, self.by = s, base_xy[0], base_xy[1]
        self.to_px, self.k = to_px, scale_px           # px per world unit on the canvas
        self.sy = s["squash"]
        self.sx = 1 / math.sqrt(max(0.5, self.sy))

    def body(self, pts):
        s = self.s
        out = []
        a = math.radians(s["lean"])
        c, si = math.cos(a), math.sin(a)
        for x, y in pts:
            x, y = x * self.sx, (y + 62) * self.sy - 62
            x, y = x * c - (y + 62) * si, x * si + (y + 62) * c - 62
            out.append(self.to_px(self.bx + x, self.by + y + s["bob"] + s["hop"]))
        return out

    def base(self, pts):
        return [self.to_px(self.bx + x, self.by + y + self.s["hop"]) for x, y in pts]

    def head_local(self, pts):
        s = self.s
        px, py = HEAD_PIVOT
        pts = rot(pts, px, py, s["head_tilt"])
        return [(x, y + s["head_dy"]) for x, y in pts]

    def head(self, pts):
        return self.body(self.head_local(pts))


def _poly(d, pts, fill, k, ow=3.0):
    d.polygon(pts, fill=fill)
    if ow:
        d.line(pts + [pts[0]], fill=OUTL, width=max(1, int(ow * k)), joint="curve")


def _arm(d, P: Painter, side: int, arm: float, elb: float, hand: str, k: float):
    sx, sy = SHOULDER[0] * side, SHOULDER[1]
    up = rot(rrect(sx - 22, sy, sx + 22, sy + UPPER + 12, 22), sx, sy, -side * arm)
    _poly(d, P.body(up), SHADE, k)
    ex, ey = rot([(sx, sy + UPPER)], sx, sy, -side * arm)[0]
    fa_ang = -side * (arm + elb)
    fa = rot(rrect(ex - 20, ey - 6, ex + 20, ey + FORE, 20), ex, ey, fa_ang)
    _poly(d, P.body(fa), BODY, k)
    _poly(d, P.body(rot(ell(ex, ey, 17, 17, 18), ex, ey, 0)), SHADE, k, 2)          # elbow joint
    hx, hy = rot([(ex, ey + FORE + 4)], ex, ey, fa_ang)[0]
    if hand == "point":
        fx, fy = rot([(hx, hy + 44)], hx, hy, fa_ang)[0]
        finger = rot(rrect(hx - 9, hy, hx + 9, hy + 50, 9), hx, hy, fa_ang)
        _poly(d, P.body(finger), LIGHT, k, 2.5)
    elif hand == "open":
        for sp in (-32, 0, 32):
            finger = rot(rrect(hx - 8, hy, hx + 8, hy + 40, 8), hx, hy, fa_ang + sp)
            _poly(d, P.body(finger), LIGHT, k, 2.5)
    _poly(d, P.body(ell(hx, hy, 29, 27, 24)), LIGHT, k)


def draw_robot(canvas: Image.Image, s: dict, base_xy, to_px, scale_px: float, face_tex: Image.Image | None):
    """Draw the robot onto an RGBA canvas. to_px maps world -> canvas px; scale_px = px per world unit."""
    d = ImageDraw.Draw(canvas)
    P = Painter(s, base_xy, to_px, scale_px)
    k = scale_px
    # base + wheels (wheels spin with travel)
    _poly(d, P.base(rrect(-105, -70, 105, 0, 28)), (70, 66, 92), k)
    for wx in (-62, 62):
        _poly(d, P.base(ell(wx, -8, 26, 14)), (40, 36, 56), k)
        a = s["wheel"]
        d.line(P.base([(wx - 20 * math.cos(a), -8 - 10 * math.sin(a)), (wx + 20 * math.cos(a), -8 + 10 * math.sin(a))]),
               fill=(90, 84, 120), width=max(1, int(3 * k)))
    # arms behind the body
    for side, key in ((-1, "l"), (1, "r")):
        if not s[f"front_{key}"]:
            _arm(d, P, side, s[f"arm_{key}"], s[f"elb_{key}"], s[f"hand_{key}"], k)
    # body
    _poly(d, P.body(rrect(-118, -350, 118, -62, 46)), BODY, k)
    _poly(d, P.body(rrect(-100, -340, 60, -300, 20)), LIGHT, k, 0)
    _poly(d, P.body(rrect(40, -336, 108, -76, 36)), SHADE, k, 0)
    _poly(d, P.body(rrect(-104, -330, -78, -120, 13)), LIGHT, k, 0)
    _poly(d, P.body(rrect(-58, -250, 58, -170, 18)), (60, 56, 84), k)
    tt = s.get("t", 0.0)
    for i, c in enumerate(((255, 120, 90), (255, 210, 90), (110, 240, 255))):
        on = i == 2 or (tt * 2 + i) % 2 < 1.4
        _poly(d, P.body(ell(-30 + i * 30, -210, 10, 10, 16)), c if on else (40, 38, 60), k, 1.5)
    # head
    hp = HEAD_PIVOT
    _poly(d, P.body(rrect(hp[0] - 30, hp[1] - 30, hp[0] + 30, hp[1] + 20, 10)), (70, 66, 92), k)
    for kx in (-1, 1):
        _poly(d, P.head(ell(hp[0] + kx * 150, hp[1] - 130, 22, 34, 24)), (176, 70, 70), k)
    _poly(d, P.head(rrect(-150, hp[1] - 250, 150, hp[1] - 18, 54)), BODY, k)
    _poly(d, P.head(rrect(-128, hp[1] - 242, 80, hp[1] - 228, 7)), LIGHT, k, 0)
    _poly(d, P.head(rrect(-130, hp[1] - 40, 130, hp[1] - 24, 8)), SHADE, k, 0)
    _poly(d, P.head(rrect(90, hp[1] - 236, 138, hp[1] - 34, 30)), SHADE, k, 0)
    turn = s["head_turn"] * 14
    sx0, sy0, sx1, sy1 = SCREEN_RECT
    scr = rrect(sx0 + turn, hp[1] + sy0, sx1 + turn, hp[1] + sy1, 36)
    _poly(d, P.head(scr), SCREEN_BG, k, 2.5)
    if face_tex is not None:
        c = P.head([(turn + (sx0 + sx1) / 2, hp[1] + (sy0 + sy1) / 2)])[0]
        w = (sx1 - sx0) * k * P.sx
        h = (sy1 - sy0) * k * P.sy
        ang = s["head_tilt"] + s["lean"]
        tex = face_tex
        fx, fy = w / tex.width, h / tex.height
        if abs(ang) > 0.2:      # rotate the small texture first, then scale (much cheaper)
            tex = tex.rotate(-ang, Image.BILINEAR, expand=True)
        tex = tex.resize((max(1, int(tex.width * fx)), max(1, int(tex.height * fy))), Image.BILINEAR)
        paste_rgba(canvas, tex, int(c[0] - tex.width / 2), int(c[1] - tex.height / 2))
        d = ImageDraw.Draw(canvas)
    # scarf (over the neck) + tail on a spring
    _poly(d, P.body(rrect(-128, -372, 128, -332, 20)), SCARF, k)
    for i in range(-5, 6):
        x = i * 22
        d.line(P.body([(x - 6, -368), (x + 6, -336)]), fill=SCARF_DARK, width=max(1, int(4 * k)))
    sw = s["sway"]
    _poly(d, P.body([(70, -345), (112, -345), (128 + sw, -220), (92 + sw, -222)]), SCARF, k)
    for i in range(3):
        y = -320 + i * 30
        d.line(P.body([(84 + sw * (i + 0.5) / 5, y), (118 + sw * (i + 1) / 4, y + 4)]), fill=SCARF_STRIPE,
               width=max(1, int(6 * k)))
    # arms in front of the body
    for side, key in ((-1, "l"), (1, "r")):
        if s[f"front_{key}"]:
            _arm(d, P, side, s[f"arm_{key}"], s[f"elb_{key}"], s[f"hand_{key}"], k)


def screen_center_world(s: dict, base_xy) -> tuple[float, float]:
    """World position of the face-screen centre (for glow, beams and the zoom transition)."""
    P = Painter(s, base_xy, lambda x, y: (x, y), 1.0)
    hp = HEAD_PIVOT
    return P.head([(s["head_turn"] * 14, hp[1] + (SCREEN_RECT[1] + SCREEN_RECT[3]) / 2)])[0]


def paste_rgba(dst: Image.Image, src: Image.Image, x: int, y: int):
    """alpha_composite with clipping (destination may be partly outside)."""
    sx0, sy0 = max(0, -x), max(0, -y)
    sx1, sy1 = min(src.width, dst.width - x), min(src.height, dst.height - y)
    if sx1 <= sx0 or sy1 <= sy0:
        return
    part = src if (sx0, sy0, sx1, sy1) == (0, 0, src.width, src.height) else src.crop((sx0, sy0, sx1, sy1))
    dst.alpha_composite(part, (x + sx0, y + sy0))


__all__ = ["POSES", "ACTIONS", "GESTURES", "RobotTrack", "draw_robot", "screen_center_world", "paste_rgba",
           "BBOX", "lerp"]
