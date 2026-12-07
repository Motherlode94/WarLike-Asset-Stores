"""WAR MILITARY COLLECTION — infantry roles that complete the `military` collection (side view).

Recrue, grenadier, heavy machine gunner (tripod), mortar operator, engineer, drone operator and paratrooper,
for the 7 factions of `military.py`. Same rig, camouflage, material masks, expressions and sockets as the
existing soldiers. The 133 existing sheets are not regenerated: this builds its own collection, `infantry`.
A parachute canopy is a separate animated asset, attached to the paratrooper's « risers » socket in Engine
(Sprite Socket 2D), so one canopy serves every faction (its fabric is a material slot).
"""
from __future__ import annotations

import math
import sys
from dataclasses import asdict, replace

import humanoid_side as hs
import military as m
import military_gear as mg
from core import OUTLINE, AnimatedSheet, Collection, blob, clean_dir, f, group, line, polyline, rect, shade
from humanoid_side import Pose

S = m.S


def _kneel(**kw):
    """Kneeling behind a ground-mounted weapon: near knee down, far foot planted."""
    base = Pose(lean=16, head=-6, near_hip=78, far_hip=26, near_knee=118, far_knee=92, near_foot=86, far_foot=94, dy=0, face="focus")
    return replace(base, **kw)


def role_poses(p, role):
    """The soldier clips of military.soldier_poses, adapted and completed for the new roles. Every pose takes the
    lower elbow of the arm IK (elbows hang down, never raised to the shoulder while holding the weapon)."""
    return [(n, [replace(x, elbow_down=True) for x in poses], fps, loop) for n, poses, fps, loop in _role_poses(p, role)]


