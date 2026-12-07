"""WAR MILITARY COLLECTION — armour and land vehicles seen from above (lot 2).

New archetypes and turrets drawn in the same style as vehicles_td.py (bevelled shading, dark outlines,
32 px = 1 m, front = +x, three paint slots). The existing vehicles_td.py drawings are not changed: this
module adds to them, so the 47 vehicles already published keep their pixels.
"""
from __future__ import annotations

import math

import vehicles_td as V
from core import OUTLINE, blob, circle, group, line, poly, polyline, rect, shade
from vehicles_td import PPM, rr, damage_layer, tracks, wheels


def _hatches(xs, W, color, r=0.11):
    return "".join(circle((x, y * W), W * r, shade(color, -0.08), OUTLINE, 1.1) + circle((x, y * W), W * r * 0.5, shade(color, -0.3), None)
                   for x, y in xs)


def apc_tracked(spec, paint, frame, moving, dmg, seed):
    """Tracked troop carrier: flat box hull, roof hatches, rear ramp, no main turret (a small weapon station)."""
    L, W = spec["L"] * PPM, spec["W"] * PPM
    tw = W * 0.22
    s = tracks(L, W, tw, frame, moving=moving)
    s += rr(0, 0, L * 0.98, W - tw * 1.1, 3, paint.body)
    s += rr(-L * 0.04, 0, L * 0.82, W - tw * 1.9, 2, shade(paint.body, 0.12), None)
    s += poly([(L * 0.49, -W / 2 + tw), (L * 0.34, -W / 2 + tw * 1.2), (L * 0.34, W / 2 - tw * 1.2), (L * 0.49, W / 2 - tw)], shade(paint.body, -0.12), OUTLINE, 1.1)
    s += rr(-L * 0.47, 0, L * 0.05, W * 0.5, 1, shade(paint.second, -0.12), OUTLINE, 1.2)  # rear ramp
    s += _hatches([(-L * 0.18, -0.16), (-L * 0.18, 0.16), (-L * 0.34, -0.16), (-L * 0.34, 0.16), (L * 0.26, -0.2)], W, paint.body)
    for side in (-1, 1):
        s += rr(0, side * (W / 2 - tw * 0.55), L * 0.92, tw * 0.5, 2, paint.second, OUTLINE, 1.1)
        s += circle((L * 0.47, side * W * 0.28), 1.8, "#f4f0c8", OUTLINE, 0.8)
    s += rr(L * 0.12, W * 0.26, L * 0.08, W * 0.12, 1, paint.mark, OUTLINE, 0.9)
    return s + damage_layer(seed, L, W, dmg)


def engineer_tank(spec, paint, frame, moving, dmg, seed):
    """Combat engineering vehicle: tank hull with a dozer blade in front and fascine / tool racks."""
    L, W = spec["L"] * PPM, spec["W"] * PPM
    s = V.tank_hull(spec, paint, frame, moving, 0, seed)
    s += rr(L / 2 + 5, 0, 8, W * 1.02, 2, shade(paint.second, -0.05))  # blade
    s += rr(L / 2 + 3, 0, 3, W * 0.96, 1, shade(paint.second, -0.3), None)
    for side in (-1, 1):
        s += line((L * 0.4, side * W * 0.3), (L / 2 + 2, side * W * 0.34), OUTLINE, 3)
        s += line((L * 0.4, side * W * 0.3), (L / 2 + 2, side * W * 0.34), "#6a6a62", 1.6)
    s += rr(-L * 0.3, 0, L * 0.22, W * 0.5, 4, "#8a7650", OUTLINE, 1.2)  # fascine bundle
    for i in range(5):
        s += line((-L * 0.4, -W * 0.2 + i * W * 0.1), (-L * 0.2, -W * 0.2 + i * W * 0.1), "#6a5a3a", 1.0)
    return s + damage_layer(seed, L, W, dmg)


