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
import sys
import tempfile

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
STORE = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import glb_pose as GP  # noqa: E402

ENGINE = os.path.abspath(os.environ.get("WARLIKE_ENGINE", os.path.join(STORE, "..", "WarLike-Engine")))
OUT = os.path.join(STORE, "assets", "free", "warlike-originals-2d", "master-sprites")
SOURCES = {"vehicle": "assets/free/warlike/military-vehicles", "structure": "assets/free/warlike/military-structures"}
LAYER_DIR = ".sprite-bake-layers"  # temporary layer GLBs, served from the Engine checkout, never committed
MASTER_PPM, RTS_PPM = 64, 32
PITCH_ISO = 30.0  # 2:1 dimetric, as every 2.5D sheet of the Store
ORIENT = {"e": (1, 0), "se": (1, 1), "s": (0, 1), "sw": (-1, 1), "w": (-1, 0), "nw": (-1, -1), "n": (0, -1), "ne": (1, -1)}
MOUNTED = ("Turret", "Mount", "Cupola", "Mast", "CraneBase", "ArmBase", "LampMast", "Searchlight", "Dish", "Radar")
KEY = {"Paint1": "#ff0000", "Paint2": "#00ff00", "Paint3": "#0000ff", "Insignia": "#ffffff"}
MARGIN = 2
HEADINGS = 16  # a mounted part turning about the vertical (turret sweep, radar spin…): 16 headings, shared by all clips
LIMITS = {MASTER_PPM: 16 * 1024 * 1024, RTS_PPM: 1024 * 1024}
MAX_SIDE = 4096


def views():
    out = []
    for fam, pitch in (("top", 90.0), ("iso", PITCH_ISO)):
        for o, (dx, dy) in ORIENT.items():
            out.append((fam, o, round(math.degrees(math.atan2(-dx, dy / math.sin(math.radians(pitch)))) % 360, 6), pitch))
    return out + [("side", "right", 270.0, 0.0), ("side", "left", 90.0, 0.0)]


def load_meta():
    models = {}
    for kind, rel in SOURCES.items():
        doc = json.load(open(os.path.join(ENGINE, rel, "metadata.json")))
        for m in doc["models"]:
            models[m["id"].split("-", 2)[2]] = (kind, rel, m, doc)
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
        for t in np.linspace(0, float(c["duration"]), 9):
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


