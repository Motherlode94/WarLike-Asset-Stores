"""Collection « Forces armées » (Iron Defiance, Broken Front) — soldats animés de profil.

7 identités de faction inspirées (jamais d'insigne ni de drapeau réel) × 14 rôles, plus
les variantes d'environnement (forêt, désert, urbain, hiver) du fusilier de chaque faction.
"""
from __future__ import annotations

import math
import sys
from dataclasses import asdict, replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from core import AnimatedSheet, Collection, clean_dir, rng, shade  # noqa: E402
import humanoid_side as hs  # noqa: E402
hs.STYLE["elbow_down"] = True  # arms holding a weapon or a tool: the elbow hangs down, never raised to the shoulder
from humanoid_side import Person, Pose  # noqa: E402
import military_gear as mg  # noqa: E402

FACTIONS = {
    "congo": dict(name="Inspiration congolaise", camo=(["#6b6a3e", "#2f3420", "#8f7d4a", "#1d1f18"], "stripe"), helmet="mil_classic",
                  vest="#56603a", rifle="rifle_curved", wstyle={"furniture": "#6b4a2c"}, armband="#2f7fd0", boots="#2a2420",
                  skins=["s6", "s7", "s8", "s5"], cap="mil_beret", cap_color="#3d6b34", hair="black"),
    "france": dict(name="Inspiration française", camo=(["#6f6c4c", "#3b4a2b", "#7a5838", "#1f2018"], "blotch"), helmet="mil_classic",
                   vest="#5a5f4a", rifle="bullpup", wstyle={"furniture": "#3a3d36", "handle": "#3a3d36"}, armband="#e8e8ee", boots="#2c2620",
                   skins=["s1", "s3", "s6", "s4", "s2", "s7"], cap="mil_beret", cap_color="#2d4a80", hair="brown"),
    "usa": dict(name="Inspiration américaine", camo=(["#a39276", "#6d6a4c", "#8a7a5a", "#4c4a36"], "blotch"), helmet="mil_modular",
                vest="#8c7a5a", rifle="carbine", wstyle={"furniture": "#2b2d31"}, armband="#8aa0b8", boots="#9a8160",
                skins=["s2", "s6", "s4", "s1", "s7", "s3"], cap="mil_cap", cap_color=None, hair="darkbrown"),
    "russie": dict(name="Inspiration russe", camo=(["#5f6648", "#3a4030", "#8a8a66", "#26281e"], "digital"), helmet="mil_brim",
                   vest="#4e5640", rifle="rifle_curved", wstyle={"furniture": "#26282b", "stock": "folding"}, armband="#c03a2a", boots="#1f1d1c",
                   skins=["s1", "s2", "s3"], cap="mil_cap", cap_color=None, hair="blond"),
    "chine": dict(name="Inspiration chinoise", camo=(["#5c6c4a", "#7d8d60", "#3a4a32", "#24301f"], "digital"), helmet="mil_classic",
                  vest="#4f5e40", rifle="bullpup", wstyle={"furniture": "#3e4a30", "handle": "#2b2d31"}, armband="#e3a51c", boots="#22221f",
                  skins=["s2", "s3", "s1"], cap="mil_cap", cap_color=None, hair="black"),
    "ukraine": dict(name="Inspiration ukrainienne", camo=(["#6a7050", "#485036", "#8e906a", "#2a2e22"], "digital"), helmet="mil_modular",
                    vest="#7d7056", rifle="carbine", wstyle={"furniture": "#3a3a36"}, armband="#e6c72a", boots="#3a3026",
                    skins=["s1", "s2", "s3"], cap="mil_boonie", cap_color=None, hair="brown"),
    "japon": dict(name="Inspiration japonaise", camo=(["#5e6a46", "#3d4a2f", "#8a7650", "#232a1c"], "blotch"), helmet="mil_classic",
                  vest="#4e5a3c", rifle="carbine", wstyle={"furniture": "#2a2c2e"}, armband="#d84a6a", boots="#1f1d1c",
                  skins=["s2", "s3", "s1"], cap="mil_cap", cap_color=None, hair="black"),
}