def amphibious(spec, paint, frame, moving, dmg, seed):
    """Amphibious armour: tracked, boat bow and trim vane, bow wave and wake while moving (on water)."""
    L, W = spec["L"] * PPM, spec["W"] * PPM
    tw = W * 0.2
    s = ""
    if moving:
        k = frame % 4
        for side in (-1, 1):
            s += polyline([(L / 2 + 6, side * W * 0.1), (L * 0.3, side * (W * 0.62 + k)), (-L * 0.2, side * (W * 0.7 + k * 1.5))], "#d6eef6", 2.2, extra=' opacity="0.8"')
        s += blob([(-L / 2, -W * 0.3), (-L / 2 - 14 - 4 * k, 0), (-L / 2, W * 0.3)], "#d6eef6", None, extra=' opacity="0.6"')
    s += tracks(L * 0.86, W, tw, frame, moving=moving)
    s += blob([(L / 2 + 8, -W * 0.2), (L / 2 + 12, 0), (L / 2 + 8, W * 0.2), (L * 0.3, W * 0.46), (-L / 2, W * 0.42), (-L / 2, -W * 0.42), (L * 0.3, -W * 0.46)],
              paint.body, OUTLINE, 1.6, tension=0.2)
    s += blob([(L / 2 + 4, -W * 0.14), (L / 2 + 7, 0), (L / 2 + 4, W * 0.14), (L * 0.28, W * 0.34), (-L * 0.44, W * 0.32), (-L * 0.44, -W * 0.32), (L * 0.28, -W * 0.34)],
              shade(paint.body, 0.12), None, tension=0.2)
    s += rr(L / 2 + 2, 0, 3, W * 0.5, 1, paint.second, OUTLINE, 1.1)  # trim vane
    s += _hatches([(-L * 0.1, -0.18), (-L * 0.1, 0.18), (-L * 0.3, 0)], W, paint.body)
    s += rr(-L * 0.47, -W * 0.2, 4, 5, 1, "#2a2a2a", OUTLINE, 0.8) + rr(-L * 0.47, W * 0.2, 4, 5, 1, "#2a2a2a", OUTLINE, 0.8)  # water jets
    s += rr(L * 0.05, -W * 0.3, L * 0.07, W * 0.1, 1, paint.mark, OUTLINE, 0.9)
    return s + damage_layer(seed, L, W, dmg)


def command_wheeled(spec, paint, frame, moving, dmg, seed):
    """Command vehicle: wheeled armour with a telescopic mast, several antennas and a folded awning."""
    L, W = spec["L"] * PPM, spec["W"] * PPM
    s = V.wheeled_armor(spec, paint, frame, moving, 0, seed)
    s += rr(-L * 0.18, 0, L * 0.4, W * 0.56, 3, paint.second, OUTLINE, 1.2)  # raised command module
    s += circle((-L * 0.1, 0), W * 0.09, "#2a2c2e", OUTLINE, 1.0)  # mast base
    sway = math.sin(frame * math.pi / 2) * 1.5
    for (x, y), length in [((-L * 0.36, -W * 0.3), 22), ((-L * 0.36, W * 0.3), 22), ((L * 0.2, -W * 0.34), 14), ((-L * 0.26, 0), 30)]:
        s += line((x, y), (x - length, y + sway), OUTLINE, 1.2) + circle((x, y), 1.8, "#2a2c2e", OUTLINE, 0.8)
    s += rr(-L * 0.18, W * 0.3, L * 0.34, W * 0.06, 1, "#8a8466", OUTLINE, 0.9)  # rolled awning
    s += rr(L * 0.2, W * 0.12, L * 0.06, W * 0.12, 1, paint.mark, OUTLINE, 0.9)
    return s + damage_layer(seed, L, W, dmg)


def mrap(spec, paint, frame, moving, dmg, seed):
    """MRAP: tall V-hull truck, armoured cab with thick windows, crew box, rear door, roof hatch."""
    L, W = spec["L"] * PPM, spec["W"] * PPM
    s = wheels([L * 0.3, -L * 0.28] + ([-L * 0.08] if spec.get("axles", 2) == 3 else []), W, W * 0.32, W * 0.2, frame if moving else 0)
    s += rr(0, 0, L * 0.96, W * 0.9, 5, paint.body)
    s += rr(L * 0.36, 0, L * 0.22, W * 0.84, 3, shade(paint.body, -0.06), OUTLINE, 1.1)  # engine hood
    s += rr(L * 0.22, 0, L * 0.06, W * 0.7, 1.5, "#56748a", OUTLINE, 1.2)  # thick windshield
    s += rr(-L * 0.12, 0, L * 0.6, W * 0.76, 3, shade(paint.body, 0.12), None)
    s += _hatches([(-L * 0.05, 0)], W, paint.body, r=0.13)
    s += rr(-L * 0.47, 0, L * 0.04, W * 0.46, 1, paint.second, OUTLINE, 1.1)  # rear door
    for side in (-1, 1):
        s += rr(-L * 0.15, side * W * 0.42, L * 0.36, W * 0.06, 1, paint.second, OUTLINE, 0.9)  # side steps / stowage
        s += circle((L * 0.47, side * W * 0.32), 1.8, "#f4f0c8", OUTLINE, 0.8)
    s += rr(L * 0.4, 0, L * 0.05, W * 0.3, 1, paint.mark, OUTLINE, 0.8)
    return s + damage_layer(seed, L, W, dmg)


