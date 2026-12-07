"""Collection « Population » — 29 civils animés de profil (side-scroller).

Each person is a distinct recipe (height, build, skin, hair, outfit, tool). They are not
recolours: silhouettes differ through the outfit layers, headwear, accessories and tool.
"""
from __future__ import annotations

import sys
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from core import AnimatedSheet, Collection, clean_dir  # noqa: E402
import humanoid_side as hs  # noqa: E402
hs.STYLE["elbow_down"] = True  # arms holding a weapon or a tool: the elbow hangs down, never raised to the shoulder
from humanoid_side import Person  # noqa: E402

P = Person
PEOPLE = [
    # slug, game tags, family, person
    ("ouvrier-btp", ("civilization", "redline"), "Travail", P(
        "Ouvrier du BTP", 1.78, "muscular", "m", "adult", "s5", "short", "black", "stubble",
        top={"color": "#3f6fa8", "sleeves": "short"}, bottom={"color": "#2f3e5c", "type": "pants"}, boots=True, shoes="#5b3d26",
        vest={"color": "#ff8a1c", "stripes": "#eef27a"}, belt="#3a2a1e", headwear={"type": "hardhat", "color": "#f2c230"},
        accessories=("toolbelt",), held="hammer", attack="swing", gloves="#c49a5a")),
    ("ingenieure", ("civilization",), "Travail", P(
        "Ingénieure", 1.66, "slim", "f", "adult", "s2", "ponytail", "auburn", None,
        top={"color": "#e9eef4", "sleeves": "long", "collar": "#ffffff"}, bottom={"color": "#3d4a63", "type": "pants"}, shoes="#3a3030",
        vest={"color": "#d8f24a", "stripes": "#c0c6cc"}, headwear={"type": "hardhat", "color": "#f4f4f2"}, glasses="#2a2a2a",
        held="tablet", attack="punch", accessories=("idcard",))),
    ("agriculteur", ("civilization", "after-the-fall"), "Agriculture", P(
        "Agriculteur", 1.74, "heavy", "m", "adult", "s2", "short", "brown", "full",
        top={"color": "#b8432f", "sleeves": "long", "pattern": "plaid", "cuff": "#8d2f22"}, bottom={"color": "#3c5f8a", "type": "pants", "bib": True},
        boots=True, shoes="#4d3a1f", headwear={"type": "straw", "color": "#e2c27a"}, held="pitchfork", attack="thrust")),
    ("agricultrice", ("civilization",), "Agriculture", P(
        "Agricultrice", 1.63, "average", "f", "adult", "s6", "braids", "black", None,
        top={"color": "#e8b84a", "sleeves": "short"}, bottom={"color": "#5b6b3a", "type": "pants"}, boots=True, shoes="#3b2f22",
        headwear={"type": "kerchief", "color": "#2f8a6b"}, held="basket", attack="punch", gloves="#8c6a3e")),
    ("commercant", ("civilization",), "Commerce", P(
        "Commerçant", 1.71, "heavy", "m", "adult", "s4", "side_part", "darkbrown", "moustache",
        top={"color": "#f1efe9", "sleeves": "long", "collar": "#ffffff", "cuff": "#dad6cc"}, bottom={"color": "#2d2d36", "type": "pants"},
        apron="#2f6f5e", shoes="#22201f", held="clipboard", attack="punch")),
    ("cheffe-cuisine", ("civilization",), "Commerce", P(
        "Cheffe cuisinière", 1.68, "average", "f", "adult", "s7", "bun", "black", None,
        top={"color": "#fbfbf8", "sleeves": "long", "buttons": "#2a2a2a", "collar": "#fbfbf8"}, bottom={"color": "#26262c", "type": "pants"},
        apron="#e6e3dc", shoes="#1f1f22", headwear={"type": "chef", "color": "#ffffff"}, held="spatula", attack="swing")),
    ("medecin", ("civilization", "the-unseen"), "Santé", P(
        "Médecin", 1.8, "slim", "m", "adult", "s3", "side_part", "gray", "goatee",
        top={"color": "#6fb3a8", "sleeves": "short"}, bottom={"color": "#5f9f95", "type": "pants"}, shoes="#e8e8e8",
        coat={"color": "#f6f7f8", "length": 0.5, "pocket": True}, accessories=("stethoscope", "idcard"), glasses="#3a3a3a", held="clipboard")),
    ("infirmier", ("civilization",), "Santé", P(
        "Infirmier", 1.76, "average", "m", "adult", "s6", "buzz", "black", None,
        top={"color": "#3f8fb7", "sleeves": "short", "panel": "#ffffff"}, bottom={"color": "#3f8fb7", "type": "pants"}, shoes="#f2f2f2",
        accessories=("idcard",), held="flask")),
    ("infirmiere", ("civilization",), "Santé", P(
        "Infirmière", 1.62, "average", "f", "adult", "s3", "bun", "blond", None,
        top={"color": "#d97aa0", "sleeves": "short", "cross": "#ffffff"}, bottom={"color": "#c86a91", "type": "pants"}, shoes="#f2f2f2",
        headwear={"type": "nurse_cap", "color": "#ffffff"}, accessories=("stethoscope",), held="clipboard")),
    ("policiere", ("civilization", "broken-front"), "Sécurité", P(
        "Policière", 1.7, "average", "f", "adult", "s5", "bun", "darkbrown", None,
        top={"color": "#27375c", "sleeves": "long", "collar": "#27375c", "panel": "#c9d2df"}, bottom={"color": "#1c2640", "type": "pants"},
        boots=True, shoes="#141416", belt="#16161a", headwear={"type": "peaked", "color": "#1c2640", "band": "#2a2f3a", "badge": "#e2c454"},
        vest={"color": "#2a3244", "pockets": True, "label": "#e8edf4"}, accessories=("badge", "holster", "radio"), held="torch", attack="punch")),
    ("policier", ("civilization", "redline"), "Sécurité", P(
        "Policier", 1.84, "muscular", "m", "adult", "s1", "buzz", "blond", None,
        top={"color": "#4f6da0", "sleeves": "short", "panel": "#ffffff"}, bottom={"color": "#22304f", "type": "pants"}, boots=True, shoes="#141416",
        belt="#16161a", headwear={"type": "cap", "color": "#22304f", "badge": "#e2c454"}, accessories=("badge", "holster", "radio"),
        glasses="#151515", held="torch")),
    ("pompier", ("civilization",), "Secours", P(
        "Pompier", 1.82, "muscular", "m", "adult", "s4", "short", "black", "stubble",
        top={"color": "#3b3a37", "sleeves": "long", "stripe": "#e9f27a", "cuff": "#e9f27a"}, bottom={"color": "#3b3a37", "type": "pants"},
        boots=True, shoes="#1d1d1d", gloves="#d6a33a", headwear={"type": "helmet_fire", "color": "#c7302a"},
        accessories=("tank",), coat={"color": "#3b3a37", "length": 0.36, "trim": "#e9f27a"}, held="axe", attack="swing")),
    ("chauffeur-bus", ("civilization", "redline"), "Transport", P(
        "Chauffeur de bus", 1.75, "heavy", "m", "adult", "s7", "bald", "black", "full",
        top={"color": "#a8c8e8", "sleeves": "short", "collar": "#a8c8e8", "tie": "#23315a"}, bottom={"color": "#2c3346", "type": "pants"},
        shoes="#191919", headwear={"type": "cap", "color": "#23315a", "band": "#d0a84a"}, accessories=("idcard",))),
    ("mecanicienne", ("redline", "civilization"), "Transport", P(
        "Mécanicienne", 1.67, "muscular", "f", "adult", "s4", "ponytail", "black", None,
        top={"color": "#58708c", "sleeves": "long", "cuff": "#4a5f78", "panel": "#e86a2a"}, bottom={"color": "#58708c", "type": "coverall"},
        boots=True, shoes="#2a2724", gloves="#3b3b40", headwear={"type": "bandana", "color": "#c03a2b"}, belt="#2a2420",
        accessories=("toolbelt",), held="wrench", attack="swing")),
    ("scientifique", ("exodus", "the-unseen"), "Science", P(
        "Scientifique", 1.72, "slim", "m", "adult", "s2", "curly", "red", None,
        top={"color": "#5e6f8a", "sleeves": "long", "turtleneck": True}, bottom={"color": "#3a3f4b", "type": "pants"}, shoes="#2a2a2e",
        coat={"color": "#f8f8f6", "length": 0.58, "pocket": True}, glasses="goggles", held="flask", accessories=("idcard",), attack="throw")),
    ("cadre", ("civilization",), "Ville", P(
        "Cadre en costume", 1.79, "average", "m", "adult", "s8", "short", "black", "goatee",
        top={"color": "#f4f4f6", "sleeves": "long", "collar": "#ffffff", "tie": "#8d2236"}, bottom={"color": "#2b2f3a", "type": "pants"},
        coat={"color": "#2b2f3a", "length": 0.22}, shoes="#121214", held="briefcase")),
    ("passante-voilee", ("civilization",), "Ville", P(
        "Passante", 1.64, "average", "f", "adult", "s4", "long", "black", None,
        top={"color": "#7a4fa0", "sleeves": "long"}, bottom={"color": "#3a2f4a", "type": "skirt", "length": 0.88}, shoes="#2a2026",
        headwear={"type": "hijab", "color": "#c9a2d8"}, accessories=("satchel",))),
    ("adolescente", ("civilization",), "Ville", P(
        "Adolescente", 1.6, "slim", "f", "teen", "s1", "long", "platinum", None,
        top={"color": "#ef7f6a", "sleeves": "long", "hood": True, "cuff": "#d4644f"}, bottom={"color": "#4c79b5", "type": "pants"}, shoes="#f2f2f2",
        headwear={"type": "headphones", "color": "#2d2d36"}, extra_clips=("swim",))),
    ("enfant-garcon", ("civilization", "slime-adventure"), "Famille", P(
        "Enfant (garçon)", 1.22, "average", "m", "child", "s6", "afro", "black", None,
        top={"color": "#f2c84a", "sleeves": "short", "panel": "#e8603a"}, bottom={"color": "#3e7ab8", "type": "shorts"}, shoes="#d3403a",
        extra_clips=("swim",), attack="throw")),
    ("enfant-fille", ("civilization",), "Famille", P(
        "Enfant (fille)", 1.15, "slim", "f", "child", "s2", "ponytail", "red", None,
        top={"color": "#6cc3a0", "sleeves": "short"}, bottom={"color": "#e07aa8", "type": "skirt", "length": 0.36}, shoes="#4a5ec8",
        extra_clips=("swim",))),
    ("grand-mere", ("civilization",), "Famille", P(
        "Grand-mère", 1.56, "heavy", "f", "elder", "s3", "bun", "white", None,
        top={"color": "#8e5b7a", "sleeves": "long", "buttons": "#e8dcc8"}, bottom={"color": "#5a4a5c", "type": "skirt", "length": 0.78},
        shoes="#3a2a2a", glasses="#7a5a3a", held="cane", accessories=("scarf",))),
    ("grand-pere", ("civilization",), "Famille", P(
        "Grand-père", 1.7, "slim", "m", "elder", "s7", "bald", "white", "full",
        top={"color": "#9a8f6a", "sleeves": "long", "buttons": "#4a3a2a"}, bottom={"color": "#5a5248", "type": "pants"}, shoes="#2e241c",
        headwear={"type": "beanie", "color": "#4a5a7a"}, held="cane")),
    # --- médiéval / fantasy
    ("aventuriere", ("slime-adventure", "last-bastion"), "Aventure", P(
        "Aventurière", 1.7, "muscular", "f", "adult", "s4", "ponytail", "auburn", None,
        top={"color": "#4c7a46", "sleeves": "long", "cape": "#9a3a2c", "cuff": "#6e4a2a"}, bottom={"color": "#5a4430", "type": "pants"},
        boots=True, shoes="#4a3220", vest={"color": "#8a5d36"}, belt="#3b2a1a", accessories=("cape", "pouch"), held="sword", attack="swing",
        extra_clips=("swim",))),
    ("marchand-itinerant", ("slime-adventure", "last-bastion"), "Médiéval", P(
        "Marchand itinérant", 1.68, "heavy", "m", "adult", "s5", "short", "darkbrown", "full",
        top={"color": "#a0482c", "sleeves": "long"}, bottom={"color": "#6a4c30", "type": "pants"}, shoes="#3b2a1a",
        coat={"color": "#c78a3a", "length": 0.7, "trim": "#5a2f1a"}, headwear={"type": "wide_hat", "color": "#6a3a24", "band": "#d4a84a"},
        accessories=("pack_large", "pouch"), held="stick", attack="swing")),
    ("forgeron", ("last-bastion", "slime-adventure"), "Médiéval", P(
        "Forgeron", 1.83, "muscular", "m", "adult", "s6", "buzz", "black", "full",
        top={"color": "#8a6a4a", "sleeves": "none"}, bottom={"color": "#4a3c30", "type": "pants"}, boots=True, shoes="#2c2018",
        apron="#5a3a24", gloves="#4a3424", held="hammer", attack="swing")),
    ("villageoise", ("last-bastion", "slime-adventure"), "Médiéval", P(
        "Villageoise", 1.6, "average", "f", "adult", "s2", "braids", "blond", None,
        top={"color": "#e8dcc0", "sleeves": "long"}, bottom={"color": "#6a7ab0", "type": "skirt", "length": 0.9}, shoes="#4a3424",
        apron="#f2ece0", headwear={"type": "kerchief", "color": "#b8443a"}, held="basket")),
    # --- survie / science-fiction
    ("survivant", ("after-the-fall",), "Survie", P(
        "Survivant", 1.76, "slim", "m", "adult", "s4", "short", "brown", "full",
        top={"color": "#5a6a4a", "sleeves": "long", "hood": True, "cuff": "#4a5a3a"}, bottom={"color": "#4a4a46", "type": "pants"}, boots=True,
        shoes="#3a3026", gloves="#2c2c2c", headwear={"type": "bandana", "color": "#7a2e26"}, accessories=("backpack",), held="pipe", attack="swing",
        extra_clips=("swim",))),
    ("refugiee", ("after-the-fall", "broken-front"), "Survie", P(
        "Réfugiée", 1.62, "slim", "f", "adult", "s7", "long", "black", None,
        top={"color": "#8a6a52", "sleeves": "long", "scarf": "#c08a3a"}, bottom={"color": "#5a4f62", "type": "skirt", "length": 0.85},
        shoes="#3a2e28", headwear={"type": "hijab", "color": "#a85a3a"}, accessories=("scarf", "satchel"), held="basket")),
    ("exploratrice-spatiale", ("exodus",), "Espace", P(
        "Exploratrice spatiale", 1.72, "average", "f", "adult", "s5", "short", "black", None,
        top={"color": "#e8ecf0", "sleeves": "long", "cuff": "#f08a2a", "panel": "#2f6fd0", "pack": "#c9cfd6"}, bottom={"color": "#e2e6ea", "type": "pants"},
        boots=True, shoes="#5a6270", gloves="#f08a2a", headwear={"type": "helmet_space", "color": "#c9cfd6", "visor": "#5fb8e8"},
        accessories=("backpack", "lifesupport"), held="scanner", extra_clips=("fly",))),
]


