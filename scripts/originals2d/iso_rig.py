"""WAR MILITARY COLLECTION, MIL.06 — isometric (2.5D) humanoid rig, 8 directions.

The side-view rig (humanoid_side.py) already holds every pose of the soldiers: hip, knee, shoulder and elbow
angles, IK targets and the weapon held (military_gear.weapon_in_hands). This module reads the same poses,
computes the joints in the side plane, lifts them into 3D (forward, up, and a lateral offset for the near and
far limbs), turns them to one of 8 facings and projects them in 2:1 isometric. Limbs are capsules sorted back to
front. Nothing of the side-view drawing changes.
"""
from __future__ import annotations

import math
from dataclasses import replace

import humanoid_side as hs
import military_gear as mg
from core import OUTLINE, circle, f, shade

# 2:1 isometric, horizontal axes scaled so a world unit stays a unit on screen along X and Y.
KX, KY = 0.8944, 0.4472
DIRS = ["e", "se", "s", "sw", "w", "nw", "n", "ne"]  # screen directions of the facing


def project(p):
    x, y, z = p
    return ((x - y) * KX, (x + y) * KY - z)


def depth(p):
    x, y, z = p
    return x + y + z * 0.01


def facing_angle(name):
    """World yaw (radians) whose forward vector points to the named screen direction."""
    sx, sy = {"e": (1, 0), "se": (1, 1), "s": (0, 1), "sw": (-1, 1), "w": (-1, 0), "nw": (-1, -1), "n": (0, -1), "ne": (1, -1)}[name]
    # screen (sx, sy) from world (x, y): sx = (x - y) KX, sy = (x + y) KY  →  solve for a world direction
    x = sx / (2 * KX) + sy / (2 * KY)
    y = -sx / (2 * KX) + sy / (2 * KY)
    return math.atan2(y, x)


def joints2d(p, pose):
    """Side-plane joints (x forward, y down) of the side rig for this pose, and the weapon held (stock → muzzle)."""
    d = hs.dims(p)
    hip = hs.solve_root(p, pose, d)
    T = d["torso"]
    if pose.near_local:
        pose = replace(pose, near_target=(hip[0] + pose.near_local[0], hip[1] - pose.near_local[1]))
    if pose.far_local:
        pose = replace(pose, far_target=(hip[0] + pose.far_local[0], hip[1] - pose.far_local[1]))
    weapon = None
    mg.LAST.clear()
    if p.weapon and pose.wmode not in ("none", "slung", "drop"):
        if pose.wmode == "deployed":
            _, grip, support = mg.deployed_weapon(p, pose, d, hip)
        else:
            _, grip, support = mg.weapon_in_hands(p, pose, d, hip, hs.to_world)
        pose = replace(pose, near_target=grip, far_target=support if support else pose.far_target)
        if mg.LAST.get("muzzle") and grip is not None:
            (mx, my), ang = mg.LAST["muzzle"]
            k = p.H / 112.0
            back = mg.WEAPONS[p.weapon][1] * k * (0.42 if p.weapon not in ("pistol",) else 0.2)
            a = math.radians(ang)
            L = math.hypot(mx - grip[0], my - grip[1]) + back
            weapon = ((mx - L * math.cos(a), my - L * math.sin(a)), (mx, my))
    sh = hs.to_world(hip, pose.lean, -0.02 * d["depth"], 0.9 * T)
    neck = hs.to_world(hip, pose.lean, 0.06 * d["depth"], 1.0 * T)
    head = hs.to_world(hip, pose.lean + pose.head * 0.3, 0.1 * d["depth"], 1.0 * T + d["neck"] + d["hh"] * 0.42)

    def arm(sh_a, el_a, target):
        if target is not None:
            e1, w1 = hs.ik2(sh, target, d["ua"], d["fa"], bend=1)
            e2, w2 = hs.ik2(sh, target, d["ua"], d["fa"], bend=-1)
            return (e2, w2) if e2[1] > e1[1] else (e1, w1)
        e = hs.polar(sh, d["ua"], sh_a)
        return e, hs.polar(e, d["fa"], sh_a + el_a)

    out = {"hip": hip, "sh": sh, "neck": neck, "head": head, "d": d, "weapon": weapon, "pose": pose}
    for side, th, kn, fa in (("near", pose.near_hip, pose.near_knee, pose.near_foot), ("far", pose.far_hip, pose.far_knee, pose.far_foot)):
        knee, ankle, shin_a, foot_a = hs.leg_points(hip, th, kn, d, fa)
        out[side + "_knee"], out[side + "_ankle"] = knee, ankle
        out[side + "_toe"] = hs.polar(ankle, d["H"] * 0.08, foot_a if foot_a is not None else 90)
    out["near_elbow"], out["near_wrist"] = arm(pose.near_sh, pose.near_el, pose.near_target)
    out["far_elbow"], out["far_wrist"] = arm(pose.far_sh, pose.far_el, pose.far_target)
    return out


