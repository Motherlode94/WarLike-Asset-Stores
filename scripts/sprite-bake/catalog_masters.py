"""Store catalogue of the sprites baked from the GLB masters: one Store collection per master collection.

assets/free/warlike-originals-2d/glb-<collection>/ keeps the technical manifests (<key>.sprites2d.json,
warlike.sprites2d.v1) and the folders side/ top/ iso/ animations/ damaged/ masks/ previews/, and gains what the Store
reads (sprites.json, collection.json, preview.png), like every other WarLike Originals 2D collection:
- one catalogue entry per view (side / top / iso) of each model: the Engine page (32 px/m, ≤ 1 MB) of its base layer with
  every clip × orientation, its sockets (mount_<layer> included) and its material mask;
- one entry per mounted part (turret, rotor, mast…) and view, attached to the base by its mount_<layer> socket;
- one entry per view for the wreck (static atlas of the 8 / 2 orientations), its Engine sheet kept beside it.
Statics (whole model, Idle), 64 px/m masters, boards and thumbnails are referenced from those entries, never listed twice.
Each page JSON's warlikeOriginals.id becomes its catalogue id (the bake id stays in warlikeOriginals.page).

Also migrates a lot baked with the first layout (master-sprites/<collection>/, *.mask.png, durations in seconds) and,
for a model whose master is 32 px/m, replaces its 16 px/m pages by 32 px/m Engine pages (same scale as every scene).
Usage: WARLIKE_ENGINE=<Engine checkout with the masters> python3 scripts/sprite-bake/catalog_masters.py <collection>…
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bake_masters as BM  # noqa: E402

STORE = os.path.normpath(os.path.join(HERE, "..", ".."))
ROOT = os.path.join(STORE, "assets", "free", "warlike-originals-2d")
URL = "./assets/free/warlike-originals-2d/"
ENGINE = os.environ.get("WARLIKE_ENGINE", os.path.join(STORE, "..", "WarLike-Engine"))
VIEW = {"side": ("side", "2D de profil", "profil"), "top": ("topdown", "2D vue de dessus", "vue de dessus"), "iso": ("iso", "2.5D isométrique", "ISO")}
COLLECTION = {
    "military-aircraft": ("Aéronefs militaires", ["aerien", "aeronef"]),
    "military-drones": ("Drones et robots militaires", ["drone", "robot"]),
    "military-ships": ("Navires militaires", ["naval", "navire"]),
    "military-artillery": ("Artillerie", ["artillerie"]),
    "military-vehicles": ("Véhicules militaires", ["terrestre", "blinde"]),
    "military-structures": ("Structures militaires", ["structure", "batiment"]),
    "civilian-vehicles": ("Voitures civiles", ["civil", "voiture", "trafic"]),
    "rail": ("Ferroviaire", ["train", "rail"]),
    "airport": ("Aéroport", ["aeroport", "civil"]),
    "racing-vehicles": ("Véhicules de course", ["course", "voiture", "racing"]),
    "weapons": ("Armes", ["arme", "weapon"]),
    "military": ("Soldats", ["soldat", "infanterie"]),
}
CATEGORY = {"military": ("Characters", "soldat"), "weapons": ("Weapons", "arme"), "military-structures": ("Buildings", "structure"), "airport": ("Buildings", "aeroport")}
FAMILY = [("helicopter", "Hélicoptères"), ("jet", "Avions"), ("plane", "Avions"), ("robot", "Robots"), ("ugv", "Robots"), ("usv", "Drones"),
          ("drone", "Drones"), ("copter", "Drones"), ("fpv", "Drones"), ("loitering", "Drones"), ("vtol", "Drones"), ("submarine", "Sous-marins"),
          ("boat", "Bateaux"), ("machine-pistol", "Pistolets-mitrailleurs"), ("smg", "Pistolets-mitrailleurs"), ("pistol", "Armes de poing"), ("revolver", "Armes de poing"), ("rifle", "Fusils"), ("carbine", "Fusils"), ("shotgun", "Fusils à pompe"), ("machine-gun", "Mitrailleuses"), ("launcher", "Lance-roquettes et lance-grenades"), ("grenade", "Grenades"), ("knife", "Armes blanches"), ("bayonet", "Armes blanches"), ("machete", "Armes blanches"), ("kart", "Karts"), ("formula", "Monoplaces"), ("buggy", "Tout-terrain"), ("truck", "Tout-terrain"), ("rib", "Bateaux"), ("craft", "Bateaux"), ("corvette", "Navires"), ("car", "Voitures")]
PART = {"turret": "Tourelle", "mount": "Affût", "cupola": "Coupole", "mast": "Mât", "cranebase": "Grue", "armbase": "Bras", "lampmast": "Mât d'éclairage",
        "searchlight": "Projecteur", "dish": "Antenne", "radar": "Radar", "rotor": "Rotor", "ciws": "Défense rapprochée", "periscope": "Périscope", "crown": "Couronne"}
SLOTS = [("r", "Paint1", "paint", "Peinture principale"), ("g", "Paint2", "secondary", "Peinture secondaire"), ("b", "Paint3", "detail", "Détails peints")]
ORIENT_LABEL = {"e": "est", "se": "sud-est", "s": "sud", "sw": "sud-ouest", "w": "ouest", "nw": "nord-ouest", "n": "nord", "ne": "nord-est", "right": "droite", "left": "gauche"}


def rel(path):
    return URL + os.path.relpath(path, ROOT).replace(os.sep, "/")


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def migrate(coll):
    """First layout → glb-<collection>/, *.materials.png masks, durations as Engine weights."""
    old, new = os.path.join(ROOT, "master-sprites", coll), os.path.join(ROOT, "glb-" + coll)
    if os.path.isdir(old):
        os.makedirs(os.path.dirname(new), exist_ok=True)
        shutil.move(old, new)
        if not os.listdir(os.path.join(ROOT, "master-sprites")):
            os.rmdir(os.path.join(ROOT, "master-sprites"))
    for dp, _, fs in os.walk(new):
        for f in fs:
            p = os.path.join(dp, f)
            if f.endswith(".mask.png"):
                os.rename(p, p[: -len(".mask.png")] + ".materials.png")
            elif f.endswith(".sprites.json"):
                d = json.load(open(p))
                for c in d["spriteAnimation2d"]["clips"]:
                    c["grid"]["durations"] = [1] * len(c["grid"]["sequence"])
                mat = d["warlikeOriginals"].get("materials")
                if mat:
                    mat["mask"] = mat["mask"].replace(".mask.png", ".materials.png")
                json.dump(d, open(p, "w"), ensure_ascii=False, indent=1)
                open(p, "a").write("\n")
            elif f.endswith(".sprites2d.json"):
                r = json.load(open(p))
                for g in ("static", "atlases", "destroyed", "damagedLight"):
                    for e in r.get(g, []):
                        e["mask"] = e["mask"].replace(".mask.png", ".materials.png")
                json.dump(r, open(p, "w"), ensure_ascii=False, indent=1)
    rename_pages(new)
    return new


def rename_pages(base):
    """Static and wreck pages get their own names (<key>.static.<view>…, <key>.wreck.<view>…): Engine names each imported
    object after its image, so a wreck must not be called like the animated page of the same view."""
    keys = [f[: -len(".sprites2d.json")] for f in os.listdir(base) if f.endswith(".sprites2d.json")]
    moved = {}
    for sub, tag in (("damaged", "wreck"), ("side", "static"), ("top", "static"), ("iso", "static")):
        for d in (os.path.join(base, sub), os.path.join(base, "masks", sub)):
            if not os.path.isdir(d):
                continue
            for f in os.listdir(d):
                k = next((k for k in keys if f.startswith(k + ".") and f[len(k) + 1:].split(".")[0] in ("side", "top", "iso")), None)
                if k:
                    nf = f"{k}.{tag}.{f[len(k) + 1:]}"
                    os.rename(os.path.join(d, f), os.path.join(d, nf))
                    moved[os.path.relpath(os.path.join(d, f), base)] = os.path.relpath(os.path.join(d, nf), base)
    if not moved:
        return
    for k in keys:
        rp = os.path.join(base, f"{k}.sprites2d.json")
        r = json.load(open(rp))
        for g in ("static", "destroyed"):
            for e in r[g]:
                for x in ("atlas", "mask", "json"):
                    e[x] = moved.get(e[x], e[x])
        json.dump(r, open(rp, "w"), ensure_ascii=False, indent=1)
    for old, nw in moved.items():
        if nw.endswith(".sprites.json") and not nw.startswith("masks"):
            p = os.path.join(base, nw)
            d = json.load(open(p))
            d["image"] = os.path.basename(nw).replace(".sprites.json", ".png")
            m = d["warlikeOriginals"].get("materials")
            if m:
                m["mask"] = os.path.relpath(os.path.join(base, moved.get(os.path.normpath(os.path.join(os.path.dirname(old), m["mask"])), "")), os.path.dirname(p))
            json.dump(d, open(p, "w"), ensure_ascii=False, indent=1)
            open(p, "a").write("\n")


def units_of(base, entry):
    """Cells, masks and sockets of one page, clip by clip (to page them again)."""
    d = json.load(open(os.path.join(base, entry["json"])))
    im = Image.open(os.path.join(base, entry["atlas"])).convert("RGBA")
    mk = Image.open(os.path.join(base, entry["mask"])).convert("RGBA")
    cw, ch = d["cell"]["width"], d["cell"]["height"]
    out = []
    for c in d["spriteAnimation2d"]["clips"]:
        cols, frames = c["grid"]["columns"], []
        for i, k in enumerate(c["grid"]["sequence"]):
            box = ((k % cols) * cw, (k // cols) * ch, (k % cols + 1) * cw, (k // cols + 1) * ch)
            socks = {n: s["clips"][c["name"]][i] for n, s in d.get("sockets", {}).items() if c["name"] in s["clips"]}
            frames.append((im.crop(box), mk.crop(box), socks))
        out.append((c["name"], frames, c["fps"], c["loop"]))
    return d, out


def engine_scale(base, key, rec):
    """A model mastered at 32 px/m or less (it only fits the 2048 px capture frame there): its Engine pages are the master
    itself, paged for Engine (no halved copy, no duplicate). Below 32 px/m the Engine pages stay at the master scale."""
    ppm = rec["pixelsPerMeter"]
    M = ppm["master"]
    if M > 32 or ppm["rts"] == M:
        return False
    for g in ("static", "atlases", "destroyed", "damagedLight"):
        groups = {}
        for e in rec.get(g, []):
            groups.setdefault((e["layer"], e["view"]), []).append(e)
        kept = []
        for (ly, view), es in groups.items():
            src = sorted((e for e in es if e["pixelsPerMeter"] == M), key=lambda e: e["json"])
            units, doc = [], None
            for e in src:
                doc, u = units_of(base, e)
                units += u
            for e in es:
                for k in ("atlas", "mask", "json"):
                    os.remove(os.path.join(base, e[k]))
            meta = {k: v for k, v in doc["warlikeOriginals"].items() if k not in ("pivot", "pivotPx", "materials")}
            sub = os.path.dirname(src[0]["json"])
            name = os.path.basename(src[0]["json"]).split(".")
            stem = os.path.join(base, sub, ".".join(name[: name.index(str(M)) + 1]))
            px = doc["warlikeOriginals"]["pivotPx"]
            files = BM.write_pages(units, doc["cell"]["width"], doc["cell"]["height"], px, stem, meta, BM.LIMITS["rts"], os.path.join(base, "masks", sub))
            for f in files:
                kept.append({"layer": ly, "view": view, "pixelsPerMeter": M, **{k: (os.path.normpath(sub + "/" + v) if k in ("atlas", "mask", "json") else v) for k, v in f.items()},
                             "pivotPx": px})
        rec[g] = kept
    rec["pixelsPerMeter"] = {**ppm, "rts": M, "note": "rts = the Engine pages: the master itself here (one set, no duplicate)" +
                             ("" if M == 32 else f"; {M} px/m because the model only fits the 2048 px capture frame at that scale: show it ×{32 // M} in a 32 px/m scene")}
    BM.MASTER_PPM = BM.RTS_PPM = M
    BM.previews(base, key, rec)
    json.dump(rec, open(os.path.join(base, f"{key}.sprites2d.json"), "w"), ensure_ascii=False, indent=1)
    return True


def variant_safe(base, key, rec):
    """Engine pages over the variant-safe budget (bake_masters.LIMITS["rts"]) are paged again, group by group."""
    ppm, changed = rec["pixelsPerMeter"]["rts"], False
    for g in ("static", "atlases", "destroyed", "damagedLight"):
        groups, keep = {}, []
        for e in rec.get(g, []):
            (groups.setdefault((e["layer"], e["view"]), []) if e["pixelsPerMeter"] == ppm else keep).append(e)
        for (ly, view), es in groups.items():
            es.sort(key=lambda e: e["json"])
            if all(os.path.getsize(os.path.join(base, e["atlas"])) <= BM.LIMITS["rts"] for e in es):
                keep += es
                continue
            changed = True
            units, doc = [], None
            for e in es:
                doc, u = units_of(base, e)
                units += u
            for e in es:
                for k in ("atlas", "mask", "json"):
                    os.remove(os.path.join(base, e[k]))
                ap = os.path.join(base, e["json"]).replace(".sprites.json", ".atlas.json")
                if os.path.exists(ap):
                    os.remove(ap)
            meta = {k: v for k, v in doc["warlikeOriginals"].items() if k not in ("pivot", "pivotPx", "materials", "page")}
            meta["id"] = doc["warlikeOriginals"].get("page") or meta["id"]
            sub = os.path.dirname(es[0]["json"])
            name = os.path.basename(es[0]["json"]).split(".")
            stem = os.path.join(base, sub, ".".join(name[: name.index(str(ppm)) + 1]))
            px = doc["warlikeOriginals"]["pivotPx"]
            for f in BM.write_pages(units, doc["cell"]["width"], doc["cell"]["height"], px, stem, meta, BM.LIMITS["rts"], os.path.join(base, "masks", sub)):
                keep.append({"layer": ly, "view": view, "pixelsPerMeter": ppm, **{k: (os.path.normpath(sub + "/" + v) if k in ("atlas", "mask", "json") else v) for k, v in f.items()},
                             "pivotPx": px})
        rec[g] = keep
    if changed:
        json.dump(rec, open(os.path.join(base, f"{key}.sprites2d.json"), "w"), ensure_ascii=False, indent=1)
    return changed


def family_of(m, coll):
    if coll == "military":  # soldiers: special forces apart, the others by faction
        return "Forces spéciales" if m["id"].rsplit("-", 1)[-1] in ("commando", "sniper", "recon", "breacher", "freefall", "jtac") else "Infanterie"
    text = (m.get("role", "") + " " + m["id"]).lower()
    f = next((f for k, f in FAMILY if k in text), COLLECTION.get(coll, ("Véhicules",))[0])
    return "Voitures de course" if coll == "racing-vehicles" and f in ("Voitures", "Véhicules de course") else f


def collection_preview(base, keys):
    th = [Image.open(os.path.join(base, "previews", k + ".png")).convert("RGBA") for k in keys]
    cols = min(4, len(th))
    rows = (len(th) + cols - 1) // cols
    out = Image.new("RGBA", (cols * 256, rows * 256))
    for i, t in enumerate(th):
        out.alpha_composite(t, ((i % cols) * 256, (i // cols) * 256))
    out.thumbnail((768, 768), Image.LANCZOS)
    out.save(os.path.join(base, "preview.png"), optimize=True)


def catalogue(coll):
    base = migrate(coll)
    md = json.load(open(os.path.join(ENGINE, "assets/free/warlike", coll, "metadata.json")))
    cname, ctags = COLLECTION.get(coll, (coll, []))
    cid, pack = "glb-" + coll, "wlo2d-glb-" + coll
    pack_name = f"WarLike Originals 2D · {cname} · masters GLB"
    military = coll.startswith("military")
    game = "iron-defiance / broken-front" if military or coll == "weapons" else "warlike-racing" if coll == "racing-vehicles" else "warlike-city / simulation"
    genres = ["battlefield", "tactical", "rts"] if military or coll == "weapons" else ["racing", "arcade", "simulation"] if coll == "racing-vehicles" else ["simulation", "openworld", "racing"]
    entries, keys = [], []
    for m in md["models"]:
        key = m["id"].split("-", 2)[2]
        rp = os.path.join(base, f"{key}.sprites2d.json")
        if not os.path.exists(rp):
            continue
        rec = json.load(open(rp))
        engine_scale(base, key, rec)
        variant_safe(base, key, rec)
        keys.append(key)
        ppm = rec["pixelsPerMeter"]["rts"]
        mats = {x["name"]: x["color"] for x in m.get("materials", [])}
        rec_names = [r for r in (md.get("recolourable") or []) if isinstance(r, str)]
        slot_def = SLOTS if not rec_names or rec_names[:3] == ["Paint1", "Paint2", "Paint3"] else \
            [(ch, n, n.lower(), f"Camouflage {i + 1}") for i, (ch, n) in enumerate(zip("rgb", rec_names[:3]))]
        slots = [{"channel": ch, "id": sid, "label": lab, "default": mats[n]} for ch, n, sid, lab in slot_def if n in mats]
        category, noun = CATEGORY.get(coll, ("Vehicles", "vehicule"))
        common = {"category": category, "pack": pack, "packName": pack_name, "game": game, "family": family_of(m, coll), "genres": genres,
                  "sourceType": "png", "license": "CC0-1.0", "author": "WarLike Originals", "sourceUrl": "https://github.com/Motherlode94/WarLike-Asset-Stores",
                  "model3dId": m["id"], "source": {"glb": m["glb"]["url"], "sha256": m["glb"]["sha256"], "metadata": f"assets/free/warlike/{coll}/metadata.json", "repo": "WarLike-Engine"},
                  "sizeMeters": m["size"], "pixelsPerMeter": ppm, "masterPixelsPerMeter": rec["pixelsPerMeter"]["master"],
                  "sceneScale": round(32 / ppm, 3),  # temporary compatibility metadata only: never applied by the Store, and never on top of Engine's native pixelsPerMeter conversion (#665)
                  "manifest": rel(rp), "previews": {k: rel(os.path.join(base, v)) for k, v in rec["previews"].items()}}
        tags0 = [noun, "militaire" if military else "civil", *ctags, key, m.get("role", ""), "glb-master", cid]
        for view, (persp, plabel, vlabel) in VIEW.items():
            pages = lambda g, ly: sorted((e for e in rec.get(g, []) if e["layer"] == ly and e["view"] == view and e["pixelsPerMeter"] == ppm), key=lambda e: e["json"])

            def entry(e, eid, name, kind, extra):
                png, doc_path = os.path.join(base, e["atlas"]), os.path.join(base, e["json"])
                d = json.load(open(doc_path))
                d["warlikeOriginals"]["page"] = d["warlikeOriginals"].get("page") or d["warlikeOriginals"]["id"]
                d["warlikeOriginals"]["id"] = eid
                json.dump(d, open(doc_path, "w"), ensure_ascii=False, indent=1)
                open(doc_path, "a").write("\n")
                w, h = Image.open(png).size
                clips = d["spriteAnimation2d"]["clips"]
                cols, rows = clips[0]["grid"]["columns"], clips[0]["grid"]["rows"]
                a = {"id": eid, "name": name, **common, "kind": kind, "perspective": persp, "perspectiveLabel": plabel,
                     "tags": [t for t in tags0 + [persp] + extra.pop("tags", []) if t], "spriteUrl": rel(png), "width": w, "height": h,
                     "sha256": sha(png), "bytes": os.path.getsize(png), "animation": d["spriteAnimation2d"]["activeClip"],
                     "directions": d["warlikeOriginals"].get("orientations"), "materials": {"mask": rel(os.path.join(base, e["mask"])), "slots": slots}}
                grid = {"json": rel(doc_path), "cell": {"width": d["cell"]["width"], "height": d["cell"]["height"]}, "columns": cols, "rows": rows}
                return a, d, grid, clips


            def as_atlas(a, e, d, grid, clips, name):
                """A static set of cells (wreck, or a part that barely changes in this view): Store atlas + its Engine sheet."""
                atlas_path = os.path.join(base, e["json"]).replace(".sprites.json", ".atlas.json")
                cells = []
                for c in clips:
                    k = c["grid"]["sequence"][0]
                    cells.append({"name": c["name"], "orientation": ORIENT_LABEL.get(c["name"].split("_")[-1]), "pivot": d["pivot"], "index": k,
                                  "rect": {"x": (k % grid["columns"]) * grid["cell"]["width"], "y": (k // grid["columns"]) * grid["cell"]["height"], **grid["cell"]}})
                json.dump({"schema": "warlike.originals.atlas.v1", "id": a["id"], "name": name, "image": os.path.basename(e["atlas"]), "cell": grid["cell"],
                           "columns": grid["columns"], "rows": grid["rows"], "perspective": persp, "pixelsPerMeter": ppm, "cells": cells},
                          open(atlas_path, "w"), ensure_ascii=False, indent=1)
                a.pop("sheet", None)
                a["atlas"] = {"json": rel(atlas_path), "cell": grid["cell"], "columns": grid["columns"], "rows": grid["rows"], "count": len(cells),
                              "names": [c["name"] for c in cells]}
                a["engineSheet"] = grid["json"]

            def sheet(a, d, grid, clips, e, name):
                a["sheet"] = {**grid, "pivot": d["pivot"], "clips": {c["name"]: {"sequence": c["grid"]["sequence"], "fps": c["fps"], "loop": c["loop"],
                                                                                  "durations": c["grid"]["durations"]} for c in clips}}
                if d.get("sockets"):
                    # sockets drawn on (or next to) the sprite; points far off it (a chase camera behind a car) stay in the
                    # Engine JSON and are listed apart, the Store only previews the near ones
                    cw_, ch_ = d["cell"]["width"], d["cell"]["height"]
                    near = lambda v: all(-48 <= f["x"] <= cw_ + 48 and -48 <= f["y"] <= ch_ + 48 for fs in v["clips"].values() for f in fs if f)
                    a["sockets"] = {s: sorted(v["clips"]) for s, v in d["sockets"].items() if near(v)}
                    far = sorted(s for s, v in d["sockets"].items() if not near(v))
                    if far:
                        a["remoteSockets"] = far
                    if not a["sockets"]:
                        del a["sockets"]
                distinct = {k for c in clips for k in c["grid"]["sequence"]}
                if len(distinct) < 5 or not any(len(c["grid"]["sequence"]) > 1 for c in clips):  # the Store's rule for an animated sheet
                    as_atlas(a, e, d, grid, clips, name)
                    a.pop("sockets", None)
                    a["tags"].append("statique")
            base_ids = []
            for i, e in enumerate(pages("atlases", "base")):
                n = len(pages("atlases", "base"))
                eid = f"free-wlo2d-{cid}-{key}-{view}" + (f"-p{i + 1}" if n > 1 else "")
                nm = f"{rec['name']} · {vlabel}" + (f" ({i + 1}/{n})" if n > 1 else "")
                a, d, grid, clips = entry(e, eid, nm, {"Vehicles": "vehicle", "Characters": "unit", "Weapons": "weapon", "Buildings": "building"}.get(category, "prop"), {})
                sheet(a, d, grid, clips, e, nm)
                a["static"] = [{"json": rel(os.path.join(base, s["json"])), "png": rel(os.path.join(base, s["atlas"]))} for s in pages("static", "static")]
                a["master"] = [{"json": rel(os.path.join(base, s["json"])), "png": rel(os.path.join(base, s["atlas"]))}
                               for s in rec["atlases"] if s["layer"] == "base" and s["view"] == view and s["pixelsPerMeter"] != ppm]
                entries.append(a)
                base_ids.append(eid)
            for ly in [x for x in rec["layers"] if x != "base"]:
                ps = pages("atlases", ly)
                for i, e in enumerate(ps):
                    eid = f"free-wlo2d-{cid}-{key}-{ly}-{view}" + (f"-p{i + 1}" if len(ps) > 1 else "")
                    label = PART.get(ly, ly)
                    nm = f"{rec['name']} · {label} · {vlabel}" + (f" ({i + 1}/{len(ps)})" if len(ps) > 1 else "")
                    a, d, grid, clips = entry(e, eid, nm, "part", {"tags": ["piece", ly]})
                    sheet(a, d, grid, clips, e, nm)
                    a["attachTo"] = base_ids[0] if base_ids else None
                    a["mount"] = {"socket": f"mount_{ly}", "relativeTo": base_ids, "units": "px", "pivot": "cell centre (Sprite Socket 2D)"}
                    entries.append(a)
            for i, e in enumerate(pages("damagedLight", "damagedlight")):
                n = len(pages("damagedLight", "damagedlight"))
                eid = f"free-wlo2d-{cid}-{key}-{view}-endommage" + (f"-p{i + 1}" if n > 1 else "")
                name = f"{rec['name']} · endommagé · {vlabel}" + (f" ({i + 1}/{n})" if n > 1 else "")
                a, d, grid, clips = entry(e, eid, name, "vehicle" if category == "Vehicles" else "prop", {"tags": ["endommage", "damaged-light", "impacts"]})
                as_atlas(a, e, d, grid, clips, name)
                a["damagedOf"] = base_ids
                a["source"] = {**common["source"], "glb": m["damagedLight"]["url"], "sha256": m["damagedLight"]["sha256"]}
                entries.append(a)
            for i, e in enumerate(pages("destroyed", "destroyed")):
                n = len(pages("destroyed", "destroyed"))
                eid = f"free-wlo2d-{cid}-{key}-{view}-epave" + (f"-p{i + 1}" if n > 1 else "")
                name = f"{rec['name']} · épave · {vlabel}" + (f" ({i + 1}/{n})" if n > 1 else "")
                a, d, grid, clips = entry(e, eid, name, "vehicle", {"tags": ["detruit", "epave", "damaged"]})
                as_atlas(a, e, d, grid, clips, name)
                a["damagedOf"] = base_ids
                entries.append(a)
    collection_preview(base, keys)
    json.dump(entries, open(os.path.join(base, "sprites.json"), "w"), ensure_ascii=False, indent=1)
    files = sorted(os.path.relpath(os.path.join(dp, f), base).replace(os.sep, "/") for dp, _, fs in os.walk(base) for f in fs)
    info = {"schema": "warlike.originals.collection.v1", "id": cid, "name": f"{cname} · masters GLB (2D / 2.5D)", "game": game,
            "artDirection": "Rendu par le Sprite Baker de WarLike Engine depuis les GLB maîtres (caméra orthographique, éclairage standard, PBR conservé). "
                            "Aucun effet (fumée, poussière, lumière, sillage) cuit dans les sprites.",
            "note": "Une entrée par vue (profil, dessus, ISO) et par pièce montée ; épaves à part. Pages Engine à 32 px/m (≤ 1 MB) ; masters à "
                    "64 px/m référencés. Recoloration par masque (R/G/B = Paint1/2/3, blanc = insigne). Manifestes techniques : <modèle>.sprites2d.json. « sceneScale » est une métadonnée de compatibilité temporaire : Engine convertit nativement la taille depuis warlikeOriginals.pixelsPerMeter (#665), elle ne doit jamais s'y ajouter.",
            "pixelsPerMeter": 32, "assetCount": len(entries), "animatedCount": sum(1 for e in entries if "sheet" in e),
            "models": [m["id"] for m in md["models"] if m["id"].split("-", 2)[2] in keys], "preview": rel(os.path.join(base, "preview.png")), "files": files + ["collection.json"]}
    info["files"] = sorted(set(info["files"]))
    json.dump(info, open(os.path.join(base, "collection.json"), "w"), ensure_ascii=False, indent=1)
    print(f"{cid}: {len(keys)} models, {len(entries)} catalogue entries, {len(info['files'])} files")


if __name__ == "__main__":
    for c in sys.argv[1:]:
        catalogue(c)
