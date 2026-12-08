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
ROOT = os.path.join(HERE, "..", "..", "assets", "free", "warlike-originals-2d", "master-sprites")
ENGINE = os.environ.get("WARLIKE_ENGINE", os.path.join(HERE, "..", "..", "..", "WarLike-Engine"))
O8 = ["e", "se", "s", "sw", "w", "nw", "n", "ne"]
VIEWS = (("top", O8), ("iso", O8), ("side", ["right", "left"]))


def check(coll):
    meta = {m["id"]: m for m in json.load(open(os.path.join(ENGINE, "assets/free/warlike", coll, "metadata.json")))["models"]}
    base = os.path.join(ROOT, coll)
    problems, files, size = {}, 0, 0
    for mid, m in meta.items():
        key = mid.split("-", 2)[2]
        p = []
        rp = os.path.join(base, f"{key}.sprites2d.json")
        if not os.path.exists(rp):
            problems[mid] = ["not baked"]
            continue
        r = json.load(open(rp))
        if r["source"]["sha256"] != m["glb"]["sha256"]:
            p.append("source sha256 differs from metadata.json")
        have = set()
        for group in ("static", "atlases", "destroyed"):
            for a in r[group]:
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
                    for c in m["clips"]:
                        if (view, ppm, f"{c['name']}_{o}") not in have:
                            p.append(f"missing {view} {ppm} {c['name']}_{o}")
                    if (m.get("destroyed") or m.get("wreck")) and (view, ppm, f"Destroyed_{o}") not in have:
                        p.append(f"missing wreck {view} {ppm} {o}")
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
    sys.exit(1 if bad else 0)
