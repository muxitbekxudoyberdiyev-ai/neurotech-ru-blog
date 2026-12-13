"""Virtual camera: framings, eased moves, punch-ins, handheld drift, parallax and set cropping."""
from __future__ import annotations

import math
from dataclasses import dataclass

from PIL import Image

from .core import EASINGS, H, W, WH, WW, clamp, e_back, lerp

# robot face-screen geometry relative to the robot spot (see rig.py): centre and width in world units
SCREEN_DY = -496
SCREEN_W = 240
SCREEN_H = 176


@dataclass
class Cam:
    cx: float
    cy: float
    z: float

    @staticmethod
    def make(cx: float, cy: float, z: float, shake=(0.0, 0.0)) -> "Cam":
        z = max(1.0, z)
        vw, vh = WW / z, WH / z
        cx = clamp(cx + shake[0] / z, vw / 2, WW - vw / 2)
        cy = clamp(cy + shake[1] / z, vh / 2, WH - vh / 2)
        return Cam(cx, cy, z)

    def p(self, x: float, y: float, depth: float = 1.0) -> tuple[float, float]:
        """World -> frame pixels. depth > 1 = foreground layer (moves faster), < 1 = far layer."""
        if depth == 1.0:
            return (x - self.cx) * self.z + W / 2, (y - self.cy) * self.z + H / 2
        cx = WW / 2 + (self.cx - WW / 2) * depth
        cy = WH / 2 + (self.cy - WH / 2) * depth
        z = 1 + (self.z - 1) * depth
        return (x - cx) * z + W / 2, (y - cy) * z + H / 2

    def s(self, v: float, depth: float = 1.0) -> float:
        return v * (self.z if depth == 1.0 else 1 + (self.z - 1) * depth)

    def box(self) -> tuple[float, float, float, float]:
        vw, vh = WW / self.z, WH / self.z
        return self.cx - vw / 2, self.cy - vh / 2, self.cx + vw / 2, self.cy + vh / 2

    def crop(self, img: Image.Image, scale: float) -> Image.Image:
        """Sub-pixel crop of a pre-rendered set (rendered at `scale` px per world unit)."""
        x0, y0, x1, y1 = self.box()
        return img.resize((W, H), Image.BILINEAR, box=(x0 * scale, y0 * scale, x1 * scale, y1 * scale))


# ---------------------------------------------------------------- framings
def framing(spec, robot_xy: tuple[float, float], panel_xy: tuple[float, float] | None = None) -> tuple[float, float, float]:
    """Return (cx, cy, z) for a named framing or an explicit {"center": [x, y], "zoom": z}."""
    rx, ry = robot_xy
    if isinstance(spec, dict):
        if "center" in spec:
            return spec["center"][0], spec["center"][1], spec.get("zoom", 1.0)
        base = framing(spec.get("preset", "medium"), robot_xy, panel_xy)
        return base[0] + spec.get("dx", 0), base[1] + spec.get("dy", 0), base[2] * spec.get("zoom_mul", 1.0)
    name = spec or "medium"
    if name == "wide":
        return WW / 2, WH / 2, 1.0
    if name == "full":           # whole robot with some floor and air
        return rx, ry - 330, 1.25
    if name == "medium":         # robot head+torso, face in the upper-middle zone
        return rx, ry - 420, 1.5
    if name == "close":          # head and scarf
        return rx, ry - 470, 2.3
    if name == "screen":         # face-screen fills ~90 % of the frame width
        return rx, ry + SCREEN_DY, W * 0.9 / SCREEN_W
    if name == "panel":          # two-shot: robot + floating panel
        if panel_xy is None:
            return framing("medium", robot_xy)
        px, py = panel_xy
        side = 1 if px > rx else -1
        left, right = sorted((rx - side * 200, px + side * 200))   # robot incl. arm / panel incl. glow
        span = right - left + 120                                   # + 60 px margins each side
        z = min(1.6, W / span)
        return (left + right) / 2, min(ry - 420, py + 120), max(1.0, z)
    raise ValueError(f"unknown framing {name!r}")


