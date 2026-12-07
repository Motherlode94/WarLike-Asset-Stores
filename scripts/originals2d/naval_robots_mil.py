"""WAR MILITARY COLLECTION, lot 5 — naval forces and ground robots seen from above (nose / bow toward +x).

Drawn in the vehicles_td.py style (not modified). Gun turrets, robot weapon stations and manipulator arms are
separate parts; ships long enough are drawn at a smaller scale stated in their sheet (see naval_td.py).
"""
from __future__ import annotations

import math

import vehicles_td as V
from core import OUTLINE, blob, circle, group, line, poly, polyline, rect, shade
from vehicles_td import PPM, rr, damage_layer, tracks, wheels

GLASS = "#4a6a84"


def _wake(L, W, frame, strength=1.0):
    s = ""
    for k in range(3):
        t = ((frame / 4) + k / 3) % 1
        x = -L / 2 - t * L * 0.3
        s += polyline([(x - 4, -W * (0.5 + t * 0.6 * strength)), (x + 6, -W * 0.3), (x + 6, W * 0.3), (x - 4, W * (0.5 + t * 0.6 * strength))], "#ffffff", 2.0,
                      extra=f' opacity="{0.7 * (1 - t):.2f}"')
    s += polyline([(L * 0.52, -W * 0.08), (L * 0.42, -W * 0.6)], "#ffffff", 1.6, extra=' opacity="0.7"') + polyline([(L * 0.52, W * 0.08), (L * 0.42, W * 0.6)], "#ffffff", 1.6, extra=' opacity="0.7"')
    return s


