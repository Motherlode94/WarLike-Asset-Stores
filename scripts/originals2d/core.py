"""WarLike Originals 2D — shared procedural toolkit.

Every sprite is drawn as vector SVG by code, rasterised with rsvg-convert, then packed
into one PNG grid per asset. Animated assets are written in the format WarLike Engine
already imports: ``warlike.animated.sprites.v1`` (PNG + ``.sprites.json``, read by
js/core/animated-sprites.js). Static atlases (tilesets, icons, props) are one PNG grid +
a JSON that lists every cell.

Nothing here downloads anything: the output depends only on the code and the seeds.
"""
from __future__ import annotations

import hashlib
import io
import json
import math
import os
import random
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image

try:  # optional, lossless
    import oxipng  # type: ignore
except Exception:  # pragma: no cover
    oxipng = None

ROOT = Path(__file__).resolve().parents[2]
OUT_ROOT = ROOT / "assets" / "free" / "warlike-originals-2d"
STORE_PREFIX = "./assets/free/warlike-originals-2d"
PX_PER_METER = 64
MAX_ENGINE_PNG = 1024 * 1024  # Engine refuses sprite sheets above 1 MB
GENERATOR_VERSION = 1

# --------------------------------------------------------------------------- colour


def hex_rgb(c: str):
    c = c.lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def rgb_hex(r, g, b):
    clamp = lambda v: max(0, min(255, int(round(v))))
    return "#%02x%02x%02x" % (clamp(r), clamp(g), clamp(b))


def mix(a: str, b: str, t: float) -> str:
    if a.startswith("url(") or a == "none":
        return a
    ra, rb = hex_rgb(a), hex_rgb(b)
    return rgb_hex(*(ra[i] + (rb[i] - ra[i]) * t for i in range(3)))


def shade(c: str, k: float) -> str:
    """k<0 darkens toward a cool shadow, k>0 lightens toward a warm light."""
    return mix(c, "#1a1426", -k) if k < 0 else mix(c, "#fff6e6", k)


OUTLINE = "#1b1722"

# --------------------------------------------------------------------------- svg helpers


def f(v: float) -> str:
    s = "%.2f" % v
    return s.rstrip("0").rstrip(".") if "." in s else s


def pts(points) -> str:
    return " ".join(f"{f(x)},{f(y)}" for x, y in points)


def path_d(points, closed=True) -> str:
    if not points:
        return ""
    d = "M" + " L".join(f"{f(x)} {f(y)}" for x, y in points)
    return d + (" Z" if closed else "")


def smooth_d(points, closed=True, tension=0.5) -> str:
    """Catmull-Rom spline through points, as cubic Béziers."""
    n = len(points)
    if n < 3:
        return path_d(points, closed)
    P = points
    get = (lambda i: P[i % n]) if closed else (lambda i: P[max(0, min(n - 1, i))])
    segs = n if closed else n - 1
    d = f"M{f(P[0][0])} {f(P[0][1])}"
    for i in range(segs):
        p0, p1, p2, p3 = get(i - 1), get(i), get(i + 1), get(i + 2)
        c1 = (p1[0] + (p2[0] - p0[0]) * tension / 3, p1[1] + (p2[1] - p0[1]) * tension / 3)
        c2 = (p2[0] - (p3[0] - p1[0]) * tension / 3, p2[1] - (p3[1] - p1[1]) * tension / 3)
        d += f" C{f(c1[0])} {f(c1[1])} {f(c2[0])} {f(c2[1])} {f(p2[0])} {f(p2[1])}"
    return d + (" Z" if closed else "")


def poly(points, fill, stroke=OUTLINE, sw=1.6, extra="") -> str:
    s = f' stroke="{stroke}" stroke-width="{f(sw)}" stroke-linejoin="round"' if stroke else ""
    return f'<path d="{path_d(points)}" fill="{fill}"{s}{extra}/>'


def blob(points, fill, stroke=OUTLINE, sw=1.6, tension=0.5, extra="") -> str:
    s = f' stroke="{stroke}" stroke-width="{f(sw)}" stroke-linejoin="round"' if stroke else ""
    return f'<path d="{smooth_d(points, True, tension)}" fill="{fill}"{s}{extra}/>'


