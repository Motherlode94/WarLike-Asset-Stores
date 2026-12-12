"""WAR 2D / 2.5D from the WarLike Originals master models (Claude 2D).

Source of truth: `metadata.json` (schema warlike.master-models.v1) of
WarLike-Engine assets/free/warlike/military-vehicles/ and assets/free/warlike/military-structures/, and the GLB masters
it points to. Every frame is a capture of the GLB by Engine's Sprite Baker (scripts/sprite-baker/capture.mjs: Engine's
PBR shader, GLB parser and clip evaluator) in Chromium; nothing is drawn by hand, nothing is estimated.

For each model:
- views: top-down and 2:1 isometric in 8 orientations (e, se, s, sw, w, nw, n, ne = where the front points on screen),
  profile right (front toward screen right, right flank seen) and profile left;
- 64 px/m master and 32 px/m RTS version (the master downscaled: both are the same pixels);
- layers per part: the base (hull and everything fixed to it) and one layer per mounted part that turns or rises on
  its own (Turret, Mount, Cupola, Mast, CraneBase, ArmBase, LampMast, Searchlight, Dish, Radar). A clip is rendered
  only on the layers whose nodes it animates; the other layers keep their Idle frame. No combination is exported:
  Engine draws the layers at the same pivot (base first). Hull never moves (bodyMotion of metadata.json);
- `Reverse` reuses the `Drive` frames backwards when both animate the same nodes;
- the destroyed variant (wreck GLB): static, whole model, in damaged/;
- material mask per atlas (same layout): R, G, B = coverage of Paint1, Paint2, Paint3, white = Insignia, from a second
  capture with these materials in pure keys; palettes are applied on the fly, never baked;
- atlases: one common cell per layer and view (one pivot pixel for the 8 orientations), a 2 px transparent margin in
  every cell, identical frames stored once; 32 px/m pages within Engine's import limits (cell ≤ 4096 px, PNG ≤ 1 MB),
  64 px/m master pages up to 4096 × 4096; each page with a warlike.animated.sprites.v1 JSON (clips, sockets);
- `<id>.sprites2d.json` (schema warlike.sprites2d.v1): source id and SHA-256, physical size, ground pivot, views,
  orientations, layers, animations, atlases, masks, 64 / 32 px/m versions, and sockets computed from the GLB nodes
  for every frame (glb_pose.py).
No effect is drawn (smoke, dust, light, wake): see `effects-military`.

Usage: WARLIKE_ENGINE=<Engine checkout with the masters and SB.01> python3 scripts/sprite-bake/bake_masters.py <id>…
"""
from __future__ import annotations

import hashlib
import io
import json
import math
import os
import subprocess
import shutil
import sys
import tempfile

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
STORE = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import glb_pose as GP  # noqa: E402
from large_atlas import write_master_atlas, reconstruct_frame  # noqa: E402

# Explicit opt-in; the legacy catalogue pipeline remains unchanged.
HD_PILOT = os.environ.get("WARLIKE_HD_PILOT") == "1"

ENGINE = os.path.abspath(os.environ.get("WARLIKE_ENGINE", os.path.join(STORE, "..", "WarLike-Engine")))
OUT = os.path.abspath(os.environ.get("WARLIKE_OUT") or os.path.join(STORE, "assets", "free", "warlike-originals-2d"))  # one Store collection folder per source: glb-<collection>/ (WARLIKE_OUT: another output root, e.g. for pilots and certification runs)
SOURCES_ROOT = "assets/free/warlike"  # every <collection>/metadata.json of schema warlike.master-models.v1
LAYER_DIR = ".sprite-bake-layers"  # virtual browser URL prefix, not an Engine directory
MASTER_PPM, RTS_PPM = 64, 32
PITCH_ISO = 30.0  # 2:1 dimetric, as every 2.5D sheet of the Store
ORIENT = {"e": (1, 0), "se": (1, 1), "s": (0, 1), "sw": (-1, 1), "w": (-1, 0), "nw": (-1, -1), "n": (0, -1), "ne": (1, -1)}
MOUNTED = ("Turret", "Mount", "Cupola", "Mast", "CraneBase", "ArmBase", "LampMast", "Searchlight", "Dish", "Radar", "Rotor", "Ciws",
           "Periscope", "Crown")  # parts on top of their model: drawn as layers above the base
KEY = {"Paint1": "#ff0000", "Paint2": "#00ff00", "Paint3": "#0000ff", "Insignia": "#ffffff"}


def key_of(doc):
    """Mask key colours of a collection: its recolourable materials (metadata.json) in order, R, G, B, then white.
    Vehicles: Paint1, Paint2, Paint3, Insignia. Soldiers: Camo1, Camo2, Camo3, Camo4 (white)."""
    rec = [r for r in (doc.get("recolourable") or []) if isinstance(r, str)]
    if not rec or rec[:3] == ["Paint1", "Paint2", "Paint3"]:
        return KEY
    return dict(zip(rec[:4], ("#ff0000", "#00ff00", "#0000ff", "#ffffff")))


# WARLIKE_SKIP="MastRaise:top,…": clips that Engine's Sprite Baker cannot capture in a view (depth range), documented per lot
SKIP = {x for x in os.environ.get("WARLIKE_SKIP", "").split(",") if x}
MARGIN = 2
HEADINGS = 16  # a mounted part turning about the vertical (turret sweep, radar spin…): 16 headings, shared by all clips
# Engine pages: Engine imports ≤ 1 MB, and a faction variant re-encoded by the browser (Store « Variante pour Engine »,
# canvas PNG) weighs up to 2.75 × the optimised page (measured on the air lot): 350 KB keeps every variant under 1 MB.
LIMITS = {"master": 16 * 1024 * 1024, "rts": 350 * 1024}
SUPERSAMPLE = 2  # the Sprite Baker frame is at most 2048 px: larger models get a lower master scale instead
MAX_SIDE = 4096


def views():
    out = []
    for fam, pitch in (("top", 90.0), ("iso", PITCH_ISO)):
        for o, (dx, dy) in ORIENT.items():
            out.append((fam, o, round(math.degrees(math.atan2(-dx, dy / math.sin(math.radians(pitch)))) % 360, 6), pitch))
    return out + [("side", "right", 270.0, 0.0), ("side", "left", 90.0, 0.0)]


