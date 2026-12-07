"""WAR MILITARY COLLECTION, lot 4 — helicopters, aircraft and drones seen from above (collection `aircraft-topdown`).

Only what docs/military-2d-inventory.md lists as missing from above. Same format as lots 2 and 3: idle / move /
damaged / destroyed, three paint slots with 7 faction presets. Rotors, proprotors and the AWACS rotodome are
separate parts with their mount (x, y in px from the hull pivot) so they turn on their own.
"""
from __future__ import annotations

import math

import aircraft_td_mil as AM
import armor_td as A
import vehicles as VH
import vehicles_td as V
from core import Collection, clean_dir, group
from vehicles_td import Paint

V.DRAW.update(AM.DRAW)
HELI = ("#5a6248", "#454c38", "#d8d0a0")
GREY = ("#7d868e", "#646c74", "#e0e4e8")
DARK = ("#4a4f56", "#3a3e44", "#c8ccd0")
DRONE = ("#8a9298", "#6a7278", "#e3a51c")
G = ("iron-defiance", "broken-front", "war-military-collection")
R = lambda x=0.0, y=0.0, rotor=0.48, blades=4, slug="rotor", label="Rotor principal": dict(kind="rotor", x=x, y=y, rotor=rotor, blades=blades, slug=slug, label=label)
VEHICLES = [
    # helicopters
    ("helico-leger", "Hélicoptère léger", "Hélicoptères", "heli2", dict(L=9.0, W=2.4, style="light", parts=[R(0.04, rotor=0.5, blades=2)]), HELI),
    ("helico-reconnaissance", "Hélicoptère de reconnaissance", "Hélicoptères", "heli2", dict(L=10.0, W=2.6, style="scout", parts=[R(0.04, rotor=0.48, blades=4)]), HELI),
    ("helico-multirole", "Hélicoptère multirôle", "Hélicoptères", "heli2", dict(L=16.0, W=3.4, style="utility", parts=[R(0.06, rotor=0.46, blades=4)]), HELI),
    ("helico-transport-lourd", "Hélicoptère de transport lourd (rotors en tandem)", "Hélicoptères", "heli2",
     dict(L=16.0, W=3.8, style="heavy", parts=[R(0.36, rotor=0.38, blades=3, slug="rotor-avant", label="Rotor avant"), R(-0.36, rotor=0.38, blades=3, slug="rotor-arriere", label="Rotor arrière")]), HELI),
    ("helico-medical", "Hélicoptère médical", "Hélicoptères", "heli2", dict(L=15.0, W=3.2, style="medical", parts=[R(0.06, rotor=0.46, blades=4)]), ("#e6e8e2", "#c8ccc4", "#c8302a")),
    ("convertible", "Aéronef à rotors basculants", "Hélicoptères", "tiltrotor",
     dict(L=17.5, W=14.0, parts=[R(0.0, -0.46 * 14.0 / 17.5, rotor=0.22, blades=3, slug="rotor-gauche", label="Rotor gauche"),
                                 R(0.0, 0.46 * 14.0 / 17.5, rotor=0.22, blades=3, slug="rotor-droit", label="Rotor droit")]), HELI),
    # aircraft
    ("chasseur-leger", "Chasseur léger", "Avions", "jet2", dict(L=13.0, W=8.2, style="light_fighter"), GREY),
    ("chasseur-furtif", "Chasseur furtif", "Avions", "jet2", dict(L=19.0, W=13.5, style="stealth"), DARK),
    ("intercepteur", "Intercepteur", "Avions", "jet2", dict(L=21.0, W=12.0, style="interceptor"), GREY),
    ("avion-attaque-sol", "Avion d'attaque au sol", "Avions", "jet2", dict(L=16.0, W=17.0, style="attack"), ("#6e7468", "#585e54", "#e0e4d8")),
    ("bombardier-tactique", "Bombardier tactique", "Avions", "jet2", dict(L=22.0, W=17.0, style="tactical_bomber"), GREY),
    ("bombardier-strategique", "Bombardier stratégique (aile volante)", "Avions", "jet2", dict(L=21.0, W=52.0, style="strategic_bomber"), DARK),
    ("avion-surveillance", "Avion de surveillance aérienne", "Avions", "jet2",
     dict(L=46.0, W=44.0, style="awacs", parts=[dict(kind="dome", x=-0.12, y=0.0, dome=0.11, slug="radome", label="Radôme tournant")]), GREY),
    ("avion-ravitailleur", "Avion ravitailleur", "Avions", "jet2", dict(L=48.0, W=46.0, style="tanker"), GREY),
    # drones
    ("microdrone", "Microdrone", "Drones", "multirotor", dict(L=0.18, W=0.18, style="micro"), DRONE),
    ("drone-fpv", "Drone FPV", "Drones", "multirotor", dict(L=0.32, W=0.32, style="fpv", payload=True), ("#3a3d40", "#2a2c30", "#e3a51c")),
    ("drone-hexacoptere", "Drone hexacoptère", "Drones", "multirotor", dict(L=1.4, W=1.4, arms=6), ("#3a3d40", "#2a2c30", "#e3a51c")),
    ("drone-octocoptere", "Drone octocoptère", "Drones", "multirotor", dict(L=1.8, W=1.8, arms=8), ("#3a3d40", "#2a2c30", "#e3a51c")),
    ("drone-transport", "Drone de transport", "Drones", "multirotor", dict(L=2.6, W=2.6, arms=8, style="transport"), ("#5a6248", "#3a3e34", "#c8b46a")),
    ("drone-guerre-electronique", "Drone de guerre électronique", "Drones", "multirotor", dict(L=1.6, W=1.6, arms=6, style="ew"), ("#3a3d40", "#2a2c30", "#e05a2a")),
    ("drone-combat", "Drone de combat", "Drones", "fixed_drone", dict(L=8.0, W=12.0, style="combat"), DARK),
    ("drone-surveillance", "Drone de surveillance longue portée", "Drones", "fixed_drone", dict(L=11.0, W=20.0, style="male"), DRONE),
    ("drone-furtif", "Drone furtif (aile volante)", "Drones", "fixed_drone", dict(L=8.0, W=15.0, style="stealth"), DARK),
    ("drone-communication", "Drone de communication (relais)", "Drones", "fixed_drone", dict(L=6.0, W=10.0, style="relay"), DRONE),
]