def plan_model(key, meta):
    kind, rel, m, doc = meta
    src = os.path.join(ENGINE, rel, os.path.basename(m["glb"]["url"]))
    glb = GP.Glb(src)
    sockets = [n["name"] for n in m["nodes"] if n["kind"] == "socket"]
    tips = [GP.socket_pose(glb, s)[0] for s in sockets]
    mats = {x["name"] for x in m.get("materials", [])}
    keyc = {k: v for k, v in KEY.items() if k in mats}
    layers = layers_of(m, glb)
    node_layer = {n: ly for ly, ns in layers.items() for n in ns}
    rings = ring_pivots(m, layers)
    clips = []  # (clip, times, loop, fps, derived from, layers it is rendered on)
    cl = {c["name"]: c for c in m["clips"]}
    for c in m["clips"]:
        if c["name"] == "Idle":
            clips.append(("Idle", [0.0], True, 1, None, set(layers)))
            continue
        on = {node_layer.get(n, "base") for n in c.get("nodes", [])} or {"base"}
        if c["name"] == "Reverse" and "Drive" in cl and sorted(c.get("nodes", [])) == sorted(cl["Drive"].get("nodes", [])):
            n = len(frame_times(cl["Drive"])[0])
            clips.append(("Reverse", None, True, round(n / float(c["duration"]), 3), "Drive", on))
            continue
        times, fps = frame_times(c)
        heading = len(on) == 1 and next(iter(on)) != "base" and is_yaw_clip(glb, c, next(iter(on)))
        clips.append((c["name"], times, bool(c.get("loop")), fps, "heading" if heading else None, on))
    cams, ext = {}, {}
    rt = reach(m, glb)
    for fam, o, yaw, pitch in views():  # one canvas per view family: one pivot pixel for the 8 orientations
        e = canvas_ext(rt, tips, yaw, pitch, MASTER_PPM)
        a = ext.get(fam, e)
        ext[fam] = (min(a[0], e[0]), min(a[1], e[1]), max(a[2], e[2]), max(a[3], e[3]))
    # mounted layers are captured around their own pivot: widen the frame by how far that pivot is from the origin
    off = max((math.hypot(p[0], p[2]) + abs(p[1]) for p in rings.values()), default=0.0) * MASTER_PPM
    for fam, o, yaw, pitch in views():
        x0, y0, x1, y1 = ext[fam]
        x0, y0, x1, y1 = x0 - off, y0 - off, x1 + off, y1 + off
        cams[(fam, o)] = dict(width=min(2048, int(math.ceil((x1 - x0 + 16) / 2) * 2)), height=min(2048, int(math.ceil((y1 - y0 + 16) / 2) * 2)),
                              anchor=[round(-x0 + 8, 2), round(-y0 + 8, 2)], yaw=yaw, pitch=pitch)
    os.makedirs(os.path.join(ENGINE, LAYER_DIR), exist_ok=True)
    variants = []
    for ly, keep in layers.items():
        url = f"{LAYER_DIR}/{key}.{ly}.glb"
        GP.write_subset(src, os.path.join(ENGINE, url), keep)
        used = GP.materials_of(glb, keep)
        lkey = {k: v for k, v in keyc.items() if k in used}
        jobs = []
        for fam, o, yaw, pitch in views():
            cam = cams[(fam, o)]
            base = dict(width=cam["width"], height=cam["height"], ppm=MASTER_PPM, yaw=yaw, pitch=pitch, anchor=cam["anchor"], supersample=2,
                        pivot=rings[ly])
            for clip, times, loop, fps, derived, on in clips:
                if ly not in on or (derived and not (derived == "heading" and fam == "side")):
                    continue
                for k, t in enumerate(times):
                    jobs.append(dict(base, name=f"{ly}.{fam}.{o}.{clip}.{k}", clip=None if clip == "Idle" else clip, time=t, loop=loop))
        if any(c[4] == "heading" and ly in c[5] for c in clips):
            for fam in ("top", "iso"):
                cam = next(v for k_, v in cams.items() if k_[0] == fam)
                for h in range(HEADINGS):
                    jobs.append(dict(width=cam["width"], height=cam["height"], ppm=MASTER_PPM, yaw=h * 360 / HEADINGS, pitch=cam["pitch"],
                                     anchor=cam["anchor"], supersample=2, pivot=rings[ly], name=f"{ly}.{fam}.h{h}.Heading.0", clip=None, time=0, loop=False))
        variants.append({"name": ly, "url": url, "jobs": jobs, "keyColors": lkey})
    dest = m.get("destroyed") or m.get("wreck")
    if dest:
        dglb = GP.Glb(os.path.join(ENGINE, rel, "damaged", os.path.basename(dest["url"])))
        dmats = {x["name"] for x in dglb.json.get("materials", [])}
        jobs = []
        for fam, o, yaw, pitch in views():
            cam = cams[(fam, o)]
            jobs.append(dict(width=cam["width"], height=cam["height"], ppm=MASTER_PPM, yaw=yaw, pitch=pitch, anchor=cam["anchor"], supersample=2,
                             name=f"destroyed.{fam}.{o}.Destroyed.0", clip=None, time=0, loop=False))
        variants.append({"name": "destroyed", "url": dest["url"], "jobs": jobs, "keyColors": {k: v for k, v in KEY.items() if k in dmats}})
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
    return Image.fromarray(out, "RGBA")


