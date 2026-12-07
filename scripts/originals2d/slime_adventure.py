"""Collection « Slime Adventure » — slimes (10 éléments × 3 évolutions), tileset, parallaxe, décors, icônes."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from core import AnimatedSheet, Atlas, Collection, clean_dir  # noqa: E402
import slimes as S  # noqa: E402
import slime_world as SW  # noqa: E402

PROPS = ["arbre-rond", "sapin", "arbre-cristal", "buisson", "champignon-geant", "rocher", "panneau", "coffre", "coffre-ouvert", "lanterne",
         "cristal", "puits", "barriere", "portail-magique", "drapeau-checkpoint", "tonneau", "statue-slime"]


def build():
    cid = "slime-adventure"
    clean_dir(cid)
    col = Collection(cid, "Slime Adventure", "slime-adventure",
                     "Fantasy Isekai : couleurs saturées et chaudes, contours doux, slimes expressifs (yeux, joues, émotions).",
                     "Profil (side-scroller). Les slimes regardent vers la droite. Tileset 32 px compatible TileMap 2D d'Engine (block9 / platform4).")
    for el, (label, *_rest) in S.ELEMENTS.items():
        for stage, (sname, size, cell) in S.STAGES.items():
            gid = f"slime-{el}-{stage}"
            sh = AnimatedSheet(f"slime-{el}-{stage}", f"Slime {label} · {sname}", cell[0], cell[1], (0.38, (cell[1] - 4) / cell[1]),
                               columns=8, defs=S.gradient(gid, el))
            for name, frames, fps, loop in S.clips(el, stage, cell, gid):
                sh.add(name, frames, fps, loop)
            w = size
            collider = {"shape": "ellipse", "units": "px", "offsetX": 0, "offsetY": round(-size * 0.41, 1), "width": round(w, 1),
                        "height": round(size * 0.82, 1), "note": "relatif au pivot (contact au sol)"}
            col.write_animated(sh, category="Monsters", kind="actor", perspective="side", family="Slimes",
                               tags=("slime", el, sname.lower(), "ennemi", "evolution-" + str(stage)), variant=f"évolution {stage}",
                               recipe={"element": el, "stage": stage, "generator": "slimes.py"}, collider=collider,
                               scale_m=round(size / 64, 2))
    at, tile = SW.build_tileset()
    col.write_atlas(at, category="Terrain", kind="tileset", perspective="side", family="Tilesets", tags=("tileset", "autotile", "plateforme"),
                    tile=tile, recipe={"generator": "slime_world.build_tileset"})
    for slug, label, factor, img in SW.parallax_layers():
        col.write_image(f"parallaxe-{slug}", f"Parallaxe · {label}", img, category="Backgrounds", kind="background", perspective="side",
                        family="Parallaxe", tags=("parallaxe", "fond", "boucle"),
                        meta={"parallax": {"factor": factor, "repeatX": True, "order": ["ciel", "montagnes", "collines", "buissons"].index(slug)}})
    pa = Atlas("decors-slime", "Décors Slime Adventure", 64, 64, 6)
    for name in PROPS:
        pa.add(name.replace("-", " ").capitalize(), SW.prop(name), pivot={"x": 0.5, "y": 1.0})
    col.write_atlas(pa, category="Props", kind="prop", perspective="side", family="Décors", tags=("decor", "objet"))
    ia = Atlas("icones-objets", "Icônes d'objets et ressources", 48, 48, 8)
    for key, label in SW.ICONS:
        ia.add(label, SW.icon(key), id=key)
    col.write_atlas(ia, category="UI", kind="icon", perspective="ui", family="Icônes", tags=("icone", "inventaire", "objet", "ressource"))
    return col.finish()


if __name__ == "__main__":
    info = build()
    print(info["id"], info["assetCount"])
