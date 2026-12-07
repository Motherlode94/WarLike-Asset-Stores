"""Collection « Véhicules · vue de dessus » — military and civil vehicles for top-down games.

Scale 32 px = 1 m (top-down collections). Hull, turret, rotor and arm are separate animated
sheets with their pivots and mount offsets, so a game can turn the turret or spin the rotor.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from core import AnimatedSheet, Collection, clean_dir, group  # noqa: E402
import vehicles_td as V  # noqa: E402
from vehicles_td import Paint  # noqa: E402

OLIVE = ("#5f6a3e", "#4a5232", "#d8d0a0")
M = "Militaire"
C = "Civil"
VEHICLES = [
    # slug, name, family, kind (military/civil), archetype, spec, paint, games, parts
    ("char-leger", "Char léger", "Chars", M, "tank", dict(L=6.4, W=3.0, turret="tank", turret_size=0.38, barrel=0.48, mount=0.04), OLIVE, ("iron-defiance", "broken-front")),
    ("char-moyen", "Char moyen", "Chars", M, "tank", dict(L=7.2, W=3.4, turret="tank", turret_size=0.42, barrel=0.6, mount=0.02), OLIVE, ("iron-defiance", "broken-front")),
    ("char-lourd", "Char lourd", "Chars", M, "tank", dict(L=8.2, W=3.7, turret="tank", turret_size=0.46, barrel=0.62, barrel_w=0.08, mount=0.0), ("#6b6448", "#545038", "#e0d8b0"), ("iron-defiance", "broken-front")),
    ("vbci-chenille", "Véhicule de combat d'infanterie", "Blindés", M, "tank", dict(L=6.8, W=3.2, turret="ifv", turret_size=0.3, mount=0.08), OLIVE, ("iron-defiance", "broken-front")),
    ("vtt-8x8", "Blindé de transport 8×8", "Blindés", M, "wheeled", dict(L=7.8, W=2.9, axles=4, turret="mg", turret_size=0.26, mount=0.05), OLIVE, ("iron-defiance", "broken-front")),
    ("blinde-reco", "Véhicule de reconnaissance 4×4", "Blindés", M, "wheeled", dict(L=5.4, W=2.5, axles=2, turret="mg", turret_size=0.28, mount=-0.02), ("#7a7250", "#5e583c", "#e0d8b0"), ("iron-defiance", "broken-front")),
    ("camion-logistique", "Camion logistique 6×6", "Logistique", M, "truck", dict(L=8.0, W=2.5, axles=3, cargo="canvas"), OLIVE, ("iron-defiance", "broken-front")),
    ("camion-citerne-mil", "Camion-citerne militaire", "Logistique", M, "truck", dict(L=8.4, W=2.5, axles=3, cargo="tank"), OLIVE, ("iron-defiance",)),
    ("artillerie-mobile", "Artillerie automotrice", "Artillerie", M, "tank", dict(L=7.6, W=3.4, turret="artillery", turret_size=0.32, barrel=0.74, mount=-0.06), OLIVE, ("iron-defiance",)),
    ("lance-roquettes", "Lance-roquettes multiple", "Artillerie", M, "truck", dict(L=8.6, W=2.6, axles=3, cargo="flat", turret="launcher", turret_size=0.3, mount=-0.18), OLIVE, ("iron-defiance",)),
    ("antiaerien-chenille", "Véhicule antiaérien", "Défense antiaérienne", M, "tank", dict(L=7.0, W=3.3, turret="aa", turret_size=0.34, mount=0.0), OLIVE, ("iron-defiance",)),
    ("depanneuse-blindee", "Dépanneuse blindée", "Logistique", M, "tank", dict(L=7.5, W=3.4, turret="crane", turret_size=0.3, mount=-0.1), OLIVE, ("iron-defiance",)),
    ("helico-transport", "Hélicoptère de transport", "Aériens", M, "heli", dict(L=15.0, W=3.4, rotor=0.5, blades=4, mount=0.08), ("#5a6248", "#454c38", "#d8d0a0"), ("iron-defiance", "broken-front")),
    ("helico-combat", "Hélicoptère de combat", "Aériens", M, "heli", dict(L=14.0, W=3.0, style="attack", rotor=0.46, blades=4, mount=0.08), ("#4e5544", "#3a4034", "#d8d0a0"), ("iron-defiance",)),
    ("avion-chasse", "Avion de chasse", "Aériens", M, "jet", dict(L=16.0, W=10.5), ("#7d868e", "#646c74", "#e0e4e8"), ("iron-defiance",)),
    ("avion-transport-mil", "Avion de transport militaire", "Aériens", M, "jet", dict(L=26.0, W=30.0, style="transport"), ("#6d7468", "#5a6056", "#e0e4e8"), ("iron-defiance",)),
    ("drone-quadri", "Drone quadrirotor", "Drones", M, "drone", dict(L=1.2, W=1.2), ("#3a3d40", "#2a2c30", "#e3a51c"), ("iron-defiance", "broken-front", "exodus")),
    ("drone-reco", "Drone de reconnaissance", "Drones", M, "jet", dict(L=4.2, W=7.0), ("#9aa2a8", "#7a828a", "#e3a51c"), ("iron-defiance",)),
    ("patrouilleur", "Bateau de patrouille", "Navals", M, "boat", dict(L=16.0, W=4.6, style="patrol"), ("#7a838a", "#9aa2a8", "#d8dde2"), ("iron-defiance",)),
    ("navire-transport", "Navire de transport", "Navals", M, "boat", dict(L=40.0, W=8.5, style="transport"), ("#5c646a", "#d8dde2", "#c03a2a"), ("iron-defiance",)),
    ("fregate", "Frégate", "Navals", M, "boat", dict(L=44.0, W=7.5, style="frigate"), ("#7d868e", "#9aa2a8", "#e0e4e8"), ("iron-defiance",)),
    ("sous-marin", "Sous-marin (surface)", "Navals", M, "boat", dict(L=34.0, W=4.6, style="sub"), ("#2e3236", "#24272a", "#d8dde2"), ("iron-defiance",)),
    # --- civil
    ("citadine", "Citadine", "Voitures", C, "car", dict(L=3.7, W=1.7, style="city"), ("#d8473a", "#2a2c30", "#ffffff"), ("civilization", "redline")),
    ("berline", "Berline", "Voitures", C, "car", dict(L=4.7, W=1.85, style="sedan"), ("#3a5a8a", "#2a3a5a", "#ffffff"), ("civilization", "redline")),
    ("suv", "SUV", "Voitures", C, "car", dict(L=4.8, W=2.0, style="suv"), ("#e6e8ea", "#2a2c30", "#3a3d40"), ("civilization", "redline", "after-the-fall")),
    ("sportive", "Voiture sportive", "Voitures", C, "car", dict(L=4.5, W=1.95, style="sports", stripe=True), ("#e3a51c", "#1e1f22", "#1e1f22"), ("redline",)),
    ("sportive-gt", "GT de course", "Voitures", C, "car", dict(L=4.7, W=2.0, style="sports", stripe=True), ("#2a6ad8", "#e8e8ee", "#e8e8ee"), ("redline",)),
    ("taxi", "Taxi", "Services", C, "car", dict(L=4.7, W=1.85, style="sedan", roofsign="#f6d84a"), ("#f2c230", "#2a2c30", "#1e1f22"), ("civilization", "redline")),
    ("police", "Voiture de police", "Secours", C, "car", dict(L=4.8, W=1.9, style="sedan", lightbar=("#3a6ae8", "#e83a3a"), stripe=True), ("#f2f4f6", "#1f2a44", "#1f2a44"), ("civilization", "redline")),
    ("ambulance", "Ambulance", "Secours", C, "car", dict(L=5.8, W=2.1, style="van", lightbar=("#3a6ae8", "#3a6ae8"), cross="#2f8a4a", stripe=True), ("#f6f6f4", "#e8e8e6", "#2f8a4a"), ("civilization",)),
    ("camionnette", "Camionnette", "Utilitaires", C, "car", dict(L=5.2, W=2.0, style="van"), ("#dfe2e4", "#c8ccd0", "#3a6ad8"), ("civilization", "redline")),
    ("bus", "Bus urbain", "Transport public", C, "bus", dict(L=12.0, W=2.55), ("#2f8a6a", "#e8eaec", "#f2c230"), ("civilization",)),
    ("tramway", "Tramway", "Transport public", C, "bus", dict(L=24.0, W=2.65, tram=True), ("#c8304a", "#e8eaec", "#f2f2f2"), ("civilization",)),
    ("locomotive", "Locomotive", "Transport public", C, "bus", dict(L=19.0, W=3.0), ("#d8a02a", "#3a3d40", "#c03a2a"), ("civilization",)),
    ("camion-fourgon", "Camion fourgon", "Utilitaires", C, "truck", dict(L=9.0, W=2.5, axles=2, cargo="box"), ("#3a6ad8", "#e8eaec", "#3a6ad8"), ("civilization", "redline")),
    ("camion-plateau", "Camion plateau", "Utilitaires", C, "truck", dict(L=11.0, W=2.5, axles=3, cargo="flat"), ("#c8442a", "#5a4a3a", "#ffffff"), ("civilization",)),
    ("camion-benne", "Camion benne", "Chantier", C, "truck", dict(L=8.4, W=2.5, axles=3, cargo="dump"), ("#f2a02a", "#8a8e92", "#1e1f22"), ("civilization",)),
    ("camion-pompiers", "Camion de pompiers", "Secours", C, "truck", dict(L=9.6, W=2.5, axles=2, cargo="crane", beacon="#3a6ae8"), ("#c8302a", "#d8dde2", "#f2f2f2"), ("civilization",)),
    ("tracteur", "Tracteur agricole", "Agriculture", C, "tractor", dict(L=4.2, W=2.3), ("#3f8a3a", "#f2c230", "#ffffff"), ("civilization",)),
    ("pelleteuse", "Pelleteuse", "Chantier", C, "excavator", dict(L=7.0, W=3.0, mount=0.0), ("#f2b42a", "#3a3d40", "#1e1f22"), ("civilization",)),
    ("moto", "Moto", "Deux-roues", C, "bike", dict(L=2.1, W=0.8, style="moto"), ("#c8302a", "#1e1f22", "#ffffff"), ("redline", "civilization")),
    ("scooter", "Scooter", "Deux-roues", C, "bike", dict(L=1.8, W=0.7, style="moto"), ("#6ab8d8", "#e8e8e6", "#ffffff"), ("civilization",)),
    ("velo", "Vélo", "Deux-roues", C, "bike", dict(L=1.8, W=0.6, style="bicycle"), ("#3a8a5a", "#2a2a2a", "#ffffff"), ("civilization",)),
    ("bateau-civil", "Bateau à moteur", "Bateaux", C, "boat", dict(L=8.0, W=2.8, style="civil"), ("#f2f4f6", "#3a6ad8", "#3a6ad8"), ("civilization", "after-the-fall")),
    ("avion-ligne", "Avion de ligne", "Aériens", C, "jet", dict(L=28.0, W=30.0, style="transport"), ("#f2f4f6", "#d8dde2", "#3a6ad8"), ("civilization",)),
    ("voiture-futuriste", "Voiture futuriste", "Futuristes", C, "car", dict(L=4.8, W=2.0, style="future", stripe=True), ("#d8dde2", "#1e2a3a", "#62f0e4"), ("exodus",)),
    ("rover", "Rover d'exploration", "Futuristes", C, "rover", dict(L=4.6, W=2.6), ("#e8ecf0", "#f08a2a", "#2f6fd0"), ("exodus",)),
]


def cell_for(L, W, extra=48):
    s = lambda v: int(math.ceil((v + extra) / 8) * 8)
    return s(L), s(W)


def hull_frames(arch, spec, paint, seed):
    draw = V.DRAW[arch]
    L, W = spec["L"] * V.PPM, spec["W"] * V.PPM
    cw, ch = cell_for(L + (40 if arch in ("boat",) else 0), max(W, 24) * (1.6 if arch == "boat" else 1))
    cx, cy = cw / 2 + (16 if arch == "boat" else 0), ch / 2
    D = lambda frame, moving, dmg: group(draw(spec, paint, frame, moving, dmg, seed) + V.smoke(seed, frame, -L * 0.3, -W * 0.1, dmg if moving or dmg == 2 else 0), cx, cy)
    clips = [("idle", [D(0, False, 0)], 1, True), ("move", [D(i, True, 0) for i in range(4)], 10, True),
             ("idle_damaged", [D(0, False, 1)], 1, True), ("move_damaged", [D(i, True, 1) for i in range(4)], 10, True),
             ("destroyed", [D(i, False, 2) for i in range(4)], 6, True)]
    return clips, (cw, ch), (cx / cw, cy / ch)


def part_frames(kind, spec, paint, seed):
    """Turret / rotor / arm: centred on its own pivot."""
    L, W = spec["L"] * V.PPM, spec["W"] * V.PPM
    if kind == "rotor":
        R = spec.get("rotor", 0.48) * L
        size = int(math.ceil((2 * R + 12) / 8) * 8)
        c = size / 2
        clips = [("idle", [group(V.rotor(spec, paint, 0, None, 0, seed), c, c)], 1, True),
                 ("spin", [group(V.rotor(spec, paint, i, 1, 0, seed), c, c) for i in range(4)], 24, True)]
        return clips, (size, size), (0.5, 0.5)
    if kind == "arm":
        size = int(math.ceil((2 * L + 24) / 8) * 8)
        c = size / 2
        A = lambda fire, dmg: group(V.excavator_arm(spec, paint, 0, fire, dmg, seed), c, c)
        return [("idle", [A(0, 0)], 1, True), ("attack", [A(i, 0) for i in (1, 2, 3, 0)], 6, False)], (size, size), (0.5, 0.5)
    tr = spec.get("turret_size", 0.42) * W
    reach = max(tr * 2.4, (spec.get("barrel", 0.6) * L + tr * 0.8 + 30) if spec.get("turret") in ("tank", "artillery") else tr * 2.8)
    size = int(math.ceil((2 * reach + 16) / 8) * 8)
    c = size / 2
    T = lambda frame, fire, dmg: group(V.turret(spec, paint, frame, fire, dmg, seed), c, c)
    clips = [("idle", [T(0, 0, 0)], 1, True), ("attack", [T(i, f_, 0) for i, f_ in enumerate((1, 2, 3, 0))], 12, False),
             ("idle_damaged", [T(0, 0, 1)], 1, True), ("destroyed", [T(0, 0, 2)], 1, True)]
    if spec.get("turret") == "aa":
        clips.append(("radar", [T(i, 0, 0) for i in range(4)], 6, True))
    return clips, (size, size), (0.5, 0.5)


SLOTS = [{"id": "paint", "label": "Peinture de caisse"}, {"id": "secondary", "label": "Éléments secondaires (toit, bâches, garde-boue)"},
         {"id": "markings", "label": "Marquages (bandes, plaques d'identification)"}]


def sheet_for(slug, name, clips, cell, pivot, key_clips, paint):
    cols = max(1, min(4, 4096 // cell[0]))
    sh = AnimatedSheet(slug, name, cell[0], cell[1], pivot, columns=cols)
    for n, fr, fps, loop in clips:
        sh.add(n, fr, fps, loop)
    sh.key_frames = [fr for _, frames, _, _ in key_clips for fr in frames]
    sh.materials = [{**s, "default": c} for s, c in zip(SLOTS, (paint.body, paint.second, paint.mark))]
    return sh


def build():
    cid = "vehicles-topdown"
    clean_dir(cid)
    col = Collection(cid, "Véhicules · vue de dessus", "multi",
                     "Véhicules militaires et civils vus du dessus, ombrage biseauté, contours sombres, états intact / endommagé / détruit.",
                     "Vue de dessus, avant vers +x (Engine fait tourner le sprite). Échelle 32 px = 1 m. Tourelles, rotors et bras sont "
                     "des feuilles séparées : leur pivot et leur point de montage (« mount ») sont dans le JSON.")
    col.ppm = V.PPM
    for slug, name, family, mk, arch, spec, colors, games in VEHICLES:
        paint, key = Paint(*colors), Paint(V.K1, V.K2, V.K3)
        clips, cell, pivot = hull_frames(arch, spec, paint, slug)
        kclips, _, _ = hull_frames(arch, spec, key, slug)
        sh = sheet_for(slug, name, clips, cell, pivot, kclips, paint)
        L, W = spec["L"] * V.PPM, spec["W"] * V.PPM
        collider = {"shape": "box", "units": "px", "width": round(L, 1), "height": round(W, 1), "offsetX": 0, "offsetY": 0}
        parts = []
        part_kinds = []
        if spec.get("turret"):
            part_kinds.append(("turret", "tourelle", "Tourelle"))
        if arch == "heli":
            part_kinds.append(("rotor", "rotor", "Rotor principal"))
        if arch == "excavator":
            part_kinds.append(("arm", "bras", "Bras de pelle"))
        for kind, suffix, label in part_kinds:
            pclips, pcell, ppivot = part_frames(kind, spec, paint, slug)
            pk, _, _ = part_frames(kind, spec, key, slug)
            psh = sheet_for(f"{slug}-{suffix}", f"{name} · {label}", pclips, pcell, ppivot, pk, paint)
            mount = {"x": round(spec.get("mount", 0) * L, 1), "y": 0, "units": "px", "relativeTo": f"free-wlo2d-{cid}-{slug}"}
            e = col.write_animated(psh, category="Vehicles", kind="part", perspective="topdown", family=family,
                                   tags=("vehicule", "piece", kind, mk.lower(), *games), facing="+x",
                                   recipe={"archetype": arch, "part": kind, "spec": spec, "paint": colors})
            e["mount"] = mount
            parts.append({"id": e["id"], "kind": kind, "mount": mount})
        e = col.write_animated(sh, category="Vehicles", kind="vehicle", perspective="topdown", family=family,
                               tags=("vehicule", mk.lower(), arch, *games), facing="+x", collider=collider,
                               recipe={"archetype": arch, "spec": spec, "paint": colors}, scale_m=spec["L"])
        if parts:
            e["parts"] = parts
    return col.finish()


if __name__ == "__main__":
    info = build()
    print(info["id"], info["assetCount"])
