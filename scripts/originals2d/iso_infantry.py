"""WAR MILITARY COLLECTION, MIL.06 — infantry in 2:1 isometric (2.5D), 8 directions (collection `infantry-iso`).

One sheet per role (the 15 roles of `military` and the 7 of `infantry`): the same poses as the side view, lifted
into 3D by iso_rig.py. Each sheet has 8 clips × 8 directions (`walk_se`, `aim_n`…), the 64 clips Engine accepts.
Factions are colour presets of the three material slots (uniform, gear, faction sign): no geometry is duplicated.
Scale 32 px = 1 m, pivot at the feet.
"""
from __future__ import annotations

import math
import sys

import humanoid_side as hs
import infantry as inf
import iso_rig as IR
import military as m
from core import AnimatedSheet, Collection, clean_dir, group

SCALE = 0.5  # side rig 64 px = 1 m → 32 px = 1 m
BASE_FACTION = "usa"
ALL_ROLES = m.ROLES + m.ROLES_INFANTRY
NEW = {slug for slug, _, _ in m.ROLES_INFANTRY}
# The 8 clips of each role (first available name wins), in the order of the sheet.
CLIP_PLAN = [
    ("idle", ["idle"]), ("walk", ["walk"]), ("run", ["run"]),
    ("aim", ["aim", "drone_control", "idle_deployed", "gather"]),
    ("attack", ["attack", "attack_deployed", "repair", "interact"]),
    ("special", ["attack_gl", "deploy", "drone_launch", "parachute", "reload", "climb"]),
    ("crouch", ["crouch_aim", "crouch"]),
    ("death", ["death"]),
]


def poses_for(p, role):
    return inf.role_poses(p, role) if role in NEW else [(n, [x for x in pp], fps, loop) for n, pp, fps, loop in m.soldier_poses(p)]


def plan(poses, role=""):
    by = {n: (pp, fps, loop) for n, pp, fps, loop in poses}
    out = []
    for label, names in CLIP_PLAN:
        if role == "mitrailleur-lourd" and label in ("aim", "attack"):  # the tripod gun is its weapon in 2.5D
            names = ["idle_deployed"] if label == "aim" else ["attack_deployed"]
        name = next(n for n in names if n in by)
        out.append((name, *by[name]))
    return out


def cell_for(p, clips):
    """Cell (width, height) and foot line that hold every clip in every direction, falls included: measured on the
    rig's points (head, hands, body, muzzle) with room for the drawn volumes around them."""
    xs, ys = [0.0], [0.0]
    for _, poses, _, _ in clips:
        for d in IR.DIRS:
            for pose in poses:
                for v in IR.draw_iso(p, pose, d, scale=SCALE)[1].values():
                    xs.append(v[0])
                    ys.append(v[1])
    half = int(math.ceil((max(-min(xs), max(xs)) + 12) / 8) * 8)
    top, bottom = -min(ys) + 14, max(ys) + 10
    ch = int(math.ceil((top + bottom) / 8) * 8)
    return 2 * half, ch, round(ch - bottom)


def build(cid="infantry-iso", only=None):
    clean_dir(cid)
    col = Collection(cid, "Infanterie isométrique · 8 directions", "iron-defiance / broken-front",
                     "Les soldats de « Forces armées » et « Infanterie » en 2.5D : mêmes poses, mêmes armes, couleurs à plat par faction.",
                     "Isométrique 2:1, 8 directions (e, se, s, sw, w, nw, n, ne = direction du regard à l'écran). Clips « nom_direction ». "
                     "32 px = 1 m, pivot aux pieds. Factions = préréglages des trois matériaux.")
    col.ppm = 32
    for slug, label, family in ALL_ROLES:
        if only and not only(slug):
            continue
        p, _, _ = m.soldier(BASE_FACTION, slug, None)
        clips = plan(poses_for(p, slug), slug)
        cw, ch, foot = cell_for(p, clips)
        sheet = AnimatedSheet(f"{slug}", f"{label} · isométrique", cw, ch, (0.5, foot / ch), columns=max(1, min(16, 4096 // cw)))
        kp = hs.keyed_person(p, military=True)
        kclips = plan(poses_for(kp, slug), slug)
        sockets = {n: {"clips": {}} for n in ("hand", "hand_far", "head", "body", "muzzle")}
        keyframes = []
        for (name, poses, fps, loop), (_, kposes, _, _) in zip(clips, kclips):
            for dname in IR.DIRS:
                frames = []
                for k, pose in enumerate(poses):
                    svg, sk = IR.draw_iso(p, pose, dname, scale=SCALE)
                    frames.append(group(svg, cw / 2, foot))
                    for n in sockets:
                        v = sk.get(n)
                        sockets[n]["clips"].setdefault(f"{name}_{dname}", []).append(
                            {"x": round(v[0] + cw / 2, 1), "y": round(v[1] + foot, 1), "angle": round(v[2], 1)} if v else None)
                    ksvg, _ = IR.draw_iso(kp, kposes[k], dname, key=True, scale=SCALE)
                    keyframes.append(group(ksvg, cw / 2, foot))
                sheet.add(f"{name}_{dname}", frames, fps, loop)
        sheet.key_frames = keyframes
        sheet.materials = hs.material_slots(p, military=True)
        sheet.sockets = {n: v for n, v in sockets.items() if any(any(f for f in fr) for fr in v["clips"].values())}
        presets = {}
        for fid, F in m.FACTIONS.items():
            q, _, _ = m.soldier(fid, slug, None)
            c = IR.colors_of(q)
            presets[fid] = {"uniform": c["uniform"], "gear": c["gear"], "faction": c["band"]}
        e = col.write_animated(sheet, category="Characters", kind="actor", perspective="iso", family=family,
                               tags=("militaire", slug, "isometrique", "8-directions", "war-military-collection"),
                               recipe={"rig": "iso_rig (poses de humanoid_side)", "role": slug, "weapon": p.weapon, "baseFaction": BASE_FACTION,
                                       "clips": [c[0] for c in clips], "directions": IR.DIRS},
                               collider={"shape": "circle", "units": "px", "radius": 9, "offsetX": 0, "offsetY": 0, "note": "empreinte au sol"},
                               facing="8 directions", scale_m=p.height_m)
        e["directions"] = IR.DIRS
        e["factionPaints"] = presets
    return col.finish()


if __name__ == "__main__":
    flt = None
    if len(sys.argv) > 1:
        want = sys.argv[1]
        flt = lambda s: want == s
    info = build(only=flt)
    print(info["id"], info["assetCount"])