def jeep(spec, paint, frame, moving, dmg, seed):
    """Light utility vehicle: open top (seats, roll bar) or hard top / armoured (style), spare wheel at the back."""
    L, W = spec["L"] * PPM, spec["W"] * PPM
    style = spec.get("style", "open")
    s = wheels([L * 0.31, -L * 0.3], W, W * 0.26, W * 0.18, frame if moving else 0)
    s += rr(0, 0, L * 0.96, W * 0.88, 3, paint.body)
    s += rr(L * 0.32, 0, L * 0.3, W * 0.8, 2, shade(paint.body, 0.1), OUTLINE, 1.0)  # hood
    s += line((L * 0.3, -W * 0.3), (L * 0.44, -W * 0.3), shade(paint.body, -0.25), 1.0) + line((L * 0.3, W * 0.3), (L * 0.44, W * 0.3), shade(paint.body, -0.25), 1.0)
    s += rr(L * 0.16, 0, 3, W * 0.8, 1, "#56748a", OUTLINE, 1.0)  # windshield
    if style == "open":
        for x in (L * 0.04, -L * 0.18):
            for side in (-1, 1):
                s += rr(x, side * W * 0.2, W * 0.24, W * 0.26, 2, "#3a3426", OUTLINE, 0.9)  # seats
        s += line((-L * 0.06, -W * 0.42), (-L * 0.06, W * 0.42), OUTLINE, 3.2) + line((-L * 0.06, -W * 0.42), (-L * 0.06, W * 0.42), "#4a4c48", 1.8)
        s += rr(-L * 0.36, 0, L * 0.2, W * 0.7, 1, shade(paint.second, -0.05), OUTLINE, 1.0)  # cargo area
    else:
        s += rr(-L * 0.12, 0, L * 0.54, W * 0.8, 3, paint.second, OUTLINE, 1.2)  # hard top
        s += _hatches([(-L * 0.06, 0)], W, paint.second, r=0.14)
        if style == "armored":
            for side in (-1, 1):
                s += rr(-L * 0.12, side * W * 0.44, L * 0.5, W * 0.06, 1, shade(paint.body, -0.2), OUTLINE, 0.9)  # add-on plates
    s += circle((-L / 2 - 2, 0), W * 0.16, "#1e1e20", OUTLINE, 1.2) + circle((-L / 2 - 2, 0), W * 0.07, "#4a4a4c", None)  # spare wheel
    for side in (-1, 1):
        s += circle((L * 0.47, side * W * 0.3), 1.8, "#f4f0c8", OUTLINE, 0.8)
    s += rr(L * 0.32, W * 0.22, L * 0.06, W * 0.12, 1, paint.mark, OUTLINE, 0.8)
    return s + damage_layer(seed, L * 0.9, W * 0.9, dmg)


def pickup(spec, paint, frame, moving, dmg, seed):
    """Military pickup: cab and open bed (a weapon mount in the bed is a separate turret)."""
    L, W = spec["L"] * PPM, spec["W"] * PPM
    s = wheels([L * 0.31, -L * 0.28], W, W * 0.26, W * 0.17, frame if moving else 0)
    s += rr(0, 0, L * 0.96, W * 0.9, 3, paint.body)
    s += rr(L * 0.34, 0, L * 0.26, W * 0.82, 2, shade(paint.body, 0.1), OUTLINE, 1.0)
    s += rr(L * 0.18, 0, 3, W * 0.78, 1, "#56748a", OUTLINE, 1.0)
    s += rr(L * 0.06, 0, L * 0.2, W * 0.8, 2, paint.second, OUTLINE, 1.1)  # cab roof
    s += rr(-L * 0.24, 0, L * 0.44, W * 0.8, 1, shade(paint.body, -0.18), OUTLINE, 1.1)  # bed
    for i in range(4):
        s += line((-L * 0.44 + i * L * 0.12, -W * 0.36), (-L * 0.44 + i * L * 0.12, W * 0.36), shade(paint.body, -0.32), 1.0)
    for side in (-1, 1):
        s += circle((L * 0.47, side * W * 0.3), 1.8, "#f4f0c8", OUTLINE, 0.8)
        s += rr(L * 0.12, side * (W * 0.5 + 1.5), 3, 3, 1, paint.body, OUTLINE, 0.8)
    s += rr(L * 0.34, -W * 0.24, L * 0.06, W * 0.12, 1, paint.mark, OUTLINE, 0.8)
    return s + damage_layer(seed, L * 0.9, W * 0.9, dmg)