def _role_poses(p, role):
    clips = m.soldier_poses(p)
    H = p.H
    if p.held:  # the tool is put away while the weapon is in the hands
        clips = [(n, [S(x, show_item=False) for x in poses], fps, loop) for n, poses, fps, loop in clips]
    if role == "mitrailleur-lourd":  # too heavy to carry raised: the machine gun stays low (and inside the cell)
        clips = [(n, [S(x, wmode="low") if x.wmode == "port" else x for x in poses], fps, loop) for n, poses, fps, loop in clips]
    if role == "grenadier":
        aim = dict((n, poses) for n, poses, *_ in clips)["aim"][0]
        clips.append(("attack_gl", [S(aim, flash=2, recoil=1.4, head=2, face="effort"), S(aim, recoil=0.8, face="effort"),
                                    S(aim, recoil=0.3), S(aim)], 9, False))
    if role in ("mitrailleur-lourd", "mortier"):
        if role == "mortier":  # the tube rides on the back while moving; it is only used set up on the ground
            keep = {"aim", "crouch_aim", "attack", "reload"}
            clips = [(n, [S(x, wmode="slung") if x.wmode in ("low", "port") else x for x in poses], fps, loop)
                     for n, poses, fps, loop in clips if n not in keep]
        stand = hs.idle(0, 6, 0)
        dep = [S(stand, wmode="low" if role == "mitrailleur-lourd" else "slung"),
               S(hs.crouch(0, 2, 0), wmode="low" if role == "mitrailleur-lourd" else "slung"),
               _kneel(wmode="deployed", deploy=0.35, lean=24),
               _kneel(wmode="deployed", deploy=0.75),
               _kneel(wmode="deployed", deploy=1.0)]
        clips.append(("deploy", dep, 7, False))
        clips.append(("pack", list(reversed(dep)), 7, False))
        clips.append(("idle_deployed", [_kneel(wmode="deployed", deploy=1.0), _kneel(wmode="deployed", deploy=1.0, dy=-0.6)], 3, True))
        if role == "mitrailleur-lourd":
            fire = [_kneel(wmode="deployed", deploy=1.0, flash=1, recoil=1, face="angry"), _kneel(wmode="deployed", deploy=1.0, recoil=0.4, face="angry"),
                    _kneel(wmode="deployed", deploy=1.0, flash=1, recoil=1, face="angry"), _kneel(wmode="deployed", deploy=1.0, recoil=0.2, face="angry")]
            clips.append(("attack_deployed", fire, 14, True))
        else:
            # load a round over the muzzle, let it slide, the round fires: hand up, release, flash, hands back
            hand = [(0.32 * H, 0.42 * H), (0.36 * H, 0.62 * H), (0.38 * H, 0.66 * H), (0.30 * H, 0.46 * H), (0.22 * H, 0.36 * H), (0.22 * H, 0.36 * H)]
            mag = [1, 0.55, 0.2, 0, 0, 0]
            flash = [0, 0, 0, 0, 1, 0]
            face = ["focus", "focus", "focus", "afraid", "effort", "focus"]
            clips.append(("attack_deployed", [_kneel(wmode="deployed", deploy=1.0, near_local=hand[i], mag=mag[i], flash=flash[i], face=face[i],
                                                     head=-2 if i < 3 else -10) for i in range(6)], 8, False))
    if role == "ingenieur":
        work = []
        bend = hs.gather(2, 4, 0)  # bent over the work, like gathering
        for i in range(6):
            s = math.sin(2 * math.pi * i / 6)
            work.append(S(bend, wmode="slung", near_sh=bend.near_sh + 14 * s, near_el=bend.near_el + 18 * max(0, s),
                          item_angle=70 + 60 * s, head=bend.head + 4, face="effort" if s > 0.5 else "focus"))
        clips.append(("repair", work, 9, True))
    if role == "operateur-drone":
        hold = []
        for i in range(6):
            b = math.sin(2 * math.pi * i / 6) * 0.01 * H
            hold.append(S(hs.idle(i, 6, 2 * math.pi * i / 6), wmode="slung", near_local=(0.3 * H, 0.22 * H + b), far_local=(0.25 * H, 0.2 * H + b),
                          item_angle=155, head=16, face="focus", tool_glow=0.6, elbow_down=True))
        clips.append(("drone_control", hold, 6, True))
        up = [0.0, 0.3, 0.8, 1.0, 1.0]
        clips.append(("drone_launch", [S(hs.idle(0, 6, 0), wmode="slung", show_item=False, near_local=(0.2 * H + 0.08 * H * u, 0.42 * H + 0.5 * H * u),
                                         far_sh=-4, far_el=14, head=-8 - 10 * u, face="focus", elbow_down=True) for u in up], 8, False))
    if role == "parachutiste":
        hang = lambda s, **kw: Pose(**{**dict(lean=2 + 2 * s, head=-6, near_local=(0.17 * H, 0.74 * H + 0.02 * H * s), far_local=(-0.04 * H, 0.72 * H - 0.02 * H * s),
                                              near_hip=8 + 4 * s, far_hip=2 - 4 * s, near_knee=18, far_knee=22, near_foot=70, far_foot=74,
                                              air=0.06 * H, wmode="slung", face="focus", elbow_down=True), **kw})
        clips.append(("parachute", [hang(math.sin(2 * math.pi * i / 4)) for i in range(4)], 5, True))
        land = [hang(0, near_hip=30, far_hip=24, near_knee=40, far_knee=40, face="effort"),
                hang(0, air=0, near_hip=50, far_hip=44, near_knee=90, far_knee=86, near_foot=88, far_foot=90, lean=12, face="effort"),
                S(hs.crouch(0, 2, 0), wmode="slung", near_local=(0.1 * H, 0.7 * H), far_local=(0.04 * H, 0.66 * H)),
                S(hs.crouch(1, 2, math.pi), wmode="slung"),
                S(hs.idle(0, 6, 0), wmode="slung")]
        clips.append(("parachute_land", land, 8, False))
        arch = lambda s: Pose(rot=80, rot_dx=-0.48 * H, dy=-0.4 * H, lean=0, head=-24, near_sh=-120 + 8 * s, near_el=40, far_sh=-112 - 8 * s, far_el=46,
                              near_hip=-14, far_hip=-22, near_knee=70, far_knee=64, wmode="slung", face="effort", grounded=False)
        clips.append(("freefall", [arch(math.sin(math.pi * i)) for i in range(2)], 4, True))
    return clips


def _mini_drone(at, k, spin):
    """A small quadcopter seen from the side, carried in the hand and launched upward."""
    x, y = at
    s = rect(x - 7 * k, y - 2 * k, 14 * k, 4 * k, "#2f3336", OUTLINE, 1.0, r=1.4)
    for dx in (-8 * k, 8 * k):
        s += line((x + dx, y - 2 * k), (x + dx, y - 4.5 * k), OUTLINE, 1.2)
        w = 6 * k * abs(math.cos(spin + dx))
        s += line((x + dx - w, y - 5 * k), (x + dx + w, y - 5 * k), "#7f8a90", 1.4)
    return s + rect(x - 1.5 * k, y + 1.5 * k, 3 * k, 2 * k, "#1b1e21", None, 0)


