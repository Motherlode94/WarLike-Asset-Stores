"""Mounted-layer atlases (turret, mount, cupola, mast…) with their pivot at the centre of the cell.

WarLike Engine's Sprite Socket 2D puts the pivot of an attached sprite on the socket, and an imported sheet's pivot is
the centre of its cell. So every layer page is repacked with cells grown symmetrically around the layer pivot (the
part's own pivot node): the pixels, clips and order do not change; sockets move with the frames.
Usage: python3 scripts/sprite-bake/center_layers.py [model dir…]   (default: every model of master-sprites)
"""
from __future__ import annotations

import glob
import io
import json
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..", "assets", "free", "warlike-originals-2d", "master-sprites")
MAX_SIDE = 4096


def png(im):
    b = io.BytesIO()
    im.save(b, "PNG", optimize=True)
    return b.getvalue()


def recentre(base, entry):
    """Returns the list of entries that replace `entry` (one, or several pages when the bigger cells need them), or
    None when the pivot is already centred."""
    jpath = os.path.join(base, entry["json"])
    doc = json.load(open(jpath))
    cw, ch = doc["cell"]["width"], doc["cell"]["height"]
    px, py = doc["warlikeOriginals"]["pivotPx"]
    g0 = doc["spriteAnimation2d"]["clips"][0]["grid"]
    fits = g0["columns"] * cw <= MAX_SIDE and g0["rows"] * ch <= MAX_SIDE
    if abs(px - cw / 2) < 0.6 and abs(py - ch / 2) < 0.6 and fits:
        return None
    hw, hh = math.ceil(max(px, cw - px)), math.ceil(max(py, ch - py))
    ncw, nch = 2 * hw, 2 * hh
    dx, dy = round(hw - px), round(hh - py)
    old_cols = doc["spriteAnimation2d"]["clips"][0]["grid"]["columns"]
    srcs = {k: Image.open(os.path.join(base, entry[k])).convert("RGBA") for k in ("atlas", "mask")}
    cap = max(1, MAX_SIDE // ncw) * max(1, MAX_SIDE // nch)
    groups, cur, cells = [], [], set()
    for c in doc["spriteAnimation2d"]["clips"]:
        hs = set(c["grid"]["sequence"])
        if cur and len(cells | hs) > cap:
            groups.append(cur)
            cur, cells = [], set()
        cur.append(c)
        cells |= hs
    groups.append(cur)
    stem = entry["json"][: -len(".sprites.json")]
    out_entries = []
    for gi, clips in enumerate(groups):
        old_ids = sorted({k for c in clips for k in c["grid"]["sequence"]})
        remap = {k: i for i, k in enumerate(old_ids)}
        n = len(old_ids)
        cols = max(1, min(n, MAX_SIDE // ncw, math.ceil(math.sqrt(n * nch / ncw))))
        rows = math.ceil(n / cols)
        name = stem if len(groups) == 1 else f"{stem}-{gi + 1}"
        data = {}
        for key, src in srcs.items():
            dst = Image.new("RGBA", (cols * ncw, rows * nch))
            for k, i in remap.items():
                cell = src.crop(((k % old_cols) * cw, (k // old_cols) * ch, (k % old_cols + 1) * cw, (k // old_cols + 1) * ch))
                dst.paste(cell, ((i % cols) * ncw + dx, (i // cols) * nch + dy))
            data[key] = png(dst)
        d2 = json.loads(json.dumps(doc))
        names = {c["name"] for c in clips}
        d2["spriteAnimation2d"]["clips"] = [c for c in d2["spriteAnimation2d"]["clips"] if c["name"] in names]
        d2["spriteAnimation2d"]["activeClip"] = d2["spriteAnimation2d"]["clips"][0]["name"]
        for c in d2["spriteAnimation2d"]["clips"]:
            c["grid"].update(columns=cols, rows=rows, sequence=[remap[k] for k in c["grid"]["sequence"]])
        socks = {}
        for sn, sv in d2.get("sockets", {}).items():
            cl = {cn: [({**v, "x": round(v["x"] + dx, 1), "y": round(v["y"] + dy, 1)} if v else None) for v in fr] for cn, fr in sv["clips"].items() if cn in names}
            if cl:
                socks[sn] = {"clips": cl}
        if socks:
            d2["sockets"] = socks
        else:
            d2.pop("sockets", None)
        base_name = os.path.basename(name)
        d2["image"] = base_name + ".png"
        d2["cell"] = {"width": ncw, "height": nch}
        d2["pivot"] = {"x": 0.5, "y": 0.5}
        d2["warlikeOriginals"].update(pivot={"x": 0.5, "y": 0.5}, pivotPx=[hw, hh])
        d2["warlikeOriginals"]["materials"]["mask"] = base_name + ".mask.png"
        open(os.path.join(base, name + ".png"), "wb").write(data["atlas"])
        open(os.path.join(base, name + ".mask.png"), "wb").write(data["mask"])
        open(os.path.join(base, name + ".sprites.json"), "w").write(json.dumps(d2, ensure_ascii=False, indent=1) + "\n")
        pre = os.path.dirname(entry["json"])
        rel = (pre + "/" if pre else "") + base_name
        out_entries.append({**entry, "atlas": rel + ".png", "mask": rel + ".mask.png", "json": rel + ".sprites.json", "clips": sorted(names),
                            "cell": [ncw, nch], "columns": cols, "rows": rows, "cells": n, "bytes": len(data["atlas"]), "pivotPx": [hw, hh]})
    if len(groups) > 1:  # the original page was replaced by its parts
        for k in ("atlas", "mask", "json"):
            os.remove(os.path.join(base, entry[k]))
    return out_entries


def main(dirs):
    for d in dirs or sorted(glob.glob(os.path.join(ROOT, "*", "*"))):
        rec_path = next(iter(glob.glob(os.path.join(d, "*.sprites2d.json"))), None)
        if not rec_path:
            continue
        rec = json.load(open(rec_path))
        changed, atl = 0, []
        for e in rec["atlases"]:
            r = recentre(d, e) if e["layer"] != "base" else None
            if r is None:
                atl.append(e)
            else:
                changed += 1
                atl += r
        rec["atlases"] = atl
        if changed:
            for ly, info in rec["layers"].items():
                if ly != "base":
                    info["pivotInCell"] = "centre (Sprite Socket 2D attaches the centre of the cell to mount_" + ly + ")"
            json.dump(rec, open(rec_path, "w"), ensure_ascii=False, indent=1)
        print(os.path.basename(d), changed, "layer pages re-centred")


if __name__ == "__main__":
    main(sys.argv[1:])
