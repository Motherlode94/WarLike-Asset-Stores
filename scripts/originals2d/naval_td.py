"""WAR MILITARY COLLECTION, lot 5 — naval forces (collection `naval-topdown`) and ground robots (`robots-topdown`).

Only what docs/military-2d-inventory.md lists as missing from above. Same format as lots 2 to 4: idle / move /
damaged / destroyed, three paint slots with 7 faction presets, parts with x / y mounts. Ships keep their real
proportions; the long ones are drawn at a smaller scale, written in their sheet (pixelsPerMeter) — 32, 16, 8 or
4 px = 1 m — so that a 330 m carrier stays a usable sheet.
"""
from __future__ import annotations

import math
import sys

import armor_td as A
import naval_robots_mil as NR
import vehicles as VH
import vehicles_td as V
from core import Collection, clean_dir, group
from vehicles_td import Paint

V.DRAW.update(NR.DRAW)
NAVY = ("#7d868e", "#9aa2a8", "#e0e4e8")
G = ("iron-defiance", "broken-front", "war-military-collection")
gun = lambda x, y=0.0, size=0.16, slug="canon", label="Tourelle de canon": dict(kind="naval_gun", x=x, y=y, gun_size=size, slug=slug, label=label)
NAVAL = [
    ("zodiac", "Zodiac militaire", "ship", dict(L=5.8, W=2.5, style="zodiac"), ("#3a3d36", "#2a2c2e", "#e3a51c"), []),
    ("vedette-rapide", "Vedette rapide d'attaque", "ship", dict(L=24.0, W=6.0, style="vedette"), NAVY, [gun(0.3, size=0.2)]),
    ("navire-debarquement", "Navire de débarquement", "ship", dict(L=110.0, W=18.0, style="landing"), ("#6e767c", "#8a9298", "#e0e4e8"), []),
    ("corvette", "Corvette", "ship", dict(L=90.0, W=13.0, style="corvette"), NAVY, [gun(0.36, size=0.2)]),
    ("destroyer", "Destroyer", "ship", dict(L=155.0, W=20.0, style="destroyer"), NAVY, [gun(0.38, size=0.18)]),
    ("croiseur", "Croiseur", "ship", dict(L=175.0, W=21.0, style="cruiser"), NAVY,
     [gun(0.4, size=0.17, slug="canon-avant", label="Canon avant"), gun(-0.3, size=0.17, slug="canon-arriere", label="Canon arrière")]),
    ("porte-avions", "Porte-avions", "ship", dict(L=330.0, W=76.0, style="carrier"), ("#80888e", "#9aa2a8", "#e8d24a"), []),
    ("drone-naval-surface", "Drone naval de surface", "ship", dict(L=7.0, W=2.2, style="usv"), ("#4a4f56", "#3a3e44", "#e3a51c"), []),
    ("drone-sous-marin", "Drone sous-marin", "ship", dict(L=4.5, W=0.55, style="uuv"), ("#e8c63a", "#3a3e44", "#2a2c2e"), []),
]
arm = dict(kind="robot_part", robot_part="arm", x=0.12, y=0.0, slug="bras", label="Bras manipulateur")
rws = dict(kind="robot_part", robot_part="rws", x=0.0, y=0.0, slug="tourelle", label="Poste d'armes téléopéré")
ROBOTS = [
    ("robot-roues", "Robot terrestre à roues (6×6)", "robot", dict(L=2.6, W=1.6, style="wheeled"), A.OLIVE, []),
    ("robot-chenille", "Robot terrestre chenillé", "robot", dict(L=2.2, W=1.4, style="tracked"), A.OLIVE, []),
    ("robot-quadrupede", "Robot quadrupède", "robot", dict(L=1.1, W=0.6, style="quadruped"), ("#3a3d40", "#2a2c30", "#e3a51c"), []),
    ("robot-reconnaissance", "Robot de reconnaissance", "robot", dict(L=0.9, W=0.6, style="recon"), ("#4a4f46", "#3a3e36", "#e3a51c"), []),
    ("robot-combat", "Robot de combat", "robot", dict(L=2.8, W=1.8, style="tracked"), A.OLIVE, [rws]),
    ("robot-deminage", "Robot de déminage", "robot", dict(L=1.4, W=0.9, style="tracked"), ("#5a6248", "#e3a51c", "#e05a2a"), [arm]),
    ("robot-logistique", "Robot logistique (mule)", "robot", dict(L=2.4, W=1.5, style="logistics"), A.OLIVE, []),
    ("robot-evacuation", "Robot d'évacuation médicale", "robot", dict(L=2.6, W=1.4, style="medevac"), A.OLIVE, []),
]


def scale_for(real):
    m = max(real["L"], real["W"])
    return 1.0 if m <= 32 else 0.5 if m <= 64 else 0.25 if m <= 160 else 0.125