def draw_role(p, role, name, poses):
    """Draw frames; the drone launch adds the small drone; the paratrooper gets a « risers » socket above the hands."""
    out = []
    k = p.H / 112.0
    for i, pose in enumerate(poses):
        svg = hs.draw(p, pose)
        log = hs.SOCKETS[-1]
        if name == "drone_launch":
            h = log["hand"]
            lift = [0, 0, 0, 0.35, 0.8][i] * 0.45 * p.H
            svg += _mini_drone((h["x"] + 2 * k, h["y"] - 6 * k - lift), k, i * 1.3)
        if role == "parachutiste" and name in ("parachute", "parachute_land"):
            a, b = log["hand"], log["hand_far"]
            if name == "parachute" or i == 0:
                log["risers"] = {"x": round((a["x"] + b["x"]) / 2, 1), "y": round(min(a["y"], b["y"]) - 4 * k, 1), "angle": -90.0}
        out.append(svg)
    return out


# --------------------------------------------------------------------------- parachute canopy (separate asset)

CANOPY_W, CANOPY_H = 288, 224
CONFLUENCE = (CANOPY_W / 2, CANOPY_H - 8)  # where the risers meet: the asset's pivot, attached to the « risers » socket


def canopy_frame(state, t, fabric="#6b7350", key=False):
    """Square parachute seen from the side. state: bag | streamer | half | open | collapse; t: 0..1 inside the state."""
    cx, cy = CONFLUENCE
    fab = "#ff0000" if key else fabric
    lines_c = "#ff0000" if key else "#d8d4c4"
    out = ""
    if state == "bag":
        return group(rect(-8, -10, 16, 12, fab, OUTLINE, 1.4, r=2), cx, cy - 14)
    if state == "streamer":
        top = cy - 60 - 70 * t
        out += polyline([(cx, cy - 6), (cx + 6, (cy + top) / 2), (cx - 4, top)], lines_c, 1.2)
        out += blob([(cx - 10, top + 8), (cx - 4, top - 18), (cx + 6, top - 20), (cx + 10, top + 6)], fab, OUTLINE, 1.4, tension=0.4)
        return out
    open_ = {"half": 0.45 + 0.4 * t, "open": 1.0, "collapse": max(0.1, 1.0 - t)}[state]
    sway = math.sin(t * 2 * math.pi) * 6 if state == "open" else 0
    w = 104 * open_ + 24
    top = cy - 150 - 20 * open_ + (60 * t if state == "collapse" else 0)
    tilt = (-30 * t) if state == "collapse" else sway
    l, r = (cx - w + tilt, top + 26), (cx + w + tilt, top + 26)
    for u in (0.08, 0.3, 0.5, 0.7, 0.92):
        px = l[0] + (r[0] - l[0]) * u
        out += line((cx, cy - 4), (px, top + 30 - 8 * math.sin(u * math.pi)), lines_c, 0.9)
    cells = 7
    pts = [l]
    for i in range(cells + 1):
        u = i / cells
        pts.append((l[0] + (r[0] - l[0]) * u, top - 22 * math.sin(u * math.pi) * open_))
    pts.append(r)
    pts.append((r[0] - 6, top + 34))
    for i in range(cells, -1, -1):
        u = i / cells
        pts.append((l[0] + (r[0] - l[0]) * u, top + 34 - 10 * math.sin(u * math.pi) - (6 if i % 2 else 0)))
    pts.append((l[0] + 6, top + 34))
    out += blob(pts, fab, OUTLINE, 1.6, tension=0.18)
    if not key:
        for i in range(1, cells):
            u = i / cells
            x = l[0] + (r[0] - l[0]) * u
            out += line((x, top - 22 * math.sin(u * math.pi) * open_ + 3), (x, top + 30 - 10 * math.sin(u * math.pi)), shade(fabric, -0.22), 1.1)
        out += polyline([(l[0] + 8, top + 6), (cx + tilt, top - 20 * open_), (r[0] - 8, top + 6)], shade(fabric, 0.18), 1.4, extra=' opacity="0.7"')
    out += group(rect(-5, -4, 10, 6, "#2a2c2e" if not key else "#2a2c2e", OUTLINE, 1.0, r=1), cx, cy - 4)
    return out


def canopy_clips(fabric, key=False):
    seq = [("deploy", [("bag", 0), ("streamer", 0.2), ("streamer", 1.0), ("half", 0), ("half", 1.0)], 10, False),
           ("open", [("open", i / 4) for i in range(4)], 5, True),
           ("collapse", [("collapse", i / 4) for i in range(5)], 8, False)]
    return [(name, [f'<g>{canopy_frame(st, t, fabric, key)}</g>' for st, t in frames], fps, loop) for name, frames, fps, loop in seq]


# --------------------------------------------------------------------------- build

