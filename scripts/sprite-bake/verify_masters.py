"""Checks of the sprites baked from the GLB masters (scripts/sprite-bake/bake_masters.py), per collection.

For every model of the given collections: source SHA-256 = metadata.json; every clip in every view (8 top, 8 iso,
2 side) at 64 and 32 px/m; static Idle and wreck in every view; atlas / mask sizes equal; transparent corners; no
empty frame; 32 px/m pages within Engine limits (≤ 1 MB, ≤ 4096 px); mounted layers centred on their pivot; PNG files
decode; previews present. Prints one line per model and a summary (files, size).
Usage: WARLIKE_ENGINE=<Engine checkout> python3 scripts/sprite-bake/verify_masters.py <collection>…
"""
from __future__ import annotations

import json
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..", "assets", "free", "warlike-originals-2d")
ENGINE = os.environ.get("WARLIKE_ENGINE", os.path.join(HERE, "..", "..", "..", "WarLike-Engine"))
sizes = []
O8 = ["e", "se", "s", "sw", "w", "nw", "n", "ne"]
VIEWS = (("top", O8), ("iso", O8), ("side", ["right", "left"]))


def check(coll):
    doc = json.load(open(os.path.join(ENGINE, "assets/free/warlike", coll, "metadata.json")))
    meta = {m["id"]: m for m in doc["models"]}
    tpose = doc.get("restPose") == "t-pose"
    base = os.path.join(ROOT, "glb-" + coll)
    problems, files, size = {}, 0, 0
    global sizes
    for mid, m in meta.items():
        key = mid.split("-", 2)[2]
        p = []
        rp = os.path.join(base, f"{key}.sprites2d.json")
        if not os.path.exists(rp):
            if os.environ.get("VERIFY_BAKED_ONLY"):  # a lot covering part of a collection (special forces of the 231 soldiers)
                continue
            problems[mid] = ["not baked"]
            continue
        r = json.load(open(rp))
        if r["source"]["sha256"] != m["glb"]["sha256"]:
            p.append("source sha256 differs from metadata.json")
        if m.get("damagedLight") and r["source"].get("damagedLightSha256") != m["damagedLight"]["sha256"]:
            p.append("damaged-light sha256 differs from metadata.json (bake it again from the current GLB)")
        have = set()
        for group in ("static", "atlases", "destroyed", "damagedLight"):
            for a in r.get(group, []):
                d = json.load(open(os.path.join(base, a["json"])))
                im = Image.open(os.path.join(base, a["atlas"]))
                im.load()
                mk = Image.open(os.path.join(base, a["mask"]))
                files += 3
                size += sum(os.path.getsize(os.path.join(base, a[k])) for k in ("atlas", "mask", "json"))
                cw, ch = d["cell"]["width"], d["cell"]["height"]
                if im.size != mk.size:
                    p.append("mask size " + a["atlas"])
                if im.getpixel((0, 0))[3] != 0:
                    p.append("opaque corner " + a["atlas"])
                cols = d["spriteAnimation2d"]["clips"][0]["grid"]["columns"]
                if a["pixelsPerMeter"] == r["pixelsPerMeter"]["rts"] and (os.path.getsize(os.path.join(base, a["atlas"])) > 1048576 or max(im.size) > 4096):
                    p.append("over Engine limits " + a["atlas"])
                if group == "atlases" and a["layer"] != "base" and (abs(d["pivot"]["x"] - 0.5) * cw > 1 or abs(d["pivot"]["y"] - 0.5) * ch > 1):
                    p.append("layer pivot not centred " + a["atlas"])
                for c in d["spriteAnimation2d"]["clips"]:
                    have.add((a["view"], a["pixelsPerMeter"], c["name"]))
                    for k in set(c["grid"]["sequence"]):
                        cell = im.crop(((k % cols) * cw, (k // cols) * ch, (k % cols + 1) * cw, (k // cols + 1) * ch))
                        if cell.getbbox() is None:
                            p.append(f"empty frame {a['atlas']} {c['name']}")
        for ppm in (r["pixelsPerMeter"]["master"], r["pixelsPerMeter"]["rts"]):
            for view, ors in VIEWS:
                for o in ors:
                    for c in [c for c in m["clips"] if not c["name"].startswith("Face_")]:  # facial clips are not baked
                        if (view, ppm, f"{c['name']}_{o}") not in have:
                            p.append(f"missing {view} {ppm} {c['name']}_{o}")
                    if (m.get("destroyed") or m.get("wreck")) and (view, ppm, f"Destroyed_{o}") not in have:
                        p.append(f"missing wreck {view} {ppm} {o}")
                    if m.get("damagedLight") and (view, ppm, f"Damaged_{o}") not in have:
                        p.append(f"missing damaged-light {view} {ppm} {o}")
        # displayed size = master size, whatever the scale: static Idle bounding box ÷ px/m vs metadata size (side right: length × height,
        # top e: length × width), at every resolution of the model
        sz = m["size"]
        for a in r["static"]:
            want = {"side": ("Idle_right", sz["length"], sz["height"]), "top": ("Idle_e", sz["length"], sz["width"])}.get(a["view"])
            if tpose:  # soldiers: dimensions are those of the T-pose (arms spread); the Idle pose keeps only the height
                want = ("Idle_right", None, sz["height"])  # with antennas, packs… if a["view"] == "side" else None
            if not want:
                continue
            d = json.load(open(os.path.join(base, a["json"])))
            c = next((c for c in d["spriteAnimation2d"]["clips"] if c["name"] == want[0]), None)
            if not c:
                continue
            im = Image.open(os.path.join(base, a["atlas"]))
            cw, ch, cols, k = d["cell"]["width"], d["cell"]["height"], c["grid"]["columns"], c["grid"]["sequence"][0]
            bb = im.crop(((k % cols) * cw, (k // cols) * ch, (k % cols + 1) * cw, (k // cols + 1) * ch)).getchannel("A").point(lambda v: 255 if v > 24 else 0).getbbox()
            ppm = a["pixelsPerMeter"]
            got = ((bb[2] - bb[0]) / ppm, (bb[3] - bb[1]) / ppm)
            sizes.append((mid, a["view"], ppm, round(got[0], 2), round(got[1], 2), want[1], want[2]))
            for g, w in zip(got, want[1:]):
                if w is None:
                    continue
                if abs(g - w) > max(3 / ppm, (0.06 if tpose else 0.03) * w):
                    p.append(f"displayed size {a['view']} {ppm} px/m: {got[0]:.2f} × {got[1]:.2f} m vs master {want[1]} × {want[2]} m")
        for k in ("thumbnail", "board"):
            if not os.path.exists(os.path.join(base, r["previews"][k])):
                p.append("missing preview " + k)
        if p:
            problems[mid] = p
        print(("OK  " if not p else "ERR ") + mid, "" if not p else p[:3])
    print(f"{coll}: {len(meta)} models, {len(problems)} with problems, {files} atlas/mask/json files, {size / 1e6:.1f} MB")
    return problems


if __name__ == "__main__":
    bad = {}
    for c in sys.argv[1:]:
        bad.update(check(c))
    if os.environ.get("SIZES"):
        json.dump(sizes, open(os.environ["SIZES"], "w"), indent=0)
    sys.exit(1 if bad else 0)
