"""Render a «Домовой» explainer Short from a shot list.

Usage:
    python -m src.animation.render <episode_dir> [--preview [t1,t2,...]] [--workers 4] [--crf 23]

Inputs (episode_dir = storage/episodes/<id>/): shots.json (format: brand/ANIMATION.md §10),
words.json (from `python -m src.production.tts <id>`), narration mp3 named in shots.json.
Outputs (storage/videos/<id>/): final.mp4 (1080x1920, 30 fps, H.264, AAC 48 kHz), preview PNGs,
render_report.json (render time, size, loudness, caption margins, warnings).
"""
from __future__ import annotations

import argparse
import json
import math
import multiprocessing as mp
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from . import audio as audio_mod
from .camera import SCREEN_H, Cam, FullCam, ShotCamera
from .captions import Captions
from .lipsync import mouth_track
from .core import (BLUE, EYE, FPS, H, SS, VIDEOS, W, ROOT, clamp, e_back, e_inout, e_out, ffbin, lerp,
                   num_font, ui_font)
from .rig import BBOX, draw_robot, screen_center_world
from .screen import FACE_INSET, FULL_BOX, face_texture, fullscreen_frame, item_brightness, panel_sprite
from .sets import BGS, load_set
from .timeline import PANEL_DY, PANEL_SIZE, Episode, audio_path, load, panel_dx

MAX_BYTES = int(9.5 * 1024 * 1024)


def smooth(x: float) -> float:
    x = clamp(x)
    return x * x * (3 - 2 * x)