def lift(pt, lateral, origin=(hs.ROOT_X, hs.GROUND)):
    """Side-plane point (x forward, y down) + lateral offset → body space (forward, left, up)."""
    return (pt[0] - origin[0], lateral, origin[1] - pt[1])


def turn(p3, yaw, rot_deg=0.0, pivot_x=0.0, dx=0.0):
    """Body space → world: optional roll about the lateral axis at the ground under the hip (death, freefall: the side
    rig's `rot`) followed by its forward shift `rot_dx`, exactly as the side rig draws it, then yaw."""
    fwd, lat, up = p3
    if rot_deg:
        a = math.radians(rot_deg)
        fx, uz = fwd - pivot_x, up
        fwd, up = pivot_x + fx * math.cos(a) + uz * math.sin(a) + dx, -fx * math.sin(a) + uz * math.cos(a)
    c, s = math.cos(yaw), math.sin(yaw)
    return (fwd * c - lat * s, fwd * s + lat * c, up)


def capsule(a, b, r, fill, ow=0.8):
    """Projected capsule: a dark wide stroke for the outline, then the fill, round caps."""
    pa, pb = project(a), project(b)
    seg = f'M{f(pa[0])} {f(pa[1])} L{f(pb[0])} {f(pb[1])}'
    return (f'<path d="{seg}" stroke="{OUTLINE}" stroke-width="{f(2 * r + 2 * ow)}" stroke-linecap="round" fill="none"/>'
            f'<path d="{seg}" stroke="{fill}" stroke-width="{f(2 * r)}" stroke-linecap="round" fill="none"/>')


def ball(c, r, fill, ow=0.8):
    pc = project(c)
    return circle(pc, r, fill, OUTLINE, ow)


def colors_of(p, key=False):
    """Flat colours per region (camouflage patterns are too fine at this scale: the base colour of the pattern)."""
    if key:
        return dict(uniform="#ff0000", pants="#ff0000", gear="#00ff00", band="#0000ff", skin=p.skin_rgb if hasattr(p, "skin_rgb") else hs.SKIN.get(p.skin, p.skin),
                    boots="#222222", helmet="#ff0000", weapon="#2b2d31", item="#2b2d31")
    cam = p.gear.get("camo_default", "#6b6a4a")
    solid = lambda c, fb: c if isinstance(c, str) and c.startswith("#") else fb
    top = solid((p.top or {}).get("color"), cam)
    hw = (p.headwear or {}).get("color") if p.headwear else None
    return dict(uniform=top, pants=solid((p.bottom or {}).get("color"), shade(cam, -0.05)),
                gear=solid(p.gear.get("plate") or p.gear.get("chestrig"), shade(cam, -0.15)), band=solid(p.gear.get("armband"), "#c03a2a"),
                skin=hs.SKIN.get(p.skin, p.skin), boots=p.shoes, helmet=solid(hw, shade(cam, -0.1)), weapon="#2b2d31", item="#3a3d40")


