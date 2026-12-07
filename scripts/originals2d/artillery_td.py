"""WAR MILITARY COLLECTION, lot 3 — artillery, air defence and surveillance seen from above (collection `artillery-topdown`).

Only what docs/military-2d-inventory.md lists as missing from above. Same format as lot 2 (armor_td.py): intact /
damaged / destroyed, the weapon as a separate part with its mount, faction paint presets. Towed guns are drawn
set up (trails spread) in `idle` and closed for towing in `move`. Crew weapons dug in (mortars, fixed AA gun) are
emplacements with the weapon part on top.
"""
from __future__ import annotations

import armor_td as A
import vehicles_td_mil as VM

OLIVE, SAND, GREY = A.OLIVE, A.SAND, A.GREY
VEHICLES = [
    ("mortier-leger", "Mortier léger (position)", "Artillerie", "emplacement",
     dict(L=2.6, W=2.6, gap=True, turret="mortar_tube", turret_size=0.2, tube=0.9, mount=0.0, part_slug="tube", part_label="Tube"), OLIVE),
    ("mortier-lourd", "Mortier lourd (position)", "Artillerie", "emplacement",
     dict(L=4.0, W=4.0, gap=True, turret="mortar_tube", turret_size=0.2, tube=1.3, mount=0.0, part_slug="tube", part_label="Tube"), OLIVE),
    ("mortier-automoteur", "Mortier automoteur", "Artillerie", "apc_tracked",
     dict(L=6.8, W=3.0, turret="mortar_tube", turret_size=0.26, tube=1.1, mount=-0.14, part_slug="tube", part_label="Tube"), OLIVE),
    ("canon-tracte", "Canon tracté", "Artillerie", "towed",
     dict(L=6.0, W=2.2, turret="towed_gun", turret_size=0.5, barrel=0.6, mount=0.0, part_slug="canon", part_label="Canon"), OLIVE),
    ("obusier-tracte", "Obusier tracté", "Artillerie", "towed",
     dict(L=8.0, W=2.6, turret="towed_gun", turret_size=0.55, barrel=0.72, mount=0.0, part_slug="canon", part_label="Canon"), OLIVE),
    ("artillerie-camion", "Artillerie sur camion", "Artillerie", "truck_mil",
     dict(L=10.0, W=2.6, axles=4, cargo="flat", turret="artillery", turret_size=0.34, barrel=0.6, mount=-0.2), SAND),
    ("canon-aa-fixe", "Canon antiaérien fixe (position)", "Défense antiaérienne", "emplacement",
     dict(L=4.6, W=4.6, gap=True, turret="aa_gun", turret_size=0.2, mount=0.0, part_slug="canon", part_label="Canon bitube"), OLIVE),
    ("canon-aa-mobile", "Canon antiaérien mobile", "Défense antiaérienne", "truck_mil",
     dict(L=7.6, W=2.5, axles=3, cargo="flat", turret="aa_gun", turret_size=0.34, mount=-0.2), OLIVE),
    ("sol-air-courte-portee", "Système sol-air courte portée", "Défense antiaérienne", "wheeled",
     dict(L=7.2, W=2.9, axles=3, turret="sam_short", turret_size=0.32, mount=-0.04, part_slug="lanceur", part_label="Lanceur et radar"), OLIVE),
    ("sol-air-moyenne-portee", "Système sol-air moyenne portée", "Défense antiaérienne", "truck_mil",
     dict(L=9.4, W=2.6, axles=4, cargo="flat", turret="sam_medium", turret_size=0.34, mount=-0.2, part_slug="lanceur", part_label="Lanceur"), OLIVE),
    ("sol-air-longue-portee", "Système sol-air longue portée", "Défense antiaérienne", "truck_mil",
     dict(L=12.0, W=2.8, axles=4, cargo="flat", turret="sam_long", turret_size=0.34, mount=-0.18, part_slug="lanceur", part_label="Lanceur"), GREY),
    ("radar-mobile", "Radar mobile", "Surveillance", "truck_mil",
     dict(L=9.0, W=2.6, axles=3, cargo="flat", turret="radar", turret_size=0.34, mount=-0.2, part_slug="antenne", part_label="Antenne"), OLIVE),
    ("guerre-electronique", "Véhicule de guerre électronique", "Surveillance", "ew_truck",
     dict(L=8.6, W=2.5, axles=3), OLIVE),
]

if __name__ == "__main__":
    info = A.build("artillery-topdown", VEHICLES, "Artillerie, défense antiaérienne et surveillance · vue de dessus", VM.lot3_turret)
    print(info["id"], info["assetCount"])