def half(im):
    return im.convert("RGBa").resize((max(1, im.width // 2), max(1, im.height // 2)), Image.LANCZOS).convert("RGBA")


def png_bytes(im):
    b = io.BytesIO()
    im.save(b, "PNG", optimize=True)
    return b.getvalue()


def write_pages(units, cw, ch, pivot, stem, sheet_meta, limit):
    """units: [(clip name, [(img, mask, sockets)], fps, loop)]; one clip never splits across pages."""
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
        if len(r[5]) > limit and len(page) > 1:
            mid = len(page) // 2
            pages[0:0] = [page[:mid], page[mid:]]
            continue
        if len(r[5]) > limit:
            raise RuntimeError(f"{stem}: one clip alone exceeds the page limit")
        done.append((page, r))
    files = []
    for i, (page, (seqs, c, rows, atlas, matlas, data, n)) in enumerate(done):
        s = stem + (f".p{i + 1}" if len(done) > 1 else "")
        name = os.path.basename(s)
        os.makedirs(os.path.dirname(s), exist_ok=True)
        open(s + ".png", "wb").write(data)
        open(s + ".mask.png", "wb").write(png_bytes(matlas))
        clips_json, sockets = [], {}
        for cname, frames, fps, loop in page:
            clips_json.append({"name": cname, "fps": fps, "loop": loop,
                               "grid": {"columns": c, "rows": rows, "sequence": seqs[cname], "durations": [round(1 / fps, 4)] * len(seqs[cname])}})
            for fr in frames:
                for sn, v in fr[2].items():
                    sockets.setdefault(sn, {"clips": {}})["clips"].setdefault(cname, []).append(v)
        pv = {"x": round(pivot[0] / cw, 5), "y": round(pivot[1] / ch, 5)}
        doc = {"schema": "warlike.animated.sprites.v1", "image": name + ".png", "cell": {"width": cw, "height": ch},
               "spriteAnimation2d": {"activeClip": clips_json[0]["name"], "clips": clips_json}, "pivot": pv,
               "warlikeOriginals": {**sheet_meta, "pivot": pv, "pivotPx": [round(pivot[0], 2), round(pivot[1], 2)],
                                    "materials": {"mask": name + ".mask.png", "encoding": "R,G,B = Paint1,Paint2,Paint3 coverage; white = Insignia"}}}
        if sockets:
            doc["sockets"] = sockets
        open(s + ".sprites.json", "w").write(json.dumps(doc, ensure_ascii=False, indent=1) + "\n")
        files.append({"atlas": name + ".png", "mask": name + ".mask.png", "json": name + ".sprites.json", "clips": [u[0] for u in page],
                      "cell": [cw, ch], "columns": c, "rows": rows, "cells": n, "bytes": len(data)})
    return files


# ---------------------------------------------------------------------------------------------------------- model
def sockets_at(glb, names, clip, t, loop, cam, crop, scale, pivot=(0, 0, 0), mounts=None):
    out = {}
    for ly, ring in (mounts or {}).items():  # where each mounted layer is attached on the base (static: Hull never moves)
        x, y = GP.project(ring, cam["yaw"], cam["pitch"], MASTER_PPM, cam["anchor"])
        out[f"mount_{ly}"] = {"x": round((x - crop[0]) * scale, 1), "y": round((y - crop[1]) * scale, 1), "angle": 0.0}
    for s in names:
        p, d = GP.socket_pose(glb, s, None if clip in ("Idle", None) else clip, t or 0.0, loop)
        x, y = GP.project(p, cam["yaw"], cam["pitch"], MASTER_PPM, cam["anchor"], pivot)
        tx, ty = GP.project(tuple(p[i] + d[i] * 0.5 for i in range(3)), cam["yaw"], cam["pitch"], MASTER_PPM, cam["anchor"], pivot)
        ang = math.degrees(math.atan2(ty - y, tx - x)) if math.hypot(tx - x, ty - y) > 0.5 else 0.0
        out[s.removeprefix("Socket_").lower()] = {"x": round((x - crop[0]) * scale, 1), "y": round((y - crop[1]) * scale, 1), "angle": round(ang, 1)}
    return out


def build_model(key, meta, fdir, glb, clips, cams, sockets, layers, node_layer, rings):
    kind, rel, m, doc = meta
    out_dir = os.path.join(OUT, f"{kind}s", key)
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
                      "destroyed": dest.get("url"), "destroyedSha256": dest.get("sha256")},
           "sizeMeters": m["size"], "units": "metres", "facing": doc["facing"], "bodyMotion": doc.get("bodyMotion"),
           "pixelsPerMeter": {"master": MASTER_PPM, "rts": RTS_PPM, "note": "rts = master downscaled ×0.5; Engine imports the 32 px/m pages (≤ 1 MB)"},
           "palettes": {"source": f"{rel}/metadata.json#palettes", "names": list(doc["palettes"]),
                        "slots": {"r": "Paint1", "g": "Paint2", "b": "Paint3", "white": "Insignia"},
                        "rule": "pixel = mix(pixel, colour × luminance(pixel) / luminance(default), weight); never one image per palette"},
           "views": {}, "layers": {}, "animations": {}, "atlases": [], "destroyed": []}
    for clip, times, loop, fps, derived, on in clips:
        c = next(x for x in m["clips"] if x["name"] == clip)
        nfr = len(times) if times else len(frame_times(next(x for x in m["clips"] if x["name"] == derived))[0])
        extra = {}
        if derived == "heading":
            extra = {"headings": HEADINGS, "method": "top/iso: frames of the part alone at the nearest of 16 headings (22.5°) to its real yaw "
                     "at each time; side: rendered frame by frame; sockets exact"}
        elif derived:
            extra = {"derivedFrom": derived, "order": "reversed"}
        rec["animations"][clip] = {"duration": c["duration"], "loop": loop, "fps": fps, "frames": nfr, "nodes": c.get("nodes", []),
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
        for ly in list(layers) + (["destroyed"] if dest else []):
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
            pivot64 = (anchor[0] - crop[0], anchor[1] - crop[1])
            load = lambda n: Image.open(os.path.join(fdir, n + ".png")).convert("RGBA")
            loadk = lambda n: Image.open(os.path.join(fdir, n + ".key.png")).convert("RGBA") if os.path.exists(os.path.join(fdir, n + ".key.png")) else load(n)
            lsockets = [] if ly == "destroyed" else [s for s in sockets if layer_of_socket(s) == ly]
            mounts = {k: v for k, v in rings.items() if k != "base"} if ly == "base" else None
            for ppm, scale in ((MASTER_PPM, 1.0), (RTS_PPM, 0.5)):
                units, cache = [], {}
                for _, o, _, _ in vs:
                    cam = cams[(fam, o)]
                    if ly == "destroyed":
                        n = f"destroyed.{fam}.{o}.Destroyed.0"
                        img, k_ = load(n).crop(crop), loadk(n).crop(crop)
                        if scale != 1:
                            img, k_ = half(img), half(k_)
                        units.append((f"Destroyed_{o}", [(img, mask_of(img, k_), {})], 1, True))
                        continue
                    for clip, times, loop, fps, derived, on in clips:
                        if ly not in on:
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
                sub = "damaged" if ly == "destroyed" else ""
                stem = os.path.join(out_dir, sub, f"{key}.{'' if ly in ('base', 'destroyed') else ly + '.'}{fam}.{ppm}")
                meta_sheet = {"id": f"{m['id']}.{ly}.{fam}.{ppm}", "model": m["id"], "layer": ly, "view": fam, "pixelsPerMeter": ppm,
                              "sourceSha256": dest.get("sha256") if ly == "destroyed" else m["glb"]["sha256"], "orientations": [o for _, o, _, _ in vs],
                              "generator": "scripts/sprite-bake/bake_masters.py (WarLike Engine Sprite Baker SB.01, war.sprite-capture.v1)"}
                files = write_pages(units, cw, ch, (pivot64[0] * scale, pivot64[1] * scale), stem, meta_sheet, LIMITS[ppm])
                tgt = rec["destroyed"] if ly == "destroyed" else rec["atlases"]
                pre = "damaged/" if ly == "destroyed" else ""
                for f_ in files:
                    tgt.append({"layer": ly, "view": fam, "pixelsPerMeter": ppm, **{k: pre + v if k in ("atlas", "mask", "json") else v for k, v in f_.items()},
                                "pivotPx": [round(pivot64[0] * scale, 1), round(pivot64[1] * scale, 1)]})
    json.dump(rec, open(os.path.join(out_dir, f"{key}.sprites2d.json"), "w"), ensure_ascii=False, indent=1)
    return rec


def main(keys):
    meta = load_meta()
    work = tempfile.mkdtemp(prefix="masters-")
    for key in keys or list(meta):
        plan, glb, clips, cams, sockets, layers, node_layer, rings = plan_model(key, meta[key])
        pf = os.path.join(work, key + ".plan.json")
        json.dump({"models": [plan]}, open(pf, "w"))
        subprocess.run(["node", os.path.join(HERE, "bake-frames.mjs"), pf, work], check=True, cwd=ENGINE, env={**os.environ, "WARLIKE_ENGINE": ENGINE})
        rec = build_model(key, meta[key], os.path.join(work, key), glb, clips, cams, sockets, layers, node_layer, rings)
        print(key, "layers", list(layers), len(rec["atlases"]), "atlases", len(rec["destroyed"]), "destroyed")


if __name__ == "__main__":
    main(sys.argv[1:])