class Renderer:
    def __init__(self, ep_dir: Path, estimate_words: bool = False):
        self.ep: Episode = load(ep_dir, estimate_words)
        self.sets = {s: load_set(s) for s in {sh.set for sh in self.ep.shots}}
        self.cams: dict[int, ShotCamera] = {}
        self.fcams: dict[int, FullCam] = {}
        self.caps = Captions(self.ep.words, self.ep.duration) if self.ep.captions else None
        self.vignettes = {}
        self.shadow = self._shadow_sprite()
        self.glow = self._glow_sprite()
        self.title = self._title_sprite()
        self.brand = self._brand_sprite()
        self.panel_bounds: list[float] = []
        # talking mouth on the face-screen (robot.mouth, default true; set false to keep old episodes as they were)
        self.mouth = None
        if self.ep.robot_opts.get("mouth", True):
            self.mouth = mouth_track(audio_path(self.ep, "narration"), self.ep.words, self.ep.duration,
                                     float(self.ep.audio.get("narration_offset", 0.0)), self.ep.robot.style)

    # ------------------------------------------------------------ cached sprites
    @staticmethod
    def _shadow_sprite() -> Image.Image:
        m = Image.new("L", (200, 60), 0)
        ImageDraw.Draw(m).ellipse([20, 14, 180, 46], fill=255)
        return m.filter(ImageFilter.GaussianBlur(7))

    @staticmethod
    def _glow_sprite() -> Image.Image:
        s = 128
        m = Image.new("L", (s, s), 0)
        px = m.load()
        for y in range(s):
            for x in range(s):
                r = math.hypot(x - s / 2, y - s / 2) / (s / 2)
                px[x, y] = int(255 * clamp(1 - r) ** 2)
        col = Image.new("RGB", (s, s), (40, 150, 190))
        return ImageChops.multiply(col, Image.merge("RGB", [m] * 3))

    def _vignette(self, strength: float) -> Image.Image:
        if strength not in self.vignettes:
            v = Image.new("L", (W // 8, H // 8), 0)
            ImageDraw.Draw(v).ellipse([-W // 16, -H // 24, W // 8 + W // 16, H // 8 + H // 24], fill=255)
            v = v.filter(ImageFilter.GaussianBlur(14)).resize((W, H), Image.BICUBIC)
            lo = int(255 * strength)
            self.vignettes[strength] = Image.merge("RGB", [v.point(lambda p: lo + p * (255 - lo) // 255)] * 3)
        return self.vignettes[strength]

    def _title_sprite(self):
        tt = self.ep.overlays.get("title")
        if not tt:
            return None
        layer = Image.new("RGBA", (W, 420), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        f = num_font(118)
        while d.textlength(tt["text"], font=f) > W - 160 and f.size > 50:
            f = num_font(f.size - 6)
        d.text((W / 2, 120), tt["text"], font=f, fill=(*EYE, 255), anchor="mm")
        glow = layer.filter(ImageFilter.GaussianBlur(12))
        out = Image.new("RGBA", layer.size, (0, 0, 0, 0))
        # dark backing plate so the title stays readable over bright sets (window light)
        plate = Image.new("RGBA", layer.size, (0, 0, 0, 0))
        pw = d.textlength(tt["text"], font=f) + 120
        ph_bottom = 275 if tt.get("sub") else 190
        ImageDraw.Draw(plate).rounded_rectangle([(W - pw) / 2, 45, (W + pw) / 2, ph_bottom], 36,
                                                fill=(9, 13, 24, 175))
        out.alpha_composite(plate.filter(ImageFilter.GaussianBlur(3)))
        out.alpha_composite(glow)
        d2 = ImageDraw.Draw(out)
        d2.text((W / 2, 120), tt["text"], font=f, fill=(245, 252, 255, 255), anchor="mm",
                stroke_width=4, stroke_fill=(10, 14, 30, 255))
        if tt.get("sub"):
            fs = ui_font(50)
            while d2.textlength(tt["sub"], font=fs) > W - 160 and fs.size > 30:
                fs = ui_font(fs.size - 4)
            d2.text((W / 2, 225), tt["sub"], font=fs, fill=(255, 214, 150, 255), anchor="mm",
                    stroke_width=5, stroke_fill=(10, 14, 30, 255))
        return out

    def _brand_sprite(self):
        if not self.ep.overlays.get("brand", True):
            return None
        layer = Image.new("RGBA", (W, 60), (0, 0, 0, 0))
        ImageDraw.Draw(layer).text((W / 2, 30), "NEUROTECH RU", font=num_font(32), fill=(*BLUE, 210), anchor="mm",
                                   stroke_width=2, stroke_fill=(9, 13, 24, 160))
        return layer

    # ------------------------------------------------------------ helpers
    def robot_xy(self, set_name: str, s: dict) -> tuple[float, float]:
        sx, sy = self.sets[set_name]["spot"]
        return sx + s["dx"], sy

    def camera(self, shot) -> ShotCamera:
        if shot.index not in self.cams:
            st = self.ep.robot.state(shot.start)
            rxy = self.robot_xy(shot.set, st)
            p = None
            for k in range(1, 9):                      # first moment in the shot with a visible panel
                p = self.ep.panel_at(shot.start + (shot.end - shot.start) * k / 9)
                if p is not None:
                    break
            pxy = None
            if p is not None:
                side = 1 if p[2] == "right" else -1
                pxy = (rxy[0] + side * panel_dx(p[0][0].get("panel_size", PANEL_SIZE)), rxy[1] + PANEL_DY)
            self.cams[shot.index] = ShotCamera(shot.camera, shot.start, shot.end, rxy, pxy,
                                               calm=self.sets[shot.set]["calm"])
        return self.cams[shot.index]

    def fullcam(self, shot) -> FullCam:
        if shot.index not in self.fcams:
            self.fcams[shot.index] = FullCam(shot.camera, shot.start, shot.end, FULL_BOX)
        return self.fcams[shot.index]

    def screen_target(self, shot, t: float, fc=None) -> tuple[float, float, float]:
        """Camera (cx, cy, z) at which the face content lands exactly on the full-frame layout
        (fc = FullCam state of the fullscreen shot: the set camera follows its zoom/offset too)."""
        st = self.ep.robot.state(t)
        sx, sy = screen_center_world(st, self.robot_xy(shot.set, st))
        fb = FULL_BOX
        u_full = min((fb[2] - fb[0]) / 1.36, fb[3] - fb[1])
        z = u_full / (SCREEN_H * FACE_INSET)
        cx, cy = sx, sy - ((fb[1] + fb[3]) / 2 - H / 2) / z
        if fc is not None:
            fcx, fcy, zf = fc
            cx, cy, z = cx + (fcx - W / 2) / z, cy + (fcy - H / 2) / z, z * zf
        return cx, cy, z

    # ------------------------------------------------------------ views
    def set_view(self, shot, t: float, cam: Cam, face_switch: float | None = None) -> Image.Image:
        S = self.sets[shot.set]
        # depth of field is decided per shot (blending sharp/blur every frame cost ~35 ms)
        if self.camera(shot).max_zoom >= 1.7:
            frame = cam.crop(S["blur"], BGS)
        elif cam.z < 1.3:
            frame = cam.crop(S["img1"], 1)          # 1x mip: no expensive 2x downscale for wide shots
        else:
            frame = cam.crop(S["img"], BGS)
        tp = math.floor(t * FPS / 2) * 2 / FPS          # characters on twos, camera on ones
        st = self.ep.robot.state(tp)
        st["t"] = tp
        bx, by = self.robot_xy(shot.set, st)
        # contact shadow (shrinks when hopping)
        hop = -st["hop"]
        sw = cam.s(330) * (1 - hop / 200)
        sh = cam.s(64) * (1 - hop / 200)
        sx, sy = cam.p(bx, by)
        if sw > 4:
            m = self.shadow.resize((int(sw), max(2, int(sh))), Image.BILINEAR)
            col = Image.new("RGB", m.size, S["shadow"][:3])
            m = m.point(lambda v: v * S["shadow"][3] // 255)
            frame.paste(col, (int(sx - sw / 2), int(sy - sh / 2)), m)
        # face texture
        (cur, prev) = self.ep.face_at(t)
        if face_switch and prev is not None and t - cur[1] < face_switch:
            cur = (dict(cur[0], switch=face_switch, switch_fade=True), cur[1])   # zoom-out: old content dissolves into the new
        eyes = st["eyes"]
        if self.mouth is not None:          # mouth only on the set view, only where eyes are drawn (draw_eyes)
            eyes = dict(eyes, mouth=self.mouth[min(len(self.mouth) - 1, int(round(tp * FPS)))])
        tex = face_texture(cur, prev, t, eyes)
        # robot layer (supersampled, only its on-screen bbox)
        corners = [cam.p(bx + BBOX[0], by + BBOX[1] + st["hop"]), cam.p(bx + BBOX[2], by + BBOX[3])]
        x0, y0 = max(0, int(corners[0][0])), max(0, int(corners[0][1]))
        x1, y1 = min(W, int(corners[1][0]) + 1), min(H, int(corners[1][1]) + 1)
        if x1 > x0 and y1 > y0:
            canvas = Image.new("RGBA", ((x1 - x0) * SS, (y1 - y0) * SS), (0, 0, 0, 0))

            def to_px(x, y):
                px, py = cam.p(x, y)
                return (px - x0) * SS, (py - y0) * SS

            draw_robot(canvas, st, (bx, by), to_px, cam.z * SS, tex)
            small = canvas.reduce(SS)
            frame.paste(small, (x0, y0), small)
        # room glow thrown by the face-screen
        g = S["glow"] * item_brightness(cur[0])
        if g > 0.02:
            gx, gy = cam.p(*screen_center_world(st, (bx, by)))
            gs = int(cam.s(760))
            if gs > 8:
                spr = self.glow.resize((gs, gs), Image.BILINEAR)
                if g < 1:
                    spr = Image.blend(Image.new("RGB", spr.size), spr, g)
                bx0, by0 = int(gx - gs / 2), int(gy - gs / 2)
                box = (max(0, bx0), max(0, by0), min(W, bx0 + gs), min(H, by0 + gs))
                if box[2] > box[0] and box[3] > box[1]:
                    reg = frame.crop(box)
                    spr = spr.crop((box[0] - bx0, box[1] - by0, box[2] - bx0, box[3] - by0))
                    frame.paste(ImageChops.add(reg, spr), box[:2])
        # floating panel
        pa = self.ep.panel_at(t)
        if pa is not None:
            self._panel(frame, cam, pa, st, (bx, by), t)
        # foreground parallax layers
        for sp, wx, wy, dep in S["fg"]:
            px, py = cam.p(wx, wy, dep)
            w, h = int(cam.s(sp.width / BGS, dep)), int(cam.s(sp.height / BGS, dep))
            if px > W or py > H or px + w < 0 or py + h < 0 or w < 2:
                continue
            spr = sp.resize((w, h), Image.BILINEAR)
            frame.paste(spr, (int(px), int(py)), spr)      # paste clips at the frame edges
        return frame

    def _panel(self, frame: Image.Image, cam: Cam, pa, st: dict, base_xy, t: float):
        cur, prev, side, appear = pa
        sgn = 1 if side == "right" else -1
        psz = cur[0].get("panel_size", PANEL_SIZE)
        wx, wy = base_xy[0] + sgn * panel_dx(psz), base_xy[1] + PANEL_DY + 6 * math.sin(t * 1.9)
        k = e_back(appear, 2.0) if appear < 1 else 1.0
        pw, ph = int(cam.s(psz[0]) * max(0.05, k)), int(cam.s(psz[1]) * max(0.05, k))
        if pw < 8:
            return
        # keep the panel inside the frame: shrink if wider than the safe area, then clamp its centre
        safe = 76
        if pw > W - 2 * safe:
            f = (W - 2 * safe) / pw
            pw, ph = int(pw * f), int(ph * f)
        spr = panel_sprite(cur, prev, t, (pw, ph), clamp(appear * 1.6))
        vis = spr.width * 0.8                      # the sprite has ~10% transparent padding per side
        if vis > W - 2 * safe:
            f = (W - 2 * safe) / vis
            pw, ph = int(pw * f), int(ph * f)
            spr = panel_sprite(cur, prev, t, (pw, ph), clamp(appear * 1.6))
            vis = spr.width * 0.8
        cx, cy = cam.p(wx, wy)
        cx_c = min(max(cx, safe + vis / 2), W - safe - vis / 2)
        if abs(cx_c - cx) > 0.3 * vis:     # panel really off-screen (e.g. camera still inside the face on a
            return                          # zoom-out): clamping it in would put it over the face (QC 2026-12-13)
        cx = cx_c
        cy = min(max(cy, 260 + spr.height / 2), H - 560 - spr.height / 2) if H - 560 - 260 > spr.height else cy
        # beam from the face-screen to the panel
        sx, sy = cam.p(*screen_center_world(st, base_xy))
        ex = cx - sgn * pw / 2
        beam_alpha = int(46 * clamp(appear * 1.5))
        if beam_alpha > 3:
            xs = [sx, ex]
            bx0, bx1 = int(min(xs)) - 4, int(max(xs)) + 4
            by0, by1 = int(min(sy, cy - ph / 2)) - 4, int(max(sy, cy + ph / 2)) + 4
            if bx1 > bx0 and by1 > by0:
                lay = Image.new("RGBA", (bx1 - bx0, by1 - by0), (0, 0, 0, 0))
                ImageDraw.Draw(lay).polygon([(sx - bx0, sy - 14 - by0), (ex - bx0, cy - ph * 0.42 - by0),
                                             (ex - bx0, cy + ph * 0.42 - by0), (sx - bx0, sy + 14 - by0)],
                                            fill=(*EYE, beam_alpha))
                frame.paste(lay, (bx0, by0), lay)
        x, y = int(cx - spr.width / 2), int(cy - spr.height / 2)
        self.panel_bounds.append(min(x + spr.width * 0.1, W - (x + spr.width * 0.9)))
        frame.paste(spr, (x, y), spr)

    def full_view(self, t: float, fc=None, face_t: float | None = None) -> Image.Image:
        """face_t: look the content up at this time (zoom-out keeps the previous shot's content on the
        fullscreen layer, otherwise the new eyes pop in opaque over it — LESSONS / QC 2026-12-13)."""
        cur, prev = self.ep.face_at(t if face_t is None else face_t)
        st = self.ep.robot.state(t)
        return fullscreen_frame(cur, prev, t, st["eyes"], fc).convert("RGB")

    # ------------------------------------------------------------ frame
    def frame(self, n: int) -> Image.Image:
        ep = self.ep
        t = n / FPS
        shot = ep.shot_at(t)
        prev = ep.shots[shot.index - 1] if shot.index > 0 else None
        u = (t - shot.start) / shot.tz
        if shot.view == "fullscreen":
            fc = self.fullcam(shot).at(t)
            img = self.full_view(t, fc)
            if shot.transition == "screen_zoom" and prev is not None and prev.view == "set" and u < 1:
                base = self.camera(prev).at(t)
                tx, ty, tz = self.screen_target(prev, t, fc)
                k = e_inout(u / 0.6)        # camera arrives before the dissolve starts: no double image
                zc = Cam.make(lerp(base.cx, tx, k), lerp(base.cy, ty, k),
                              math.exp(lerp(math.log(base.z), math.log(tz), k)))
                img = Image.blend(self.set_view(prev, t, zc), img, smooth((u - 0.6) / 0.4))
        else:
            cam = self.camera(shot).at(t)
            if shot.transition == "screen_zoom" and prev is not None and prev.view == "fullscreen" and u < 1:
                fc = self.fullcam(prev).at(t)
                tx, ty, tz = self.screen_target(shot, t, fc)
                k = e_inout((u - 0.4) / 0.6)  # camera holds on the screen until the dissolve is done
                cam = Cam.make(lerp(tx, cam.cx, k), lerp(ty, cam.cy, k), math.exp(lerp(math.log(tz), math.log(cam.z), k)))
                img = self.set_view(shot, t, cam, face_switch=0.6 * shot.tz)
                img = Image.blend(self.full_view(t, fc, face_t=shot.start - 1e-3), img, smooth(u / 0.4))
            else:
                img = self.set_view(shot, t, cam)
        if shot.transition == "fade" and prev is not None and t - shot.start < 0.3:
            pimg = self.full_view(t, self.fullcam(prev).at(t)) if prev.view == "fullscreen" else self.set_view(prev, t, self.camera(prev).at(t))
            img = Image.blend(pimg, img, smooth((t - shot.start) / 0.3))
        strength = 0.62 if self.sets[shot.set]["tone"] == "night" else 0.8
        img = ImageChops.multiply(img, self._vignette(strength))
        # overlays
        if self.brand is not None:
            img.paste(self.brand, (0, 130), self.brand)
        tt = ep.overlays.get("title")
        if self.title is not None and t < tt.get("until", 2.5) + 0.3:
            a = 1 - clamp((t - tt.get("until", 2.5)) / 0.3)
            spr = self.title if a >= 1 else self._alpha(self.title, a)
            img.paste(spr, (0, 170 - int(12 * e_out(t / 2.5))), spr)
        badge = ep.overlays.get("badge")
        if badge:
            d = ImageDraw.Draw(img, "RGBA")
            f = ui_font(30)
            w = d.textlength(badge, font=f)
            d.rounded_rectangle([60, 200, 60 + w + 44, 252], 14, fill=(0, 0, 0, 150), outline=(255, 255, 255, 90), width=2)
            d.text((82, 206), badge, font=f, fill=(255, 255, 255, 230))
        ec = ep.overlays.get("endcard")
        if ec and t >= ec["at"]:
            self._endcard(img, ec, t - ec["at"])
        if self.caps is not None and shot.captions:
            self.caps.draw(img, t)
        return img

    def _endcard(self, img: Image.Image, ec: dict, tl: float):
        """Final card over the set: disclosure lines, brand, handle (fades/slides in over 0.35 s)."""
        k = e_out(tl / 0.35)
        lay = Image.new("RGBA", (W, 620), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        d.rounded_rectangle([70, 20, W - 70, 600], 44, fill=(9, 13, 24, 205), outline=(*EYE, 160), width=3)
        y = 110
        for i, line in enumerate(ec.get("lines", [])):
            f = ui_font(56 if i == 0 else 44)
            while d.textlength(line, font=f) > W - 220 and f.size > 28:
                f = ui_font(f.size - 2)
            d.text((W / 2, y), line, font=f, fill=(245, 248, 255, 255) if i == 0 else (*EYE, 255), anchor="mm")
            y += 96
        d.text((W / 2, y + 60), ec.get("brand", "NeuroTech RU"), font=num_font(84), fill=(*BLUE, 255), anchor="mm")
        if ec.get("handle"):
            d.text((W / 2, y + 150), ec["handle"], font=ui_font(44), fill=(229, 231, 235, 255), anchor="mm")
        if k < 1:
            lay = self._alpha(lay, k)
        img.paste(lay, (0, int(ec.get("y", 240)) + int(30 * (1 - k))), lay)   # endcard "y": top of the card layer

    @staticmethod
    def _alpha(img: Image.Image, a: float) -> Image.Image:
        out = img.copy()
        out.putalpha(out.getchannel("A").point(lambda v: int(v * a)))
        return out


# ---------------------------------------------------------------- workers
_R: Renderer | None = None


def _init(ep_dir: str, estimate: bool = False):
    global _R
    _R = Renderer(Path(ep_dir), estimate)


def _chunk(args):
    a, b, out, crf = args
    proc = subprocess.Popen([ffbin("ffmpeg"), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                             "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium",
                             "-crf", str(crf), "-maxrate", "1200k", "-bufsize", "1200k", "-g", "60",
                             "-pix_fmt", "yuv420p", "-threads", "2", out], stdin=subprocess.PIPE)
    t0 = time.time()
    for n in range(a, b):
        proc.stdin.write(_R.frame(n).tobytes())
    proc.stdin.close()
    proc.wait()
    m = _R.caps.min_margin if _R.caps else 9999
    pm = min(_R.panel_bounds) if _R.panel_bounds else 9999
    return {"frames": b - a, "sec": time.time() - t0, "caption_margin": m, "panel_margin": pm}


def preview(ep_dir: Path, times: list[float] | None, estimate: bool = False):
    r = Renderer(ep_dir, estimate)
    outdir = VIDEOS / r.ep.id
    outdir.mkdir(parents=True, exist_ok=True)
    nmax = int(math.ceil(r.ep.duration * FPS)) - 1
    if not times:
        times = sorted({0.0, *(s.start + 0.4 for s in r.ep.shots), *(s.start + s.tz / 2 for s in r.ep.shots
                                                                       if s.transition != "cut"), nmax / FPS})
    paths = []
    for t in times:
        n = min(nmax, int(round(t * FPS)))
        t0 = time.time()
        img = r.frame(n)
        p = outdir / f"preview_{n / FPS:05.2f}.png"
        img.save(p)
        paths.append(str(p))
        print(f"  {p.name}  {1000 * (time.time() - t0):.0f} ms")
    for w in r.ep.warnings:
        print("WARNING:", w)
    if r.caps:
        print(f"caption min side margin: {r.caps.min_margin:.0f} px")
    if r.panel_bounds:
        print(f"panel min side margin: {min(r.panel_bounds):.0f} px")
    return paths


def render(ep_dir: Path, workers: int = 4, crf: int = 23) -> dict:
    t_start = time.time()
    r = Renderer(ep_dir)                      # builds/caches sets once before the workers start
    ep = r.ep
    outdir = VIDEOS / ep.id
    outdir.mkdir(parents=True, exist_ok=True)
    nframes = int(math.ceil(ep.duration * FPS))
    step = math.ceil(nframes / workers)
    parts = [(i, min(nframes, i + step), str(outdir / f"_seg{k}.mp4"), crf)
             for k, i in enumerate(range(0, nframes, step))]
    print(f"{ep.id}: {ep.duration:.2f}s, {nframes} frames, {len(ep.shots)} shots, {workers} workers")
    ctx = mp.get_context("spawn")
    with ctx.Pool(workers, initializer=_init, initargs=(str(ep_dir),)) as pool:
        stats = pool.map(_chunk, parts)
    t_video = time.time() - t_start
    lst = outdir / "_segs.txt"
    lst.write_text("".join(f"file '{Path(p[2]).name}'\n" for p in parts), encoding="utf-8")
    video = outdir / "_video.mp4"
    subprocess.run([ffbin("ffmpeg"), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-c", "copy", str(video)], check=True)
    # audio
    lib = ep.audio.get("sfx_library", {})
    sfx = []
    for t, name, g in ep.sfx:
        p = audio_mod.resolve_sfx(name, lib)
        if p is None:
            ep.warnings.append(f"sfx {name!r} not found, skipped")
            continue
        sfx.append((max(0.0, t), p, g))
    room = ep.audio.get("room_tone", "auto")
    room_p = "auto" if room == "auto" else audio_path(ep, "room_tone")
    wav = outdir / "_mix.wav"
    loud = audio_mod.mix(wav, ep.duration, audio_path(ep, "narration"), sfx, room_p,
                         ep.audio.get("room_gain_db", -30 if room == "auto" else -14),
                         0.0 + ep.audio.get("narration_offset", 0.0),
                         audio_path(ep, "music"), ep.audio.get("music_gain_db", -20))
    final = outdir / "final.mp4"
    try:                                       # a player holding final.mp4 open (Windows lock) must not lose the render
        if final.exists():
            open(final, "r+b").close()
    except PermissionError:
        final = outdir / "final.pending.mp4"
        ep.warnings.append("final.mp4 is locked by another program (player?): output written to final.pending.mp4, "
                           "replace final.mp4 with it after closing the player")

    def mux(src: Path):
        subprocess.run([ffbin("ffmpeg"), "-y", "-loglevel", "error", "-i", str(src), "-i", str(wav), "-map", "0:v",
                        "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
                        "-t", f"{ep.duration:.3f}", "-movflags", "+faststart", str(final)], check=True)

    mux(video)
    if final.stat().st_size > MAX_BYTES:      # one safety re-encode with a higher crf
        print(f"final.mp4 is {final.stat().st_size / 1e6:.2f} MB > 9.5 MB, re-encoding with crf {crf + 3}")
        re_v = outdir / "_video_re.mp4"
        subprocess.run([ffbin("ffmpeg"), "-y", "-loglevel", "error", "-i", str(video), "-c:v", "libx264",
                        "-preset", "medium", "-crf", str(crf + 3), "-maxrate", "1000k", "-bufsize", "2000k",
                        "-pix_fmt", "yuv420p", str(re_v)], check=True)
        mux(re_v)
        re_v.unlink(missing_ok=True)
    for p in parts:
        Path(p[2]).unlink(missing_ok=True)
    for p in (lst, video, wav):
        p.unlink(missing_ok=True)
    report = {
        "episode": ep.id, "duration_s": round(ep.duration, 3), "frames": nframes,
        "render_s": round(time.time() - t_start, 1), "video_s": round(t_video, 1),
        "ms_per_frame_worker": round(1000 * sum(s["sec"] for s in stats) / nframes, 1),
        "size_mb": round(final.stat().st_size / 1024 / 1024, 2), "loudness": loud,
        "caption_min_margin_px": round(min(s["caption_margin"] for s in stats), 1),
        "panel_min_margin_px": round(min(s["panel_margin"] for s in stats), 1),
        "warnings": ep.warnings, "output": str(final.relative_to(ROOT)),
    }
    (outdir / "render_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    return report


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("episode_dir")
    ap.add_argument("--preview", nargs="?", const="auto", default=None,
                    help="save preview PNGs only; optional comma-separated seconds")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--crf", type=int, default=23)
    ap.add_argument("--estimate-words", action="store_true",
                    help="preview without words.json: estimated timings from the script (never for release)")
    args = ap.parse_args()
    ep_dir = Path(args.episode_dir)
    if not ep_dir.is_absolute():
        ep_dir = (Path.cwd() / ep_dir) if (Path.cwd() / ep_dir).exists() else ROOT / ep_dir
    if not (ep_dir / "shots.json").exists():
        sys.exit(f"no shots.json in {ep_dir}")
    if args.preview is not None:
        times = None if args.preview == "auto" else [float(x) for x in args.preview.split(",") if x.strip()]
        preview(ep_dir, times, args.estimate_words)
        return
    rep = render(ep_dir, args.workers, args.crf)
    print(json.dumps(rep, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