def quad(spec, paint, frame, moving, dmg, seed):
    """Military quad bike: four fat wheels, saddle, front and rear racks with jerrycans."""
    L, W = spec["L"] * PPM, spec["W"] * PPM
    s = wheels([L * 0.32, -L * 0.32], W, W * 0.36, W * 0.24, frame if moving else 0)
    s += blob([(L * 0.4, -W * 0.26), (L * 0.46, 0), (L * 0.4, W * 0.26), (-L * 0.4, W * 0.28), (-L * 0.46, 0), (-L * 0.4, -W * 0.28)], paint.body, OUTLINE, 1.4, tension=0.3)
    s += rr(-L * 0.02, 0, L * 0.34, W * 0.26, 3, "#2e2a24", OUTLINE, 1.0)  # saddle
    s += line((L * 0.24, -W * 0.38), (L * 0.24, W * 0.38), "#2a2a2a", 2.0)  # handlebar
    s += rr(L * 0.36, 0, L * 0.14, W * 0.46, 1, paint.second, OUTLINE, 1.0)  # front rack
    s += rr(-L * 0.34, 0, L * 0.18, W * 0.5, 1, paint.second, OUTLINE, 1.0)  # rear rack
    s += rr(-L * 0.34, -W * 0.12, L * 0.12, W * 0.16, 1, paint.mark, OUTLINE, 0.8) + rr(-L * 0.34, W * 0.12, L * 0.12, W * 0.16, 1, paint.mark, OUTLINE, 0.8)
    s += circle((L * 0.47, 0), 1.6, "#f4f0c8", OUTLINE, 0.6)
    return s + damage_layer(seed, L * 0.8, W * 0.6, dmg)


def moto_mil(spec, paint, frame, moving, dmg, seed):
    """Military motorcycle: the moto of vehicles_td with panniers and a rifle scabbard."""
    L, W = spec["L"] * PPM, spec["W"] * PPM
    s = V.bike(spec, paint, frame, moving, 0, seed)
    for side in (-1, 1):
        s += rr(-L * 0.28, side * W * 0.34, L * 0.2, W * 0.22, 1.5, paint.second, OUTLINE, 1.0)  # panniers
    s += rr(L * 0.06, W * 0.32, L * 0.34, W * 0.1, 1, "#3a3426", OUTLINE, 0.8)  # scabbard
    return s + damage_layer(seed, L * 0.8, W * 0.5, dmg)


def truck_mil(spec, paint, frame, moving, dmg, seed):
    """Military trucks built on vehicles_td.truck: supply (pallets, ammunition), ambulance (box, red-cross panel),
    workshop (box, side tool lockers, small crane)."""
    L, W = spec["L"] * PPM, spec["W"] * PPM
    role = spec.get("role")
    base = dict(spec, cargo={"supply": "flat", "ambulance": "box", "workshop": "box"}.get(role, spec.get("cargo", "canvas")))
    s = V.truck(base, paint, frame, moving, 0, seed)
    cab = spec.get("cab", 0.26)
    cx0, cx1 = -L / 2, L / 2 - cab * L - 2
    mid = (cx0 + cx1) / 2
    if role == "supply":
        for i in range(4):
            for j in (-1, 1):
                x = cx0 + 10 + i * (cx1 - cx0 - 20) / 3.2
                s += rr(x, j * W * 0.2, 13, W * 0.32, 1, "#4f5a3c", OUTLINE, 1.0) + line((x - 5, j * W * 0.2), (x + 5, j * W * 0.2), "#2e3424", 1.0)
        s += line((cx0 + 4, -W * 0.44), (cx1 - 4, W * 0.44), "#c8b46a", 1.2) + line((cx0 + 4, W * 0.44), (cx1 - 4, -W * 0.44), "#c8b46a", 1.2)  # straps
    elif role == "ambulance":
        c = spec.get("cross", "#c8302a")
        s += rr(mid, 0, W * 0.46, W * 0.46, 2, "#f2f2ee", OUTLINE, 1.0)
        s += rr(mid, 0, W * 0.32, W * 0.1, 0, c, None) + rr(mid, 0, W * 0.1, W * 0.32, 0, c, None)
    elif role == "workshop":
        for side in (-1, 1):
            for i in range(3):
                s += rr(cx0 + 12 + i * (cx1 - cx0 - 24) / 2.2, side * W * 0.44, (cx1 - cx0) * 0.22, W * 0.08, 1, shade(paint.second, -0.18), OUTLINE, 0.9)
        s += circle((cx0 + 10, -W * 0.26), W * 0.1, "#2a2a2a", OUTLINE, 1.0)
        s += rr(cx0 + 10 + (cx1 - cx0) * 0.2, -W * 0.26, (cx1 - cx0) * 0.4, W * 0.08, 1, "#d8b040", OUTLINE, 1.0)  # folded crane
    return s + damage_layer(seed, L, W, dmg)


