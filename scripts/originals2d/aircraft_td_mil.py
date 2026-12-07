"""WAR MILITARY COLLECTION, lot 4 — helicopters, aircraft and drones seen from above (32 px = 1 m, nose +x).

Drawn in the vehicles_td.py style, which is not modified. Rotors and proprotors are separate parts (they turn on
their own); multirotor drones draw their small rotors in the hull frames, like vehicles_td.drone.
"""
from __future__ import annotations

import math

import vehicles_td as V
from core import OUTLINE, blob, circle, group, line, poly, rect, shade
from vehicles_td import PPM, rr, damage_layer

GLASS = "#4a6a84"


def heli2(spec, paint, frame, moving, dmg, seed):
    """Helicopters: light (bubble canopy, skids), scout (light + mast sight), utility / medical (cabin, doors, stub
    wings), heavy (tandem rotors, long box fuselage, rear ramp)."""
    L, W = spec["L"] * PPM, spec["W"] * PPM
    style = spec.get("style", "utility")
    s = ""
    if style in ("light", "scout"):
        s += rr(-L * 0.28, 0, L * 0.5, W * 0.06, 1.5, paint.body)  # slim boom
        s += rr(-L * 0.52, 0, L * 0.05, W * 0.28, 1, paint.body)
        s += circle((-L * 0.53, W * 0.12), W * 0.07, "#2a2a2a", OUTLINE, 0.8)
        for side in (-1, 1):
            s += line((L * 0.24, side * W * 0.24), (-L * 0.12, side * W * 0.24), OUTLINE, 3) + line((L * 0.24, side * W * 0.24), (-L * 0.12, side * W * 0.24), "#6a6c70", 1.6)  # skids
        s += blob([(L * 0.4, 0), (L * 0.3, -W * 0.17), (-L * 0.08, -W * 0.15), (-L * 0.12, 0), (-L * 0.08, W * 0.15), (L * 0.3, W * 0.17)], paint.body, OUTLINE, 1.5, tension=0.4)
        s += blob([(L * 0.4, 0), (L * 0.3, -W * 0.14), (L * 0.14, -W * 0.13), (L * 0.14, W * 0.13), (L * 0.3, W * 0.14)], GLASS, OUTLINE, 1.1, tension=0.45)
        if style == "scout":
            s += circle((0, 0), W * 0.08, "#2a2c2e", OUTLINE, 1.0) + circle((W * 0.03, 0), W * 0.03, "#3a8ad0", None)  # mast sight
            for side in (-1, 1):
                s += rr(L * 0.02, side * W * 0.2, L * 0.12, W * 0.05, 1, "#4a5236", OUTLINE, 0.8)  # light pods
        s += rr(-L * 0.24, 0, L * 0.05, W * 0.05, 1, paint.mark, None)
        return s + damage_layer(seed, L * 0.4, W * 0.3, dmg)
    if style == "heavy":
        s += rr(0, 0, L * 0.9, W * 0.5, W * 0.12, paint.body)
        s += rr(-L * 0.02, 0, L * 0.7, W * 0.36, 4, shade(paint.body, 0.12), None)
        s += blob([(L * 0.47, 0), (L * 0.4, -W * 0.2), (L * 0.32, -W * 0.2), (L * 0.32, W * 0.2), (L * 0.4, W * 0.2)], GLASS, OUTLINE, 1.1, tension=0.4)
        s += rr(-L * 0.36, 0, L * 0.2, W * 0.4, 3, paint.second, OUTLINE, 1.2)  # rear pylon
        s += rr(L * 0.33, 0, L * 0.1, W * 0.3, 3, paint.second, OUTLINE, 1.1)  # front pylon
        for side in (-1, 1):
            s += rr(L * 0.02, side * W * 0.27, L * 0.5, W * 0.07, 2, shade(paint.second, -0.08), OUTLINE, 1.0)  # side fuel pods
        s += rr(-L * 0.46, 0, L * 0.04, W * 0.3, 1, shade(paint.body, -0.2), OUTLINE, 1.0)  # ramp
        s += rr(0, 0, L * 0.06, W * 0.18, 1, paint.mark, None)
        return s + damage_layer(seed, L * 0.8, W * 0.4, dmg)
    # utility / medical: cabin, doors, stub wings
    s += rr(-L * 0.32, 0, L * 0.46, W * 0.1, 2, paint.body)
    s += rr(-L * 0.54, 0, L * 0.06, W * 0.36, 1, paint.body)
    s += circle((-L * 0.55, W * 0.16), W * 0.08, "#2a2a2a", OUTLINE, 0.8)
    for side in (-1, 1):
        s += rr(L * 0.0, side * W * 0.28, L * 0.08, W * 0.2, 1, paint.second, OUTLINE, 1.0)  # stub wings / sponsons
    s += blob([(L * 0.44, 0), (L * 0.32, -W * 0.22), (-L * 0.14, -W * 0.22), (-L * 0.18, 0), (-L * 0.14, W * 0.22), (L * 0.32, W * 0.22)], paint.body, OUTLINE, 1.6, tension=0.3)
    s += blob([(L * 0.42, 0), (L * 0.3, -W * 0.16), (L * 0.16, -W * 0.16), (L * 0.16, W * 0.16), (L * 0.3, W * 0.16)], GLASS, OUTLINE, 1.1, tension=0.35)
    for side in (-1, 1):
        s += rr(L * 0.02, side * W * 0.21, L * 0.18, 3, 1, shade(paint.body, -0.25), None)  # sliding doors
    if style == "medical":
        c = spec.get("cross", "#c8302a")
        s += rr(-L * 0.04, 0, W * 0.26, W * 0.26, 2, "#f2f2ee", OUTLINE, 1.0) + rr(-L * 0.04, 0, W * 0.18, W * 0.06, 0, c, None) + rr(-L * 0.04, 0, W * 0.06, W * 0.18, 0, c, None)
        s += circle((L * 0.36, W * 0.16), W * 0.04, "#f4f0c8", OUTLINE, 0.8)  # search light
    else:
        s += rr(-L * 0.06, 0, L * 0.05, W * 0.2, 1, paint.mark, None)
    return s + damage_layer(seed, L * 0.5, W * 0.4, dmg)