def ship(spec, paint, frame, moving, dmg, seed):
    """Ships: zodiac, fast attack craft (vedette), landing ship (bow ramp, vehicle deck), corvette, destroyer, cruiser
    (superstructure, missile cells, masts, helideck), aircraft carrier (angled deck, island, parked aircraft),
    surface drone (USV) and underwater drone (UUV)."""
    L, W = spec["L"] * PPM, spec["W"] * PPM
    st = spec.get("style")
    s = _wake(L, W, frame, 0.6 if st in ("carrier", "landing") else 1.0) if moving and st != "uuv" else ""
    if st == "zodiac":
        s += blob([(L * 0.5, 0), (L * 0.36, -W * 0.5), (-L * 0.5, -W * 0.48), (-L * 0.5, W * 0.48), (L * 0.36, W * 0.5)], "#2c2e30", OUTLINE, 1.6, tension=0.4)  # tubes
        s += blob([(L * 0.4, 0), (L * 0.3, -W * 0.3), (-L * 0.44, -W * 0.3), (-L * 0.44, W * 0.3), (L * 0.3, W * 0.3)], paint.body, OUTLINE, 1.1, tension=0.4)
        s += rr(L * 0.05, 0, L * 0.12, W * 0.3, 1.5, paint.second, OUTLINE, 1.0)  # console
        s += rr(-L * 0.52, 0, L * 0.1, W * 0.22, 2, "#2a2c30", OUTLINE, 1.1)  # outboard
        return s + damage_layer(seed, L * 0.7, W * 0.6, dmg)
    if st == "uuv":  # torpedo-shaped, cruciform fins, bubbles when moving
        if moving:
            for k in range(4):
                t = ((frame / 4) + k / 4) % 1
                s += circle((-L / 2 - 4 - t * 24, (k % 2 - 0.5) * W * 0.4 * t), 1.2 + t * 2, "#e8f6fa", None, extra=f' opacity="{0.8 * (1 - t):.2f}"')
        s += rr(0, 0, L, W * 0.8, W * 0.4, paint.body)
        s += rr(L * 0.38, 0, L * 0.14, W * 0.5, W * 0.25, paint.mark, OUTLINE, 1.0)
        s += poly([(-L * 0.36, 0), (-L * 0.48, -W * 0.8), (-L * 0.5, -W * 0.8), (-L * 0.46, 0), (-L * 0.5, W * 0.8), (-L * 0.48, W * 0.8)], paint.second, OUTLINE, 1.0)
        return s + damage_layer(seed, L * 0.6, W * 0.6, dmg)
    if st == "carrier":
        deck = [(L * 0.5, -W * 0.3), (L * 0.46, -W * 0.5), (-L * 0.5, -W * 0.5), (-L * 0.5, W * 0.36), (-L * 0.1, W * 0.5), (L * 0.3, W * 0.42), (L * 0.5, W * 0.2)]
        s += poly(deck, paint.body, OUTLINE, 1.6)
        s += poly([(x * 0.98, y * 0.94) for x, y in deck], shade(paint.body, 0.08), None)
        s += line((-L * 0.48, -W * 0.06), (L * 0.1, W * 0.4), "#f2f2f2", 1.2, extra=' stroke-dasharray="8 6"')  # angled landing line
        for k in (-0.2, 0.0):
            s += line((L * 0.1, W * k), (L * 0.48, W * k), "#c8ccd0", 1.0)  # catapults
        s += rr(-L * 0.06, -W * 0.42, L * 0.12, W * 0.12, 2, paint.second, OUTLINE, 1.3)  # island
        s += rr(-L * 0.06, -W * 0.42, L * 0.04, W * 0.08, 1, "#d8dde2", OUTLINE, 0.9)
        k = L / 330 * 15 / 12  # parked aircraft about 15 m long at the sheet's scale
        for i in range(7):
            x, y = L * (0.34 - i * 0.065), -W * 0.27
            s += group(poly([(6, 0), (-4, -6), (-6, -6), (-3, 0), (-6, 6), (-4, 6)], "#565e66", OUTLINE, 0.8), x, y, 200, sx=k, sy=k)
        for i in range(3):
            s += group(poly([(6, 0), (-4, -6), (-6, -6), (-3, 0), (-6, 6), (-4, 6)], "#565e66", OUTLINE, 0.8), -L * (0.3 + i * 0.06), W * 0.3, 20, sx=k, sy=k)
        s += rr(-L * 0.3, W * 0.2, L * 0.08, W * 0.06, 1, paint.mark, None)
        return s + damage_layer(seed, L * 0.8, W * 0.7, dmg)
    hull = [(L * 0.52, 0), (L * 0.28, -W / 2), (-L / 2, -W * 0.44), (-L / 2, W * 0.44), (L * 0.28, W / 2)]
    if st in ("landing",):
        hull = [(L * 0.5, -W * 0.36), (L * 0.36, -W / 2), (-L / 2, -W * 0.46), (-L / 2, W * 0.46), (L * 0.36, W / 2), (L * 0.5, W * 0.36)]
    s += blob(hull, paint.body, OUTLINE, 1.6, tension=0.12)
    s += blob([(x * 0.94, y * 0.82) for x, y in hull], shade(paint.body, 0.12), None, tension=0.12)
    if st == "vedette":
        s += rr(-L * 0.06, 0, L * 0.3, W * 0.56, 3, paint.second)
        s += rr(L * 0.06, 0, L * 0.05, W * 0.48, 1, GLASS, OUTLINE, 1.0)
        for side in (-1, 1):
            s += rr(-L * 0.32, side * W * 0.24, L * 0.16, W * 0.12, 1, "#3a3d36", OUTLINE, 0.9)  # missile boxes
    elif st == "landing":
        s += rr(L * 0.47, 0, L * 0.05, W * 0.66, 1, shade(paint.second, -0.1), OUTLINE, 1.2)  # bow ramp
        s += rr(L * 0.1, 0, L * 0.62, W * 0.7, 2, "#6a6c64", OUTLINE, 1.0)  # vehicle deck
        for i in range(3):
            for j in (-1, 1):
                s += rr(L * (0.3 - i * 0.16), j * W * 0.16, L * 0.12, W * 0.22, 1.5, "#5f6a3e", OUTLINE, 0.9)  # vehicles aboard
        s += rr(-L * 0.36, 0, L * 0.2, W * 0.66, 3, paint.second, OUTLINE, 1.2)  # bridge aft
        s += rr(-L * 0.36, 0, L * 0.05, W * 0.5, 1, GLASS, OUTLINE, 0.9)
    elif st in ("corvette", "destroyer", "cruiser"):
        n_vls = {"corvette": 2, "destroyer": 4, "cruiser": 8}[st]
        s += rr(-L * 0.02, 0, L * 0.3, W * 0.62, 3, paint.second, OUTLINE, 1.3)  # superstructure
        s += rr(L * 0.06, 0, L * 0.03, W * 0.5, 1, GLASS, OUTLINE, 0.9)
        s += rr(-L * 0.04, 0, L * 0.05, W * 0.36, 2, "#d8dde2", OUTLINE, 1.0)  # mast
        for i in range(n_vls):  # missile cells forward
            x = L * (0.22 + (i // 2) * 0.03)
            s += rr(x, (i % 2 - 0.5) * W * 0.26, L * 0.026, W * 0.22, 1, shade(paint.body, -0.2), OUTLINE, 0.8)
        if st != "corvette":
            s += rr(-L * 0.24, 0, L * 0.06, W * 0.4, 2, paint.second, OUTLINE, 1.1)  # funnel
        s += rr(-L * 0.4, 0, L * 0.16, W * 0.66, 1, shade(paint.body, -0.1), OUTLINE, 1.0)  # helideck
        s += circle((-L * 0.4, 0), W * 0.18, "none", "#f2f2f2", 1.1)
    elif st == "usv":  # surface drone: low hull, sensor mast, antennas, no cabin
        s += rr(-L * 0.02, 0, L * 0.12, W * 0.3, 2, paint.second, OUTLINE, 1.0)
        s += circle((L * 0.04, 0), W * 0.09, "#2a2c2e", OUTLINE, 0.9)
        for side in (-1, 1):
            s += line((-L * 0.06, side * W * 0.06), (-L * 0.2, side * W * 0.16), OUTLINE, 1.0)
    s += rr(-L * 0.3, W * 0.34, L * 0.08, W * 0.08, 1, paint.mark, None)
    return s + damage_layer(seed, L * 0.8, W * 0.7, dmg)


def naval_gun(spec, paint, frame, fire, dmg, seed):
    """Naval gun turret (stealthy faceted mount), barrel toward +x, recoil and flash on fire."""
    W = spec["W"] * PPM
    tr = spec.get("gun_size", 0.16) * W
    bl = tr * 2.6
    recoil = [0, 4, 2, 1][fire] if fire else 0
    s = rr(bl / 2 + tr * 0.5 - recoil, 0, bl, tr * 0.22, 1, shade(paint.body, -0.1))
    s += poly([(tr * 0.9, -tr * 0.5), (tr * 0.4, -tr * 0.9), (-tr * 0.9, -tr * 0.8), (-tr * 0.9, tr * 0.8), (tr * 0.4, tr * 0.9), (tr * 0.9, tr * 0.5)], paint.second, OUTLINE, 1.3)
    s += poly([(tr * 0.6, -tr * 0.36), (tr * 0.3, -tr * 0.6), (-tr * 0.6, -tr * 0.56), (-tr * 0.6, tr * 0.56), (tr * 0.3, tr * 0.6), (tr * 0.6, tr * 0.36)], shade(paint.second, 0.12), None)
    if fire:
        x0 = bl + tr * 0.5 - recoil + 2
        if fire == 1:
            s += blob([(x0, -2), (x0 + 8, -6), (x0 + 16, 0), (x0 + 8, 6), (x0, 2)], "#ffd75a", None) + circle((x0 + 4, 0), 3, "#fff6d0", None)
        s += circle((x0 + 3 + fire * 3, 0), 4 + fire * 2, "#bdb6aa", None, extra=f' opacity="{0.6 - fire * 0.12:.2f}"')
    return s + damage_layer(seed + "g", tr * 2, tr * 2, dmg)


# --------------------------------------------------------------------------- ground robots

def robot(spec, paint, frame, moving, dmg, seed):
    """Unmanned ground vehicles: wheeled (6×6), tracked, quadruped (4 legs walking), recon (small, camera mast),
    combat (tracked, weapon station part), EOD (tracked, manipulator arm part), logistics mule (cargo), medevac
    (stretcher)."""
    L, W = spec["L"] * PPM, spec["W"] * PPM
    st = spec.get("style", "tracked")
    s = ""
    if st == "quadruped":
        ph = frame * math.pi / 2 if moving else 0
        for i, (x, side) in enumerate([(L * 0.3, -1), (L * 0.3, 1), (-L * 0.3, -1), (-L * 0.3, 1)]):
            swing = math.sin(ph + (0 if i in (0, 3) else math.pi)) * L * 0.12
            hip, foot = (x, side * W * 0.26), (x + swing, side * W * 0.5)
            s += line(hip, foot, OUTLINE, W * 0.16) + line(hip, foot, paint.second, W * 0.1) + circle(foot, W * 0.07, "#2a2c2e", OUTLINE, 0.8)
        s += rr(0, 0, L * 0.8, W * 0.5, W * 0.2, paint.body)
        s += rr(L * 0.38, 0, L * 0.14, W * 0.3, 2, "#2a2c2e", OUTLINE, 1.0) + circle((L * 0.44, 0), W * 0.06, "#3a8ad0", None)  # sensor head
        s += rr(-L * 0.1, 0, L * 0.2, W * 0.12, 1, paint.mark, None)
        return s + damage_layer(seed, L * 0.7, W * 0.5, dmg)
    if st in ("wheeled", "logistics"):
        s += wheels([L * 0.32, 0, -L * 0.32], W, W * 0.28, W * 0.2, frame if moving else 0)
    else:
        s += tracks(L, W, W * 0.26, frame, moving=moving)
    s += rr(0, 0, L * 0.86, W * (0.64 if st not in ("wheeled", "logistics") else 0.72), 3, paint.body)
    s += rr(-L * 0.04, 0, L * 0.6, W * 0.4, 2, shade(paint.body, 0.12), None)
    if st == "logistics":
        s += rr(-L * 0.08, 0, L * 0.6, W * 0.56, 1, paint.second, OUTLINE, 1.1)
        for i in range(3):
            s += rr(-L * 0.28 + i * L * 0.2, 0, L * 0.16, W * 0.4, 1, "#4f5a3c", OUTLINE, 0.9)  # loads
    elif st == "medevac":
        s += rr(-L * 0.06, 0, L * 0.66, W * 0.34, 3, "#d8d4c4", OUTLINE, 1.1)  # stretcher
        s += rr(-L * 0.06, 0, L * 0.6, W * 0.04, 0, "#c8302a", None) + rr(-L * 0.06, 0, W * 0.04 * 2, W * 0.26, 0, "#c8302a", None)
    elif st == "recon":
        s += circle((L * 0.12, 0), W * 0.14, "#2a2c2e", OUTLINE, 1.0) + circle((L * 0.16, 0), W * 0.05, "#3a8ad0", None)  # camera mast
    s += circle((L * 0.42, -W * 0.18), W * 0.05, "#f4f0c8", OUTLINE, 0.7) + circle((L * 0.42, W * 0.18), W * 0.05, "#f4f0c8", OUTLINE, 0.7)
    s += line((-L * 0.36, W * 0.2), (-L * 0.52, W * 0.3), OUTLINE, 1.0)  # radio antenna
    s += rr(-L * 0.3, -W * 0.18, L * 0.12, W * 0.1, 1, paint.mark, None)
    return s + damage_layer(seed, L * 0.7, W * 0.6, dmg)


def robot_part(spec, paint, frame, fire, dmg, seed):
    """Robot parts: weapon station (combat) or manipulator arm (EOD: reaches forward and grips on « attack »)."""
    L, W = spec["L"] * PPM, spec["W"] * PPM
    kind = spec.get("robot_part")
    if kind == "arm":
        reach = [0.0, 0.5, 1.0, 0.4][fire] if fire else 0.0
        seg1, seg2 = L * (0.36 + 0.12 * reach), L * (0.26 + 0.14 * reach)
        a1, a2 = -10 + 20 * reach, 30 - 40 * reach
        p1 = (seg1 * math.cos(math.radians(a1)), seg1 * math.sin(math.radians(a1)))
        p2 = (p1[0] + seg2 * math.cos(math.radians(a1 + a2)), p1[1] + seg2 * math.sin(math.radians(a1 + a2)))
        s = line((0, 0), p1, OUTLINE, W * 0.16) + line((0, 0), p1, paint.second, W * 0.1)
        s += line(p1, p2, OUTLINE, W * 0.12) + line(p1, p2, paint.second, W * 0.07)
        g = W * (0.12 - 0.06 * reach)
        s += line(p2, (p2[0] + W * 0.1, p2[1] - g), OUTLINE, 2.2) + line(p2, (p2[0] + W * 0.1, p2[1] + g), OUTLINE, 2.2)  # gripper
        s += circle((0, 0), W * 0.12, paint.body, OUTLINE, 1.1) + circle(p1, W * 0.06, "#3a3c40", OUTLINE, 0.8) + circle(p2, W * 0.05, "#3a8ad0", OUTLINE, 0.8)
        return s
    # weapon station
    recoil = [0, 3, 2, 1][fire] if fire else 0
    s = rr(W * 0.36 - recoil, 0, W * 0.5, W * 0.07, 1, "#2b2d31")
    s += rr(0, 0, W * 0.34, W * 0.3, 2, paint.body) + rr(-W * 0.04, W * 0.12, W * 0.14, W * 0.08, 1, "#2a2c2e", OUTLINE, 0.8)
    if fire in (1, 3):
        x0 = W * 0.62 - recoil
        s += poly([(x0, -2), (x0 + 8, 0), (x0, 2)], "#ffd75a", None)
    return s + damage_layer(seed + "r", W * 0.4, W * 0.4, dmg)


DRAW = {"ship": ship, "robot": robot}