def mil_turret(spec, paint, frame, fire, dmg, seed):
    """New turret kinds; the others are drawn by vehicles_td.turret unchanged."""
    kind = spec.get("turret")
    L, W = spec["L"] * PPM, spec["W"] * PPM
    tr = spec.get("turret_size", 0.42) * W
    recoil = [0, 5, 3, 1][fire] if fire else 0
    if kind == "mbt":  # angular composite-armour turret, long smoothbore with thermal sleeve, bustle, sights
        bl = spec.get("barrel", 0.6) * L
        bw = spec.get("barrel_w", 0.075) * W
        s = rr(bl / 2 + tr * 0.6 - recoil, 0, bl, bw, 1.5, shade(paint.body, -0.1))
        for i in range(3):
            s += rr(tr * 0.9 + (i + 0.5) * bl * 0.22 - recoil, 0, 3, bw * 1.25, 1, shade(paint.body, -0.22), None)
        s += rr(bl + tr * 0.6 - recoil - 3, 0, 5, bw * 1.3, 1, shade(paint.body, -0.3))
        s += poly([(tr * 1.25, -tr * 0.32), (tr * 0.6, -tr * 0.98), (-tr * 1.0, -tr * 0.9), (-tr * 1.35, -tr * 0.5), (-tr * 1.35, tr * 0.5),
                   (-tr * 1.0, tr * 0.9), (tr * 0.6, tr * 0.98), (tr * 1.25, tr * 0.32)], paint.body, OUTLINE, 1.6)
        s += poly([(tr * 1.0, -tr * 0.24), (tr * 0.5, -tr * 0.72), (-tr * 0.8, -tr * 0.66), (-tr * 0.8, tr * 0.66), (tr * 0.5, tr * 0.72), (tr * 1.0, tr * 0.24)], shade(paint.body, 0.12), None)
        s += rr(-tr * 1.5, 0, tr * 0.3, tr * 1.3, 1.5, paint.second, OUTLINE, 1.0)  # bustle rack
        s += circle((-tr * 0.35, -tr * 0.42), tr * 0.22, shade(paint.body, -0.08), OUTLINE, 1.1)
        s += rr(tr * 0.2, -tr * 0.5, tr * 0.34, tr * 0.24, 1, "#2a2c2e", OUTLINE, 0.9)  # commander's sight
        s += rr(-tr * 0.1, tr * 0.5, tr * 0.5, tr * 0.18, 1, paint.second, OUTLINE, 0.9)
        s += rr(-tr * 0.6, tr * 0.3, tr * 0.36, tr * 0.24, 1, "#2b2d31", OUTLINE, 0.9)  # remote MG
        s += line((-tr * 0.9, -tr * 0.7), (-tr * 1.7, -tr * 1.0), OUTLINE, 1.0)
        s += rr(tr * 0.2, tr * 0.72, tr * 0.36, tr * 0.12, 1, paint.mark, OUTLINE, 0.8)
        x0 = bl + tr * 0.6 - recoil + 3
    elif kind == "casemate":  # tank destroyer: fixed superstructure with a long gun in a mantlet (narrow traverse)
        bl = spec.get("barrel", 0.62) * L
        bw = spec.get("barrel_w", 0.07) * W
        s = rr(bl / 2 + tr * 0.9 - recoil, 0, bl, bw, 1.5, shade(paint.body, -0.1))
        s += rr(bl + tr * 0.9 - recoil - 3, 0, 7, bw * 1.8, 1, shade(paint.body, -0.25))
        s += poly([(tr * 1.0, -tr * 0.9), (-tr * 1.6, -tr * 1.05), (-tr * 1.6, tr * 1.05), (tr * 1.0, tr * 0.9)], paint.body, OUTLINE, 1.6)
        s += poly([(tr * 0.7, -tr * 0.62), (-tr * 1.3, -tr * 0.76), (-tr * 1.3, tr * 0.76), (tr * 0.7, tr * 0.62)], shade(paint.body, 0.12), None)
        s += circle((tr * 0.95, 0), tr * 0.36, shade(paint.body, -0.06), OUTLINE, 1.3)  # mantlet
        s += circle((-tr * 0.7, -tr * 0.45), tr * 0.2, shade(paint.body, -0.1), OUTLINE, 1.0)
        s += rr(-tr * 0.4, tr * 0.6, tr * 0.6, tr * 0.16, 1, paint.mark, OUTLINE, 0.8)
        x0 = bl + tr * 0.9 - recoil + 4
    else:
        return V.turret(spec, paint, frame, fire, dmg, seed)
    if fire:
        if fire == 1:
            s += blob([(x0, -3), (x0 + 11, -10), (x0 + 24, 0), (x0 + 11, 10), (x0, 3)], "#ffd75a", None)
            s += circle((x0 + 6, 0), 4.5, "#fff6d0", None)
        s += circle((x0 + 4 + fire * 4, 0), 5 + fire * 3, "#bdb6aa", None, extra=f' opacity="{0.6 - fire * 0.12:.2f}"')
    return s + damage_layer(seed + "t", tr * 2, tr * 2, dmg)