def load_meta():
    """{key: (collection, rel dir, model, collection doc)} for every master-model collection of the Engine checkout."""
    models = {}
    root = os.path.join(ENGINE, SOURCES_ROOT)
    for coll in sorted(os.listdir(root)):
        p = os.path.join(root, coll, "metadata.json")
        if not os.path.isfile(p):
            continue
        doc = json.load(open(p))
        if doc.get("schema") != "warlike.master-models.v1":
            continue
        for m in doc["models"]:
            models[m["id"].split("-", 2)[2]] = (coll, f"{SOURCES_ROOT}/{coll}", m, doc)
    return models


def layers_of(m, glb):
    """{layer: set of node names}: base + one layer per mounted part present in the model."""
    par = {n["name"]: n["parent"] for n in m["nodes"]}
    all_nodes = {nd.get("name") for nd in glb.nodes}
    out = {}
    for root in MOUNTED:
        if root in par and par[root] == "Hull":
            out[root.lower()] = GP.subtree(glb, root)
    taken = set().union(*out.values()) if out else set()
    return {"base": all_nodes - taken, **out}


def frame_times(c):
    dur, loop = float(c["duration"]), bool(c.get("loop"))
    if loop:
        n = 16 if dur > 4 else 8
        return [round(dur * k / n, 4) for k in range(n)], round(n / dur, 3)
    n = 5
    return [round(dur * k / (n - 1), 4) for k in range(n)], round((n - 1) / dur, 3)


def ring_pivots(m, layers):
    """Pivot of each mounted layer (its root node, metadata.json): the layer is captured around it, and the base carries
    a `mount_<layer>` socket there."""
    piv = {n["name"]: n["pivot"] for n in m["nodes"]}
    return {ly: [0.0, 0.0, 0.0] if ly == "base" else list(piv[next(r for r in MOUNTED if r.lower() == ly)]) for ly in layers}


def is_yaw_clip(glb, c, layer):
    """The clip only turns the mounted part's root about the vertical: its frames are headings of the part alone."""
    root = next(r for r in MOUNTED if r.lower() == layer)
    if c.get("nodes") != [root]:
        return False
    ch = glb.channels(c["name"])
    return bool(ch) and all(path == "rotation" and glb.nodes[n].get("name") == root and np.abs(v[:, [0, 2]]).max() < 1e-3 for (n, path), (_, v, _) in ch.items())


def heading_of(glb, root, clip, t, loop):
    q = glb.overrides(clip, t, loop).get((glb.by_name[root], "rotation"), [0, 0, 0, 1])
    return math.degrees(2 * math.atan2(q[1], q[3]))


def reach(m, glb):
    """Largest horizontal radius and height reached by the model in any pose of any clip: rest bounds, and every node
    origin sampled along every clip (a barrier rising, a crane turning…), plus a margin for the part around its node."""
    lo, hi = m["bounds"]["min"], m["bounds"]["max"]
    r = max(math.hypot(x, z) for x in (lo[0], hi[0]) for z in (lo[2], hi[2]))
    top = hi[1]
    names = [nd.get("name") for nd in glb.nodes if nd.get("name")]
    corners = {}  # mesh bounds of each node (POSITION min / max), in node space
    for nd in glb.nodes:
        if "mesh" in nd:
            for pr in glb.json["meshes"][nd["mesh"]]["primitives"]:
                a = glb.json["accessors"][pr["attributes"]["POSITION"]]
                if "min" in a and "max" in a:
                    mn, mx = a["min"], a["max"]
                    corners.setdefault(nd.get("name"), []).extend((x, y, z) for x in (mn[0], mx[0]) for y in (mn[1], mx[1]) for z in (mn[2], mx[2]))
    for c in m["clips"]:
        if c["name"] == "Idle":
            continue
        for t in np.linspace(0, float(c["duration"]), 17):
            ov = glb.overrides(c["name"], float(t), bool(c.get("loop")))
            for n in names:
                i = glb.by_name[n]
                M = np.eye(4)
                chain = []
                while i is not None:
                    chain.append(i)
                    i = glb.parent.get(i)
                for j in reversed(chain):
                    M = M @ glb.local(j, ov)
                for p in corners.get(n, [(0.0, 0.0, 0.0)]):
                    q = M @ np.array([p[0], p[1], p[2], 1.0])
                    r, top = max(r, math.hypot(q[0], q[2])), max(top, q[1])
    return r, top, min(lo[1], 0)


def canvas_ext(rt, tips, yaw, pitch, ppm):
    r, top, bottom = rt
    for p in tips:
        r = max(r, math.hypot(p[0], p[2]))
    r = r * 1.1 + 0.6
    pts = [(r * math.cos(t), y, r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 48) for y in (bottom - 0.2, top * 1.15 + 1.0)]
    xy = [GP.project(p, yaw, pitch, ppm, (0, 0)) for p in pts]
    return min(p[0] for p in xy), min(p[1] for p in xy), max(p[0] for p in xy), max(p[1] for p in xy)