ROLES = [
    # slug, label, family, body hints
    ("fusilier", "Fusilier", "Infanterie légère"),
    ("fusilier-lourd", "Fusilier lourd · mitrailleur", "Infanterie lourde"),
    ("officier", "Officier", "Commandement"),
    ("commandant", "Commandant", "Commandement"),
    ("tireur-elite", "Tireur de précision", "Tireurs"),
    ("radio", "Opérateur radio · soutien", "Soutien"),
    ("medecin", "Médecin militaire", "Soutien"),
    ("sapeur", "Ingénieur · sapeur", "Génie"),
    ("eclaireur", "Éclaireur", "Reconnaissance"),
    ("forces-speciales", "Forces spéciales", "Forces spéciales"),
    ("tankiste", "Équipage de véhicule", "Équipages"),
    ("pilote", "Pilote", "Équipages"),
    ("antichar", "Antichar", "Armes lourdes"),
    ("antiaerien", "Antiaérien", "Armes lourdes"),
    ("logisticien", "Logisticien", "Logistique"),
]
# WAR MILITARY COLLECTION: roles that complete the infantry (built by infantry.py into its own collection,
# so the 133 sheets above are never regenerated).
ROLES_INFANTRY = [
    ("recrue", "Recrue", "Infanterie légère"),
    ("grenadier", "Grenadier", "Infanterie légère"),
    ("mitrailleur-lourd", "Mitrailleur lourd", "Armes lourdes"),
    ("mortier", "Opérateur mortier", "Armes lourdes"),
    ("ingenieur", "Ingénieur militaire", "Génie"),
    ("operateur-drone", "Opérateur drone", "Soutien"),
    ("parachutiste", "Parachutiste", "Troupes aéroportées"),
]