def line(a, b, color, w, cap="round", extra="") -> str:
    return (f'<line x1="{f(a[0])}" y1="{f(a[1])}" x2="{f(b[0])}" y2="{f(b[1])}" stroke="{color}" '
            f'stroke-width="{f(w)}" stroke-linecap="{cap}"{extra}/>')


def polyline(points, color, w, cap="round", extra="") -> str:
    return (f'<polyline points="{pts(points)}" fill="none" stroke="{color}" stroke-width="{f(w)}" '
            f'stroke-linecap="{cap}" stroke-linejoin="round"{extra}/>')


def circle(c, r, fill, stroke=OUTLINE, sw=1.6, extra="") -> str:
    s = f' stroke="{stroke}" stroke-width="{f(sw)}"' if stroke else ""
    return f'<circle cx="{f(c[0])}" cy="{f(c[1])}" r="{f(r)}" fill="{fill}"{s}{extra}/>'


def ellipse(c, rx, ry, fill, stroke=OUTLINE, sw=1.6, rot=0.0, extra="") -> str:
    s = f' stroke="{stroke}" stroke-width="{f(sw)}"' if stroke else ""
    t = f' transform="rotate({f(rot)} {f(c[0])} {f(c[1])})"' if rot else ""
    return f'<ellipse cx="{f(c[0])}" cy="{f(c[1])}" rx="{f(rx)}" ry="{f(ry)}" fill="{fill}"{s}{t}{extra}/>'


def rect(x, y, w, h, fill, stroke=OUTLINE, sw=1.6, r=0.0, extra="") -> str:
    s = f' stroke="{stroke}" stroke-width="{f(sw)}" stroke-linejoin="round"' if stroke else ""
    rr = f' rx="{f(r)}"' if r else ""
    return f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}"{rr} fill="{fill}"{s}{extra}/>'


def group(body: str, tx=0.0, ty=0.0, rot=0.0, sx=1.0, sy=1.0, rc=(0, 0), opacity=1.0) -> str:
    t = []
    if tx or ty:
        t.append(f"translate({f(tx)} {f(ty)})")
    if rot:
        t.append(f"rotate({f(rot)} {f(rc[0])} {f(rc[1])})")
    if sx != 1 or sy != 1:
        t.append(f"scale({f(sx)} {f(sy)})")
    attrs = f' transform="{" ".join(t)}"' if t else ""
    if opacity < 1:
        attrs += f' opacity="{f(opacity)}"'
    return f"<g{attrs}>{body}</g>"


def capsule(a, b, w, fill, outline=OUTLINE, ow=1.6, light=None, cap="round") -> str:
    """A limb segment: outline, base and a cylindrical highlight toward the light."""
    s = line(a, b, outline, w + 2 * ow, cap) + line(a, b, fill, w, cap)
    if light and w >= 3:
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L, dx / L  # left normal
        if ny > 0:  # light from above: use the normal pointing up
            nx, ny = -nx, -ny
        o = w * 0.18
        s += line((a[0] + nx * o, a[1] + ny * o), (b[0] + nx * o, b[1] + ny * o), light, w * 0.42, cap)
    return s


def lerp(a, b, t):
    return a + (b - a) * t


def lerp2(p, q, t):
    return (lerp(p[0], q[0], t), lerp(p[1], q[1], t))


def polar(origin, length, angle_deg):
    """Point at `length` from origin; angle 0 points down (+y), positive turns toward +x."""
    a = math.radians(angle_deg)
    return (origin[0] + length * math.sin(a), origin[1] + length * math.cos(a))


def ik2(root, target, l1, l2, bend=1):
    """Two-bone IK. Returns (elbow, end) with the elbow bent to the `bend` side."""
    dx, dy = target[0] - root[0], target[1] - root[1]
    d = max(1e-3, min(l1 + l2 - 1e-3, math.hypot(dx, dy)))
    base = math.atan2(dy, dx)
    cos_a = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
    a = math.acos(max(-1, min(1, cos_a)))
    ang = base - bend * a
    elbow = (root[0] + l1 * math.cos(ang), root[1] + l1 * math.sin(ang))
    end = (root[0] + d * math.cos(base), root[1] + d * math.sin(base))
    return elbow, end


