"""WAR Sprite Baker, Store side (Claude 2D) — sprite sheets of the WarLike Originals vehicles generated from their GLB
masters (collection `vehicles-glb-sprites`).

The 3D model is the master: every frame is a capture of the Engine GLB by Engine's Sprite Baker (SB.01, Engine's PBR
shader, GLB parser and clip evaluator, run by bake-frames.mjs in Chromium), never a drawing. For each vehicle:
- profile (front +x), top-down (front +x) and 2:1 isometric in 8 screen directions (`move_se`…), 32 px = 1 m;
- clips sampled from the GLB clips: idle, move (Drive), attack (Fire), hatch (HatchOpen), ramp (RampOpen), and
  destroyed (the wreck GLB);
- material mask from a second capture with the paint materials in pure red / green / blue: the 7 faction palettes of
  the Engine catalogue recolour the sheet (`factionPaints`), no duplicated sheet per faction;
- fixed pivot (the model origin, on the ground under the vehicle) for every frame and direction; transparent
  background; frames cropped to one common box per sheet; identical frames share a cell.
Effects (smoke, fire, muzzle flash, dust) are not in these sheets: see `effects-military`.

Usage: WARLIKE_ENGINE=<Engine checkout with SB.01> python3 scripts/sprite-bake/bake_vehicles.py [vehicle ids]
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import struct
import subprocess
import sys
import tempfile

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
STORE = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(STORE, "scripts", "originals2d"))
import iso3d as I  # noqa: E402
from core import AnimatedSheet, Collection, clean_dir  # noqa: E402

ENGINE = os.path.abspath(os.environ.get("WARLIKE_ENGINE", os.path.join(STORE, "..", "WarLike-Engine")))
VEH_DIR = "assets/free/warlike/military-vehicles"
PPM = 32
PITCH_ISO = 30.0  # 2:1 dimetric, as the other 2.5D sheets of the Store
PILOT = ["main-battle-tank", "ifv-wheeled", "apc-tracked"]
KEY = {"Paint1": "#ff0000", "Paint2": "#00ff00", "Paint3": "#0000ff"}
SLOTS = [{"id": "paint1", "label": "Peinture 1 (base du camouflage)", "material": "Paint1"},
         {"id": "paint2", "label": "Peinture 2 (teinte sombre)", "material": "Paint2"},
         {"id": "paint3", "label": "Peinture 3 (teinte claire)", "material": "Paint3"}]
# Plain colour schemes added on the Store side (same three paint slots, no new sheet).
EXTRA_PRESETS = {"couleur · bleu": {"Paint1": "#3a5878", "Paint2": "#273e58", "Paint3": "#56789a"},
                 "couleur · noir": {"Paint1": "#2b2d30", "Paint2": "#1a1b1d", "Paint3": "#3f4246"}}
SCREEN = {"e": (1, 0), "se": (1, 1), "s": (0, 1), "sw": (-1, 1), "w": (-1, 0), "nw": (-1, -1), "n": (0, -1), "ne": (1, -1)}
# clip name in the sheet, GLB clip, frames, fps, loop
CLIPS = [("idle", None, 1, 1, True), ("move", "Drive", 8, 12, True), ("attack", "Fire", 6, 12, False),
         ("hatch", "HatchOpen", 5, 8, False), ("ramp", "RampOpen", 6, 6, False)]


def glb_json(path):
    b = open(path, "rb").read()
    n = struct.unpack("<I", b[12:16])[0]
    return json.loads(b[20:20 + n])


def clip_lengths(path):
    j = glb_json(path)
    return {a["name"]: max(j["accessors"][s["input"]]["max"][0] for s in a["samplers"]) for a in j.get("animations", [])}


def catalogue():
    """Engine's vehicle catalogue (names, palettes), parsed from js/assets/warlike-vehicles.js."""
    out = {}
    for line in open(os.path.join(ENGINE, "js/assets/warlike-vehicles.js"), encoding="utf8"):
        line = line.strip().rstrip(",")
        if line.startswith('{"id":"warlike-vehicle-'):
            e = json.loads(line)
            out[e["id"].removeprefix("warlike-vehicle-")] = e
    return out


def yaw_for(view, d=None):
    """Sprite Baker yaw (camera, degrees; yaw 0 looks from +Z, the vehicles face +Z) for a screen direction."""
    if view in ("side", "top"):
        return 270.0  # front toward screen +x
    dx, dy = SCREEN[d]
    return math.degrees(math.atan2(-dx, dy / math.sin(math.radians(PITCH_ISO)))) % 360