def tiltrotor(spec, paint, frame, moving, dmg, seed):
    """Tiltrotor: fuselage, straight wing, engine nacelles at the tips (the proprotors are separate parts)."""
    L, W = spec["L"] * PPM, spec["W"] * PPM
    s = poly([(L * 0.06, -W * 0.46), (-L * 0.06, -W * 0.46), (-L * 0.06, W * 0.46), (L * 0.06, W * 0.46)], paint.second, OUTLINE, 1.4)  # wing
    for side in (-1, 1):
        s += rr(0, side * W * 0.46, L * 0.2, W * 0.08, W * 0.04, paint.body, OUTLINE, 1.3)  # nacelles
    s += poly([(-L * 0.4, 0), (-L * 0.46, -W * 0.16), (-L * 0.5, -W * 0.16), (-L * 0.48, 0), (-L * 0.5, W * 0.16), (-L * 0.46, W * 0.16)], paint.second, OUTLINE, 1.2)
    s += blob([(L * 0.5, 0), (L * 0.4, -W * 0.08), (-L * 0.44, -W * 0.06), (-L * 0.48, 0), (-L * 0.44, W * 0.06), (L * 0.4, W * 0.08)], paint.body, OUTLINE, 1.5, tension=0.25)
    s += blob([(L * 0.48, 0), (L * 0.4, -W * 0.05), (L * 0.32, -W * 0.05), (L * 0.32, W * 0.05), (L * 0.4, W * 0.05)], GLASS, OUTLINE, 1.0, tension=0.3)
    s += rr(-L * 0.2, W * 0.03, L * 0.06, W * 0.03, 1, paint.mark, None)
    return s + damage_layer(seed, L * 0.6, W * 0.2, dmg)


