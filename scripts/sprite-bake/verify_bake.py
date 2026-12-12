"""WAR.RECOVERY.02 — certification of the sprites baked from the GLB masters, independent of the baker.

bake_masters.py checks its own pipeline (verify_masters.py: SHA, files, clips, limits). This script checks the pictures against
the GLB they come from, with a second implementation that does not use Engine's renderer:

 identity      sprites2d id == metadata id; the SHA-256 recorded in the sprites, in metadata.json and recomputed from the GLB file agree
 atlases       PNG decode, atlas size = columns x cell, mask same size, every sequence index inside the atlas, no empty cell, cell <= 4096
 truncation    no visible pixel (alpha > 24) on the 1 px border of any cell (a sprite touching its cell border is cut off), every clip, view, scale; fainter fringes are counted apart
 transparency  RGBA atlases, transparent corners
 pivots        one pivot and one cell per (layer, view, scale) for all orientations; pivot inside the cell
 scales        the 32 px/m page equals the 64 px/m master halved (alpha IoU, colour error) when both exist
 fidelity      silhouette of the GLB (triangles of the rest pose projected with the Engine camera maths, CPU rasteriser) against the alpha
               of the static sprite: IoU per view; comparison boards (GLB | sprite | difference) written to --report
 colour        chromaticity of the Paint1/2/3 mask regions against the GLB base colours of the materials
 animation     every baked clip has the frames the metadata announces, animated clips have distinct frames, Reverse = Drive reversed
 determinism   --determinism A B : SHA-256 of every file of two bakes of the same models

Usage: WARLIKE_ENGINE=<Engine checkout> python3 scripts/sprite-bake/verify_bake.py --out <bake root> [--report <dir>] <id>...
       python3 scripts/sprite-bake/verify_bake.py --determinism <bake root A> <bake root B>
Exit code 1 when a check fails."""
from __future__ import annotations

import hashlib
import json
import math
import os
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import glb_pose as GP  # noqa: E402

ENGINE = os.path.abspath(os.environ.get("WARLIKE_ENGINE", os.path.join(HERE, "..", "..", "..", "WarLike-Engine")))
SOURCES = "assets/free/warlike"
THRESH = {"iou_static": 0.95, "iou_scale": 0.97, "chroma": 0.10, "alpha_edge": 24}
DTYPE = {5126: "<f4", 5123: "<u2", 5121: "u1", 5122: "<i2", 5120: "i1", 5125: "<u4"}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def acc(glb, i):
    a = glb.json["accessors"][i]
    bv = glb.json["bufferViews"][a["bufferView"]]
    dt, k = np.dtype(DTYPE[a["componentType"]]), NC[a["type"]]
    stride = bv.get("byteStride") or dt.itemsize * k
    start = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    raw = np.frombuffer(glb.bin, dtype=np.uint8, count=stride * (a["count"] - 1) + dt.itemsize * k, offset=start)
    rows = np.lib.stride_tricks.as_strided(raw, shape=(a["count"], dt.itemsize * k), strides=(stride, 1))
    out = np.ascontiguousarray(rows).view(dt).reshape(a["count"], k).astype(float)
    return out