def rng(*seed) -> random.Random:
    h = hashlib.sha256(("|".join(map(str, seed))).encode()).hexdigest()
    return random.Random(int(h[:16], 16))


# --------------------------------------------------------------------------- rasterising


def svg_document(width, height, body, defs="") -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}">' + (f"<defs>{defs}</defs>" if defs else "") + body + "</svg>")


def cell_svg(body, x, y, w, h) -> str:
    return f'<svg x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" viewBox="0 0 {f(w)} {f(h)}" overflow="hidden">{body}</svg>'


def rasterise(svg: str) -> Image.Image:
    proc = subprocess.run(["rsvg-convert", "--format=png"], input=svg.encode(), capture_output=True, check=True)
    return Image.open(io.BytesIO(proc.stdout)).convert("RGBA")


def png_bytes(img: Image.Image) -> bytes:
    # Clean colour under fully transparent pixels: smaller files, no halo when filtered.
    if img.mode == "RGBA":
        clean = Image.new("RGBA", img.size, (0, 0, 0, 0))
        alpha = img.getchannel("A")
        clean.paste(img, mask=alpha.point(lambda a: 255 if a else 0))
        img = clean
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    data = buf.getvalue()
    if oxipng is not None:
        try:
            data = oxipng.optimize_from_memory(data, level=3)
        except Exception:
            pass
    return data


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# --------------------------------------------------------------------------- sheets


@dataclass
class Clip:
    name: str
    frames: list  # svg bodies drawn in a cell-sized coordinate system
    fps: float = 10
    loop: bool = True
    durations: list | None = None