def soldier(fid: str, role: str, env: str | None = None) -> tuple[Person, str]:
    F = FACTIONS[fid]
    r = rng("soldier", fid, role, env or "")
    pid = f"camo-{fid}-{env or 'sig'}"
    if env:
        colors, style = mg.ENVIRONMENTS[env][1], mg.ENVIRONMENTS[env][2]
        vest = {"foret": "#4e5638", "desert": "#a8916a", "urbain": "#4a4f55", "hiver": "#d8dde2"}[env]
    else:
        colors, style = F["camo"]
        vest = F["vest"]
    defs = mg.camo_pattern(pid, colors, style, fid + (env or ""))
    key_defs = mg.camo_pattern(pid, ["#ff0000"], "plain", "key")
    camo = f"url(#{pid})"
    skin = r.choice(F["skins"])
    body = "f" if role in ("medecin", "pilote", "tireur-elite", "radio") and r.random() < 0.6 else "m"
    hair = "bun" if body == "f" else r.choice(["buzz", "short", "short"])
    build = r.choice(["average", "muscular", "average", "slim"])
    height = round(r.uniform(1.66, 1.78) if body == "f" else r.uniform(1.72, 1.9), 2)
    gear = {"armband": F["armband"], "weapon_style": F["wstyle"], "camo_default": colors[0]}
    helmet = {"type": F["helmet"], "color": camo}
    top = {"color": camo, "sleeves": "long", "cuff": shade(colors[0], -0.2)}
    bottom = {"color": camo, "type": "pants"}
    weapon = F["rifle"]
    beard = None
    extra = dict(boots=True, shoes=F["boots"], gloves=None)
    if role == "fusilier":
        gear |= {"plate": vest, "pouches": 3}
    elif role == "fusilier-lourd":
        build, height = "heavy", max(height, 1.84)
        gear |= {"plate": shade(vest, -0.1), "pouches": 4, "kneepads": shade(vest, -0.25), "grenades": True}
        weapon = "lmg"
        extra["gloves"] = "#2a2a28"
    elif role == "officier":
        gear |= {"chestrig": vest, "binoculars": True}
        helmet = {"type": "mil_officer", "color": shade(colors[0], -0.05), "band": shade(colors[1], -0.3), "badge": "#d8c069"}
        weapon = "pistol"
        beard = r.choice([None, "moustache"])
    elif role == "commandant":
        build, height = "heavy", max(height, 1.8)
        gear |= {"chestrig": shade(vest, -0.1), "binoculars": True, "radio": True}
        helmet = {"type": "mil_beret", "color": F["cap_color"] or "#3a4a2a", "badge": "#e8d47a"}
        weapon = "pistol"
        beard = r.choice(["moustache", "full", None])
        hair = "short"
    elif role == "tireur-elite":
        gear |= {"chestrig": vest}
        helmet = {"type": "mil_boonie", "color": camo}
        weapon = "dmr"
        build = "slim"
    elif role == "radio":
        gear |= {"plate": vest, "pouches": 2, "radio": True}
    elif role == "medecin":
        gear |= {"plate": vest, "pouches": 2, "medic": "#2f8a4a"}
        extra_acc = ("backpack",)
        weapon = "carbine" if F["rifle"] != "bullpup" else "bullpup"
    elif role == "sapeur":
        gear |= {"plate": vest, "pouches": 2, "shovel": True, "kneepads": shade(vest, -0.2)}
        weapon = "detector"
    elif role == "eclaireur":
        gear |= {"chestrig": vest, "binoculars": True}
        helmet = {"type": F["cap"] if F["cap"] != "mil_beret" else "mil_boonie", "color": F["cap_color"] or camo}
        build = "slim"
    elif role == "forces-speciales":
        gear |= {"plate": "#2f3234", "pouches": 4, "kneepads": "#2a2c2e"}
        helmet = {"type": "mil_balaclava", "color": "#3a3d36" if not env else camo}
        weapon = "smg"
        extra["gloves"] = "#232426"
        build = "muscular"
    elif role == "tankiste":
        top = {"color": shade(colors[1], 0.05), "sleeves": "long"}
        bottom = {"color": shade(colors[1], 0.05), "type": "coverall"}
        helmet = {"type": "mil_tank", "color": "#3a3a34"}
        weapon = "pistol"
        gear |= {}
        extra["gloves"] = "#3a3026"
    elif role == "pilote":
        sage = "#7c8466" if fid not in ("russie",) else "#5f6a7a"
        top = {"color": sage, "sleeves": "long", "panel": "#c9c2a0"}
        bottom = {"color": sage, "type": "coverall"}
        helmet = {"type": "mil_pilot", "color": "#c9cdd2" if fid not in ("congo",) else "#9aa2a8", "visor": "#2e3a58"}
        weapon = "pistol"
        gear |= {"chestrig": "#5a5f4a"}
        extra["gloves"] = "#5a4a36"
    elif role == "antichar":
        gear |= {"plate": vest, "pouches": 2}
        weapon = "launcher_at"
    elif role == "antiaerien":
        gear |= {"chestrig": vest}
        weapon = "launcher_aa"
    elif role == "logisticien":
        top = {"color": camo, "sleeves": "short"}
        helmet = {"type": "mil_cap", "color": camo}
        gear |= {}
        weapon = "crate"
        extra["gloves"] = "#8c6a3e"
        build = "muscular"
    held = None
    if role == "recrue":
        gear |= {"chestrig": shade(vest, 0.12)}
        helmet = {"type": "mil_cap", "color": camo}
        build = r.choice(["slim", "average"])
        beard = None
    elif role == "grenadier":
        gear |= {"plate": vest, "pouches": 4, "grenades": True}
        gear["weapon_style"] = dict(F["wstyle"], gl_base=F["rifle"])
        weapon = "rifle_gl"
    elif role == "mitrailleur-lourd":
        build, height = "heavy", max(height, 1.84)
        gear |= {"plate": shade(vest, -0.1), "pouches": 2, "kneepads": shade(vest, -0.25)}
        weapon = "hmg"
        extra["gloves"] = "#2a2a28"
    elif role == "mortier":
        gear |= {"plate": vest, "pouches": 3, "kneepads": shade(vest, -0.2)}
        weapon = "mortar"
        extra["gloves"] = "#3a3026"
    elif role == "ingenieur":
        gear |= {"plate": vest, "pouches": 2, "shovel": True, "kneepads": shade(vest, -0.2)}
        weapon = "carbine"
        held = "wrench"
        extra["gloves"] = "#6a5236"
    elif role == "operateur-drone":
        gear |= {"chestrig": vest, "radio": True}
        weapon = "carbine" if F["rifle"] != "bullpup" else "bullpup"
        held = "tablet"
    elif role == "parachutiste":
        gear |= {"chestrig": shade(vest, -0.05), "kneepads": shade(vest, -0.25)}
        weapon = "carbine"
        build = r.choice(["average", "muscular"])
    accessories = ("backpack",) if role in ("medecin", "radio", "sapeur", "mortier", "mitrailleur-lourd", "ingenieur", "operateur-drone", "parachutiste") else ()
    if role == "antiaerien":
        gear["tube_back"] = False
    name = ROLES_BY[role] + " · " + F["name"].replace("Inspiration ", "") + (" · " + mg.ENVIRONMENTS[env][0] if env else "")
    p = Person(name, height, build, body, "adult", skin, hair, F["hair"] if r.random() < 0.7 else "darkbrown", beard,
               top=top, bottom=bottom, belt="#2a2824" if role != "pilote" else None, headwear=helmet, accessories=accessories,
               weapon=weapon, gear=gear, held=held, **extra)
    if top.get("color", "").startswith("url"):
        p.top["pack"] = shade(vest, -0.1)
    return p, defs, key_defs


ROLES_BY = {slug: label for slug, label, _ in ROLES + ROLES_INFANTRY}