DRAW = {"apc_tracked": apc_tracked, "engineer": engineer_tank, "amphibious": amphibious, "command": command_wheeled, "mrap": mrap,
        "jeep": jeep, "pickup": pickup, "quad": quad, "moto_mil": moto_mil, "truck_mil": truck_mil}


# --------------------------------------------------------------------------- lot 3: artillery, air defence, radars

def towed(spec, paint, frame, moving, dmg, seed):
    """Towed gun / howitzer carriage seen from above: axle and two wheels, split trails spread when set up
    (idle) and closed for towing (move), lunette at the trail end. The gun is the turret part."""
    L, W = spec["L"] * PPM, spec["W"] * PPM
    s = ""
    spread = 0.08 if moving else 0.36
    for side in (-1, 1):
        tip = (-L * 0.48, side * W * spread)
        s += line((0, side * W * 0.12), tip, OUTLINE, W * 0.11) + line((0, side * W * 0.12), tip, paint.body, W * 0.07)
        if not moving:
            s += rr(tip[0] - 2, tip[1], 6, W * 0.12, 1, shade(paint.second, -0.2), OUTLINE, 0.9)  # spade
    if moving:
        s += circle((-L * 0.5, 0), W * 0.05, "#2a2a2a", OUTLINE, 0.9)  # lunette
    s += rr(0, 0, W * 0.16, W * 0.96, 1, shade(paint.body, -0.15), OUTLINE, 1.1)  # axle
    for side in (-1, 1):
        s += rr(0, side * W * 0.46, W * 0.36, W * 0.16, 2, "#1e1e20")
    s += rr(L * 0.02, 0, W * 0.34, W * 0.4, 2, paint.body, OUTLINE, 1.2)  # cradle base
    if moving:  # towed: the lunette leads (hooked to the tractor ahead), so the trails point to +x
        s = group(s, sx=-1)
    return s + damage_layer(seed, L * 0.6, W * 0.8, dmg)


def emplacement(spec, paint, frame, moving, dmg, seed):
    """Dug-in position for a crew weapon (mortar pit, fixed AA gun): sandbag ring, floor, ammunition boxes."""
    L, W = spec["L"] * PPM, spec["W"] * PPM
    R = min(L, W) / 2
    s = circle((0, 0), R * 0.98, "#7a6a4e", OUTLINE, 1.2) + circle((0, 0), R * 0.7, "#5e5038", None)
    n = 14
    for i in range(n):
        a = 2 * math.pi * i / n
        if spec.get("gap") and abs(math.cos(a) + 1) < 0.25:
            continue  # the way in, at the back
        s += group(rr(0, 0, R * 0.36, R * 0.2, 3, "#b7a57c" if i % 2 else "#a8956a", OUTLINE, 0.9), R * 0.84 * math.cos(a), R * 0.84 * math.sin(a), math.degrees(a) + 90)
    for k, (x, y) in enumerate([(-R * 0.4, -R * 0.38), (-R * 0.48, R * 0.3)]):
        s += rr(x, y, R * 0.26, R * 0.16, 1, paint.second, OUTLINE, 0.9)
    s += circle((0, 0), R * 0.24, shade(paint.body, -0.25), OUTLINE, 1.0)  # baseplate / pedestal
    return s + damage_layer(seed, R * 1.4, R * 1.4, dmg)