def jet2(spec, paint, frame, moving, dmg, seed):
    """Military aircraft: light_fighter, stealth, interceptor, attack, tactical_bomber, strategic_bomber (flying wing),
    awacs / tanker (four-engine transport layout; the rotodome is a separate part)."""
    L, W = spec["L"] * PPM, spec["W"] * PPM
    st = spec.get("style")
    s = ""
    burner = lambda x, ys: "".join(poly([(x, y - W * 0.02), (x - 6 - (frame % 2) * 4, y), (x, y + W * 0.02)], "#ffb84a", None) for y in ys) if moving else ""
    if st == "stealth":
        s += poly([(L * 0.5, 0), (L * 0.1, -W * 0.18), (-L * 0.12, -W / 2), (-L * 0.3, -W * 0.42), (-L * 0.42, -W * 0.18), (-L * 0.5, -W * 0.14),
                   (-L * 0.46, 0), (-L * 0.5, W * 0.14), (-L * 0.42, W * 0.18), (-L * 0.3, W * 0.42), (-L * 0.12, W / 2), (L * 0.1, W * 0.18)], paint.body, OUTLINE, 1.6)
        s += poly([(L * 0.4, 0), (L * 0.06, -W * 0.12), (-L * 0.3, -W * 0.12), (-L * 0.3, W * 0.12), (L * 0.06, W * 0.12)], shade(paint.body, 0.1), None)
        for side in (-1, 1):
            s += poly([(-L * 0.3, side * W * 0.1), (-L * 0.44, side * W * 0.26), (-L * 0.48, side * W * 0.24), (-L * 0.4, side * W * 0.08)], paint.second, OUTLINE, 1.1)  # canted tails
        s += blob([(L * 0.32, 0), (L * 0.2, -W * 0.04), (L * 0.08, -W * 0.04), (L * 0.08, W * 0.04), (L * 0.2, W * 0.04)], "#c8a040", OUTLINE, 1.0)
        s += burner(-L * 0.46, (-W * 0.05, W * 0.05)) if moving else ""
    elif st in ("light_fighter", "interceptor"):
        delta = st == "interceptor"
        wing = [(L * 0.1, -W * 0.06), (-L * 0.3, -W / 2), (-L * 0.36, -W / 2), (-L * 0.3, -W * 0.06)] if delta else [(L * 0.08, -W * 0.06), (-L * 0.14, -W / 2), (-L * 0.24, -W / 2), (-L * 0.2, -W * 0.06)]
        s += poly(wing + [(x, -y) for x, y in reversed(wing)], paint.second, OUTLINE, 1.4)
        if not delta:
            s += poly([(-L * 0.36, 0), (-L * 0.46, -W * 0.2), (-L * 0.5, -W * 0.2), (-L * 0.46, 0), (-L * 0.5, W * 0.2), (-L * 0.46, W * 0.2)], paint.second, OUTLINE, 1.2)
        else:
            s += poly([(L * 0.3, -W * 0.03), (L * 0.22, -W * 0.14), (L * 0.18, -W * 0.14), (L * 0.2, -W * 0.03)], paint.second, OUTLINE, 1.0) + \
                poly([(L * 0.3, W * 0.03), (L * 0.22, W * 0.14), (L * 0.18, W * 0.14), (L * 0.2, W * 0.03)], paint.second, OUTLINE, 1.0)  # canards
        fw = 0.1 if delta else 0.08
        s += blob([(L * 0.5, 0), (L * 0.3, -W * fw * 0.7), (-L * 0.46, -W * fw), (-L * 0.48, 0), (-L * 0.46, W * fw), (L * 0.3, W * fw * 0.7)], paint.body, OUTLINE, 1.5, tension=0.2)
        s += blob([(L * 0.36, 0), (L * 0.24, -W * 0.03), (L * 0.12, -W * 0.03), (L * 0.12, W * 0.03), (L * 0.24, W * 0.03)], "#d8a03a", OUTLINE, 1.0, tension=0.3)
        s += burner(-L * 0.48, ((-W * 0.04, W * 0.04) if delta else (0,)))
    elif st == "attack":  # straight wing, engine pods at the rear, many pylons, twin fins
        s += rr(-L * 0.02, 0, L * 0.18, W, 3, paint.second)
        for side in (-1, 1):
            for k in range(4):
                s += rr(L * 0.06, side * (W * 0.12 + k * W * 0.09), L * 0.1, W * 0.03, 1, "#4a5236", OUTLINE, 0.8)  # pylons / stores
            s += rr(-L * 0.3, side * W * 0.1, L * 0.16, W * 0.07, W * 0.03, shade(paint.second, -0.1), OUTLINE, 1.2)  # engine pods
        s += rr(-L * 0.44, 0, L * 0.06, W * 0.36, 1, paint.second, OUTLINE, 1.1)
        s += blob([(L * 0.5, 0), (L * 0.36, -W * 0.06), (-L * 0.46, -W * 0.05), (-L * 0.48, 0), (-L * 0.46, W * 0.05), (L * 0.36, W * 0.06)], paint.body, OUTLINE, 1.5, tension=0.2)
        s += blob([(L * 0.38, 0), (L * 0.28, -W * 0.03), (L * 0.2, -W * 0.03), (L * 0.2, W * 0.03), (L * 0.28, W * 0.03)], GLASS, OUTLINE, 1.0)
    elif st == "tactical_bomber":  # swept wing, twin engines under the wing, long glazed nose
        s += poly([(L * 0.12, -W * 0.06), (-L * 0.16, -W / 2), (-L * 0.24, -W / 2), (-L * 0.1, -W * 0.06), (-L * 0.1, W * 0.06), (-L * 0.24, W / 2),
                   (-L * 0.16, W / 2), (L * 0.12, W * 0.06)], paint.second, OUTLINE, 1.4)
        for side in (-1, 1):
            s += rr(0, side * W * 0.18, L * 0.2, W * 0.06, W * 0.03, shade(paint.second, -0.12), OUTLINE, 1.2)
        s += poly([(-L * 0.38, 0), (-L * 0.46, -W * 0.18), (-L * 0.5, -W * 0.18), (-L * 0.46, 0), (-L * 0.5, W * 0.18), (-L * 0.46, W * 0.18)], paint.second, OUTLINE, 1.2)
        s += rr(0, 0, L * 0.96, W * 0.1, W * 0.05, paint.body)
        s += blob([(L * 0.49, 0), (L * 0.42, -W * 0.04), (L * 0.36, -W * 0.04), (L * 0.36, W * 0.04), (L * 0.42, W * 0.04)], GLASS, OUTLINE, 1.0)
        s += burner(-L * 0.06, (-W * 0.18, W * 0.18))
    elif st == "strategic_bomber":  # flying wing with sawtooth trailing edge
        te = [(-L * 0.5, -W * 0.5)]
        for i in range(6):
            y = -W * 0.5 + (i + 1) * W / 6
            te.append(((-L * 0.3 if i % 2 == 0 else -L * 0.46), y))
        s += poly([(L * 0.5, 0), (-L * 0.5, -W * 0.5)] + te[1:] + [(-L * 0.5, W * 0.5)], paint.body, OUTLINE, 1.6)
        s += poly([(L * 0.38, 0), (-L * 0.1, -W * 0.18), (-L * 0.26, -W * 0.1), (-L * 0.26, W * 0.1), (-L * 0.1, W * 0.18)], shade(paint.body, 0.1), None)
        for side in (-1, 1):
            s += rr(-L * 0.1, side * W * 0.08, L * 0.14, W * 0.05, 2, shade(paint.body, -0.15), OUTLINE, 1.0)  # intakes
        s += blob([(L * 0.4, 0), (L * 0.32, -W * 0.03), (L * 0.28, 0), (L * 0.32, W * 0.03)], "#c8a040", OUTLINE, 1.0)
    else:  # awacs / tanker: four-engine transport layout
        s += V.jet(dict(spec, style="transport"), paint, frame, moving, 0, seed)
        if st == "tanker":
            s += line((-L * 0.46, 0), (-L * 0.5 - 18, 0), OUTLINE, 4) + line((-L * 0.46, 0), (-L * 0.5 - 18, 0), "#c8ccd0", 2.4)  # refuelling boom
            for side in (-1, 1):
                s += rr(-L * 0.1, side * W * 0.44, L * 0.08, W * 0.03, 1, "#c8ccd0", OUTLINE, 0.9)  # wing pods
        if st == "awacs":
            s += rr(-L * 0.12, 0, L * 0.05, W * 0.04, 1, "#3a3c40", OUTLINE, 0.9)  # rotodome struts
        return s + damage_layer(seed, L * 0.6, W * 0.3, dmg)
    s += rr(-L * 0.2, W * 0.3, L * 0.05, W * 0.06, 1, paint.mark, None)
    return s + damage_layer(seed, L * 0.6, W * 0.3, dmg)