def plan_for(vid):
    master = os.path.join(ENGINE, VEH_DIR, vid + ".glb")
    lengths = clip_lengths(master)
    views = [("side", 0.0, [None]), ("top", 90.0, [None]), ("iso", PITCH_ISO, I.DIRS)]
    W, H = 720, 560
    jobs, wreck = [], []
    for view, pitch, dirs in views:
        for d in dirs:
            yaw = yaw_for(view, d)
            base = dict(width=W, height=H if view != "top" else W, ppm=PPM, yaw=yaw, pitch=pitch, anchor=[W / 2, (H * 0.62) if view != "top" else W / 2])
            suffix = f"_{d}" if d else ""
            for name, clip, n, fps, loop in CLIPS:
                if clip and clip not in lengths:
                    continue
                L = lengths.get(clip, 0)
                for k in range(n):
                    t = (L * k / n) if loop else (L * k / max(1, n - 1))
                    jobs.append(dict(base, name=f"{view}.{name}{suffix}.{k}", clip=clip, time=round(min(t, L), 4)))
            wreck.append(dict(base, name=f"{view}.destroyed{suffix}.0", clip=None, time=0))
    keyed = lambda rel: {m: c for m, c in KEY.items() if m in {x["name"] for x in glb_json(os.path.join(ENGINE, rel))["materials"]}}
    return {"id": vid, "variants": [
        {"name": "master", "url": f"{VEH_DIR}/{vid}.glb", "jobs": jobs, "keyColors": keyed(f"{VEH_DIR}/{vid}.glb")},
        {"name": "wreck", "url": f"{VEH_DIR}/damaged/{vid}.glb", "jobs": wreck, "keyColors": keyed(f"{VEH_DIR}/damaged/{vid}.glb")}]}