def plan_model(key, meta, force=None, *, layer_dir=None):
    # Without a workspace this is a read-only dry plan.
    kind, rel, m, doc = meta
    src = os.path.join(ENGINE, rel, os.path.basename(m["glb"]["url"]))
    glb = GP.Glb(src)
    sockets = [n["name"] for n in m["nodes"] if n["kind"] == "socket"]
    tips = [GP.socket_pose(glb, s)[0] for s in sockets]
    mats = {x["name"] for x in m.get("materials", [])}
    keyc = {k: v for k, v in key_of(meta[3]).items() if k in mats}
    layers = layers_of(m, glb)
    node_layer = {n: ly for ly, ns in layers.items() for n in ns}
    rings = ring_pivots(m, layers)
    clips = []  # (clip, times, loop, fps, derived from, layers it is rendered on)
    cl = {c["name"]: c for c in m["clips"]}
    for c in m["clips"]:
        if c["name"] == "Idle":
            clips.append(("Idle", [0.0], True, 1, None, set(layers)))
            continue
        if c["name"].startswith("Face_"):  # facial clips (soldiers): the face is a few pixels at 64 px/m, nothing to draw
            continue
        on = {node_layer.get(n, "base") for n in (c.get("nodes") if isinstance(c.get("nodes"), list) else [])} or {"base"}
        if c["name"] == "Reverse" and "Drive" in cl and sorted((c.get("nodes") if isinstance(c.get("nodes"), list) else [])) == sorted((cl["Drive"].get("nodes") if isinstance(cl["Drive"].get("nodes"), list) else [])):
            n = len(frame_times(cl["Drive"])[0])
            clips.append(("Reverse", None, True, round(n / float(c["duration"]), 3), "Drive", on))
            continue
        times, fps = frame_times(c)
        heading = len(on) == 1 and next(iter(on)) != "base" and is_yaw_clip(glb, c, next(iter(on)))
        clips.append((c["name"], times, bool(c.get("loop")), fps, "heading" if heading else None, on))
    cams, ext = {}, {}
    rt = reach(m, glb)
    global MASTER_PPM, RTS_PPM
    # collections whose spritePixelsPerMetre is above 64 (weapons: 256 px/m, a pistol would be 6 px at 32) keep that scale
    # for both the master and the Engine pages (one set); the others: 64 px/m master, 32 px/m Engine pages
    target = int(meta[3].get("spritePixelsPerMetre") or 32)
    for master in ((force[0],) if force else (target,) if target > 64 else (64,) if HD_PILOT else (64, 32, 16)):  # very large models (airliner, ships…): halve the master scale until the frame fits 2048 px
        span = max(max(e[2] - e[0], e[3] - e[1]) for e in (canvas_ext(rt, tips, y, p, master) for _, _, y, p in views()))
        if span + 16 + 2 * max((math.hypot(q[0], q[2]) + abs(q[1]) for q in rings.values()), default=0) * master <= (8192 if HD_PILOT else 2048):
            break
    MASTER_PPM, RTS_PPM = (force if force else (master, (master if target > 64 else min(32, master))))  # Engine pages stay at 32 px/m (same scene scale) whenever the master allows it
    for fam, o, yaw, pitch in views():  # one canvas per view family: one pivot pixel for the 8 orientations
        e = canvas_ext(rt, tips, yaw, pitch, MASTER_PPM)
        a = ext.get(fam, e)
        ext[fam] = (min(a[0], e[0]), min(a[1], e[1]), max(a[2], e[2]), max(a[3], e[3]))
    # mounted layers are captured around their own pivot: widen the frame by how far that pivot is from the origin
    off = max((math.hypot(p[0], p[2]) + abs(p[1]) for p in rings.values()), default=0.0) * MASTER_PPM
    for fam, o, yaw, pitch in views():
        x0, y0, x1, y1 = ext[fam]
        x0, y0, x1, y1 = x0 - off, y0 - off, x1 + off, y1 + off
        # margin: 8 px a side, or 4 % of the frame (arms of loaders swing between the sampled instants)
        pad = max(8.0, float(os.environ.get("WARLIKE_FRAME_PAD", "0.04")) * max(x1 - x0, y1 - y0))  # WARLIKE_FRAME_PAD: a wider margin for one model
        width = int(math.ceil((x1 - x0 + 2 * pad) / 2) * 2)
        height = int(math.ceil((y1 - y0 + 2 * pad) / 2) * 2)
        if HD_PILOT and max(width, height) > 8192:
            raise ValueError(f"{key}: {fam} capture {width}x{height} exceeds 8192; no silent downscale")
        cams[(fam, o)] = dict(width=width if HD_PILOT else min(2048, width), height=height if HD_PILOT else min(2048, height),
                              anchor=[round(-x0 + pad, 2), round(-y0 + pad, 2)], yaw=yaw, pitch=pitch)
    if layer_dir is not None:
        os.makedirs(layer_dir, exist_ok=True)
    variants = []
    for ly, keep in layers.items():
        url = f"{LAYER_DIR}/{key}.{ly}.glb"
        if layer_dir is not None:
            GP.write_subset(src, os.path.join(layer_dir, os.path.basename(url)), keep)
        used = GP.materials_of(glb, keep)
        lkey = {k: v for k, v in keyc.items() if k in used}
        jobs = []
        for fam, o, yaw, pitch in views():
            cam = cams[(fam, o)]
            base = dict(width=cam["width"], height=cam["height"], ppm=MASTER_PPM, yaw=yaw, pitch=pitch, anchor=cam["anchor"], supersample=SUPERSAMPLE,
                        pivot=rings[ly])
            for clip, times, loop, fps, derived, on in clips:
                if ly not in on or (derived and not (derived == "heading" and fam == "side")) or f"{clip}:{fam}" in SKIP:
                    continue
                for k, t in enumerate(times):
                    jobs.append(dict(base, name=f"{ly}.{fam}.{o}.{clip}.{k}", clip=clip, time=t, loop=loop))  # Idle is a real pose (soldiers)
        if any(c[4] == "heading" and ly in c[5] for c in clips):
            for fam in ("top", "iso"):
                cam = next(v for k_, v in cams.items() if k_[0] == fam)
                for h in range(HEADINGS):
                    jobs.append(dict(width=cam["width"], height=cam["height"], ppm=MASTER_PPM, yaw=h * 360 / HEADINGS, pitch=cam["pitch"],
                                     anchor=cam["anchor"], supersample=SUPERSAMPLE, pivot=rings[ly], name=f"{ly}.{fam}.h{h}.Heading.0", clip=None, time=0, loop=False))
        variants.append({"name": ly, "url": url, "jobs": jobs, "keyColors": lkey})
    idle = "Idle" if any(c["name"] == "Idle" for c in m["clips"]) else None  # the static pose: Idle at 0 s (not the rig's T-pose)
    jobs = []  # static: the whole model at rest, one image per orientation (side/, top/, iso/)
    for fam, o, yaw, pitch in views():
        cam = cams[(fam, o)]
        jobs.append(dict(width=cam["width"], height=cam["height"], ppm=MASTER_PPM, yaw=yaw, pitch=pitch, anchor=cam["anchor"], supersample=SUPERSAMPLE,
                         name=f"static.{fam}.{o}.Idle.0", clip=idle, time=0, loop=False))
    variants.append({"name": "static", "url": m["glb"]["url"], "jobs": jobs, "keyColors": keyc})
    dest = m.get("destroyed") or m.get("wreck")
    if dest:
        dglb = GP.Glb(os.path.join(ENGINE, rel, "damaged", os.path.basename(dest["url"])))
        dmats = {x["name"] for x in dglb.json.get("materials", [])}
        jobs = []
        for fam, o, yaw, pitch in views():
            cam = cams[(fam, o)]
            jobs.append(dict(width=cam["width"], height=cam["height"], ppm=MASTER_PPM, yaw=yaw, pitch=pitch, anchor=cam["anchor"], supersample=SUPERSAMPLE,
                             name=f"destroyed.{fam}.{o}.Destroyed.0", clip=None, time=0, loop=False))
        variants.append({"name": "destroyed", "url": dest["url"], "jobs": jobs, "keyColors": {k: v for k, v in key_of(meta[3]).items() if k in dmats}})
    light = m.get("damagedLight")
    if light:  # intermediate damage (impacts, torn parts, no smoke/fire): same structure as the master, static like the wreck
        lglb = GP.Glb(os.path.join(ENGINE, rel, "damaged-light", os.path.basename(light["url"])))
        lmats = {x["name"] for x in lglb.json.get("materials", [])}
        jobs = []
        for fam, o, yaw, pitch in views():
            cam = cams[(fam, o)]
            jobs.append(dict(width=cam["width"], height=cam["height"], ppm=MASTER_PPM, yaw=yaw, pitch=pitch, anchor=cam["anchor"], supersample=SUPERSAMPLE,
                             name=f"damagedlight.{fam}.{o}.Damaged.0", clip=None, time=0, loop=False))
        variants.append({"name": "damagedlight", "url": light["url"], "jobs": jobs, "keyColors": {k: v for k, v in key_of(meta[3]).items() if k in lmats}})
    # top view: the Sprite Baker puts its eye a fixed distance above the pivot; a part rising high above it (a ladder or a
    # mast deployed) would pass the camera. Height does not move anything on screen from straight above, so the pivot of
    # every top-view job is lifted to the highest point the model reaches (picture, anchor and sockets unchanged)
    for v in variants:
        for j in v["jobs"]:
            if j.get("pitch") == 90.0:
                p = list(j.get("pivot") or [0.0, 0.0, 0.0])
                j["pivot"] = [p[0], max(p[1], rt[1]), p[2]]
    return {"id": key, "variants": variants}, glb, clips, cams, sockets, layers, node_layer, rings