def rotodome(spec, paint, frame, fire, dmg, seed):
    """Radar rotodome seen from above: a disc with a rotating stripe (4 seamless frames)."""
    R = spec.get("dome", 0.16) * spec["L"] * PPM
    s = circle((0, 0), R, paint.second, OUTLINE, 1.4) + circle((0, 0), R * 0.86, shade(paint.second, 0.1), None)
    a = (frame or 0) * 45
    s += group(rr(0, 0, R * 1.7, R * 0.24, 2, paint.mark, OUTLINE, 0.9), 0, 0, a, rc=(0, 0))
    return s + circle((0, 0), R * 0.12, "#3a3c40", OUTLINE, 0.8)


def multirotor(spec, paint, frame, moving, dmg, seed):
    """Multirotor drones: n arms (4, 6, 8), body, camera; micro / fpv / transport (cargo pod) / ew (antennas)."""
    L, W = spec["L"] * PPM, spec["W"] * PPM
    n, st = spec.get("arms", 4), spec.get("style", "quad")
    s = ""
    R = L * (0.36 if n == 4 else 0.42)
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        c = (R * math.cos(a), R * math.sin(a))
        s += line((0, 0), c, paint.second, max(1.6, L * 0.05))
        s += circle(c, L * (0.16 if n == 4 else 0.12), "#20242a", None, extra=' opacity="0.18"')
        spin = (frame * 45 + (30 if i % 2 else 0)) % 180
        s += group(rr(0, 0, L * (0.28 if n == 4 else 0.22), max(1.4, L * 0.03), 1, "#2a2c30"), c[0], c[1], spin, rc=(0, 0))
        s += circle(c, max(1.4, L * 0.035), "#3a3c40", OUTLINE, 0.7)
    body = {"micro": 0.3, "fpv": 0.34, "transport": 0.3}.get(st, 0.3)
    s += rr(0, 0, L * body, W * body * 0.8, 3, paint.body)
    s += circle((L * body * 0.42, 0), max(1.2, L * 0.04), "#3a8ad0", OUTLINE, 0.7)
    if st == "fpv":
        s += rr(-L * 0.04, 0, L * 0.14, W * 0.12, 1, "#2a2c2e", OUTLINE, 0.8)  # battery strap
        s += line((-L * 0.12, 0), (-L * 0.26, -W * 0.08), OUTLINE, 1.0)  # antenna
        if spec.get("payload"):
            s += rr(L * 0.02, 0, L * 0.12, W * 0.1, 2, "#5a6040", OUTLINE, 0.9)  # payload under the frame
    if st == "transport":
        s += rr(0, 0, L * 0.26, W * 0.22, 2, paint.mark, OUTLINE, 1.1)  # cargo pod
    if st == "ew":
        for k in (-1, 1):
            s += line((0, k * W * 0.08), (-L * 0.3, k * W * 0.2), OUTLINE, 1.0) + circle((-L * 0.3, k * W * 0.2), 1.4, "#2a2c2e", None)
        s += rr(0, 0, L * 0.1, W * 0.1, 1, paint.mark, OUTLINE, 0.8)
    if st != "transport":
        s += rr(-L * 0.08, 0, max(2, L * 0.04), W * 0.12, 1, paint.mark, None)
    return s + damage_layer(seed, L * 0.3, W * 0.26, dmg)