class ShotCamera:
    """Camera of one shot: eased move between two framings + punch-ins + drift/shake."""

    def __init__(self, spec: dict | str | None, start: float, end: float, robot_xy, panel_xy=None,
                 calm: bool = True):
        spec = {"from": spec} if isinstance(spec, str) or spec is None else dict(spec)
        self.start, self.end = start, end
        f = framing(spec.get("from", "medium"), robot_xy, panel_xy)
        if "to" in spec:
            to = framing(spec["to"], robot_xy, panel_xy)
        else:                    # never fully static: slow 3 % push-in
            to = (f[0], f[1], f[2] * (1 + spec.get("push", 0.03)))
        self.f, self.to = f, to
        self.max_zoom = max(f[2], to[2])
        self.ease = EASINGS[spec.get("ease", "inout")]
        self.move = spec.get("move", [0.0, 1.0])            # fraction of the shot used for the move
        self.punch = spec.get("punch", [])                   # [{"at": abs_t, "amount": 0.06}]
        self.hits = spec.get("hits", [])                     # [{"at": abs_t, "amount": 14 px, "dur": 0.35}]
        # reframes inside the shot: [{"at": abs_t, "to": framing, "dur": 0.35, "ease": "out"}]
        self.moves = [dict(m, _to=framing(m["to"], robot_xy, panel_xy)) for m in spec.get("moves", [])]
        if self.moves:
            self.max_zoom = max([self.max_zoom] + [m["_to"][2] for m in self.moves])
        self.shake = spec.get("shake", 0.0)                  # px amplitude (night/alarm only)
        self.drift = spec.get("drift", 2.5 if calm else 5.0)  # px handheld drift

    def at(self, t: float) -> Cam:
        d = max(1e-3, self.end - self.start)
        u = clamp(((t - self.start) / d - self.move[0]) / max(1e-3, self.move[1] - self.move[0]))
        k = self.ease(u)
        cx, cy = lerp(self.f[0], self.to[0], k), lerp(self.f[1], self.to[1], k)
        z = math.exp(lerp(math.log(self.f[2]), math.log(self.to[2]), k))   # zoom feels linear in log space
        cx, cy, z = apply_moves(self.moves, t, cx, cy, z)
        for p in self.punch:
            dt = t - p["at"]
            if dt >= 0:
                z *= 1 + p.get("amount", 0.06) * e_back(dt / p.get("dur", 0.18), 2.0)
        dx = self.drift * (math.sin(t * 0.83) + 0.6 * math.sin(t * 1.71 + 1.3))
        dy = self.drift * (math.sin(t * 0.67 + 0.4) + 0.6 * math.sin(t * 1.37 + 2.1))
        hx, hy, hz = hit_offsets(self.hits, t)
        dx, dy, z = dx + hx, dy + hy, z * hz
        if self.shake:
            fade = 1.0
            dx += self.shake * fade * math.sin(t * 61) * math.sin(t * 7.3)
            dy += self.shake * fade * math.cos(t * 53) * math.sin(t * 5.9)
        return Cam.make(cx, cy, z, (dx, dy))


def apply_moves(moves: list[dict], t: float, cx: float, cy: float, z: float):
    """Blend the camera path into each reframe target (m["_to"] = (cx, cy, z)) after m["at"]; once there the
    camera keeps creeping in (1.2 %/s) so it never freezes."""
    for m in moves:
        dt = t - m["at"]
        if dt < 0:
            continue
        k = EASINGS[m.get("ease", "out")](dt / m.get("dur", 0.35))
        tx, ty, tz = m["_to"]
        tz *= 1 + m.get("creep", 0.012) * dt
        cx, cy = lerp(cx, tx, k), lerp(cy, ty, k)
        z = math.exp(lerp(math.log(z), math.log(tz), k))
    return cx, cy, z