def part_sheet(spec, part, paint, seed):
    pspec = dict(spec, **{k: v for k, v in part.items() if k not in ("x", "y", "slug", "label", "kind")})
    fn = NR.naval_gun if part["kind"] == "naval_gun" else NR.robot_part
    W = spec["W"] * V.PPM
    L = spec["L"] * V.PPM
    reach = (part.get("gun_size", 0.16) * W * 3.6 + 24) if part["kind"] == "naval_gun" else (L * 0.9 + 10 if part.get("robot_part") == "arm" else W * 0.8 + 12)
    size = int(math.ceil((2 * reach + 8) / 8) * 8)
    c = size / 2
    T = lambda fr, fire, dmg: group(fn(pspec, paint, fr, fire, dmg, seed), c, c)
    clips = [("idle", [T(0, 0, 0)], 1, True), ("attack", [T(i, f_, 0) for i, f_ in enumerate((1, 2, 3, 0))], 10, False)]
    if part["kind"] == "naval_gun" or part.get("robot_part") == "rws":
        clips += [("idle_damaged", [T(0, 0, 1)], 1, True), ("destroyed", [T(0, 0, 2)], 1, True)]
    return clips, (size, size), (0.5, 0.5)


def build(cid, title, items, perspective_note):
    clean_dir(cid)
    col = Collection(cid, title, "iron-defiance / broken-front",
                     "Même style que « Véhicules · vue de dessus ». Matériel fictif inspiré de catégories réelles, aucun modèle réel reproduit.",
                     perspective_note)
    for slug, name, arch, real, colors, parts_def in items:
        k = scale_for(real)
        spec = dict(real, L=real["L"] * k, W=real["W"] * k)
        col.ppm = int(V.PPM * k)
        paint, key = Paint(*colors), Paint(V.K1, V.K2, V.K3)
        # ships: the wake runs about 0.3 L behind the stern and spreads to 1.1 W each side; bow waves ahead
        Lp, Wp = spec["L"] * V.PPM, spec["W"] * V.PPM
        pad = dict(back=0.34 * Lp + 12, front=0.06 * Lp + 6, side=0.62 * Wp + 6) if arch == "ship" and real.get("style") != "uuv" else (
            dict(back=30, side=0.4 * Wp + 4) if arch == "ship" else {})
        clips, cell, pivot = A.hull_frames_padded(arch, spec, paint, slug, **pad)
        kclips, _, _ = A.hull_frames_padded(arch, spec, key, slug, **pad)
        sh = VH.sheet_for(slug, name, clips, cell, pivot, kclips, paint)
        L, W = spec["L"] * V.PPM, spec["W"] * V.PPM
        collider = {"shape": "box", "units": "px", "width": round(L, 1), "height": round(W, 1), "offsetX": 0, "offsetY": 0}
        family = {"ship": "Forces navales", "robot": "Robots terrestres"}[arch]
        parts = []
        for part in parts_def:
            pclips, pcell, ppivot = part_sheet(spec, part, paint, slug)
            pk, _, _ = part_sheet(spec, part, key, slug)
            psh = VH.sheet_for(f"{slug}-{part['slug']}", f"{name} · {part['label']}", pclips, pcell, ppivot, pk, paint)
            mount = {"x": round(part["x"] * L, 1), "y": round(part["y"] * W, 1), "units": "px", "relativeTo": f"free-wlo2d-{cid}-{slug}"}
            e = col.write_animated(psh, category="Vehicles", kind="part", perspective="topdown", family=family,
                                   tags=("vehicule", "piece", part["kind"], "militaire", *G), facing="+x",
                                   recipe={"archetype": arch, "part": part, "spec": real, "paint": colors, "pixelsPerMeter": col.ppm})
            e["mount"] = mount
            parts.append({"id": e["id"], "kind": part["kind"], "mount": mount})
        e = col.write_animated(sh, category="Vehicles", kind="vehicle", perspective="topdown", family=family,
                               tags=("vehicule", "militaire", arch, real.get("style", ""), *G), facing="+x", collider=collider,
                               recipe={"archetype": arch, "spec": real, "paint": colors, "pixelsPerMeter": col.ppm}, scale_m=real["L"])
        if parts:
            e["parts"] = parts
        e["factionPaints"] = {fid: dict(zip(("paint", "secondary", "markings"), c)) for fid, c in A.FACTION_PAINTS.items()}
    col.ppm = V.PPM
    return col.finish()


if __name__ == "__main__":
    a = build("naval-topdown", "Forces navales · vue de dessus", NAVAL,
              "Vue de dessus, proue vers +x. Échelle indiquée par feuille : 32 px = 1 m jusqu'à 32 m, puis 16, 8 ou 4 px = 1 m (porte-avions). "
              "Les tourelles de canon sont des pièces séparées avec leur point de montage.")
    b = build("robots-topdown", "Robots terrestres militaires · vue de dessus", ROBOTS,
              "Vue de dessus, avant vers +x, 32 px = 1 m. Le robot quadrupède marche (4 images) ; poste d'armes et bras manipulateur séparés.")
    print(a["id"], a["assetCount"], b["id"], b["assetCount"])