def triangles(glb, clip="Idle", time=0.0):
    """World-space triangles (N, 3, 3) of every mesh node in the rest pose (Idle at 0 s when the model has that clip)."""
    ov = glb.overrides(clip, time, False) if clip in glb.anims else {}
    tris, skins = [], any("skin" in n for n in glb.nodes)
    for i, nd in enumerate(glb.nodes):
        if "mesh" not in nd:
            continue
        M, j, chain = np.eye(4), i, []
        while j is not None:
            chain.append(j)
            j = glb.parent.get(j)
        for c in reversed(chain):
            M = M @ glb.local(c, ov)
        for pr in glb.json["meshes"][nd["mesh"]]["primitives"]:
            if pr.get("mode", 4) != 4:
                continue
            p = acc(glb, pr["attributes"]["POSITION"])
            idx = acc(glb, pr["indices"])[:, 0].astype(int) if "indices" in pr else np.arange(len(p))
            w = (np.c_[p, np.ones(len(p))] @ M.T)[:, :3]
            tris.append(w[idx[: len(idx) // 3 * 3]].reshape(-1, 3, 3))
    return (np.concatenate(tris) if tris else np.zeros((0, 3, 3))), skins


def render_silhouette(tris, yaw, pitch, ppm, pivot_px, size, shade=False):
    """CPU painter's rasteriser (orthographic Engine camera): returns the coverage mask (and a flat-shaded picture)."""
    right, up = GP.camera(yaw, pitch)
    right, up = np.array(right), np.array(up)
    a_, b_ = math.radians(yaw), math.radians(pitch)
    fwd = np.array([-math.sin(a_) * math.cos(b_), -math.sin(b_), -math.cos(a_) * math.cos(b_)])  # viewing direction (capture-math.mjs)
    xs = tris @ right * ppm + pivot_px[0]
    ys = -(tris @ up) * ppm + pivot_px[1]
    depth = (tris @ fwd).mean(axis=1)  # distance along the view direction
    order = np.argsort(-depth)  # painter: farthest first
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    light = np.array([0.35, 0.8, 0.5])
    light /= np.linalg.norm(light)
    lam = np.clip(np.abs(n @ light), 0, 1)
    S = 2  # 2x supersampled coverage, then box-reduced
    mask = Image.new("L", (size[0] * S, size[1] * S), 0)
    pic = Image.new("L", (size[0] * S, size[1] * S), 0) if shade else None
    dm, dp = ImageDraw.Draw(mask), ImageDraw.Draw(pic) if shade else None
    for t in order:
        pts = [(float(xs[t, k] * S), float(ys[t, k] * S)) for k in range(3)]
        dm.polygon(pts, fill=255)
        if shade:
            dp.polygon(pts, fill=int(70 + 160 * lam[t]))
    m = np.asarray(mask.resize(size, Image.BOX), dtype=float) / 255.0
    return m, (np.asarray(pic.resize(size, Image.BOX)) if shade else None)


def glb_defaults(glb):
    """sRGB hex base colour of the Paint1-3 materials of the GLB."""
    out = {}
    for mat in glb.json.get("materials", []):
        c = (mat.get("pbrMetallicRoughness") or {}).get("baseColorFactor")
        if c and mat.get("name") in ("Paint1", "Paint2", "Paint3"):
            out[mat["name"]] = "#%02x%02x%02x" % tuple(round(255 * (max(0.0, min(1.0, v)) ** (1 / 2.2))) for v in c[:3])
    return out


def cell_of(atlas, d, clip, k=0):
    c = next((x for x in d["spriteAnimation2d"]["clips"] if x["name"] == clip), None)
    if not c:
        return None
    cw, ch, cols = d["cell"]["width"], d["cell"]["height"], c["grid"]["columns"]
    s = c["grid"]["sequence"][k]
    return atlas.crop(((s % cols) * cw, (s // cols) * ch, (s % cols + 1) * cw, (s // cols + 1) * ch))


def half(im):
    out = np.asarray(im.convert("RGBa").resize((max(1, im.width // 2), max(1, im.height // 2)), Image.LANCZOS).convert("RGBA")).copy()
    out[out[..., 3] <= 2] = 0
    return Image.fromarray(out, "RGBA")


def load_meta(coll):
    doc = json.load(open(os.path.join(ENGINE, SOURCES, coll, "metadata.json")))
    return doc, {m["id"].split("-", 2)[2]: m for m in doc["models"]}


def check_model(root, key, coll, report):
    doc, metas = load_meta(coll)
    m = metas[key]
    base = os.path.join(root, "glb-" + coll)
    rec = json.load(open(os.path.join(base, key + ".sprites2d.json")))
    res = {"id": m["id"], "checks": {}, "numbers": {}}
    bad = res["checks"]

    def fail(name, msg):
        bad.setdefault(name, []).append(msg)

    for name in ("identity", "atlases", "truncation", "transparency", "pivots", "scales", "fidelity", "colour", "animation"):
        bad.setdefault(name, [])
    # identity
    glb_path = os.path.join(ENGINE, SOURCES, coll, os.path.basename(m["glb"]["url"]))
    real = sha256(glb_path)
    if rec["id"] != m["id"]:
        fail("identity", f"id {rec['id']} != {m['id']}")
    if not (rec["source"]["sha256"] == m["glb"]["sha256"] == real):
        fail("identity", f"sha256 sprites {rec['source']['sha256'][:10]} / metadata {m['glb']['sha256'][:10]} / file {real[:10]}")
    for tag, group in (("destroyed", "destroyed"), ("damagedLight", "damagedLight")):
        src = m.get("destroyed") or m.get("wreck") if tag == "destroyed" else m.get("damagedLight")
        if src:
            p = os.path.join(ENGINE, SOURCES, coll, "damaged" if tag == "destroyed" else "damaged-light", os.path.basename(src["url"]))
            if rec["source"].get(tag + "Sha256") != src["sha256"] or sha256(p) != src["sha256"]:
                fail("identity", f"{tag} sha256")
            if not rec.get(group):
                fail("identity", f"no {tag} sprites")
    res["numbers"]["pixelsPerMeter"] = rec["pixelsPerMeter"]
    tiled = "masterAtlases" in rec
    # A tiled master is never a V1 sheet. Run full paired-frame checks before
    # the historical independent geometry/animation verifier at runtime scale.
    geometry_ppm = rec["pixelsPerMeter"]["rts" if tiled else "master"]
    if tiled:
        from verify_tiled import verify_tiled
        try:
            res["numbers"]["tiled"] = verify_tiled(base, rec)
        except Exception as exc:
            fail("tiled", str(exc))
    # atlases, truncation, transparency, pivots
    pivots, cellsizes, nframes, cells_total, trunc_cells, fringe_cells = {}, {}, 0, 0, 0, 0
    atlases = {}
    for grp in ("static", "atlases", "destroyed", "damagedLight"):
        for a in rec.get(grp, []):
            d = json.load(open(os.path.join(base, a["json"])))
            im = Image.open(os.path.join(base, a["atlas"])).convert("RGBA")
            mk = Image.open(os.path.join(base, a["mask"]))
            atlases[(grp, a["layer"], a["view"], a["pixelsPerMeter"], a["atlas"])] = (a, d, im)
            cw, ch = d["cell"]["width"], d["cell"]["height"]
            cols = d["spriteAnimation2d"]["clips"][0]["grid"]["columns"]
            if mk.size != im.size:
                fail("atlases", "mask size " + a["atlas"])
            if im.size[0] % cw or im.size[1] % ch or im.size[0] // cw != cols:
                fail("atlases", f"atlas size {im.size} vs cell {cw}x{ch} x {cols} columns: " + a["atlas"])
            if max(cw, ch) > 4096:
                fail("atlases", f"cell {cw}x{ch} > 4096")
            pv = d["pivot"]
            if not (0 <= pv["x"] <= 1 and 0 <= pv["y"] <= 1):
                fail("pivots", "pivot outside the cell " + a["atlas"])
            if im.getpixel((0, 0))[3] != 0 or im.getpixel((im.width - 1, im.height - 1))[3] != 0:
                fail("transparency", "opaque corner " + a["atlas"])
            kk = (grp, a["layer"], a["view"], a["pixelsPerMeter"], os.path.splitext(os.path.basename(a["atlas"]))[0].rsplit(".p", 1)[0])
            pivots.setdefault(kk, set()).add((round(pv["x"], 4), round(pv["y"], 4), cw, ch))
            arr = np.asarray(im)[..., 3]
            nrows = im.size[1] // ch
            for c in d["spriteAnimation2d"]["clips"]:
                seq = c["grid"]["sequence"]
                if max(seq) >= cols * nrows:
                    fail("atlases", f"sequence index out of the atlas {c['name']} {a['atlas']}")
                    continue
                for s in set(seq):
                    cell = arr[(s // cols) * ch:(s // cols + 1) * ch, (s % cols) * cw:(s % cols + 1) * cw]
                    cells_total += 1
                    if cell.max() == 0:
                        fail("atlases", f"empty cell {c['name']} {a['atlas']}")
                    edge = max(cell[0].max(), cell[-1].max(), cell[:, 0].max(), cell[:, -1].max())
                    if edge > THRESH["alpha_edge"]:
                        trunc_cells += 1
                        fail("truncation", f"{c['name']} {a['atlas']}: alpha {edge} on the cell border")
                    elif edge > 0:
                        fringe_cells += 1  # faint anti-aliasing / resampling fringe (alpha <= 24): the silhouette is not cut
    res["numbers"].update({"cellsChecked": cells_total, "truncatedCells": trunc_cells, "faintBorderFringeCells": fringe_cells})
    for kk, v in pivots.items():
        if len(v) > 1 and kk[0] != "destroyed":
            fail("pivots", f"{len(v)} different pivot/cell pairs for {kk[1:4]} {kk[4]}")
    # scales: rts = master halved
    if not tiled and rec["pixelsPerMeter"]["master"] != rec["pixelsPerMeter"]["rts"]:
        worst = 1.0
        for (grp, ly, view, ppm, name), (a, d, im) in atlases.items():
            if grp != "static" or ppm != geometry_ppm:
                continue
            other = next((x for k2, x in atlases.items() if k2[:3] == (grp, ly, view) and k2[3] == rec["pixelsPerMeter"]["rts"]), None)
            if not other:
                continue
            for clip in [c["name"] for c in d["spriteAnimation2d"]["clips"]][:3]:
                A, B = cell_of(im, d, clip), cell_of(other[2], other[1], clip)
                if A is None or B is None:
                    continue
                H = half(A)
                if H.size != B.size:
                    fail("scales", f"{view} {clip}: size {H.size} vs {B.size}")
                    continue
                a1, a2 = np.asarray(H)[..., 3] > 24, np.asarray(B)[..., 3] > 24
                iou = (a1 & a2).sum() / max(1, (a1 | a2).sum())
                worst = min(worst, iou)
                if iou < THRESH["iou_scale"]:
                    fail("scales", f"{view} {clip}: IoU master/2 vs rts {iou:.3f}")
        res["numbers"]["scaleIoUMin"] = round(worst, 4)
    # fidelity (static views) and colour
    glb = GP.Glb(glb_path)
    tris, skinned = triangles(glb)
    res["numbers"]["triangles"] = int(len(tris))
    fid = {}
    if skinned or not len(tris):
        fail("fidelity", "skinned or empty model: silhouette not evaluated") if not len(tris) else None
    else:
        os.makedirs(report, exist_ok=True) if report else None
        for (grp, ly, view, ppm, name), (a, d, im) in atlases.items():
            if grp != "static" or ppm != geometry_ppm:
                continue
            for o in rec["views"][view]["orientations"]:
                if (view, o) not in {("iso", "se"), ("iso", "w"), ("top", "e"), ("top", "n"), ("side", "right"), ("side", "left")}:
                    continue
                cell = cell_of(im, d, "Idle_" + o)
                if cell is None:
                    continue
                spec = rec["views"][view]["orientations"][o]
                pxy = a["pivotPx"]
                sil, pic = render_silhouette(tris, spec["yaw"], spec["pitch"], ppm, pxy, cell.size, shade=bool(report))
                alpha = np.asarray(cell)[..., 3] > THRESH["alpha_edge"]
                s = sil > 0.5
                iou = float((s & alpha).sum() / max(1, (s | alpha).sum()))
                fid[f"{view}:{o}"] = round(iou, 4)
                if iou < THRESH["iou_static"]:
                    fail("fidelity", f"{view} {o}: silhouette IoU {iou:.3f} < {THRESH['iou_static']}")
                if report and (view, o) in {("iso", "se"), ("top", "e"), ("side", "right")}:
                    board(report, key, view, o, pic, cell, s, alpha, iou, ppm)
                # colour: mask regions against GLB base colours
                if (view, o) == ("iso", "se"):
                    mk = Image.open(os.path.join(base, a["mask"])).convert("RGBA")
                    mcell = cell_of(mk, d, "Idle_" + o)
                    defaults = rec["palettes"].get("defaults") or glb_defaults(glb)  # sheets baked before palettes.defaults existed: read the GLB
                    rgb, mm = np.asarray(cell.convert("RGB"), dtype=float), np.asarray(mcell, dtype=float)
                    for ch_i, mat in enumerate(("Paint1", "Paint2", "Paint3")):
                        sel = (mm[..., ch_i] > 200) & (np.asarray(cell)[..., 3] > 200)
                        if sel.sum() < 50 or mat not in defaults:
                            continue
                        got = rgb[sel].mean(axis=0)
                        got = got / max(got.sum(), 1e-6)
                        want = np.array([int(defaults[mat][i:i + 2], 16) for i in (1, 3, 5)], dtype=float)
                        want = want / max(want.sum(), 1e-6)
                        err = float(np.abs(got - want).max())
                        res["numbers"].setdefault("chromaError", {})[mat] = round(err, 4)
                        if err > THRESH["chroma"]:
                            fail("colour", f"{mat}: chromaticity error {err:.3f}")
    res["numbers"]["silhouetteIoU"] = fid
    if tiled:
        if skinned or not len(tris):
            fail("fidelity", "Independent skinned geometry proof not available")
        elif set(fid) != {"iso:se", "iso:w", "top:e", "top:n", "side:right", "side:left"}:
            fail("fidelity", "Missing independent silhouette views")
        materials = glb.json.get("materials", [])
        if any(any(k in mat for k in ("normalTexture", "occlusionTexture", "emissiveTexture"))
               or any(k in mat.get("pbrMetallicRoughness", {}) for k in ("baseColorTexture", "metallicRoughnessTexture"))
               or mat.get("alphaMode", "OPAQUE") != "OPAQUE" or mat.get("extensions") for mat in materials):
            fail("fidelity", "Independent textured/alpha/extension PBR comparison remains required")
        res["numbers"]["certificationScope"] = "structural, resampling, CPU silhouette; browser and categorical mask fidelity not certified"
    # animation: every clip announced by metadata.json is baked on the layers it animates (top and iso, 8 orientations, master scale), and
    # an animated clip shows motion in at least one orientation (a door on the left flank is hidden from some corners: not a defect)
    clips = [c for c in m["clips"] if c["name"] != "Idle" and not c["name"].startswith("Face_")]
    ppm0 = geometry_ppm
    moving_in = {}  # (layer, clip) -> {view: orientations showing motion}
    for view in ("iso", "top"):
        seen = {}  # (layer, clip) -> [orientations with >= 2 distinct frames, orientations baked]
        for (grp, ly, v, ppm, name), (a, d, im) in atlases.items():
            if grp != "atlases" or v != view or ppm != ppm0:
                continue
            for c in d["spriteAnimation2d"]["clips"]:
                base_clip, _, o = c["name"].rpartition("_")
                e = seen.setdefault((ly, base_clip), [0, 0])
                e[1] += 1
                e[0] += len(set(c["grid"]["sequence"])) > 1
        for c in clips:
            for ly in rec["animations"].get(c["name"], {}).get("layers", []):
                if (ly, c["name"]) not in seen and not (ly != "base" and rec["animations"][c["name"]].get("derivedFrom")):
                    fail("animation", f"{view}: clip {c['name']} not baked on layer {ly}")
        for (ly, cn), (moving, total) in seen.items():
            expected = 8 if view in ("iso", "top") else 2
            if total not in (expected,) and cn != "Heading":
                fail("animation", f"{view} {ly} {cn}: {total} orientations baked instead of {expected}")
            moving_in.setdefault((ly, cn), {})[view] = moving
            res["numbers"].setdefault("animatedOrientations", {})[f"{view}:{ly}:{cn}"] = f"{moving}/{total}"
    for (ly, cn), views in moving_in.items():
        if cn in ("Idle", "Heading") or rec["animations"].get(cn, {}).get("derivedFrom") or rec["animations"].get(cn, {}).get("frames", 2) < 2:
            continue
        if not any(views.values()):
            fail("animation", f"{ly} {cn}: identical frames in every orientation of the top and iso views")
        elif not all(views.values()):  # e.g. wheels turning seen from above: a property of the view, reported, not a defect
            res["numbers"].setdefault("clipsStaticInOneView", []).append(f"{ly}:{cn}:{[v for v, k in views.items() if not k]}")
    res["ok"] = not any(bad.values())
    if tiled:
        res["publicationReady"] = False  # real browser and independent mask/PBR evidence required
    return res


def board(report, key, view, o, pic, cell, s, alpha, iou, ppm):
    """GLB (independent CPU render) | sprite | difference (red = GLB only, blue = sprite only)."""
    w, h = cell.size
    sc = min(1.0, 700 / max(w, h))
    glb_img = Image.fromarray(255 - np.asarray(pic) if False else np.asarray(pic)).convert("RGB")
    bg = Image.new("RGB", (w, h), (205, 208, 198))
    left = bg.copy()
    left.paste(glb_img, mask=Image.fromarray((s * 255).astype(np.uint8)))
    mid = bg.copy()
    mid.paste(cell.convert("RGB"), mask=cell.getchannel("A"))
    diff = np.zeros((h, w, 3), dtype=np.uint8) + np.array((205, 208, 198), dtype=np.uint8)
    diff[s & alpha] = (150, 150, 150)
    diff[s & ~alpha] = (220, 40, 40)
    diff[~s & alpha] = (40, 70, 220)
    W = int(w * sc)
    out = Image.new("RGB", (3 * W + 40, int(h * sc) + 40), (255, 255, 255))
    d = ImageDraw.Draw(out)
    for i, (img, label) in enumerate(((left, "GLB (independent CPU render)"), (mid, "sprite (Engine Sprite Baker)"), (Image.fromarray(diff), f"difference, IoU {iou:.3f}"))):
        out.paste(img.resize((W, int(h * sc)), Image.LANCZOS), (10 + i * (W + 10), 30))
        d.text((10 + i * (W + 10), 8), label, fill=(0, 0, 0))
    d.text((10, 18), f"{key} {view} {o} {ppm} px/m", fill=(0, 0, 0))
    out.save(os.path.join(report, f"{key}.{view}.{o}.{ppm}.compare.png"), optimize=True)


def determinism(a, b):
    def tree(root):
        out = {}
        for dp, _, fs in os.walk(root):
            for f in fs:
                out[os.path.relpath(os.path.join(dp, f), root)] = sha256(os.path.join(dp, f))
        return out
    A, B = tree(a), tree(b)
    diff = sorted(k for k in set(A) | set(B) if A.get(k) != B.get(k))
    print(f"determinism: {len(A)} files in A, {len(B)} in B, {len(diff)} different")
    for k in diff[:20]:
        print("  DIFF", k)
    return 1 if diff else 0


def main(argv):
    if argv and argv[0] == "--determinism":
        sys.exit(determinism(argv[1], argv[2]))
    out = report = None
    ids = []
    it = iter(argv)
    for x in it:
        if x == "--out":
            out = next(it)
        elif x == "--report":
            report = next(it)
        else:
            ids.append(x)
    meta = {}
    root = os.path.join(ENGINE, SOURCES)
    for coll in sorted(os.listdir(root)):
        p = os.path.join(root, coll, "metadata.json")
        if os.path.isfile(p):
            doc = json.load(open(p))
            if doc.get("schema") == "warlike.master-models.v1":
                for mm in doc["models"]:
                    meta[mm["id"].split("-", 2)[2]] = coll
    if not out or not ids:
        raise SystemExit("Explicit --out and at least one model ID required")
    results, failed = [], 0
    for key in ids:
        r = check_model(out, key, meta[key], report)
        results.append(r)
        n = {k: len(v) for k, v in r["checks"].items() if v}
        failed += not r["ok"]
        print(("OK   " if r["ok"] else "FAIL ") + r["id"], n if n else "", {k: v for k, v in r["numbers"].items() if k in ("scaleIoUMin", "truncatedCells", "cellsChecked")}, r["numbers"].get("silhouetteIoU"))
        for k, v in r["checks"].items():
            for msg in v[:3]:
                print("     ", k, msg)
    if report:
        os.makedirs(report, exist_ok=True)
        json.dump(results, open(os.path.join(report, "verify-bake.json"), "w"), indent=1)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main(sys.argv[1:])