def part_sheet(spec, part, paint, seed):
    L = spec["L"] * V.PPM
    pspec = dict(spec, rotor=part.get("rotor", 0.48), blades=part.get("blades", 4), dome=part.get("dome", 0.16))
    if part["kind"] == "dome":
        Rr = pspec["dome"] * L
        size = int(math.ceil((2 * Rr + 12) / 8) * 8)
        c = size / 2
        D = lambda fr, dmg: group(AM.rotodome(pspec, paint, fr, None, dmg, seed), c, c)
        return [("idle", [D(0, 0)], 1, True), ("radar", [D(i, 0) for i in range(4)], 6, True), ("destroyed", [D(0, 2)], 1, True)], (size, size), (0.5, 0.5)
    Rr = pspec["rotor"] * L
    size = int(math.ceil((2 * Rr + 12) / 8) * 8)
    c = size / 2
    return [("idle", [group(V.rotor(pspec, paint, 0, None, 0, seed), c, c)], 1, True),
            ("spin", [group(V.rotor(pspec, paint, i, 1, 0, seed), c, c) for i in range(4)], 24, True)], (size, size), (0.5, 0.5)


def build(cid="aircraft-topdown"):
    clean_dir(cid)
    col = Collection(cid, "Hélicoptères, avions et drones militaires · vue de dessus", "iron-defiance / broken-front",
                     "Même style que « Véhicules · vue de dessus ». Appareils fictifs inspirés de catégories réelles, aucun modèle réel reproduit.",
                     "Vue de dessus, nez vers +x. Échelle 32 px = 1 m (les plus grands avions dépassent donc 1 000 px). Rotors, rotors basculants et "
                     "radôme sont des pièces séparées avec leur point de montage (x, y).")
    col.ppm = V.PPM
    for slug, name, family, arch, real, colors in VEHICLES:
        # Aircraft longer or wider than 32 m are drawn at 16 px = 1 m (their sheet says so in pixelsPerMeter): at 32 px = 1 m a
        # tanker would need a 3 000 × 10 000 px sheet. The real size stays in realSizeMeters.
        k = 0.5 if max(real["L"], real["W"]) > 32 else 1.0
        spec = dict(real, L=real["L"] * k, W=real["W"] * k)
        col.ppm = int(V.PPM * k)
        paint, key = Paint(*colors), Paint(V.K1, V.K2, V.K3)
        # helicopter tails reach about 0.57 L behind the centre: room behind the hull, pivot unchanged
        pad = dict(back=0.1 * spec["L"] * V.PPM + 8) if arch == "heli2" else {}
        clips, cell, pivot = A.hull_frames_padded(arch, spec, paint, slug, **pad)
        kclips, _, _ = A.hull_frames_padded(arch, spec, key, slug, **pad)
        sh = VH.sheet_for(slug, name, clips, cell, pivot, kclips, paint)
        L, W = spec["L"] * V.PPM, spec["W"] * V.PPM
        collider = {"shape": "box", "units": "px", "width": round(L, 1), "height": round(W, 1), "offsetX": 0, "offsetY": 0}
        parts = []
        for part in spec.get("parts", []):
            pclips, pcell, ppivot = part_sheet(spec, part, paint, slug)
            pk, _, _ = part_sheet(spec, part, key, slug)
            psh = VH.sheet_for(f"{slug}-{part['slug']}", f"{name} · {part['label']}", pclips, pcell, ppivot, pk, paint)
            mount = {"x": round(part["x"] * L, 1), "y": round(part["y"] * L, 1), "units": "px", "relativeTo": f"free-wlo2d-{cid}-{slug}"}
            e = col.write_animated(psh, category="Vehicles", kind="part", perspective="topdown", family=family,
                                   tags=("vehicule", "piece", part["kind"], "militaire", *G), facing="+x",
                                   recipe={"archetype": arch, "part": part, "spec": {k_: v for k_, v in real.items() if k_ != "parts"}, "paint": colors, "pixelsPerMeter": col.ppm})
            e["mount"] = mount
            parts.append({"id": e["id"], "kind": part["kind"], "mount": mount})
        e = col.write_animated(sh, category="Vehicles", kind="vehicle", perspective="topdown", family=family,
                               tags=("vehicule", "militaire", arch, *G), facing="+x", collider=collider,
                               recipe={"archetype": arch, "spec": {k_: v for k_, v in real.items() if k_ != "parts"}, "paint": colors, "pixelsPerMeter": col.ppm}, scale_m=real["L"])
        if parts:
            e["parts"] = parts
        e["factionPaints"] = {fid: dict(zip(("paint", "secondary", "markings"), c)) for fid, c in A.FACTION_PAINTS.items()}
    col.ppm = V.PPM
    return col.finish()


if __name__ == "__main__":
    info = build()
    print(info["id"], info["assetCount"])