def S(base: Pose, **kw):
    return replace(base, **kw)


def soldier_clips(p: Person):
    return [(name, [hs.draw(p, pose) for pose in poses], fps, loop) for name, poses, fps, loop in soldier_poses(p)]


def soldier_poses(p: Person):
    """The clips of a soldier as poses (name, poses, fps, loop); soldier_clips draws them."""
    w = p.weapon
    two = w not in ("pistol",)
    clips = []
    idl = [S(hs.idle(i, 6, 2 * math.pi * i / 6), wmode="low") for i in range(6)]
    clips.append(("idle", idl, 6, True))
    clips.append(("walk", [S(hs.walk(i, 8, 2 * math.pi * i / 8), wmode="low", lean=6) for i in range(8)], 10, True))
    clips.append(("run", [S(hs.run(i, 8, 2 * math.pi * i / 8), wmode="low" if w != "crate" else "low") for i in range(8)], 14, True))
    if w == "crate":
        clips = [("idle", [S(x, carry=True, wmode="low") for x in idl], 6, True),
                 ("walk", [S(hs.carry(i, 8, 2 * math.pi * i / 8), wmode="low", show_item=True) for i in range(8)], 9, True),
                 ("run", [S(hs.run(i, 8, 2 * math.pi * i / 8), carry=True, lean=9) for i in range(8)], 13, True)]
    clips.append(("sprint", [S(hs.sprint(i, 6, 2 * math.pi * i / 6), wmode="port", carry=(w == "crate")) for i in range(6)], 16, True))
    clips.append(("jump", [S(hs.jump(i, 2, 0), wmode="port", carry=(w == "crate")) for i in range(2)], 8, False))
    clips.append(("fall", [S(hs.fall(i, 2, math.pi * i), wmode="port", carry=(w == "crate")) for i in range(2)], 6, True))
    clips.append(("land", [S(hs.land(i, 2, 0), wmode="low", carry=(w == "crate")) for i in range(2)], 12, False))
    clips.append(("crouch", [S(hs.crouch(i, 2, math.pi * i), wmode="low", carry=(w == "crate")) for i in range(2)], 3, True))
    if w not in ("crate", "detector"):
        aim = Pose(lean=4, head=7, far_hip=-12, near_hip=10, far_knee=8, near_knee=8, wmode="aim", face="focus")
        if w in ("launcher_at", "launcher_aa"):
            aim = S(aim, head=4, far_hip=-16, near_hip=14, near_knee=14)
        clips.append(("aim", [aim, S(aim, dy=-0.6)], 3, True))
        clips.append(("crouch_aim", [S(aim, lean=10, near_hip=74, far_hip=34, near_knee=128, far_knee=104, near_foot=88, far_foot=94)] * 1 +
                      [S(aim, lean=10, near_hip=74, far_hip=34, near_knee=128, far_knee=104, near_foot=88, far_foot=94, dy=-0.6)], 3, True))
        if w in ("launcher_at", "launcher_aa"):
            shoot = [S(aim, flash=1, recoil=1, head=2, face="effort"), S(aim, flash=1, recoil=0.6, face="effort"), S(aim, recoil=0.3), S(aim)]
            clips.append(("attack", shoot, 10, False))
        else:
            shoot = [S(aim, flash=1, recoil=1, face="angry"), S(aim, recoil=0.5, face="angry"), S(aim, flash=1, recoil=1, face="angry"), S(aim, recoil=0.3, face="angry")]
            clips.append(("attack", shoot, 16 if w in ("lmg", "smg", "carbine", "rifle_curved", "bullpup") else 8, True))
        if two:
            clips.append(("reload", [S(hs.idle(0, 6, 0), wmode="reload", mag=i / 7, lean=5, head=8, face="focus") for i in range(8)], 9, False))
    else:
        clips.append(("gather", [S(hs.gather(i, 4, 0), wmode="down" if w == "detector" else "low", carry=(w == "crate")) for i in range(4)], 6, True))
        if w == "detector":
            sweep = [S(hs.walk(i, 8, 2 * math.pi * i / 8), wmode="low", lean=10, head=10, near_hip=hs.walk(i, 8, 2 * math.pi * i / 8).near_hip * 0.5,
                       far_hip=hs.walk(i, 8, 2 * math.pi * i / 8).far_hip * 0.5) for i in range(8)]
            clips.append(("attack", sweep, 8, True))
    # Stow the weapon (sling / holster) to free the hands, and draw it again.
    if w != "crate":
        stow = [S(hs.idle(0, 6, 0), wmode="low"), S(hs.idle(0, 6, 0), wmode="port", lean=1),
                S(hs.idle(0, 6, 0), wmode="slung", near_sh=-30, near_el=110, far_sh=-20, far_el=100),
                S(hs.idle(0, 6, 0), wmode="slung")]
        clips.append(("stow", stow, 8, False))
        clips.append(("unstow", list(reversed(stow)), 8, False))
        free = "slung"
    else:
        free = "none"
    # Weapon stowed: walk, climb a ladder and use the bare hand (doors, switches, consoles).
    clips.append(("idle_unarmed", [S(hs.idle(i, 6, 2 * math.pi * i / 6), wmode=free) for i in range(6)], 6, True))
    clips.append(("walk_unarmed", [S(hs.walk(i, 8, 2 * math.pi * i / 8), wmode=free) for i in range(8)], 10, True))
    clips.append(("climb", [S(hs.climb(i, 6, 2 * math.pi * i / 6, p), wmode=free) for i in range(6)], 8, True))
    clips.append(("interact", [S(hs.interact(i, 6, 0, p), wmode=free) for i in range(6)], 9, False))
    # Emotions and speech, weapon slung so the hands are free
    clips += [(name, [S(x, wmode=free) for x in poses], fps, loop) for name, poses, fps, loop in hs.emote_clips(p)]
    clips.append(("hit", [S(hs.hit(i, 3, 0), wmode="low", carry=(w == "crate")) for i in range(3)], 12, False))
    # Death: the weapon leaves the hands and falls separately, then lies on the ground.
    drop = [0, 0, 0.35, 0.75, 1, 1]
    clips.append(("death", [S(hs.death(i, 6, 0, p), wmode="low" if i < 2 else "drop", drop=drop[i]) for i in range(6)], 9, False))
    return clips