def fixed_drone(spec, paint, frame, moving, dmg, seed):
    """Fixed-wing drones: combat (swept, missiles), male (long straight wings, pusher prop, satellite dome),
    stealth (flying wing), relay (antennas), ew (pods). The pusher propeller turns in « move »."""
    L, W = spec["L"] * PPM, spec["W"] * PPM
    st = spec.get("style", "male")
    s = ""
    if st == "stealth":
        s += poly([(L * 0.5, 0), (-L * 0.4, -W * 0.5), (-L * 0.5, -W * 0.36), (-L * 0.32, -W * 0.16), (-L * 0.46, 0), (-L * 0.32, W * 0.16), (-L * 0.5, W * 0.36), (-L * 0.4, W * 0.5)],
                  paint.body, OUTLINE, 1.5)
        s += poly([(L * 0.38, 0), (-L * 0.2, -W * 0.14), (-L * 0.3, 0), (-L * 0.2, W * 0.14)], shade(paint.body, 0.1), None)
        return s + damage_layer(seed, L * 0.6, W * 0.4, dmg)
    sweep = 0.12 if st == "combat" else 0.0
    wing = [(L * 0.06, -W * 0.04), (L * 0.06 - L * sweep, -W / 2), (-L * 0.04 - L * sweep, -W / 2), (-L * 0.06, -W * 0.04)]
    s += poly(wing + [(x, -y) for x, y in reversed(wing)], paint.second, OUTLINE, 1.3)
    s += poly([(-L * 0.38, 0), (-L * 0.48, -W * 0.12), (-L * 0.5, -W * 0.1), (-L * 0.44, 0), (-L * 0.5, W * 0.1), (-L * 0.48, W * 0.12)], paint.second, OUTLINE, 1.1)  # V-tail
    s += blob([(L * 0.5, 0), (L * 0.36, -W * 0.05), (-L * 0.44, -W * 0.03), (-L * 0.46, 0), (-L * 0.44, W * 0.03), (L * 0.36, W * 0.05)], paint.body, OUTLINE, 1.4, tension=0.25)
    if st == "male":
        s += circle((L * 0.36, 0), W * 0.045, shade(paint.body, 0.15), OUTLINE, 1.0)  # satellite dome
        s += circle((L * 0.2, W * 0.03), W * 0.025, "#2a2c2e", OUTLINE, 0.8)  # sensor ball
    if st == "combat":
        for side in (-1, 1):
            for k in (0.14, 0.24):
                s += rr(L * 0.0 - L * sweep * k * 2, side * W * k, L * 0.16, W * 0.022, 1, "#d8dde2", OUTLINE, 0.8)  # missiles
    if st in ("relay", "ew"):
        for side in (-1, 1):
            s += line((-L * 0.1, side * W * 0.04), (-L * 0.24, side * W * 0.12), OUTLINE, 1.1)
        if st == "ew":
            for side in (-1, 1):
                s += rr(L * 0.02, side * W * 0.3, L * 0.14, W * 0.04, 2, paint.mark, OUTLINE, 0.9)  # jammer pods
        else:
            s += circle((0, 0), W * 0.05, paint.mark, OUTLINE, 0.9)
    # pusher propeller
    a = frame * 45 if moving else 20
    s += group(rr(0, 0, 3, W * 0.12, 1, "#2a2c30"), -L * 0.47, 0, a, rc=(0, 0)) if st != "combat" else ""
    if moving and st == "combat":
        s += poly([(-L * 0.46, -W * 0.02), (-L * 0.46 - 6 - (frame % 2) * 3, 0), (-L * 0.46, W * 0.02)], "#ffb84a", None)
    s += rr(-L * 0.2, W * 0.02, L * 0.05, W * 0.02, 1, paint.mark, None)
    return s + damage_layer(seed, L * 0.6, W * 0.2, dmg)


DRAW = {"heli2": heli2, "tiltrotor": tiltrotor, "jet2": jet2, "multirotor": multirotor, "fixed_drone": fixed_drone}