def ew_truck(spec, paint, frame, moving, dmg, seed):
    """Electronic warfare vehicle: shelter truck with whip antennas, direction-finding array and a jammer panel."""
    L, W = spec["L"] * PPM, spec["W"] * PPM
    s = truck_mil(dict(spec, role="workshop"), paint, frame, moving, 0, seed)
    cab = spec.get("cab", 0.26)
    cx0, cx1 = -L / 2, L / 2 - cab * L - 2
    for i in range(4):
        x = cx0 + 8 + i * (cx1 - cx0 - 16) / 3
        for side in (-1, 1):
            s += circle((x, side * W * 0.3), 2, "#2a2c2e", OUTLINE, 0.8) + line((x, side * W * 0.3), (x - 10, side * W * 0.42), OUTLINE, 1.0)
    a = frame * 22.5
    s += group(rr(0, 0, W * 0.6, 4, 1, "#d8dde2", OUTLINE, 1.0) + circle((0, 0), 3, "#2a2c2e", OUTLINE, 0.8), (cx0 + cx1) / 2, 0, a, rc=(0, 0))
    s += rr(cx1 - 10, 0, 8, W * 0.5, 1, paint.mark, OUTLINE, 0.9)
    return s + damage_layer(seed, L, W, dmg)


def lot3_turret(spec, paint, frame, fire, dmg, seed):
    """Weapon parts of lot 3; anything else goes to mil_turret / vehicles_td.turret."""
    kind = spec.get("turret")
    L, W = spec["L"] * PPM, spec["W"] * PPM
    tr = spec.get("turret_size", 0.4) * W
    recoil = [0, 5, 3, 1][fire] if fire else 0
    flash_at = None
    if kind == "towed_gun":  # barrel, recuperator, gun shield; the barrel reaches over the closed trails when towed
        bl = spec.get("barrel", 0.75) * L
        s = rr(bl / 2 - recoil, 0, bl, tr * 0.22, 1.5, shade(paint.body, -0.1))
        s += rr(bl * 0.2 - recoil, 0, bl * 0.4, tr * 0.34, 1.5, shade(paint.body, 0.05), OUTLINE, 1.0)
        if spec.get("muzzle_brake", True):
            s += rr(bl - recoil - 3, 0, 7, tr * 0.42, 1, shade(paint.body, -0.25))
        s += poly([(tr * 0.3, -tr * 1.0), (tr * 0.5, -tr * 0.9), (tr * 0.5, tr * 0.9), (tr * 0.3, tr * 1.0)], paint.second, OUTLINE, 1.3)  # shield
        s += rr(-tr * 0.2, 0, tr * 0.6, tr * 0.7, 2, paint.body, OUTLINE, 1.2)
        flash_at = bl - recoil + 4
    elif kind == "mortar_tube":  # seen from above: the tube raised toward +x, foreshortened; bipod legs
        tl = spec.get("tube", 0.5) * tr * 2
        s = rr(tl / 2, 0, tl, tr * 0.36, tr * 0.18, shade(paint.body, -0.1), OUTLINE, 1.2)
        s += circle((tl, 0), tr * 0.2, "#1d1e21", OUTLINE, 1.0)
        for side in (-1, 1):
            s += line((tl * 0.55, 0), (tl * 0.75, side * tr * 0.5), OUTLINE, 2.2) + line((tl * 0.55, 0), (tl * 0.75, side * tr * 0.5), "#3a3d36", 1.2)
        s += circle((0, 0), tr * 0.3, "#3b3e33", OUTLINE, 1.1)
        if fire:
            s += circle((tl + 4, 0), 4 + fire * 3, "#d8d2c4", None, extra=f' opacity="{0.75 - fire * 0.15:.2f}"')
            if fire == 1:
                s += circle((tl + 2, 0), 3.5, "#fff0b8", None)
        return s + damage_layer(seed + "t", tr * 2, tr * 2, dmg)
    elif kind == "aa_gun":  # twin-barrel automatic cannon on a turntable, optical sight
        s = ""
        for side in (-1, 1):
            s += rr(tr * 1.1 - recoil, side * tr * 0.32, tr * 1.9, tr * 0.12, 1, "#3a3d36")
            s += rr(tr * 2.0 - recoil, side * tr * 0.32, 4, tr * 0.2, 1, "#1d1e21")
        s += circle((0, 0), tr * 0.95, paint.second, OUTLINE, 1.3) + rr(tr * 0.05, 0, tr * 1.1, tr * 1.0, 2, paint.body, OUTLINE, 1.3)
        s += circle((-tr * 0.45, -tr * 0.4), tr * 0.18, "#2a2c2e", OUTLINE, 0.9) + rr(-tr * 0.5, tr * 0.42, tr * 0.36, tr * 0.18, 1, paint.mark, OUTLINE, 0.8)
        if fire in (1, 3):
            for side in (-1, 1):
                x0 = tr * 2.1 - recoil
                s += poly([(x0, side * tr * 0.32 - 2), (x0 + 9, side * tr * 0.32), (x0, side * tr * 0.32 + 2)], "#ffd75a", None)
        return s + damage_layer(seed + "t", tr * 2, tr * 2, dmg)
    elif kind in ("sam_short", "sam_medium", "sam_long"):  # missile launchers: tubes / canisters; fire: one missile leaves
        n, cw, cl = {"sam_short": (8, 0.22, 1.5), "sam_medium": (4, 0.42, 2.6), "sam_long": (4, 0.55, 3.6)}[kind]
        rows = 2 if n == 8 else 2
        cols = n // rows
        s = rr(tr * 0.2, 0, tr * cl + tr * 0.3, tr * (cw * cols + 0.3) * 1.0, 2, shade(paint.body, -0.06), OUTLINE, 1.3)
        for i in range(cols):
            for j in range(rows):
                y = (i - (cols - 1) / 2) * tr * cw * 1.02
                x = tr * 0.2 + (j - 0.5) * tr * cl * 0.5
                s += rr(x, y, tr * cl * 0.48, tr * cw * 0.86, tr * 0.06, paint.second, OUTLINE, 1.0)
                s += circle((x + tr * cl * 0.24, y), tr * cw * 0.3, "#2a2c2e", None)
        if kind == "sam_short":  # search radar on the turret
            s += circle((-tr * 0.9, 0), tr * 0.45, paint.body, OUTLINE, 1.2)
            s += group(rr(0, 0, tr * 0.2, tr * 0.86, 1, "#d8dde2", OUTLINE, 0.8), -tr * 0.9, 0, frame * 45, rc=(0, 0))
        if fire:
            x0 = tr * 0.2 + tr * cl * 0.5 + 6 * fire
            s += blob([(x0 - 8, -3), (x0 + 6, -2), (x0 + 10, 0), (x0 + 6, 2), (x0 - 8, 3)], "#d8dde2", OUTLINE, 1.0)
            s += circle((x0 - 14 - 4 * fire, 0), 5 + fire * 2, "#e8e2d4", None, extra=' opacity="0.7"')
        return s + damage_layer(seed + "t", tr * 2, tr * 2, dmg)
    elif kind == "radar":  # rotating planar array on a mast; idle = turning (4 frames)
        a = frame * 45  # the array is symmetric: 4 frames of 45° loop seamlessly
        arr = rr(0, 0, tr * 0.36, tr * 2.4, 1.5, paint.second, OUTLINE, 1.3) + "".join(
            line((-tr * 0.12, -tr * 1.1 + k * tr * 0.22), (tr * 0.12, -tr * 1.1 + k * tr * 0.22), shade(paint.second, -0.3), 0.9) for k in range(11))
        s = circle((0, 0), tr * 0.5, paint.body, OUTLINE, 1.2) + group(arr, 0, 0, a, rc=(0, 0))
        return s + damage_layer(seed + "t", tr * 2, tr * 2, dmg)
    else:
        return mil_turret(spec, paint, frame, fire, dmg, seed)
    if fire and flash_at is not None:
        x0 = flash_at
        if fire == 1:
            s += blob([(x0, -3), (x0 + 10, -9), (x0 + 22, 0), (x0 + 10, 9), (x0, 3)], "#ffd75a", None)
            s += circle((x0 + 6, 0), 4, "#fff6d0", None)
        s += circle((x0 + 4 + fire * 4, 0), 5 + fire * 3, "#bdb6aa", None, extra=f' opacity="{0.6 - fire * 0.12:.2f}"')
    return s + damage_layer(seed + "t", tr * 2, tr * 2, dmg)


DRAW.update({"towed": towed, "emplacement": emplacement, "ew_truck": ew_truck})