class BitmapSheet(AnimatedSheet):
    """AnimatedSheet whose frames are captured bitmaps (tokens into `images`), packed without SVG."""

    def __init__(self, *a, images=None, **k):
        super().__init__(*a, **k)
        self.images = images or {}

    def _compose(self, keyed=False):
        index, cells, rows = self.layout()
        atlas = Image.new("RGBA", (self.cell_w * self.columns, self.cell_h * rows), (0, 0, 0, 0))
        for c, frame, kf in cells:
            atlas.alpha_composite(self.images[kf if keyed else frame], ((c % self.columns) * self.cell_w, (c // self.columns) * self.cell_h))
        return atlas, index, rows

    def render(self):
        return self._compose()

    def render_keyed(self):
        return self._compose(True)[0]


def pack(vid, frames_dir, entry, col):
    names = sorted(f[:-4] for f in os.listdir(frames_dir) if f.endswith(".png") and not f.endswith(".key.png"))
    by_view = {}
    for n in names:
        view, clip, k = n.split(".")
        by_view.setdefault(view, []).append((clip, int(k), n))
    raw = entry.get("materialPalettes") or {}
    palettes = {k.removeprefix("faction · "): v for k, v in raw.items() if k.startswith("faction · ")}
    presets = {k: v for k, v in raw.items() if not k.startswith("faction · ")}  # terrain · …, état · …
    presets.update(EXTRA_PRESETS)
    for view, items in by_view.items():
        imgs = {n: Image.open(os.path.join(frames_dir, n + ".png")).convert("RGBA") for _, _, n in items}
        keys = {n: Image.open(os.path.join(frames_dir, n + ".key.png")).convert("RGBA") for _, _, n in items}
        box = None
        for im in list(imgs.values()) + list(keys.values()):
            bb = im.getbbox()
            if bb:
                box = bb if box is None else (min(box[0], bb[0]), min(box[1], bb[1]), max(box[2], bb[2]), max(box[3], bb[3]))
        box = (max(0, box[0] - 2), max(0, box[1] - 2), box[2] + 2, box[3] + 2)
        cw, ch = box[2] - box[0], box[3] - box[1]
        any_job = next(iter(imgs.values()))
        W, H = any_job.size
        anchor = (W / 2, H * 0.62) if view != "top" else (W / 2, W / 2)
        pivot = ((anchor[0] - box[0]) / cw, (anchor[1] - box[1]) / ch)
        tokens = {}
        for n in imgs:
            for kind, src in (("rgba", imgs[n]), ("key", keys[n])):
                im = src.crop(box)
                tok = hashlib.sha1(im.tobytes()).hexdigest()
                tokens[(n, kind)] = tok
                tokens.setdefault(tok, im)
        images = {t: im for t, im in tokens.items() if isinstance(im, Image.Image)}
        order = {c[0]: i for i, c in enumerate(CLIPS + [("destroyed", None, 1, 1, True)])}
        clips = {}
        for clip, k, n in items:
            clips.setdefault(clip, []).append((k, n))
        clip_names = sorted(clips, key=lambda c: (order[c.split("_")[0] if c.split("_")[0] in order else c], I.DIRS.index(c.rsplit("_", 1)[1]) if view == "iso" else 0))
        n_cells = len(set(tokens[(n, "rgba")] for _, _, n in items))
        cols = max(1, min(n_cells, 4096 // cw, math.ceil(math.sqrt(n_cells * ch / cw))))
        label = {"side": "profil", "top": "vue de dessus", "iso": "isométrique 8 directions"}[view]
        sh = BitmapSheet(f"{vid}-{view}", f"{entry['name']} · {label}", cw, ch, pivot, columns=cols, images=images)
        sh.dedupe = True
        key_frames = []
        for cname in clip_names:
            base = cname.split("_")[0] if view != "iso" else cname.rsplit("_", 1)[0]
            meta = next((c for c in CLIPS if c[0] == base), ("destroyed", None, 1, 1, True))
            seq = [n for _, n in sorted(clips[cname])]
            sh.add(cname, [tokens[(n, "rgba")] for n in seq], meta[3], meta[4])
            key_frames += [tokens[(n, "key")] for n in seq]
        sh.key_frames = key_frames
        defaults = glb_material_colors(vid)
        sh.materials = [{"id": s["id"], "label": s["label"], "default": defaults.get(s["material"], "#808080")} for s in SLOTS]
        persp = {"side": "side", "top": "topdown", "iso": "iso"}[view]
        L = (entry.get("placeSize") or [0, 0, 0])
        e = col.write_animated(sh, category="Vehicles", kind="vehicle", perspective=persp, family=entry.get("packName", "Véhicules"),
                               tags=("vehicule", "militaire", "glb", persp, "war-military-collection"),
                               facing="+x" if view != "iso" else "8 directions",
                               recipe={"source": f"Engine {VEH_DIR}/{vid}.glb", "wreck": f"Engine {VEH_DIR}/damaged/{vid}.glb",
                                       "baker": "WarLike-Engine scripts/sprite-baker/capture.mjs (SB.01, war.sprite-capture.v1)",
                                       "pitch": {"side": 0, "top": 90, "iso": PITCH_ISO}[view], "pixelsPerMeter": PPM})
        e["model3dId"] = entry["id"]
        e["source3d"] = {"glb": f"{VEH_DIR}/{vid}.glb", "wreck": f"{VEH_DIR}/damaged/{vid}.glb", "repo": "WarLike-Engine"}
        if view == "iso":
            e["directions"] = I.DIRS
        e["factionPaints"] = {name: {s["id"]: pal.get(s["material"]) for s in SLOTS} for name, pal in palettes.items()}
        e["paintPresets"] = {name: {s["id"]: pal.get(s["material"]) for s in SLOTS} for name, pal in presets.items()}


def glb_material_colors(vid):
    j = glb_json(os.path.join(ENGINE, VEH_DIR, vid + ".glb"))
    out = {}
    for m in j["materials"]:
        c = m.get("pbrMetallicRoughness", {}).get("baseColorFactor")
        if c:
            srgb = [round(255 * (v ** (1 / 2.2))) for v in c[:3]]
            out[m["name"]] = "#%02x%02x%02x" % tuple(srgb)
    return out


def build(ids):
    cat = catalogue()
    work = tempfile.mkdtemp(prefix="bake-")
    plan = {"models": [plan_for(v) for v in ids]}
    pf = os.path.join(work, "plan.json")
    json.dump(plan, open(pf, "w"))
    subprocess.run(["node", os.path.join(HERE, "bake-frames.mjs"), pf, work], check=True, cwd=ENGINE,
                   env={**os.environ, "WARLIKE_ENGINE": ENGINE})
    cid = "vehicles-glb-sprites"
    clean_dir(cid)
    col = Collection(cid, "Véhicules militaires · sprites générés depuis les modèles 3D", "iron-defiance / broken-front",
                     "Sprites de profil, de dessus et isométriques (8 directions) capturés depuis les modèles GLB maîtres des véhicules "
                     "WarLike Originals par le Sprite Baker d'Engine : même véhicule dans les projets 2D, 2.5D et 3D.",
                     "32 px = 1 m. Profil et dessus : avant vers +x. Isométrique 2:1 : 8 directions (« move_se »…). Pivot au sol sous "
                     "l'origine du modèle, identique pour toutes les images. Couleurs de faction = préréglages des trois peintures. "
                     "Effets (fumée, feu, éclairs) : collection « effects-military ».")
    col.ppm = PPM
    for vid in ids:
        pack(vid, os.path.join(work, vid), cat[vid], col)
    return col.finish()


if __name__ == "__main__":
    info = build(sys.argv[1:] or PILOT)
    print(info["id"], info["assetCount"])