def build():
    cid = "population"
    clean_dir(cid)
    col = Collection(cid, "Population", "multi",
                     "Civils stylisés semi-réalistes, contours sombres, ombrage en deux tons, silhouettes et tenues "
                     "propres à chaque métier ; échelle réelle 64 px = 1 m.",
                     "Vue de profil (side-scroller). Tous les personnages regardent vers la droite : retourner le sprite (flipX) pour la gauche.")
    for slug, games, family, person in PEOPLE:
        sheet = AnimatedSheet(slug, person.name, hs.CELL_W, hs.CELL_H, (0.5, hs.GROUND / hs.CELL_H), columns=8)
        hs.SOCKETS.clear()
        clips = hs.build_clips(person)
        sheet.sockets = hs.sheet_sockets(clips, list(hs.SOCKETS))
        for name, frames, fps, loop in clips:
            sheet.add(name, frames, fps, loop)
        sheet.key_frames = [fr for _, frames, _, _ in hs.build_clips(hs.keyed_person(person)) for fr in frames]
        sheet.materials = hs.material_slots(person)
        d = hs.dims(person)
        w = d["depth"] * 1.1
        collider = {"shape": "capsule", "units": "px", "offsetX": 0, "offsetY": round(-person.H / 2, 1),
                    "width": round(w, 1), "height": round(person.H * 0.96, 1), "note": "relatif au pivot (pieds)"}
        recipe = {"rig": "humanoid_side", "person": asdict(person)}
        col.write_animated(sheet, category="Characters", kind="actor", perspective="side", family=family,
                           tags=("civil", *games), recipe=recipe, collider=collider, scale_m=person.height_m)
    return col.finish()


if __name__ == "__main__":
    info = build()
    print(info["id"], info["assetCount"], "assets")