# ---------------------------------------------------------------------------------------------------------- images
def mask_of(base, keyed):
    """R, G, B = coverage of Paint1, Paint2, Paint3; white = Insignia (encoding of the masters' masks/)."""
    a = np.asarray(base, dtype=np.int16)
    b = np.asarray(keyed, dtype=np.int16)
    w = np.clip(np.abs(a[..., :3] - b[..., :3]).sum(axis=2) / 60.0, 0, 1)
    rgb = b[..., :3].astype(float)
    mx, mn = rgb.max(axis=2), rgb.min(axis=2)
    white = (mn > 0.72 * mx) & (mx > 60)
    srt = np.sort(rgb, axis=2)
    sat = (srt[..., 2] - srt[..., 1]) > 24
    dom = rgb.argmax(axis=2)
    out = np.zeros(a.shape, dtype=np.uint8)
    for ch in range(3):
        out[..., ch] = np.where(white | ((dom == ch) & sat), w * 255, 0).astype(np.uint8)
    out[..., 3] = np.where(out[..., :3].max(axis=2) > 0, a[..., 3], 0).astype(np.uint8)
    # Independent resampling can leave key colour where the base has no alpha.
    # Canonical transparent mask pixels must be zero in all four channels.
    out[out[..., 3] == 0] = 0
    return Image.fromarray(out, "RGBA")