@dataclass
class AnimatedSheet:
    """One animated asset: all its clips packed into one grid PNG."""
    slug: str
    name: str
    cell_w: int
    cell_h: int
    pivot: tuple  # normalised (x, y) inside a cell — the foot / ground contact point
    clips: list = field(default_factory=list)
    columns: int = 8
    defs: str = ""
    meta: dict = field(default_factory=dict)

    def add(self, name, frames, fps=10, loop=True, durations=None):
        self.clips.append(Clip(name, frames, fps, loop, durations))
        return self

    align_rows: bool = False
    dedupe: bool = False  # identical frames share one cell (opt-in: older collections keep their exact layout)
    # Material masks: the same frames drawn with each material slot in a key colour
    # (slot 1 → #ff0000, slot 2 → #00ff00, slot 3 → #0000ff). See material_mask().
    key_frames: list | None = None
    key_defs: str = ""
    materials: list | None = None  # [{id, label, default}]
    post: object = None  # optional colour grading applied to the rendered sheet (after the material mask)
    sockets: dict | None = None  # {name: {clips: {clip: [{x, y, angle} | None per frame]}}} in cell pixels

    def layout(self):
        """Clips follow each other in reading order (optionally each on a new row). With `dedupe`, a frame identical to
        an earlier one (and with the same key frame) reuses that cell: the clip sequence points at it twice."""
        index, cells = {}, []
        cursor, flat_i, seen = 0, 0, {}
        for clip in self.clips:
            if self.align_rows and cursor % self.columns:
                cursor += self.columns - cursor % self.columns
            seq = []
            for frame in clip.frames:
                kf = self.key_frames[flat_i] if self.key_frames is not None and flat_i < len(self.key_frames) else None
                flat_i += 1
                sig = (frame, kf)
                if self.dedupe and sig in seen:
                    seq.append(seen[sig])
                    continue
                seen[sig] = cursor
                seq.append(cursor)
                cells.append((cursor, frame, kf))
                cursor += 1
            index[clip.name] = seq
        rows = max(1, math.ceil(cursor / self.columns))
        return index, cells, rows

    def render_keyed(self):
        """The key-colour pass, laid out exactly like render()."""
        index, cells, rows = self.layout()
        assert self.key_frames is not None and len(self.key_frames) == sum(len(c.frames) for c in self.clips)
        W, H = self.cell_w * self.columns, self.cell_h * rows
        body = "".join(cell_svg(kf, (c % self.columns) * self.cell_w, (c // self.columns) * self.cell_h, self.cell_w, self.cell_h)
                       for c, _, kf in cells)
        return rasterise(svg_document(W, H, body, self.key_defs or self.defs))

    def render(self):
        index, cells, rows = self.layout()
        W, H = self.cell_w * self.columns, self.cell_h * rows
        # each cell is a nested <svg>: it clips its content, nothing bleeds into the neighbour
        body = "".join(cell_svg(frame, (c % self.columns) * self.cell_w, (c // self.columns) * self.cell_h,
                                self.cell_w, self.cell_h) for c, frame, _ in cells)
        return rasterise(svg_document(W, H, body, self.defs)), index, rows


KEY_COLORS = ("#ff0000", "#00ff00", "#0000ff")


def material_mask(base: Image.Image, keyed: Image.Image) -> Image.Image:
    """RGB = weight of material slots 1/2/3 per pixel, A = the sprite's alpha.

    A pixel belongs to a slot when the keyed render differs from the normal one; the slot is
    the dominant channel of the keyed colour (key colours are pure red / green / blue, the
    rig only shades them toward dark or light, so the dominant channel survives).
    """
    import numpy as np
    a = np.asarray(base, dtype=np.int16)
    b = np.asarray(keyed, dtype=np.int16)
    diff = np.abs(a[..., :3] - b[..., :3]).sum(axis=2)
    weight = np.clip(diff / 60.0, 0, 1)
    rgb = b[..., :3]
    dom = rgb.argmax(axis=2)
    # a key colour is saturated: its dominant channel clearly exceeds the two others
    srt = np.sort(rgb, axis=2)
    sat = (srt[..., 2] - srt[..., 1]) > 24
    out = np.zeros(a.shape, dtype=np.uint8)
    for ch in range(3):
        m = (dom == ch) & sat
        out[..., ch] = np.where(m, (weight * 255).astype(np.uint8), 0)
    out[..., 3] = np.where((out[..., :3].max(axis=2) > 0), a[..., 3], 0).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def animated_json(sheet: AnimatedSheet, image_name: str, index: dict, rows: int) -> dict:
    clips = []
    for clip in sheet.clips:
        seq = index[clip.name]
        dur = clip.durations if clip.durations and len(clip.durations) == len(seq) else [1] * len(seq)
        clips.append({"name": clip.name, "frames": len(seq), "fps": clip.fps, "loop": clip.loop,
                      "grid": {"columns": sheet.columns, "rows": rows, "sequence": seq, "durations": dur}})
    first = clips[0]
    return {
        "schema": "warlike.animated.sprites.v1",
        "image": image_name,
        "cell": {"width": sheet.cell_w, "height": sheet.cell_h},
        "transparent": True,
        "spriteAnimation2d": {"enabled": True, "frames": first["frames"], "fps": first["fps"], "loop": first["loop"],
                              "grid": dict(first["grid"]), "clips": clips, "activeClip": first["name"]},
    }


@dataclass
class Atlas:
    """Static cells (tiles, icons, props, building variants) in one grid PNG."""
    slug: str
    name: str
    cell_w: int
    cell_h: int
    columns: int
    cells: list = field(default_factory=list)  # dicts: {name, svg, ...meta}
    defs: str = ""
    meta: dict = field(default_factory=dict)

    def add(self, name, svg, **meta):
        self.cells.append({"name": name, "svg": svg, **meta})
        return len(self.cells) - 1

    def render(self):
        rows = max(1, math.ceil(len(self.cells) / self.columns))
        W, H = self.cell_w * self.columns, self.cell_h * rows
        body = "".join(cell_svg(c["svg"], (i % self.columns) * self.cell_w, (i // self.columns) * self.cell_h,
                                self.cell_w, self.cell_h) for i, c in enumerate(self.cells))
        return rasterise(svg_document(W, H, body, self.defs)), rows


# --------------------------------------------------------------------------- collection writer


class Collection:
    """Writes one collection folder: PNGs, JSON, catalogue manifest and recipe."""

    def __init__(self, cid: str, name: str, game: str, art_direction: str, perspective_note: str = ""):
        self.cid, self.name, self.game, self.art = cid, name, game, art_direction
        self.dir = OUT_ROOT / cid
        self.entries: list = []
        self.files: list = []
        self.recipes: list = []
        self.note = perspective_note
        self.previews: list = []  # (label, image) for the contact sheet
        self.ppm = PX_PER_METER

    def _write(self, rel: str, data: bytes):
        p = self.dir / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        self.files.append(rel)
        return p

    def write_animated(self, sheet: AnimatedSheet, *, category, kind, perspective, family, tags=(),
                       faction=None, variant=None, recipe=None, collider=None, facing="right", scale_m=None):
        img, index, rows = sheet.render()
        data = png_bytes(img)
        if len(data) > MAX_ENGINE_PNG:
            raise RuntimeError(f"{sheet.slug}: {len(data)} bytes, above the 1 MB Engine import limit")
        sub = perspective
        png_rel = f"{sub}/{sheet.slug}.png"
        json_rel = f"{sub}/{sheet.slug}.sprites.json"
        self._write(png_rel, data)
        doc = animated_json(sheet, f"{sheet.slug}.png", index, rows)
        pivot = {"x": round(sheet.pivot[0], 4), "y": round(sheet.pivot[1], 4)}
        doc["warlikeOriginals"] = {
            "id": self.asset_id(sheet.slug), "collection": self.cid, "game": self.game, "perspective": perspective,
            "pivot": pivot, "pixelsPerMeter": self.ppm, "facing": facing,
            "collider": collider, "generator": f"scripts/originals2d (v{GENERATOR_VERSION})", "license": "CC0-1.0",
        }
        if sheet.meta:  # light presets… (kept in the Engine JSON and in the catalogue entry)
            doc["warlikeOriginals"].update(sheet.meta)
        if sheet.sockets:  # read by WarLike Engine's Sprite Socket 2D (js/core/sprite-sockets-2d.js)
            doc["sockets"] = sheet.sockets
        mat_entry = None
        raw = img
        if sheet.post is not None:
            img = sheet.post(raw)
            data = png_bytes(img)
            if len(data) > MAX_ENGINE_PNG:
                raise RuntimeError(f"{sheet.slug}: {len(data)} bytes after grading, above the 1 MB Engine import limit")
            (self.dir / png_rel).write_bytes(data)
        if sheet.key_frames is not None and sheet.materials:
            mask = material_mask(raw, sheet.render_keyed())
            mdata = png_bytes(mask)
            mask_rel = f"{sub}/{sheet.slug}.materials.png"
            self._write(mask_rel, mdata)
            mat_entry = {"mask": f"{sheet.slug}.materials.png", "encoding": "rgb-slot-weights",
                         "slots": [{"channel": "rgb"[i], **m} for i, m in enumerate(sheet.materials)],
                         "recolor": "pixel = mix(pixel, colour × luminance(pixel) / luminance(default), weight)"}
            doc["warlikeOriginals"]["materials"] = mat_entry
        self._write(json_rel, (json.dumps(doc, ensure_ascii=False, indent=1) + "\n").encode())
        clips = {c["name"]: {"sequence": c["grid"]["sequence"], "fps": c["fps"], "loop": c["loop"],
                             "durations": c["grid"]["durations"]}
                 for c in doc["spriteAnimation2d"]["clips"]}
        entry = self._entry(sheet.slug, sheet.name, category, kind, perspective, family, tags, faction, variant,
                            png_rel, img.size, data)
        entry.update({
            "animation": doc["spriteAnimation2d"]["activeClip"],
            "sheet": {"json": f"{STORE_PREFIX}/{self.cid}/{json_rel}", "cell": {"width": sheet.cell_w, "height": sheet.cell_h},
                      "columns": sheet.columns, "rows": rows, "pivot": pivot, "clips": clips},
            "collider": collider, "facing": facing,
        })
        if sheet.meta:
            entry.update(sheet.meta)
        if sheet.sockets:
            entry["sockets"] = {n: sorted(v["clips"]) for n, v in sheet.sockets.items()}
        if mat_entry:
            entry["materials"] = {"mask": f"{STORE_PREFIX}/{self.cid}/{sub}/{sheet.slug}.materials.png",
                                  "slots": mat_entry["slots"]}
        if scale_m:
            entry["realSizeMeters"] = scale_m
        self.entries.append(entry)
        if recipe is not None:
            self.recipes.append({"id": entry["id"], **recipe})
        first = img.crop((0, 0, sheet.cell_w, sheet.cell_h))
        self.previews.append((sheet.name, first))
        return entry

    def write_atlas(self, atlas: Atlas, *, category, kind, perspective, family, tags=(), tile=None, recipe=None,
                    faction=None, variant=None):
        img, rows = atlas.render()
        data = png_bytes(img)
        if len(data) > MAX_ENGINE_PNG:
            raise RuntimeError(f"{atlas.slug}: {len(data)} bytes, above the 1 MB Engine import limit")
        png_rel = f"{perspective}/{atlas.slug}.png"
        json_rel = f"{perspective}/{atlas.slug}.atlas.json"
        self._write(png_rel, data)
        cells = []
        for i, c in enumerate(atlas.cells):
            cells.append({k: v for k, v in c.items() if k != "svg"} | {
                "index": i, "rect": {"x": (i % atlas.columns) * atlas.cell_w, "y": (i // atlas.columns) * atlas.cell_h,
                                     "width": atlas.cell_w, "height": atlas.cell_h}})
        doc = {"schema": "warlike.originals.atlas.v1", "id": self.asset_id(atlas.slug), "name": atlas.name,
               "image": f"{atlas.slug}.png", "cell": {"width": atlas.cell_w, "height": atlas.cell_h},
               "columns": atlas.columns, "rows": rows, "perspective": perspective, "pixelsPerMeter": self.ppm,
               "cells": cells, "license": "CC0-1.0", **atlas.meta}
        if tile:
            doc["tilemap2d"] = tile
        self._write(json_rel, (json.dumps(doc, ensure_ascii=False, indent=1) + "\n").encode())
        entry = self._entry(atlas.slug, atlas.name, category, kind, perspective, family, tags, faction, variant,
                            png_rel, img.size, data)
        entry["atlas"] = {"json": f"{STORE_PREFIX}/{self.cid}/{json_rel}", "cell": {"width": atlas.cell_w, "height": atlas.cell_h},
                          "columns": atlas.columns, "rows": rows, "count": len(atlas.cells),
                          "names": [c["name"] for c in atlas.cells]}
        if tile:
            entry["tilemap2d"] = tile
        self.entries.append(entry)
        if recipe is not None:
            self.recipes.append({"id": entry["id"], **recipe})
        self.previews.append((atlas.name, img if img.width <= 1024 else img.resize((1024, int(img.height * 1024 / img.width)))))
        return entry

    def write_image(self, slug, name, img: Image.Image, *, category, kind, perspective, family, tags=(), meta=None,
                    recipe=None):
        data = png_bytes(img)
        png_rel = f"{perspective}/{slug}.png"
        self._write(png_rel, data)
        entry = self._entry(slug, name, category, kind, perspective, family, tags, None, None, png_rel, img.size, data)
        if meta:
            entry.update(meta)
        self.entries.append(entry)
        if recipe is not None:
            self.recipes.append({"id": entry["id"], **recipe})
        self.previews.append((name, img))
        return entry

    def asset_id(self, slug):
        return f"free-wlo2d-{self.cid}-{slug}"

    def _entry(self, slug, name, category, kind, perspective, family, tags, faction, variant, png_rel, size, data):
        persp_label = {"side": "2D de profil", "topdown": "2D vue de dessus", "iso": "2.5D isométrique",
                       "ui": "Interface", "fx": "Effets"}.get(perspective, perspective)
        e = {
            "id": self.asset_id(slug), "name": name, "category": category, "kind": kind,
            "pack": f"wlo2d-{self.cid}", "packName": f"WarLike Originals 2D · {self.name}",
            "game": self.game, "family": family, "perspective": perspective, "perspectiveLabel": persp_label,
            "tags": list(tags), "sourceType": "png", "spriteUrl": f"{STORE_PREFIX}/{self.cid}/{png_rel}",
            "width": size[0], "height": size[1], "license": "CC0-1.0", "author": "WarLike Originals",
            "sourceUrl": "https://github.com/Motherlode94/WarLike-Asset-Stores", "sha256": sha256(data), "bytes": len(data),
        }
        if faction:
            e["faction"] = faction
        if variant:
            e["variant"] = variant
        return e

    def contact_sheet(self, thumb=128, columns=10):
        items = self.previews
        rows = math.ceil(len(items) / columns)
        label_h = 16
        sheet = Image.new("RGBA", (columns * thumb, rows * (thumb + label_h)), (34, 38, 48, 255))
        from PIL import ImageDraw, ImageFont
        draw = ImageDraw.Draw(sheet)
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 10)
        except Exception:
            font = ImageFont.load_default()
        for i, (label, img) in enumerate(items):
            x, y = (i % columns) * thumb, (i // columns) * (thumb + label_h)
            im = img.copy()
            im.thumbnail((thumb - 6, thumb - 6))
            sheet.alpha_composite(im, (x + (thumb - im.width) // 2, y + (thumb - im.height) // 2))
            draw.text((x + 3, y + thumb + 2), label[:22], fill=(220, 226, 236, 255), font=font)
        return sheet

    def finish(self, extra_readme=""):
        cover = self.contact_sheet()
        self._write("preview.png", png_bytes(cover))
        manifest = sorted(self.entries, key=lambda e: e["id"])
        self._write("sprites.json", (json.dumps(manifest, ensure_ascii=False, indent=1) + "\n").encode())
        recipe = {"schema": "warlike.originals.recipes.v1", "collection": self.cid, "generator": "scripts/originals2d",
                  "generatorVersion": GENERATOR_VERSION, "pixelsPerMeter": self.ppm, "assets": self.recipes}
        self._write("recipes.json", (json.dumps(recipe, ensure_ascii=False, indent=1) + "\n").encode())
        info = {"schema": "warlike.originals.collection.v1", "id": self.cid, "name": self.name, "game": self.game,
                "artDirection": self.art, "note": self.note, "pixelsPerMeter": self.ppm, "assetCount": len(manifest),
                "animatedCount": sum(1 for e in manifest if "sheet" in e),
                "files": sorted(set(self.files + ["collection.json"])), "preview": f"{STORE_PREFIX}/{self.cid}/preview.png",
                "license": "CC0-1.0", "author": "WarLike Originals"}
        (self.dir / "collection.json").write_text(json.dumps(info, ensure_ascii=False, indent=1) + "\n")
        return info


def write_index():
    """index.json lists every collection folder. Not committed: scripts/build-store.mjs writes it into dist/
    (each collection PR only adds its own folder, so collection PRs never touch the same file)."""
    cols = []
    for d in sorted(p for p in OUT_ROOT.iterdir() if p.is_dir() and (p / "collection.json").exists()):
        info = json.loads((d / "collection.json").read_text())
        cols.append({"id": info["id"], "name": info["name"], "game": info["game"], "assetCount": info["assetCount"],
                     "animatedCount": info["animatedCount"], "manifest": f"{STORE_PREFIX}/{d.name}/sprites.json",
                     "preview": info["preview"], "collection": f"{STORE_PREFIX}/{d.name}/collection.json"})
    doc = {"schema": "warlike.originals.2d.index.v1", "pixelsPerMeter": PX_PER_METER, "license": "CC0-1.0",
           "collections": cols}
    (OUT_ROOT / "index.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n")


def clean_dir(cid: str):
    d = OUT_ROOT / cid
    if d.exists():
        for p in sorted(d.rglob("*"), reverse=True):
            p.unlink() if p.is_file() else p.rmdir()
    d.mkdir(parents=True, exist_ok=True)