def draw_iso(p, pose, facing, key=False, scale=1.0, ox=0.0, oy=0.0):
    """One isometric frame of the person in `pose`, facing one of DIRS. Returns (svg, sockets)."""
    J = joints2d(p, pose)
    d, pose = J["d"], J["pose"]
    yaw = facing_angle(facing)
    C = colors_of(p, key)
    w = d["depth"] * 0.5  # lateral offsets stay in side-rig px (P scales them)
    rot = pose.rot
    sc = scale
    P = lambda pt, lat=0.0: tuple(v * sc for v in turn(lift(pt, lat), yaw, rot, J["hip"][0] - hs.ROOT_X, pose.rot_dx))
    d = {k: (v * sc if isinstance(v, (int, float)) else v) for k, v in d.items()}
    w0 = w
    parts = []  # (depth, svg)

    def add(svg, *pts):
        parts.append((sum(depth(q) for q in pts) / len(pts), svg))
    s = 1.0
    for side, lat in (("far", -w * 0.55), ("near", w * 0.55)):
        hipp, knee, ankle, toe = P(J["hip"], lat * 0.8), P(J[side + "_knee"], lat), P(J[side + "_ankle"], lat), P(J[side + "_toe"], lat)
        add(capsule(hipp, knee, d["thigh_w"] * 0.42 * s, C["pants"]), hipp, knee)
        add(capsule(knee, ankle, d["shin_w"] * 0.42 * s, C["pants"]), knee, ankle)
        add(capsule(ankle, toe, d["shin_w"] * 0.36, C["boots"]), ankle, toe)
    hipc, shc, neck = P(J["hip"]), P(J["sh"]), P(J["neck"])
    w = w0 * sc  # from here w is a radius on screen
    add(capsule(hipc, shc, w * 0.95, C["uniform"]), hipc, shc)
    chest = P(hs.lerp2(J["hip"], J["sh"], 0.62), 0)
    add(capsule(P(hs.lerp2(J["hip"], J["sh"], 0.35)), P(hs.lerp2(J["hip"], J["sh"], 0.85)), w * 0.98, C["gear"]), chest, shc)
    if "backpack" in p.accessories:
        back = P(hs.to_world(J["hip"], pose.lean, -J["d"]["depth"] * 0.62, J["d"]["torso"] * 0.62))
        add(ball(back, w * 0.85, shade(C["gear"], -0.1)), back)
    head = P(J["head"])
    add(capsule(neck, head, d["ua_w"] * 0.42, C["skin"]), neck, head)
    hr = d["hh"] * 0.5
    helmet = (p.headwear or {}).get("type", "")
    hp = project(head)
    hsvg = circle(hp, hr, C["skin"], OUTLINE, 0.8)
    fx, fy = project(turn((1, 0, 0), yaw))  # facing on screen
    away = fy < -0.05  # seen from behind: the helmet / hair covers the head
    if helmet:
        drop = 0.55 if away else 0.05
        hsvg += (f'<path d="M{f(hp[0] - hr * 1.08)} {f(hp[1] + hr * drop)} A{f(hr * 1.08)} {f(hr * 1.06)} 0 0 1 {f(hp[0] + hr * 1.08)} {f(hp[1] + hr * drop)} Z" '
                 f'fill="{C["helmet"]}" stroke="{OUTLINE}" stroke-width="0.8"/>')
    elif away:
        hsvg += circle((hp[0], hp[1] - hr * 0.1), hr * 0.92, "#3a2c22", None)
    if not away and not key:  # eyes toward the facing
        ex = fx / (math.hypot(fx, fy) or 1) * hr * 0.45
        for k_ in ((-1, 1) if abs(fx) < 0.6 else (0,)):
            hsvg += circle((hp[0] + ex + k_ * hr * 0.32, hp[1] + hr * 0.28), max(0.5, hr * 0.12), "#1a1614", None)
    add(hsvg, head)
    for side, lat in (("far", -w0 * 0.95), ("near", w0 * 0.95)):
        shp, el, wr = P(J["sh"], lat), P(J[side + "_elbow"], lat * 0.9), P(J[side + "_wrist"], lat * 0.7)
        add(capsule(shp, el, d["ua_w"] * 0.4, C["uniform"]), shp, el)
        if side == "near":
            add(capsule(shp, P(hs.lerp2(J["sh"], J[side + "_elbow"], 0.3), lat), d["ua_w"] * 0.42, C["band"]), shp)
        add(capsule(el, wr, d["fa_w"] * 0.4, C["uniform"]), el, wr)
        add(ball(wr, d["hand"] * 0.5, C["skin"]), wr)
    sockets = {}
    if J["weapon"]:
        a, b = P(J["weapon"][0], w0 * 0.3), P(J["weapon"][1], w0 * 0.3)
        add(capsule(a, b, (1.6 + 0.6 * (p.weapon in ("hmg", "lmg", "launcher_at", "launcher_aa", "mortar"))) * sc, C["weapon"], 0.9), a, b)
        sockets["muzzle"] = b
        if pose.wmode == "deployed":  # tripod (machine gun) or bipod and baseplate (mortar) down to the ground
            heavy = p.weapon == "hmg"
            g2 = hs.lerp2(J["weapon"][0], J["weapon"][1], 0.55 if heavy else 0.5)
            ground_y = hs.GROUND
            gp = P(g2, w0 * 0.3)
            for fwd, lat in (((18, 0), (-12, 14), (-12, -14)) if heavy else ((14, 8), (14, -8))):
                foot = P((g2[0] + fwd * (p.H / 112), ground_y), w0 * 0.3 + lat * (p.H / 112))
                add(capsule(gp, foot, 0.9 * sc * 2, "#3a3d36", 0.7), gp, foot)
            if not heavy:
                base = P((J["weapon"][0][0], ground_y), w0 * 0.3)
                add(ball(base, 4.5 * sc * 2, "#3b3e33"), base)
        if pose.flash:
            pb, pa = project(b), project(a)
            dx, dy = pb[0] - pa[0], pb[1] - pa[1]
            n = math.hypot(dx, dy) or 1
            tip = (pb[0] + dx / n * 6 * sc, pb[1] + dy / n * 6 * sc)
            parts.append((depth(b) + 0.5, circle(tip, 3.2 * sc, "#ffd75a", None) + circle(tip, 1.6 * sc, "#fff6d0", None)))
    elif p.weapon and pose.wmode == "slung":
        D0 = J["d"]
        a, b = P(hs.to_world(J["hip"], pose.lean, -D0["depth"] * 0.7, D0["torso"] * 0.2), -w0 * 0.2), P(hs.to_world(J["hip"], pose.lean, -D0["depth"] * 0.6, D0["torso"] * 1.15), -w0 * 0.2)
        add(capsule(a, b, 1.5 * sc, C["weapon"], 0.9), a, b)
    parts.sort(key=lambda t: t[0])
    body = "".join(svg for _, svg in parts)
    sockets.update({"head": head, "hand": P(J["near_wrist"], w0 * 0.7), "hand_far": P(J["far_wrist"], -w0 * 0.7), "body": chest})
    # direction of each socket on screen (degrees, 0 = screen right, y down): weapon axis for the muzzle, forearm for
    # the hands, neck → head and hip → shoulders, so an attachment that follows the socket's rotation faces the art
    axes = {"head": (neck, head), "hand": (P(J["near_elbow"], w0 * 0.9), P(J["near_wrist"], w0 * 0.7)),
            "hand_far": (P(J["far_elbow"], -w0 * 0.9), P(J["far_wrist"], -w0 * 0.7)), "body": (hipc, shc)}
    if J["weapon"]:
        axes["muzzle"] = (a, b)
    proj = {}
    for k, v in sockets.items():
        x, y = project(v)
        q0, q1 = axes.get(k, (None, None))
        ang = 0.0
        if q0 is not None:
            (ax, ay), (bx, by) = project(q0), project(q1)
            if math.hypot(bx - ax, by - ay) > 1e-6:
                ang = math.degrees(math.atan2(by - ay, bx - ax))
        proj[k] = (x, y, ang)
    return body, proj