def build(cid="infantry", only=None):
    clean_dir(cid)
    col = Collection(cid, "Infanterie — rôles complémentaires", "iron-defiance / broken-front",
                     "Même direction artistique que « Forces armées » : militaire moderne semi-réaliste, camouflages par faction, "
                     "armes fictives génériques, aucun insigne ni matériel réel reproduit.",
                     "Vue de profil (side-scroller), regard vers la droite. Complète la collection « military » sans la régénérer.")
    jobs = [(fid, role) for fid in m.FACTIONS for role, _, _ in m.ROLES_INFANTRY]
    if only:
        jobs = [j for j in jobs if only(j)]
    families = {s: fam for s, _, fam in m.ROLES_INFANTRY}
    for fid, role in jobs:
        p, defs, key_defs = m.soldier(fid, role, None)
        slug = f"{fid}-{role}"
        # The heavy machine gun on its tripod reaches 1.6 m in front of the gunner: a wider cell, extra room on the right.
        cw = hs.CELL_W + (72 if role == "mitrailleur-lourd" else 0)
        sheet = AnimatedSheet(slug, p.name, cw, hs.CELL_H, (hs.ROOT_X / cw, hs.GROUND / hs.CELL_H), columns=8 if cw == hs.CELL_W else 6, defs=defs)
        hs.SOCKETS.clear()
        poses = role_poses(p, role)
        clips = [(name, draw_role(p, role, name, pp), fps, loop) for name, pp, fps, loop in poses]
        sheet.sockets = hs.sheet_sockets(clips, list(hs.SOCKETS))
        for name, frames, fps, loop in clips:
            sheet.add(name, frames, fps, loop)
        kp = hs.keyed_person(p, military=True)
        hs.SOCKETS.clear()
        sheet.key_frames = [fr for name, pp, _, _ in role_poses(kp, role) for fr in draw_role(kp, role, name, pp)]
        sheet.key_defs = key_defs
        sheet.materials = hs.material_slots(p, military=True)
        d = hs.dims(p)
        collider = {"shape": "capsule", "units": "px", "offsetX": 0, "offsetY": round(-p.H / 2, 1), "width": round(d["depth"] * 1.15, 1),
                    "height": round(p.H * 0.96, 1), "crouchHeight": round(p.H * 0.66, 1), "note": "relatif au pivot (pieds)"}
        recipe = {"rig": "humanoid_side", "faction": fid, "role": role, "environment": "signature",
                  "weapon": p.weapon, "weaponLabel": mg.WEAPONS[p.weapon][0], "held": p.held, "person": asdict(p)}
        if role == "parachutiste":
            recipe["canopy"] = {"asset": f"free-wlo2d-{cid}-parachute", "socket": "risers", "note": "Sprite Socket 2D : la voile suit le socket « risers »"}
        col.write_animated(sheet, category="Characters", kind="actor", perspective="side", family=families[role],
                           tags=("militaire", fid, role, "signature", "iron-defiance", "broken-front", "war-military-collection"),
                           faction=m.FACTIONS[fid]["name"], variant="signature", recipe=recipe, collider=collider, scale_m=p.height_m)
    if not only or only(("*", "parachute")):
        fabric = "#6b7350"
        sheet = AnimatedSheet("parachute", "Voile de parachute (carrée)", CANOPY_W, CANOPY_H, (CONFLUENCE[0] / CANOPY_W, CONFLUENCE[1] / CANOPY_H), columns=5)
        for name, frames, fps, loop in canopy_clips(fabric):
            sheet.add(name, frames, fps, loop)
        sheet.key_frames = [fr for _, frames, _, _ in canopy_clips(fabric, key=True) for fr in frames]
        sheet.materials = [{"id": "fabric", "label": "Toile de la voile", "default": fabric}]
        sheet.sockets = {"confluence": {"clips": {c.name: [{"x": CONFLUENCE[0], "y": CONFLUENCE[1], "angle": -90.0}] * len(c.frames) for c in sheet.clips}}}
        col.write_animated(sheet, category="Props", kind="prop", perspective="side", family="Troupes aéroportées",
                           tags=("militaire", "parachute", "war-military-collection"), variant="carree",
                           recipe={"generator": "infantry.canopy_frame", "attach": "socket « risers » du parachutiste, pivot au point de confluence",
                                   "realSpanMeters": 8.5},
                           collider=None, scale_m=None)
    return col.finish()


if __name__ == "__main__":
    flt = None
    if len(sys.argv) > 1:
        want = sys.argv[1]
        flt = lambda j: want in f"{j[0]}-{j[1]}"
    info = build(only=flt)
    print(info["id"], info["assetCount"])
