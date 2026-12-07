"""WAR MILITARY COLLECTION, lot 2 — armour and land vehicles seen from above (new collection `armor-topdown`).

Only the vehicles classified as missing in docs/military-2d-inventory.md. Same format as `vehicles-topdown`:
idle / move / idle_damaged / move_damaged / destroyed, turrets on separate sheets with their mount point,
three recolourable paint slots (faction variants are material presets, not new drawings), 32 px = 1 m, front +x.
"""
from __future__ import annotations

import math
import sys

import vehicles as VH
import vehicles_td as V
import vehicles_td_mil as VM
from core import Collection, clean_dir, group
from vehicles_td import Paint

V.DRAW.update(VM.DRAW)  # new archetypes for this process only; vehicles.py keeps its own drawings
OLIVE = VH.OLIVE
SAND = ("#a8956a", "#8a7a54", "#e8e0c0")
GREY = ("#6e7468", "#585e54", "#e0e4d8")
M = "Militaire"
G = ("iron-defiance", "broken-front", "war-military-collection")
VEHICLES = [
    # slug, name, family, archetype, spec, paint
    ("char-combat-principal", "Char de combat principal (MBT)", "Chars", "tank",
     dict(L=9.8, W=3.7, turret="mbt", turret_size=0.44, barrel=0.6, barrel_w=0.07, mount=0.04), GREY),
    ("chasseur-de-chars", "Chasseur de chars", "Chars", "tank",
     dict(L=8.4, W=3.4, turret="casemate", turret_size=0.32, barrel=0.66, mount=0.12, traverse=24), OLIVE),
    ("vci-roues", "Véhicule de combat d'infanterie à roues 8×8", "Blindés", "wheeled",
     dict(L=8.0, W=3.0, axles=4, turret="ifv", turret_size=0.32, mount=0.08), OLIVE),
    ("vtt-chenille", "Transport de troupes chenillé", "Blindés", "apc_tracked",
     dict(L=6.6, W=3.0, turret="mg", turret_size=0.24, mount=0.22), OLIVE),
    ("blinde-amphibie", "Blindé amphibie", "Blindés", "amphibious",
     dict(L=8.2, W=3.3, turret="mg", turret_size=0.26, mount=0.12), ("#5e6a58", "#48523f", "#e0dcc0")),
    ("blinde-commandement", "Blindé de commandement 6×6", "Blindés", "command",
     dict(L=7.0, W=2.8, axles=3), OLIVE),
    ("blinde-genie", "Blindé du génie", "Blindés", "engineer",
     dict(L=8.0, W=3.5, turret="crane", turret_size=0.3, mount=-0.12), SAND),
    ("jeep-militaire", "Jeep militaire", "Véhicules légers", "jeep", dict(L=4.2, W=1.9, style="open"), OLIVE),
    ("jeep-blindee", "Jeep blindée", "Véhicules légers", "jeep", dict(L=4.6, W=2.1, style="armored", turret="mg", turret_size=0.42, mount=-0.06), OLIVE),
    ("pickup-militaire", "Pickup militaire", "Véhicules légers", "pickup", dict(L=5.3, W=2.0, turret="mg", turret_size=0.46, mount=-0.24), SAND),
    ("vehicule-tactique-leger", "Véhicule tactique léger", "Véhicules légers", "jeep", dict(L=4.9, W=2.2, style="hard", turret="mg", turret_size=0.4, mount=-0.04), OLIVE),
    ("mrap", "MRAP", "Véhicules légers", "mrap", dict(L=6.6, W=2.6, axles=2, turret="mg", turret_size=0.3, mount=-0.04), SAND),
    ("moto-militaire", "Moto militaire", "Véhicules légers", "moto_mil", dict(L=2.2, W=0.85, style="moto"), OLIVE),
    ("quad-militaire", "Quad militaire", "Véhicules légers", "quad", dict(L=2.2, W=1.2), OLIVE),
    ("camion-ravitaillement", "Camion de ravitaillement", "Logistique", "truck_mil", dict(L=8.6, W=2.5, axles=3, role="supply"), OLIVE),
    ("ambulance-militaire", "Ambulance militaire", "Logistique", "truck_mil", dict(L=6.6, W=2.4, axles=2, role="ambulance", cab=0.3), OLIVE),
    ("camion-atelier", "Camion-atelier", "Logistique", "truck_mil", dict(L=8.4, W=2.5, axles=3, role="workshop"), OLIVE),
]

# Faction colour presets for the three paint slots (applied by the Store's materials panel / recolour export).
FACTION_PAINTS = {
    "congo": ("#5c6a3a", "#4a5530", "#e8d24a"), "france": ("#6a6a48", "#545438", "#e0dcc0"), "usa": ("#7a7458", "#5e5a44", "#e0d8b8"),
    "russie": ("#4f5a3a", "#3c4630", "#d8d4c0"), "chine": ("#5a6648", "#46523a", "#d8d0b0"), "ukraine": ("#56603e", "#444c32", "#e8d24a"),
    "japon": ("#5e6650", "#4a5240", "#e0e0d8"),
}