def half(im):
    """×0.5 with Lanczos on premultiplied colour; the filter's faint ringing (alpha ≤ 2) is cleared so margins stay empty."""
    out = np.asarray(im.convert("RGBa").resize((max(1, im.width // 2), max(1, im.height // 2)), Image.LANCZOS).convert("RGBA")).copy()
    out[out[..., 3] <= 2] = 0
    return Image.fromarray(out, "RGBA")


def glb_default_colours(glb, doc):
    """Base colour (sRGB hex) of each recolourable material in the GLB: the colour the mask slots have before any palette."""
    out = {}
    for mat in glb.json.get("materials", []):
        c = (mat.get("pbrMetallicRoughness") or {}).get("baseColorFactor")
        if c and mat.get("name") in KEY:
            lin = [max(0.0, min(1.0, v)) for v in c[:3]]
            out[mat["name"]] = "#%02x%02x%02x" % tuple(round(255 * (v ** (1 / 2.2))) for v in lin)
    return out


def png_bytes(im):
    b = io.BytesIO()
    im.save(b, "PNG", optimize=True)
    return b.getvalue()


def write_pages(units, cw, ch, pivot, stem, sheet_meta, limit, mask_dir=None):
    """units: [(clip name, [(img, mask, sockets)], fps, loop)]; one clip never splits across pages."""
    if HD_PILOT and (not 1 <= cw <= MAX_SIDE or not 1 <= ch <= MAX_SIDE):
        raise ValueError(f"{stem}: cell exceeds Engine V1 dimensions")
    cols_max = max(1, MAX_SIDE // cw)
    cells_max = cols_max * max(1, MAX_SIDE // ch)
    key = lambda f: hashlib.sha1(f[0].tobytes() + f[1].tobytes()).hexdigest()

    def render(page):
        uniq, seqs = {}, {}
        for cname, frames, fps, loop in page:
            seqs[cname] = []
            for fr in frames:
                h = key(fr)
                if h not in uniq:
                    uniq[h] = (len(uniq), fr[0], fr[1])
                seqs[cname].append(uniq[h][0])
        n = len(uniq)
        c = max(1, min(n, cols_max, math.ceil(math.sqrt(n * ch / cw))))
        rows = math.ceil(n / c)
        atlas, matlas = Image.new("RGBA", (c * cw, rows * ch)), Image.new("RGBA", (c * cw, rows * ch))
        for k, img, mask in uniq.values():
            atlas.paste(img, ((k % c) * cw, (k // c) * ch))
            matlas.paste(mask, ((k % c) * cw, (k // c) * ch))
        return seqs, c, rows, atlas, matlas, png_bytes(atlas), n

    pages, cur, cells = [], [], set()
    for u in units:
        hs = {key(f) for f in u[1]}
        if HD_PILOT and len(hs) > cells_max:
            raise ValueError(f"{stem}: one clip exceeds Engine V1 page dimensions")
        if cur and len(cells | hs) > cells_max:
            pages.append(cur)
            cur, cells = [], set()
        cur.append(u)
        cells |= hs
    if cur:
        pages.append(cur)
    done = []
    while pages:
        page = pages.pop(0)
        r = render(page)
        over_budget = len(r[5]) > limit or (HD_PILOT and len(png_bytes(r[4])) > limit)
        if over_budget and len(page) > 1:
            mid = len(page) // 2
            pages[0:0] = [page[:mid], page[mid:]]
            continue
        if over_budget:
            raise RuntimeError(f"{stem}: one clip alone exceeds the page limit")
        done.append((page, r))
    files = []
    for i, (page, (seqs, c, rows, atlas, matlas, data, n)) in enumerate(done):
        s = stem + (f".p{i + 1}" if len(done) > 1 else "")
        name = os.path.basename(s)
        os.makedirs(os.path.dirname(s), exist_ok=True)
        open(s + ".png", "wb").write(data)
        mpath = os.path.join(mask_dir, name + ".materials.png") if mask_dir else s + ".materials.png"
        os.makedirs(os.path.dirname(mpath), exist_ok=True)
        open(mpath, "wb").write(png_bytes(matlas))
        mrel = os.path.relpath(mpath, os.path.dirname(s))
        clips_json, sockets = [], {}
        for cname, frames, fps, loop in page:
            clips_json.append({"name": cname, "fps": fps, "loop": loop,
                               "grid": {"columns": c, "rows": rows, "sequence": seqs[cname], "durations": [1] * len(seqs[cname])}})
            for fr in frames:
                for sn, v in fr[2].items():
                    sockets.setdefault(sn, {"clips": {}})["clips"].setdefault(cname, []).append(v)
        pv = {"x": round(pivot[0] / cw, 5), "y": round(pivot[1] / ch, 5)}
        doc = {"schema": "warlike.animated.sprites.v1", "image": name + ".png", "cell": {"width": cw, "height": ch},
               "spriteAnimation2d": {"activeClip": clips_json[0]["name"], "clips": clips_json}, "pivot": pv,
               "warlikeOriginals": {**sheet_meta, "pivot": pv, "pivotPx": [round(pivot[0], 2), round(pivot[1], 2)],
                                    "materials": {"mask": mrel, "encoding": "R,G,B = Paint1,Paint2,Paint3 coverage; white = Insignia"}}}
        if sockets:
            doc["sockets"] = sockets
        open(s + ".sprites.json", "w").write(json.dumps(doc, ensure_ascii=False, indent=1) + "\n")
        files.append({"atlas": name + ".png", "mask": mrel, "json": name + ".sprites.json", "clips": [u[0] for u in page],
                      "cell": [cw, ch], "columns": c, "rows": rows, "cells": n, "bytes": len(data)})
    return files


# ---------------------------------------------------------------------------------------------------------- model
def sockets_at(glb, names, clip, t, loop, cam, crop, scale, pivot=(0, 0, 0), mounts=None):
    out = {}
    for ly, ring in (mounts or {}).items():  # where each mounted layer is attached on the base (static: Hull never moves)
        x, y = GP.project(ring, cam["yaw"], cam["pitch"], MASTER_PPM, cam["anchor"])
        out[f"mount_{ly}"] = {"x": round((x - crop[0]) * scale, 1), "y": round((y - crop[1]) * scale, 1), "angle": 0.0}
    for s in names:
        p, d = GP.socket_pose(glb, s, clip, t or 0.0, loop)  # Idle is a real pose (a soldier's rest pose is the T-pose)
        x, y = GP.project(p, cam["yaw"], cam["pitch"], MASTER_PPM, cam["anchor"], pivot)
        tx, ty = GP.project(tuple(p[i] + d[i] * 0.5 for i in range(3)), cam["yaw"], cam["pitch"], MASTER_PPM, cam["anchor"], pivot)
        ang = math.degrees(math.atan2(ty - y, tx - x)) if math.hypot(tx - x, ty - y) > 0.5 else 0.0
        out[s.removeprefix("Socket_").lower()] = {"x": round((x - crop[0]) * scale, 1), "y": round((y - crop[1]) * scale, 1), "angle": round(ang, 1)}
    return out


def build_model(key, meta, fdir, glb, clips, cams, sockets, layers, node_layer, rings, only=None):
    coll, rel, m, doc = meta
    kind = coll
    out_dir = os.path.join(OUT, "glb-" + coll)
    os.makedirs(out_dir, exist_ok=True)
    par = {n["name"]: n["parent"] for n in m["nodes"]}

    def layer_of_socket(s):
        n = par.get(s)
        while n is not None and n not in node_layer:
            n = par.get(n)
        return node_layer.get(n, "base")

    dest = m.get("destroyed") or m.get("wreck") or {}
    rec = {"schema": "warlike.sprites2d.v1", "id": m["id"], "name": m["name"], "kind": kind,
           "source": {"repo": "WarLike-Engine", "metadata": f"{rel}/metadata.json", "glb": m["glb"]["url"], "sha256": m["glb"]["sha256"],
                      "destroyed": dest.get("url"), "destroyedSha256": dest.get("sha256"),
                      "damagedLight": (m.get("damagedLight") or {}).get("url"), "damagedLightSha256": (m.get("damagedLight") or {}).get("sha256")},
           "sizeMeters": m["size"], "units": "metres", "facing": doc["facing"], "bodyMotion": doc.get("bodyMotion"),
           "pixelsPerMeter": {"master": MASTER_PPM, "rts": RTS_PPM, "supersample": SUPERSAMPLE,
                              "note": "rts = the Engine pages (≤ 1 MB), 32 px/m like every WarLike 2D scene: the 64 px/m master halved, or the master itself when the model only fits the 2048 px capture frame at 32 px/m (one set, no duplicate)"},
           "palettes": {"source": f"{rel}/metadata.json#palettes", "names": list(doc["palettes"]),
                        "slots": {"r": "Paint1", "g": "Paint2", "b": "Paint3", "white": "Insignia"},
                        "rule": "pixel = mix(pixel, colour × luminance(pixel) / luminance(default), weight); never one image per palette",
                        # resolved colours (copied from metadata.json#palettes, same names and slots) so the sheets are self-describing in the Store
                        "colours": {name: {slot: col for slot, col in pal.items()} for name, pal in doc["palettes"].items()},
                        "defaults": glb_default_colours(glb, doc)},
           "views": {}, "layers": {}, "animations": {}, "static": [], "atlases": [], "destroyed": [], "damagedLight": [],
           "previews": {"thumbnail": f"previews/{key}.png", "board": f"previews/{key}.board.png"}}
    if HD_PILOT:
        rec["masterAtlases"] = []  # production-only; never passed to Engine V1 importer
        rec["pixelsPerMeter"]["note"] = "Tiled production masters; Engine V1 variants independently budget-checked."
    for clip, times, loop, fps, derived, on in clips:
        c = next(x for x in m["clips"] if x["name"] == clip)
        nfr = len(times) if times else len(frame_times(next(x for x in m["clips"] if x["name"] == derived))[0])
        extra = {}
        if derived == "heading":
            extra = {"headings": HEADINGS, "method": "top/iso: frames of the part alone at the nearest of 16 headings (22.5°) to its real yaw "
                     "at each time; side: rendered frame by frame; sockets exact"}
        elif derived:
            extra = {"derivedFrom": derived, "order": "reversed"}
        rec["animations"][clip] = {"duration": c["duration"], "loop": loop, "fps": fps, "frames": nfr, "nodes": (c.get("nodes") if isinstance(c.get("nodes"), list) else []),
                                   "layers": sorted(on), **extra}
    rec_root = lambda ly: "Hull" if ly == "base" else next(r for r in MOUNTED if r.lower() == ly)
    for ly in layers:
        rec["layers"][ly] = {"root": "Hull" if ly == "base" else next(r for r in MOUNTED if r.lower() == ly),
                             "drawOrder": 0 if ly == "base" else 1, "sockets": [s.removeprefix("Socket_").lower() for s in sockets if layer_of_socket(s) == ly],
                             "clips": [c[0] for c in clips if ly in c[5]],
                             "pivotNode": rec_root(ly), "pivotMeters": rings[ly],
                             "composite": "drawn first; carries a mount_<layer> socket per frame" if ly == "base" else
                             f"its pivot (the {rec_root(ly)} node) goes on the base socket mount_{ly}; drawn above the base"}
    fams = {}
    for v in views():
        fams.setdefault(v[0], []).append(v)
    for fam, vs in fams.items():
        rec["views"][fam] = {"orientations": {o: {"yaw": y, "pitch": p} for _, o, y, p in vs},
                             "note": {"top": "vue de dessus, avant vers l'orientation", "iso": "isométrique 2:1 (pitch 30°), avant vers l'orientation",
                                      "side": "profil : right = avant à droite, flanc droit visible ; left = avant à gauche, flanc gauche visible"}[fam]}
        todo = ["static"] + list(layers) + (["destroyed"] if dest else []) + (["damagedlight"] if m.get("damagedLight") else [])
        for ly in [x for x in todo if not only or x in only]:
            names = [f for f in os.listdir(fdir) if f.startswith(f"{ly}.{fam}.") and f.endswith(".png") and not f.endswith(".key.png")]
            box = None
            for f in names:
                bb = Image.open(os.path.join(fdir, f)).getbbox()
                if bb:
                    box = bb if box is None else (min(box[0], bb[0]), min(box[1], bb[1]), max(box[2], bb[2]), max(box[3], bb[3]))
            if box is None:
                continue
            crop = [box[0] - MARGIN, box[1] - MARGIN, box[2] + MARGIN, box[3] + MARGIN]
            crop = [v - (v % 2) if i < 2 else v + (v % 2) for i, v in enumerate(crop)]
            anchor = cams[(fam, vs[0][1])]["anchor"]
            if ly not in ("base", "static", "destroyed", "damagedlight"):  # mounted layer: its pivot at the cell centre (Sprite Socket 2D attaches the centre)
                hw = math.ceil(max(anchor[0] - crop[0], crop[2] - anchor[0]))
                hh = math.ceil(max(anchor[1] - crop[1], crop[3] - anchor[1]))
                crop = [round(anchor[0]) - hw, round(anchor[1]) - hh, round(anchor[0]) + hw, round(anchor[1]) + hh]
            pivot64 = (anchor[0] - crop[0], anchor[1] - crop[1])
            load = lambda n: Image.open(os.path.join(fdir, n + ".png")).convert("RGBA")
            loadk = lambda n: Image.open(os.path.join(fdir, n + ".key.png")).convert("RGBA") if os.path.exists(os.path.join(fdir, n + ".key.png")) else load(n)
            lsockets = [] if ly in ("destroyed", "static", "damagedlight") else [s for s in sockets if layer_of_socket(s) == ly]
            mounts = {k: v for k, v in rings.items() if k != "base"} if ly == "base" else None
            # master pages (≤ 16 MB) and Engine pages (32 px/m, ≤ 1 MB); one set only when the master is already at 32 px/m (no duplicates)
            for ppm, scale in ((MASTER_PPM, 1.0), (RTS_PPM, 0.5)) if RTS_PPM != MASTER_PPM else ((RTS_PPM, 1.0),):
                units, cache = [], {}
                for _, o, _, _ in vs:
                    cam = cams[(fam, o)]
                    if ly in ("destroyed", "static", "damagedlight"):
                        clipname = {"destroyed": "Destroyed", "static": "Idle", "damagedlight": "Damaged"}[ly]
                        n = f"{ly}.{fam}.{o}.{clipname}.0"
                        img, k_ = load(n).crop(crop), loadk(n).crop(crop)
                        if scale != 1:
                            img, k_ = half(img), half(k_)
                        socks = sockets_at(glb, sockets, "Idle", 0, False, cam, crop, scale, (0, 0, 0), {k: v for k, v in rings.items() if k != "base"}) if ly == "static" else {}
                        units.append((f"{clipname}_{o}", [(img, mask_of(img, k_), socks)], 1, True))
                        continue
                    for clip, times, loop, fps, derived, on in clips:
                        if ly not in on or f"{clip}:{fam}" in SKIP:
                            continue
                        if derived == "heading" and fam != "side":
                            root = next(r for r in MOUNTED if r.lower() == ly)
                            frames = []
                            for t in times:
                                h = round(((cam["yaw"] - heading_of(glb, root, clip, t, loop)) % 360) / (360 / HEADINGS)) % HEADINGS
                                n = f"{ly}.{fam}.h{h}.Heading.0"
                                img, k_ = load(n).crop(crop), loadk(n).crop(crop)
                                if scale != 1:
                                    img, k_ = half(img), half(k_)
                                frames.append((img, mask_of(img, k_), sockets_at(glb, lsockets, clip, t, loop, cam, crop, scale, rings.get(ly, (0, 0, 0)), mounts)))
                        elif derived and derived != "heading":
                            frames = list(reversed(cache.get((o, derived), [])))
                        else:
                            frames = []
                            for k, t in enumerate(times):
                                n = f"{ly}.{fam}.{o}.{clip}.{k}"
                                img, k_ = load(n).crop(crop), loadk(n).crop(crop)
                                if scale != 1:
                                    img, k_ = half(img), half(k_)
                                frames.append((img, mask_of(img, k_), sockets_at(glb, lsockets, clip, t, loop, cam, crop, scale, rings.get(ly, (0, 0, 0)), mounts)))
                            cache[(o, clip)] = frames
                        if frames:
                            units.append((f"{clip}_{o}", frames, fps, loop))
                cw, ch = units[0][1][0][0].size
                sub = {"destroyed": "damaged", "damagedlight": "damaged", "static": fam}.get(ly, "animations")
                stem = os.path.join(out_dir, sub, f"{key}.{'' if ly == 'base' else {'destroyed': 'wreck', 'static': 'static', 'damagedlight': 'damaged'}.get(ly, ly) + '.'}{fam}.{ppm}")  # unique names: Engine names objects after them
                meta_sheet = {"id": f"{m['id']}.{ly}.{fam}.{ppm}", "model": m["id"], "layer": ly, "view": fam, "pixelsPerMeter": ppm,
                              "sourceSha256": dest.get("sha256") if ly == "destroyed" else (m.get("damagedLight") or {}).get("sha256") if ly == "damagedlight" else m["glb"]["sha256"], "orientations": [o for _, o, _, _ in vs],
                              "generator": "scripts/sprite-bake/bake_masters.py (WarLike Engine Sprite Baker SB.01, war.sprite-capture.v1)"}
                if HD_PILOT and ppm == MASTER_PPM:
                    package = os.path.join(out_dir, "master-atlases", os.path.basename(stem))
                    master_manifest = write_master_atlas(
                        package, units, cell=(cw, ch), pivot=pivot64,
                        pixels_per_meter=ppm, metadata={**meta_sheet, "generator": "BAKER.04b tiled pilot"})
                    # Verify every stored unique frame, not just the first preview.
                    for frame_index in range(len(master_manifest["frames"])):
                        reconstruct_frame(package, frame_index)
                    rec["masterAtlases"].append({
                        "layer": ly, "view": fam, "pixelsPerMeter": ppm,
                        "manifest": os.path.relpath(os.path.join(package, "atlas.json"), out_dir)})
                    if ppm != RTS_PPM:
                        continue
                files = write_pages(units, cw, ch, (pivot64[0] * scale, pivot64[1] * scale), stem, meta_sheet, LIMITS["rts" if ppm == RTS_PPM else "master"], os.path.join(out_dir, "masks", sub))
                tgt = {"destroyed": rec["destroyed"], "static": rec["static"], "damagedlight": rec["damagedLight"]}.get(ly, rec["atlases"])
                pre = sub + "/"
                for f_ in files:
                    tgt.append({"layer": ly, "view": fam, "pixelsPerMeter": ppm, **{k: (os.path.normpath(pre + v) if k in ("atlas", "mask", "json") else v) for k, v in f_.items()},
                                "pivotPx": [round(pivot64[0] * scale, 1), round(pivot64[1] * scale, 1)]})
    if only:  # added to an existing bake: keep its manifest, replace only the layers just built
        old = json.load(open(os.path.join(out_dir, f"{key}.sprites2d.json")))
        old["source"].update({k: v for k, v in rec["source"].items() if k.startswith("damagedLight")})
        for ly in only:
            g = {"damagedlight": "damagedLight", "destroyed": "destroyed", "static": "static"}.get(ly, "atlases")
            gone = [e for e in old.get(g, []) if g != "atlases" or e["layer"] == ly]
            fresh = {os.path.normpath(e[k]) for e in rec[g] for k in ("atlas", "mask", "json")}
            for e in gone:  # files of the previous bake of these layers that the new one did not rewrite
                for k in ("atlas", "mask", "json"):
                    f = os.path.join(out_dir, e[k])
                    if os.path.normpath(e[k]) not in fresh and os.path.exists(f):
                        os.remove(f)
            old[g] = [e for e in old.get(g, []) if g == "atlases" and e["layer"] != ly] + rec[g]
        rec = old
    previews(out_dir, key, rec)
    json.dump(rec, open(os.path.join(out_dir, f"{key}.sprites2d.json"), "w"), ensure_ascii=False, indent=1)
    return rec


def _cell(out_dir, entry, clip):
    d = json.load(open(os.path.join(out_dir, entry["json"])))
    c = next((x for x in d["spriteAnimation2d"]["clips"] if x["name"] == clip), None)
    if not c:
        return None
    im = Image.open(os.path.join(out_dir, entry["atlas"]))
    cw, ch = d["cell"]["width"], d["cell"]["height"]
    k, cols = c["grid"]["sequence"][0], c["grid"]["columns"]
    return im.crop(((k % cols) * cw, (k // cols) * ch, (k % cols + 1) * cw, (k // cols + 1) * ch))


def previews(out_dir, key, rec):
    """Thumbnail (iso se, 256 px) and comparison board: the 18 static views, the wreck and the clips, all from the GLB."""
    from PIL import ImageDraw
    os.makedirs(os.path.join(out_dir, "previews"), exist_ok=True)
    st = {(e["view"], e["pixelsPerMeter"]): e for e in rec["static"]}
    th = _cell(out_dir, st[("iso", RTS_PPM if HD_PILOT else MASTER_PPM)], "Idle_se")
    th = th.crop(th.getbbox() or (0, 0, th.width, th.height))
    th.thumbnail((256, 256), Image.LANCZOS)
    canvas = Image.new("RGBA", (256, 256))
    canvas.alpha_composite(th, ((256 - th.width) // 2, (256 - th.height) // 2))
    canvas.save(os.path.join(out_dir, "previews", f"{key}.png"), optimize=True)
    rows = []
    for view, ors in (("iso", list(ORIENT)), ("top", list(ORIENT)), ("side", ["right", "left"])):
        rows.append((f"{view} {RTS_PPM} px/m", [_cell(out_dir, st[(view, RTS_PPM)], f"Idle_{o}") for o in ors]))
    lit = {(e["view"], e["pixelsPerMeter"]): e for e in rec.get("damagedLight", [])}
    if ("iso", RTS_PPM) in lit:
        rows.append(("damaged-light/ iso", [_cell(out_dir, lit[("iso", RTS_PPM)], f"Damaged_{o}") for o in ("se", "sw", "nw", "ne")]))
    dmg = {(e["view"], e["pixelsPerMeter"]): e for e in rec["destroyed"]}
    if ("iso", RTS_PPM) in dmg:
        rows.append(("damaged/ iso", [_cell(out_dir, dmg[("iso", RTS_PPM)], f"Destroyed_{o}") for o in ("se", "sw", "nw", "ne")]))
    tiles = []
    for clip in rec["animations"]:
        if clip == "Idle":
            continue
        for e in rec["atlases"]:
            if e["view"] == "iso" and e["pixelsPerMeter"] == RTS_PPM and f"{clip}_se" in e["clips"]:
                t = _cell(out_dir, e, f"{clip}_se")
                if t:
                    tiles.append(t)
                break
    if tiles:
        rows.append(("animations (iso se, part layers)", tiles))
    pad, lab = 6, 16
    W = max(sum(t.width + pad for t in ts if t) for _, ts in rows) + pad
    H = sum(max(t.height for t in ts if t) + lab + pad for _, ts in rows) + pad + 20
    board = Image.new("RGBA", (W, H), (205, 208, 198, 255))
    dr = ImageDraw.Draw(board)
    dr.text((pad, 4), f"{rec['id']}  -  {rec['source']['glb']}  -  sha256 {rec['source']['sha256'][:12]}", fill=(30, 30, 30, 255))
    y = 22
    for label, ts in rows:
        dr.text((pad, y), label, fill=(40, 40, 40, 255))
        y += lab
        x = pad
        for t in ts:
            if t:
                board.alpha_composite(t, (x, y))
                x += t.width + pad
        y += max(t.height for t in ts if t) + pad
    board.convert("RGB").save(os.path.join(out_dir, "previews", f"{key}.board.png"), optimize=True)



def _main(keys, work):
    """bake_masters.py [--damaged-light] key…: --damaged-light adds only the damaged-light views to models already baked."""
    only = ["damagedlight"] if "--damaged-light" in keys else None
    keys = [k for k in keys if not k.startswith("--")]
    meta = load_meta()
    layer_dir = os.path.join(work, LAYER_DIR)
    for key in keys or list(meta):
        force = None
        if os.environ.get("WARLIKE_FORCE_PPM"):  # e.g. "32,32": a very long model (mobile crane) whose 64 px/m frames do not fit in memory
            force = tuple(int(v) for v in os.environ["WARLIKE_FORCE_PPM"].split(","))
        if only:  # same scales as the existing bake of this model (its manifest), whatever the current fitting rule says
            ex = json.load(open(os.path.join(OUT, "glb-" + meta[key][0], f"{key}.sprites2d.json")))["pixelsPerMeter"]
            force = (ex["master"], ex["rts"])
        plan, glb, clips, cams, sockets, layers, node_layer, rings = plan_model(key, meta[key], force, layer_dir=layer_dir)
        if only:
            if not meta[key][2].get("damagedLight"):
                print(key, "no damagedLight in metadata.json: skipped")
                continue
            plan["variants"] = [v for v in plan["variants"] if v["name"] == "damagedlight"]
        pf = os.path.join(work, key + ".plan.json")
        json.dump({"models": [plan]}, open(pf, "w"))
        if HD_PILOT:
            capture_out = os.path.join(work, key + ".capture")
            subprocess.run(["node", os.path.join(HERE, "bake-frames-pilot.mjs"), pf, capture_out], check=True, cwd=ENGINE, env={**os.environ, "WARLIKE_ENGINE": ENGINE, "WARLIKE_LAYER_DIR": layer_dir})
            shutil.move(os.path.join(capture_out, key), os.path.join(work, key))
        else:
            subprocess.run(["node", os.path.join(HERE, "bake-frames.mjs"), pf, work], check=True, cwd=ENGINE, env={**os.environ, "WARLIKE_ENGINE": ENGINE, "WARLIKE_LAYER_DIR": layer_dir})
        rec = build_model(key, meta[key], os.path.join(work, key), glb, clips, cams, sockets, layers, node_layer, rings, only)
        print(key, "layers", list(layers), len(rec["atlases"]), "atlases", len(rec["destroyed"]), "destroyed", len(rec.get("damagedLight", [])), "damaged-light")


def main(keys):
    global OUT
    if not HD_PILOT:
        # Keep legacy behaviour, including the default output path.
        with tempfile.TemporaryDirectory(prefix="masters-") as work:
            return _main(keys, work)
    if not os.environ.get("WARLIKE_OUT") or not os.environ.get("WARLIKE_ENGINE"):
        raise ValueError("HD pilot requires explicit WARLIKE_OUT and WARLIKE_ENGINE")
    if not keys or any(k.startswith("-") for k in keys) or len(set(keys)) != len(keys):
        raise ValueError("HD pilot requires explicit unique model IDs; partial updates are forbidden")
    if SKIP or os.environ.get("WARLIKE_FORCE_PPM"):
        raise ValueError("HD pilot forbids silent clip skipping or forced scale overrides")
    destination = os.path.abspath(OUT)
    if os.path.exists(destination):
        raise FileExistsError(destination)
    # No production catalogue mutation, including accidental output under assets/.
    if os.path.commonpath([os.path.realpath(destination), os.path.realpath(STORE)]) == os.path.realpath(STORE):
        raise ValueError("HD pilot output must be outside the Store checkout")
    if os.path.commonpath([os.path.realpath(destination), os.path.realpath(ENGINE)]) == os.path.realpath(ENGINE):
        raise ValueError("HD pilot output must be outside the Engine checkout")
    os.makedirs(os.path.dirname(destination), exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(prefix=".baker04b-", dir=os.path.dirname(destination)) as tmp:
            OUT = os.path.join(tmp, "package")
            os.makedirs(OUT)
            with tempfile.TemporaryDirectory(prefix="masters-") as work:
                _main(keys, work)
            if os.path.exists(destination):
                raise FileExistsError(destination)
            os.rename(OUT, destination)
    finally:
        OUT = destination


if __name__ == "__main__":
    main(sys.argv[1:])