def build(cid="military", only=None):
    clean_dir(cid)
    col = Collection(cid, "Forces armées", "iron-defiance / broken-front",
                     "Militaire moderne semi-réaliste stylisé : camouflages par faction, casques et équipements distincts, "
                     "armes fictives génériques. Aucun insigne, drapeau ni matériel réel reproduit.",
                     "Vue de profil (side-scroller), regard vers la droite. Les identités de faction sont « inspirées » : palettes de "
                     "camouflage, formes de casque et disposition des équipements.")
    jobs = [(fid, role, None) for fid in FACTIONS for role, _, _ in ROLES]
    jobs += [(fid, "fusilier", env) for fid in FACTIONS for env in mg.ENVIRONMENTS]
    if only:
        jobs = [j for j in jobs if only(j)]
    for fid, role, env in jobs:
        p, defs, key_defs = soldier(fid, role, env)
        slug = f"{fid}-{role}" + (f"-{env}" if env else "")
        sheet = AnimatedSheet(slug, p.name, hs.CELL_W, hs.CELL_H, (0.5, hs.GROUND / hs.CELL_H), columns=8, defs=defs)
        hs.SOCKETS.clear()
        clips = soldier_clips(p)
        sheet.sockets = hs.sheet_sockets(clips, list(hs.SOCKETS))
        for name, frames, fps, loop in clips:
            sheet.add(name, frames, fps, loop)
        sheet.key_frames = [fr for _, frames, _, _ in soldier_clips(hs.keyed_person(p, military=True)) for fr in frames]
        sheet.key_defs = key_defs
        sheet.materials = hs.material_slots(p, military=True)
        d = hs.dims(p)
        collider = {"shape": "capsule", "units": "px", "offsetX": 0, "offsetY": round(-p.H / 2, 1), "width": round(d["depth"] * 1.15, 1),
                    "height": round(p.H * 0.96, 1), "crouchHeight": round(p.H * 0.66, 1), "note": "relatif au pivot (pieds)"}
        family = dict((s, fam) for s, _, fam in ROLES)[role]
        recipe = {"rig": "humanoid_side", "faction": fid, "role": role, "environment": env or "signature",
                  "weapon": p.weapon, "weaponLabel": mg.WEAPONS[p.weapon][0], "person": asdict(p)}
        col.write_animated(sheet, category="Characters", kind="actor", perspective="side", family=family,
                           tags=("militaire", fid, role, env or "signature", "iron-defiance", "broken-front"),
                           faction=FACTIONS[fid]["name"], variant=env or "signature", recipe=recipe, collider=collider,
                           scale_m=p.height_m)
    return col.finish()


if __name__ == "__main__":
    flt = None
    if len(sys.argv) > 1:
        want = sys.argv[1]
        flt = lambda j: want in f"{j[0]}-{j[1]}-{j[2]}"
    info = build(only=flt)
    print(info["id"], info["assetCount"])