def hit_offsets(hits: list[dict], t: float) -> tuple[float, float, float]:
    """Accent "hit": a short decaying shake (px) plus a tiny zoom bump, so it also reads at zoom 1."""
    dx = dy = 0.0
    zk = 1.0
    for h in hits:
        u = (t - h["at"]) / h.get("dur", 0.35)
        if 0 <= u < 1:
            env = (1 - u) ** 2
            a = h.get("amount", 14.0)
            ph = 2 * math.pi * 9.0 * u * h.get("dur", 0.35)
            dx += a * env * math.sin(ph * 1.0 + 0.3)
            dy += a * 0.7 * env * math.sin(ph * 1.3 + 1.9)
            zk *= 1 + 0.012 * a / 14.0 * env
    return dx, dy, zk


class FullCam:
    """Camera of a fullscreen ("inside the screen") shot, in frame pixels of the unzoomed layout.

    spec: {"from": {"zoom": 1.0, "center": [x, y]}, "to": {...}, "moves": [{"at", "to", "dur", "ease"}],
    "punch": [...], "hits": [...], "push": 0.025, "drift": 3}. center is in group coordinates (-1..1 of
    FULL_BOX, the same as group items), so a reframe can aim at an item. Never fully static: without "to"
    a 2.5 % push-in. at(t) -> (fcx, fcy, zf): the frame shows the box of size W/zf x H/zf around (fcx, fcy).
    """

    def __init__(self, spec, start: float, end: float, full_box):
        spec = dict(spec) if isinstance(spec, dict) else {}
        self.start, self.end, self.fb = start, end, full_box
        self.f = self._fr(spec.get("from"))
        self.to = self._fr(spec["to"]) if "to" in spec else (self.f[0], self.f[1], self.f[2] * (1 + spec.get("push", 0.025)))
        self.ease = EASINGS[spec.get("ease", "inout")]
        self.moves = [dict(m, _to=self._fr(m["to"])) for m in spec.get("moves", [])]
        self.punch = spec.get("punch", [])
        self.hits = spec.get("hits", [])
        self.drift = spec.get("drift", 3.0)

    def _fr(self, fr) -> tuple[float, float, float]:
        fb = self.fb
        fr = fr or {}
        x, y = fr.get("center", [0.0, 0.0])
        gh = min(fb[3] - fb[1], (fb[2] - fb[0]) / 1.36)          # group layout box (screen._draw_group)
        return (fb[0] + fb[2]) / 2 + x * (fb[2] - fb[0]) / 2, (fb[1] + fb[3]) / 2 + y * gh / 2, \
            float(fr.get("zoom", 1.0))

    def at(self, t: float) -> tuple[float, float, float]:
        u = clamp((t - self.start) / max(1e-3, self.end - self.start))
        k = self.ease(u)
        cx, cy = lerp(self.f[0], self.to[0], k), lerp(self.f[1], self.to[1], k)
        z = math.exp(lerp(math.log(self.f[2]), math.log(self.to[2]), k))
        cx, cy, z = apply_moves(self.moves, t, cx, cy, z)
        for p in self.punch:
            dt = t - p["at"]
            if dt >= 0:
                z *= 1 + p.get("amount", 0.06) * e_back(dt / p.get("dur", 0.18), 2.0)
        hx, hy, hz = hit_offsets(self.hits, t)
        z = max(1.0, z * hz)
        cx += (self.drift * math.sin(t * 0.9) + hx) / z
        cy += (self.drift * math.sin(t * 0.7 + 0.5) + hy) / z
        hw, hh = W / 2 / z, H / 2 / z
        return clamp(cx, hw, W - hw), clamp(cy, hh, H - hh), z


def screen_zoom_cam(base: Cam, robot_xy, u: float) -> Cam:
    """Camera that dives from `base` into the robot face-screen (u: 0 -> 1, ease-in)."""
    rx, ry = robot_xy
    tx, ty, tz = rx, ry + SCREEN_DY, W * 1.02 / SCREEN_W
    k = u ** 2.2
    z = math.exp(lerp(math.log(base.z), math.log(tz), k))
    return Cam.make(lerp(base.cx, tx, k), lerp(base.cy, ty, k), z)