def part_frames(spec, paint, seed, draw_turret=None):
    """Turret sheet centred on its pivot (the mil_turret kinds, or vehicles_td's)."""
    L, W = spec["L"] * V.PPM, spec["W"] * V.PPM
    tr = spec.get("turret_size", 0.42) * W
    draw_turret = draw_turret or VM.mil_turret
    gun = spec.get("turret") in ("tank", "artillery", "mbt", "casemate", "towed_gun")
    reach = max(tr * 2.4, (spec.get("barrel", 0.6) * L + tr * 1.0 + 34) if gun else tr * 2.8)
    if spec.get("turret") == "mortar_tube":  # tube + the largest firing smoke (vehicles_td_mil.lot3_turret)
        reach = max(reach, spec.get("tube", 0.5) * tr * 2 + 4 + 3 * 4 + 5 + 3 * 2 + 4)
    size = int(math.ceil((2 * reach + 16) / 8) * 8)
    c = size / 2
    T = lambda frame, fire, dmg: group(draw_turret(spec, paint, frame, fire, dmg, seed), c, c)
    clips = [("idle", [T(0, 0, 0)], 1, True), ("attack", [T(i, f_, 0) for i, f_ in enumerate((1, 2, 3, 0))], 12, False),
             ("idle_damaged", [T(0, 0, 1)], 1, True), ("destroyed", [T(0, 0, 2)], 1, True)]
    if spec.get("turret") in ("radar", "sam_short"):
        clips.append(("radar", [T(i, 0, 0) for i in range(4)], 6, True))
    return clips, (size, size), (0.5, 0.5)


def hull_frames_padded(arch, spec, paint, seed, back=0.0, front=0.0, side=0.0):
    """vehicles.hull_frames with extra room (px) behind, in front and on each side, the pivot kept on the hull centre:
    wakes behind ships, helicopter tails. Archetypes without padding get exactly vehicles.hull_frames."""
    if not (back or front or side):
        return VH.hull_frames(arch, spec, paint, seed)
    draw = V.DRAW[arch]
    L, W = spec["L"] * V.PPM, spec["W"] * V.PPM
    cw = int(math.ceil((L + 48 + back + front) / 8) * 8)
    ch = int(math.ceil((max(W, 24) + 48 + 2 * side) / 8) * 8)
    cx, cy = 24 + back + L / 2 + (cw - (L + 48 + back + front)) / 2, ch / 2
    D = lambda frame, moving, dmg: group(draw(spec, paint, frame, moving, dmg, seed) + V.smoke(seed, frame, -L * 0.3, -W * 0.1, dmg if moving or dmg == 2 else 0), cx, cy)
    clips = [("idle", [D(0, False, 0)], 1, True), ("move", [D(i, True, 0) for i in range(4)], 10, True),
             ("idle_damaged", [D(0, False, 1)], 1, True), ("move_damaged", [D(i, True, 1) for i in range(4)], 10, True),
             ("destroyed", [D(i, False, 2) for i in range(4)], 6, True)]
    return clips, (cw, ch), (cx / cw, cy / ch)


def build(cid="armor-topdown", vehicles=None, title="Blindés et véhicules terrestres · vue de dessus", draw_turret=None):
    vehicles = vehicles or VEHICLES
    clean_dir(cid)
    col = Collection(cid, title, "iron-defiance / broken-front",
                     "Même style que « Véhicules · vue de dessus » : ombrage biseauté, contours sombres, états intact / endommagé / détruit. "
                     "Matériel fictif inspiré de catégories réelles, aucun modèle réel reproduit.",
                     "Vue de dessus, avant vers +x (Engine fait tourner le sprite). Échelle 32 px = 1 m. Tourelles séparées avec point de "
                     "montage (« mount »). Les couleurs de faction sont des préréglages des trois emplacements de peinture.")
    col.ppm = V.PPM
    for slug, name, family, arch, spec, colors in vehicles:
        paint, key = Paint(*colors), Paint(V.K1, V.K2, V.K3)
        clips, cell, pivot = VH.hull_frames(arch, spec, paint, slug)
        kclips, _, _ = VH.hull_frames(arch, spec, key, slug)
        sh = VH.sheet_for(slug, name, clips, cell, pivot, kclips, paint)
        L, W = spec["L"] * V.PPM, spec["W"] * V.PPM
        collider = {"shape": "box", "units": "px", "width": round(L, 1), "height": round(W, 1), "offsetX": 0, "offsetY": 0}
        parts = []
        if spec.get("turret"):
            pclips, pcell, ppivot = part_frames(spec, paint, slug, draw_turret)
            pk, _, _ = part_frames(spec, key, slug, draw_turret)
            label = spec.get("part_label", "Tourelle")
            psh = VH.sheet_for(f"{slug}-{spec.get('part_slug', 'tourelle')}", f"{name} · {label}", pclips, pcell, ppivot, pk, paint)
            mount = {"x": round(spec.get("mount", 0) * L, 1), "y": 0, "units": "px", "relativeTo": f"free-wlo2d-{cid}-{slug}"}
            if arch == "towed":
                mount["travelRotation"] = 180  # in « move » (towed, trails ahead) turn the gun to point back over them
            if spec.get("traverse"):
                mount["traverseDegrees"] = spec["traverse"]  # casemate gun: narrow traverse either side of the axis
            e = col.write_animated(psh, category="Vehicles", kind="part", perspective="topdown", family=family,
                                   tags=("vehicule", "piece", "turret", "militaire", *G), facing="+x",
                                   recipe={"archetype": arch, "part": "turret", "spec": spec, "paint": colors})
            e["mount"] = mount
            parts.append({"id": e["id"], "kind": "turret", "mount": mount})
        e = col.write_animated(sh, category="Vehicles", kind="vehicle", perspective="topdown", family=family,
                               tags=("vehicule", "militaire", arch, *G), facing="+x", collider=collider,
                               recipe={"archetype": arch, "spec": spec, "paint": colors, "factionPaints": FACTION_PAINTS}, scale_m=spec["L"])
        if parts:
            e["parts"] = parts
        e["factionPaints"] = {fid: dict(zip(("paint", "secondary", "markings"), c)) for fid, c in FACTION_PAINTS.items()}
    return col.finish()


if __name__ == "__main__":
    info = build()
    print(info["id"], info["assetCount"])
