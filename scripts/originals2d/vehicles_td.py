"""Vehicles seen from above (2D top-down, 32 px = 1 m). Front = +x; WarLike Engine rotates the sprite.

Every vehicle is an animated sheet: idle / move (tracks, wheels, rotors, wake) / damaged
variants / destroyed wreck. Turrets, rotors and excavator arms are separate sheets with their
own pivot so they can turn independently. Paint is split into three material slots
(body paint, secondary, markings) for faction recolouring.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from core import (OUTLINE, blob, circle, ellipse, f, group, line, poly, polyline, rect, rng, shade, mix)

PPM = 32  # top-down scale
K1, K2, K3 = "#ff0000", "#00ff00", "#0000ff"


@dataclass
class Paint:
    body: str
    second: str
    mark: str


def rr(cx, cy, L, W, r, fill, stroke=OUTLINE, sw=1.5, extra=""):
    return rect(cx - L / 2, cy - W / 2, L, W, fill, stroke, sw, r=r, extra=extra)


def damage_layer(seed, L, W, level):
    """Scorches, dents and holes inside the hull footprint (level 1 = damaged, 2 = wreck)."""
    if level <= 0:
        return ""
    r = rng("dmg", seed, level)
    s = ""
    for _ in range(4 + 5 * level):
        x, y = r.uniform(-0.42, 0.42) * L, r.uniform(-0.36, 0.36) * W
        rad = r.uniform(0.04, 0.1 + 0.05 * level) * W
        pts = [(x + math.cos(a) * rad * r.uniform(0.6, 1.4), y + math.sin(a) * rad * r.uniform(0.6, 1.4)) for a in [k * math.pi / 3.5 for k in range(7)]]
        s += blob(pts, "#1a1410", None, extra=f' opacity="{f(0.35 + 0.2 * level)}"')
    for _ in range(2 + 2 * level):
        x, y = r.uniform(-0.38, 0.38) * L, r.uniform(-0.3, 0.3) * W
        s += circle((x, y), r.uniform(0.6, 1.6), "#0c0a08", None)
        s += polyline([(x, y), (x + r.uniform(-4, 4), y + r.uniform(-4, 4))], "#d8d0c0", 0.7, extra=' opacity="0.6"')
    if level >= 2:
        s += rect(-L / 2, -W / 2, L, W, "#2a1a10", None, r=3, extra=' opacity="0.45"')
        for _ in range(5):
            x, y = r.uniform(-0.4, 0.4) * L, r.uniform(-0.35, 0.35) * W
            s += circle((x, y), r.uniform(2, 5), "#8a4a1c", None, extra=' opacity="0.5"')  # rust
    return s


def smoke(seed, frame, x, y, level):
    if level <= 0:
        return ""
    r = rng("smoke", seed)
    s = ""
    for k in range(3 + 2 * level):
        t = ((frame / 4) + k / (3 + 2 * level)) % 1
        px, py = x - t * 18 * level + r.uniform(-3, 3), y - t * 6 + r.uniform(-3, 3)
        rad = 3 + t * 7 * level
        s += circle((px, py), rad, "#3a3634" if level == 2 else "#6a6662", None, extra=f' opacity="{f(0.55 * (1 - t))}"')
    if level == 2:
        for k in range(3):
            fl = (frame + k) % 4
            s += blob([(x + k * 4 - 6, y + 2), (x + k * 4 - 4, y - 5 - fl * 1.5), (x + k * 4 - 2, y + 2)], "#ff8a2a", None, extra=' opacity="0.85"')
    return s


# --------------------------------------------------------------------------- archetypes
# Each drawer returns the svg of the hull centred on (0, 0), front toward +x.


def tracks(L, W, tw, frame, color="#2a2a2a", moving=True):
    s = ""
    for side in (-1, 1):
        y = side * (W / 2 - tw / 2)
        s += rr(0, y, L, tw, 3, color)
        step = 5.0
        off = (frame % 4) * step / 4 if moving else 0
        n = int(L / step)
        for i in range(n + 1):
            x = -L / 2 + 2 + ((i * step + off) % (L - 4))
            s += line((x, y - tw / 2 + 1.2), (x, y + tw / 2 - 1.2), "#4a4a48", 1.4)
    return s


def wheels(xs, W, wl, ww, frame, steer=0.0, color="#1e1e20"):
    s = ""
    for i, x in enumerate(xs):
        for side in (-1, 1):
            y = side * (W / 2 - ww * 0.15)
            ang = steer if i == 0 else 0
            tread = "".join(line((-wl / 2 + 1 + ((k * 3 + frame * 0.75) % (wl - 2)), -ww / 2 + 0.8), (-wl / 2 + 1 + ((k * 3 + frame * 0.75) % (wl - 2)), ww / 2 - 0.8), "#3c3c3e", 0.9) for k in range(int(wl / 3)))
            s += group(rr(0, 0, wl, ww, 2, color) + tread, x, y, ang, rc=(0, 0))
    return s


def tank_hull(spec, paint: Paint, frame, moving, dmg, seed):
    L, W = spec["L"] * PPM, spec["W"] * PPM
    tw = W * 0.22
    s = tracks(L, W, tw, frame, moving=moving)
    hull = [(L / 2, -W / 2 + tw * 0.8), (L / 2 + 2, 0), (L / 2, W / 2 - tw * 0.8), (-L / 2, W / 2 - tw * 0.7), (-L / 2, -W / 2 + tw * 0.7)]
    s += rr(0, 0, L * 0.98, W - tw * 1.2, 4, paint.body)
    s += rr(-L * 0.02, 0, L * 0.86, W - tw * 2.0, 3, shade(paint.body, 0.12), None)
    # front glacis + rear deck grilles
    s += poly([(L * 0.49, -W / 2 + tw), (L * 0.38, -W / 2 + tw * 1.3), (L * 0.38, W / 2 - tw * 1.3), (L * 0.49, W / 2 - tw)], shade(paint.body, -0.12), OUTLINE, 1.1)
    for i in range(5):
        x = -L * 0.44 + i * L * 0.04
        s += line((x, -W * 0.18), (x, W * 0.18), shade(paint.body, -0.35), 1.6)
    # fenders / side skirts in the secondary paint
    for side in (-1, 1):
        s += rr(0, side * (W / 2 - tw * 0.55), L * 0.9, tw * 0.5, 2, paint.second, OUTLINE, 1.1)
    # storage boxes, lights, tow hooks
    s += rr(-L * 0.36, -W * 0.28, L * 0.1, W * 0.12, 1.5, shade(paint.second, -0.1), OUTLINE, 1.0)
    s += rr(-L * 0.36, W * 0.28, L * 0.1, W * 0.12, 1.5, shade(paint.second, -0.1), OUTLINE, 1.0)
    for side in (-1, 1):
        s += circle((L * 0.47, side * W * 0.28), 1.8, "#f4f0c8", OUTLINE, 0.8)
    # markings (ID panel / chevrons)
    s += rr(L * 0.3, 0, L * 0.06, W * 0.34, 1, paint.mark, OUTLINE, 0.9)
    s += damage_layer(seed, L, W, dmg)
    return s


def turret(spec, paint: Paint, frame, fire, dmg, seed):
    """Turret centred on its rotation pivot (0, 0); barrel toward +x."""
    L, W = spec["L"] * PPM, spec["W"] * PPM
    kind = spec.get("turret", "tank")
    tr = spec.get("turret_size", 0.42) * W
    recoil = [0, 5, 3, 1][fire] if fire else 0
    s = ""
    if kind == "tank":
        bl = spec.get("barrel", 0.55) * L
        bw = spec.get("barrel_w", 0.07) * W
        s += rr(bl / 2 + tr * 0.4 - recoil, 0, bl, bw, 1.5, shade(paint.body, -0.1))
        if spec.get("muzzle_brake", True):
            s += rr(bl + tr * 0.4 - recoil - 2, 0, 6, bw * 1.7, 1, shade(paint.body, -0.25))
        s += blob([(tr * 1.0, -tr * 0.55), (tr * 0.7, -tr * 0.9), (-tr * 0.9, -tr * 0.85), (-tr * 1.15, -tr * 0.3), (-tr * 1.15, tr * 0.3),
                   (-tr * 0.9, tr * 0.85), (tr * 0.7, tr * 0.9), (tr * 1.0, tr * 0.55)], paint.body, OUTLINE, 1.6, tension=0.25)
        s += blob([(tr * 0.6, -tr * 0.4), (-tr * 0.7, -tr * 0.55), (-tr * 0.8, tr * 0.5), (tr * 0.6, tr * 0.45)], shade(paint.body, 0.12), None, tension=0.3)
        s += circle((-tr * 0.3, -tr * 0.35), tr * 0.26, shade(paint.body, -0.08), OUTLINE, 1.2)  # commander hatch
        s += circle((-tr * 0.3, -tr * 0.35), tr * 0.12, shade(paint.body, -0.3), None)
        s += rr(-tr * 0.2, tr * 0.42, tr * 0.5, tr * 0.22, 1, paint.second, OUTLINE, 1.0)  # sight / box
        s += rr(-tr * 1.05, 0, tr * 0.24, tr * 1.1, 1.5, paint.second, OUTLINE, 1.0)  # bustle rack
        s += line((-tr * 0.75, -tr * 0.6), (-tr * 1.5, -tr * 0.9), OUTLINE, 1.0)  # antenna
        s += rr(tr * 0.1, -tr * 0.6, tr * 0.3, tr * 0.12, 1, paint.mark, OUTLINE, 0.8)
    elif kind == "ifv":
        s += rr(tr * 1.1 - recoil, -tr * 0.12, tr * 1.8, tr * 0.14, 1, "#3a3d36")
        s += rr(tr * 0.1, 0, tr * 1.6, tr * 1.3, 3, paint.body)
        s += rr(-tr * 0.2, tr * 0.5, tr * 0.6, tr * 0.24, 1, paint.second, OUTLINE, 1.0)
        s += circle((-tr * 0.3, -tr * 0.25), tr * 0.22, shade(paint.body, -0.1), OUTLINE, 1.0)
    elif kind == "aa":
        for side in (-1, 1):
            s += rr(tr * 1.2 - recoil, side * tr * 0.5, tr * 1.6, tr * 0.12, 1, "#3a3d36")
        s += rr(0, 0, tr * 1.7, tr * 1.6, 4, paint.body)
        s += circle((-tr * 0.6, 0), tr * 0.45, paint.second, OUTLINE, 1.2)  # radar dish
        a = frame * 45
        s += group(rr(0, 0, tr * 0.2, tr * 0.9, 1, "#d8dde2"), -tr * 0.6, 0, a, rc=(0, 0))
    elif kind == "artillery":
        bl = spec.get("barrel", 0.7) * L
        s += rr(bl / 2 + tr * 0.6 - recoil, 0, bl, 0.08 * W, 1.5, shade(paint.body, -0.1))
        s += rr(bl + tr * 0.6 - recoil - 3, 0, 7, 0.14 * W, 1, shade(paint.body, -0.25))
        s += rr(-tr * 0.2, 0, tr * 2.4, tr * 1.7, 4, paint.body)
        s += rr(-tr * 0.6, 0, tr * 1.2, tr * 1.3, 2, shade(paint.body, 0.12), None)
        s += rr(-tr * 0.3, tr * 0.6, tr * 0.6, tr * 0.2, 1, paint.mark, OUTLINE, 0.8)
    elif kind == "mg":  # small remote weapon station
        s += rr(tr * 0.9 - recoil, 0, tr * 1.4, tr * 0.16, 1, "#2b2d31")
        s += rr(0, 0, tr * 0.9, tr * 0.8, 2, paint.body)
        s += rr(0.1 * tr, tr * 0.35, tr * 0.4, tr * 0.2, 1, "#2b2d31", OUTLINE, 0.9)
    elif kind == "crane":
        s += rr(tr * 1.2, 0, tr * 2.6, tr * 0.3, 1, "#d8b040")
        s += rr(0, 0, tr * 1.2, tr * 1.2, 3, paint.body)
        s += circle((tr * 2.4, 0), tr * 0.18, "#2a2a2a", OUTLINE, 1.0)
    elif kind == "launcher":
        s += rr(0, 0, tr * 2.4, tr * 1.8, 2, paint.second)
        for i in range(4):
            for j in range(3):
                s += circle((-tr * 0.8 + i * tr * 0.52, -tr * 0.52 + j * tr * 0.52), tr * 0.18, "#1f2022", OUTLINE, 0.8)
    if fire:
        if kind in ("tank", "artillery"):
            bl = spec.get("barrel", 0.55 if kind == "tank" else 0.7) * L
            x0 = bl + tr * (0.4 if kind == "tank" else 0.6) - recoil + 4
            if fire == 1:
                s += blob([(x0, -3), (x0 + 10, -9), (x0 + 22, 0), (x0 + 10, 9), (x0, 3)], "#ffd75a", None)
                s += circle((x0 + 6, 0), 4, "#fff6d0", None)
            s += circle((x0 + 4 + fire * 4, 0), 5 + fire * 3, "#bdb6aa", None, extra=f' opacity="{f(0.6 - fire * 0.12)}"')
        elif kind in ("ifv", "aa", "mg"):
            if fire in (1, 3):
                for side in ((-1, 1) if kind == "aa" else (0,)):
                    y0 = side * tr * 0.5 if kind == "aa" else (-tr * 0.12 if kind == "ifv" else 0)
                    x0 = tr * (2.0 if kind == "aa" else 2.0 if kind == "ifv" else 1.6)
                    s += poly([(x0, y0 - 2), (x0 + 9, y0), (x0, y0 + 2)], "#ffd75a", None)
    s += damage_layer(seed + "t", tr * 2, tr * 2, dmg)
    return s


def wheeled_armor(spec, paint, frame, moving, dmg, seed):
    L, W = spec["L"] * PPM, spec["W"] * PPM
    axles = spec.get("axles", 4)
    xs = [L * (0.34 - i * 0.68 / (axles - 1)) for i in range(axles)]
    s = wheels(xs, W, W * 0.3, W * 0.2, frame if moving else 0)
    s += blob([(L / 2, -W * 0.32), (L / 2 + 3, 0), (L / 2, W * 0.32), (L * 0.36, W * 0.44), (-L / 2, W * 0.42), (-L / 2 - 1, 0), (-L / 2, -W * 0.42), (L * 0.36, -W * 0.44)],
              paint.body, OUTLINE, 1.6, tension=0.15)
    s += blob([(L * 0.4, -W * 0.26), (L * 0.42, 0), (L * 0.4, W * 0.26), (-L * 0.44, W * 0.32), (-L * 0.44, -W * 0.32)], shade(paint.body, 0.12), None, tension=0.15)
    s += poly([(L * 0.47, -W * 0.3), (L * 0.36, -W * 0.36), (L * 0.36, W * 0.36), (L * 0.47, W * 0.3)], shade(paint.body, -0.1), OUTLINE, 1.0)
    for i, (x, y) in enumerate([(-L * 0.2, -W * 0.2), (-L * 0.2, W * 0.2), (-L * 0.38, 0)]):
        s += rr(x, y, W * 0.22, W * 0.2, 2, shade(paint.body, -0.06), OUTLINE, 1.0)
    s += rr(L * 0.1, -W * 0.36, L * 0.3, W * 0.1, 1, paint.second, OUTLINE, 1.0)
    s += rr(L * 0.1, W * 0.36, L * 0.3, W * 0.1, 1, paint.second, OUTLINE, 1.0)
    s += rr(-L * 0.05, 0, L * 0.06, W * 0.3, 1, paint.mark, OUTLINE, 0.8)
    for side in (-1, 1):
        s += circle((L * 0.47, side * W * 0.3), 1.8, "#f4f0c8", OUTLINE, 0.8)
    s += damage_layer(seed, L, W, dmg)
    return s


def truck(spec, paint, frame, moving, dmg, seed):
    L, W = spec["L"] * PPM, spec["W"] * PPM
    axles = spec.get("axles", 3)
    xs = [L * 0.33] + [L * (-0.05 - i * 0.18) for i in range(axles - 1)]
    s = wheels(xs, W, W * 0.3, W * 0.2, frame if moving else 0, steer=0)
    cab = spec.get("cab", 0.26)
    # cargo bed / box / tank
    cargo = spec.get("cargo", "canvas")
    cx0, cx1 = -L / 2, L / 2 - cab * L - 2
    if cargo == "canvas":
        s += rr((cx0 + cx1) / 2, 0, cx1 - cx0, W * 0.92, 4, paint.second)
        for i in range(5):
            x = cx0 + (i + 0.5) * (cx1 - cx0) / 5
            s += line((x, -W * 0.44), (x, W * 0.44), shade(paint.second, -0.25), 1.6)
    elif cargo == "box":
        s += rr((cx0 + cx1) / 2, 0, cx1 - cx0, W * 0.94, 2, paint.second)
        s += rr((cx0 + cx1) / 2, 0, (cx1 - cx0) * 0.9, W * 0.7, 1, shade(paint.second, 0.1), None)
        s += rr((cx0 + cx1) / 2, 0, (cx1 - cx0) * 0.5, W * 0.18, 1, paint.mark, None)
    elif cargo == "tank":
        s += rr((cx0 + cx1) / 2, 0, cx1 - cx0, W * 0.86, W * 0.42, paint.second)
        s += line((cx0 + 6, 0), (cx1 - 6, 0), shade(paint.second, 0.3), 2)
        s += circle(((cx0 + cx1) / 2, 0), 3, shade(paint.second, -0.3), OUTLINE, 1.0)
    elif cargo == "flat":
        s += rr((cx0 + cx1) / 2, 0, cx1 - cx0, W * 0.9, 1, "#6a5a48")
        for i in range(3):
            s += rr(cx0 + 10 + i * 18, 0, 14, W * 0.5, 1, "#c79a5b", OUTLINE, 1.0)
    elif cargo == "dump":
        s += rr((cx0 + cx1) / 2, 0, cx1 - cx0, W * 0.94, 3, paint.second)
        s += rr((cx0 + cx1) / 2, 0, (cx1 - cx0) * 0.86, W * 0.74, 2, "#7a6a54", None)
    elif cargo == "crane":
        s += rr((cx0 + cx1) / 2, 0, cx1 - cx0, W * 0.9, 2, paint.second)
        s += rr((cx0 + cx1) / 2 + 6, 0, (cx1 - cx0) * 0.9, W * 0.2, 1, "#d8b040", OUTLINE, 1.2)
    # cab
    s += rr(L / 2 - cab * L / 2, 0, cab * L, W * 0.96, 4, paint.body)
    s += rr(L / 2 - cab * L * 0.62, 0, cab * L * 0.5, W * 0.8, 2, shade(paint.body, 0.12), None)
    s += rr(L / 2 - cab * L * 0.14, 0, cab * L * 0.16, W * 0.78, 1.5, "#9fc8e0", OUTLINE, 1.0)  # windshield
    for side in (-1, 1):
        s += rr(L / 2 - cab * L * 0.25, side * (W * 0.5 + 2), 3, 4, 1, "#2a2a2a", OUTLINE, 0.8)  # mirrors
        s += circle((L / 2 - 1, side * W * 0.36), 1.8, "#f4f0c8", OUTLINE, 0.8)
    if spec.get("beacon"):
        s += rr(L / 2 - cab * L * 0.5, 0, 4, W * 0.5, 1, spec["beacon"], OUTLINE, 0.8)
    s += damage_layer(seed, L, W, dmg)
    return s


def car(spec, paint, frame, moving, dmg, seed):
    L, W = spec["L"] * PPM, spec["W"] * PPM
    style = spec.get("style", "sedan")
    s = wheels([L * 0.31, -L * 0.3], W, W * 0.24, W * 0.14, frame if moving else 0)
    nose = {"sports": 0.18, "suv": 0.08, "city": 0.06, "sedan": 0.12, "van": 0.04, "future": 0.2}.get(style, 0.1)
    body = [(L / 2, -W * 0.36), (L / 2 + 1, 0), (L / 2, W * 0.36), (L * 0.4, W * 0.48), (-L * 0.44, W * 0.48), (-L / 2, W * 0.4),
            (-L / 2 - 1, 0), (-L / 2, -W * 0.4), (-L * 0.44, -W * 0.48), (L * 0.4, -W * 0.48)]
    s += blob(body, paint.body, OUTLINE, 1.6, tension=0.3)
    s += blob([(x * 0.92, y * 0.8) for x, y in body], shade(paint.body, 0.14), None, tension=0.3)
    # glasshouse
    gx0 = L * (0.5 - nose - 0.2)
    roof_len = {"sports": 0.26, "suv": 0.42, "city": 0.36, "sedan": 0.34, "van": 0.58, "future": 0.3}.get(style, 0.34) * L
    s += rr(gx0 - roof_len / 2, 0, roof_len + L * 0.14, W * 0.74, 5, "#4a6a84", OUTLINE, 1.2)
    s += rr(gx0 - roof_len / 2 - L * 0.01, 0, roof_len, W * 0.7, 4, paint.second, OUTLINE, 1.0)  # roof
    s += polyline([(gx0 + roof_len * 0.45, -W * 0.3), (gx0 + roof_len * 0.6, W * 0.25)], "#c8e2f2", 1.2, extra=' opacity="0.7"')
    for side in (-1, 1):
        s += rr(gx0 + roof_len * 0.55, side * (W * 0.5 + 1.5), 3, 3.4, 1, paint.body, OUTLINE, 0.8)  # mirrors
        s += rr(L * 0.48, side * W * 0.3, 2.5, W * 0.16, 1, "#f4f0c8", OUTLINE, 0.8)
        s += rr(-L * 0.49, side * W * 0.3, 2, W * 0.14, 1, "#d83a2a", OUTLINE, 0.8)
    if spec.get("stripe"):
        s += rr(0, 0, L * 0.98, W * 0.12, 1, paint.mark, None)
    if spec.get("lightbar"):
        cols = spec["lightbar"]
        on = frame % 2
        s += rr(gx0 - roof_len * 0.1, -W * 0.14, 4, W * 0.24, 1, cols[0] if on else shade(cols[0], -0.5), OUTLINE, 0.8)
        s += rr(gx0 - roof_len * 0.1, W * 0.14, 4, W * 0.24, 1, cols[1] if not on else shade(cols[1], -0.5), OUTLINE, 0.8)
    if spec.get("roofsign"):
        s += rr(gx0 - roof_len * 0.2, 0, 5, W * 0.36, 1, spec["roofsign"], OUTLINE, 0.9)
    if spec.get("cross"):
        c = spec["cross"]
        s += rr(gx0 - roof_len * 0.4, 0, 3, 10, 0, c, None) + rr(gx0 - roof_len * 0.4, 0, 10, 3, 0, c, None)
    if style == "future":
        for side in (-1, 1):
            s += rr(-L * 0.1, side * W * 0.5, L * 0.6, 3, 1.5, "#62f0e4", None, extra=' opacity="0.8"')
    s += damage_layer(seed, L, W, dmg)
    return s


def bike(spec, paint, frame, moving, dmg, seed):
    L, W = spec["L"] * PPM, spec["W"] * PPM
    kind = spec.get("style", "moto")
    s = ""
    wl = L * 0.3
    for x in (L * 0.34, -L * 0.34):
        s += rr(x, 0, wl, W * (0.18 if kind == "bicycle" else 0.3), 2, "#1e1e20")
        if moving:
            s += line((x - wl / 2 + 1 + (frame * 2) % (wl - 2), -1), (x - wl / 2 + 1 + (frame * 2) % (wl - 2), 1), "#4a4a4c", 1.0)
    if kind == "bicycle":
        s += line((L * 0.34, 0), (-L * 0.34, 0), paint.body, 2.4)
        s += line((L * 0.3, -W * 0.45), (L * 0.3, W * 0.45), "#2a2a2a", 1.8)
        s += rr(-L * 0.12, 0, 6, 3.4, 1, paint.second, OUTLINE, 0.8)
    else:
        s += blob([(L * 0.3, -W * 0.18), (L * 0.36, 0), (L * 0.3, W * 0.18), (-L * 0.3, W * 0.22), (-L * 0.36, 0), (-L * 0.3, -W * 0.22)], paint.body, OUTLINE, 1.4, tension=0.3)
        s += rr(-L * 0.1, 0, L * 0.32, W * 0.3, 3, paint.second, OUTLINE, 1.0)  # seat
        s += line((L * 0.26, -W * 0.48), (L * 0.26, W * 0.48), "#2a2a2a", 2.0)
        s += circle((L * 0.4, 0), 1.6, "#f4f0c8", OUTLINE, 0.6)
    s += damage_layer(seed, L * 0.8, W * 0.5, dmg)
    return s


def bus(spec, paint, frame, moving, dmg, seed):
    L, W = spec["L"] * PPM, spec["W"] * PPM
    s = wheels([L * 0.32, -L * 0.25], W, W * 0.22, W * 0.14, frame if moving else 0)
    s += rr(0, 0, L, W, 6, paint.body)
    s += rr(0, 0, L * 0.94, W * 0.8, 4, shade(paint.body, 0.1), None)
    for i in range(4):
        s += rr(-L * 0.3 + i * L * 0.18, 0, L * 0.12, W * 0.5, 2, "#d8dde2", OUTLINE, 1.0)  # roof units
    s += rr(L * 0.47, 0, L * 0.05, W * 0.82, 2, "#4a6a84", OUTLINE, 1.0)
    s += rr(0, -W * 0.42, L * 0.86, W * 0.08, 1, paint.mark, None)
    s += rr(0, W * 0.42, L * 0.86, W * 0.08, 1, paint.mark, None)
    if spec.get("tram"):
        s += line((0, -W * 0.2), (0, W * 0.2), "#2a2a2a", 2.0) + line((-W * 0.2, 0), (W * 0.2, 0), "#2a2a2a", 2.0)
    s += damage_layer(seed, L, W, dmg)
    return s


def tractor(spec, paint, frame, moving, dmg, seed):
    L, W = spec["L"] * PPM, spec["W"] * PPM
    s = wheels([L * 0.3], W * 0.8, W * 0.26, W * 0.16, frame if moving else 0)
    s += wheels([-L * 0.26], W * 1.06, W * 0.44, W * 0.26, frame if moving else 0)
    s += rr(L * 0.14, 0, L * 0.62, W * 0.42, 4, paint.body)
    s += rr(-L * 0.22, 0, L * 0.4, W * 0.64, 3, paint.second)
    s += rr(-L * 0.22, 0, L * 0.3, W * 0.5, 2, "#4a6a84", OUTLINE, 1.0)
    s += rr(-L * 0.22, 0, L * 0.22, W * 0.42, 2, paint.second, OUTLINE, 1.0)
    s += circle((L * 0.24, -W * 0.08), 2.4, "#2a2a2a", OUTLINE, 0.8)  # exhaust
    s += damage_layer(seed, L, W * 0.7, dmg)
    return s


def excavator_body(spec, paint, frame, moving, dmg, seed):
    L, W = spec["L"] * PPM, spec["W"] * PPM
    s = tracks(L * 0.8, W, W * 0.24, frame, moving=moving)
    s += rr(-L * 0.04, 0, L * 0.6, W * 0.82, 5, paint.body)
    s += rr(-L * 0.2, 0, L * 0.24, W * 0.7, 3, shade(paint.body, -0.1), OUTLINE, 1.0)
    s += rr(L * 0.12, -W * 0.22, L * 0.2, W * 0.32, 2, "#4a6a84", OUTLINE, 1.0)
    s += rr(-L * 0.3, 0, L * 0.06, W * 0.8, 1, paint.mark, None)
    s += damage_layer(seed, L * 0.6, W * 0.8, dmg)
    return s


def excavator_arm(spec, paint, frame, fire, dmg, seed):
    L = spec["L"] * PPM
    reach = [0.0, 0.25, 0.55, 0.3][fire] if fire else 0
    s = rr(L * 0.32, 0, L * 0.6, 8, 2, paint.body)
    s += rr(L * 0.6 + reach * 10, 0, L * 0.3, 6, 2, paint.body)
    s += rr(L * 0.76 + reach * 14, 0, 12, 16, 2, "#4a4a48")
    for k in range(4):
        s += rr(L * 0.76 + reach * 14 + 6, -6 + k * 4, 3, 2, 0.5, "#8a8a88", None)
    return s


def heli(spec, paint, frame, moving, dmg, seed):
    L, W = spec["L"] * PPM, spec["W"] * PPM
    attack = spec.get("style") == "attack"
    s = rr(-L * 0.32, 0, L * 0.48, W * 0.1, 2, paint.body)  # tail boom
    s += rr(-L * 0.54, 0, L * 0.06, W * 0.36, 1, paint.body)  # tail fin
    s += circle((-L * 0.55, W * 0.16), W * 0.08, "#2a2a2a", OUTLINE, 0.8)
    body_w = W * (0.26 if attack else 0.42)
    s += blob([(L * 0.42, 0), (L * 0.3, -body_w / 2), (-L * 0.12, -body_w / 2), (-L * 0.16, 0), (-L * 0.12, body_w / 2), (L * 0.3, body_w / 2)], paint.body, OUTLINE, 1.6, tension=0.35)
    s += blob([(L * 0.4, 0), (L * 0.26, -body_w * 0.36), (L * 0.1, -body_w * 0.36), (L * 0.1, body_w * 0.36), (L * 0.26, body_w * 0.36)], "#4a6a84", OUTLINE, 1.1, tension=0.35)
    if attack:
        for side in (-1, 1):
            s += rr(-L * 0.02, side * W * 0.26, L * 0.1, W * 0.28, 1, paint.second, OUTLINE, 1.0)
            for k in range(2):
                s += rr(L * 0.02, side * (W * 0.32 + k * 3), L * 0.16, 3, 1, "#4a5236", OUTLINE, 0.8)
    else:
        for side in (-1, 1):
            s += rr(0, side * body_w * 0.52, L * 0.3, 3, 1, paint.second, OUTLINE, 0.9)  # skids / doors
    s += rr(-L * 0.04, 0, L * 0.05, body_w * 0.5, 1, paint.mark, None)
    s += damage_layer(seed, L * 0.5, body_w, dmg)
    return s


def rotor(spec, paint, frame, fire, dmg, seed):
    """Main rotor centred on its hub; 4 frames of rotation + motion blur disc when moving."""
    R = spec.get("rotor", 0.48) * spec["L"] * PPM
    blades = spec.get("blades", 4)
    a0 = frame * (90 / blades) if fire is not None else 0
    s = ""
    if fire:  # 'fire' reused as 'spinning fast'
        s += circle((0, 0), R, "#20242a", None, extra=' opacity="0.16"')
    for b in range(blades):
        a = a0 + b * 360 / blades
        s += group(rr(R / 2, 0, R, 4, 1.5, "#2a2c30") + rr(R * 0.96, 0, 4, 4, 1, "#d8d040", None), 0, 0, a, rc=(0, 0))
    s += circle((0, 0), 4, "#3a3c40", OUTLINE, 1.0)
    return s


def jet(spec, paint, frame, moving, dmg, seed):
    L, W = spec["L"] * PPM, spec["W"] * PPM
    transport = spec.get("style") == "transport"
    s = ""
    if transport:
        s += poly([(L * 0.08, 0), (-L * 0.08, -W / 2), (-L * 0.16, -W / 2), (-L * 0.06, 0), (-L * 0.16, W / 2), (-L * 0.08, W / 2)], paint.second, OUTLINE, 1.4)
        for side in (-1, 1):
            for k in (0.22, 0.36):
                s += rr(-L * 0.02, side * W * k, L * 0.12, W * 0.05, 2, "#4a4e52", OUTLINE, 1.0)
        s += poly([(-L * 0.38, 0), (-L * 0.46, -W * 0.18), (-L * 0.5, -W * 0.18), (-L * 0.46, 0), (-L * 0.5, W * 0.18), (-L * 0.46, W * 0.18)], paint.second, OUTLINE, 1.2)
        s += rr(0, 0, L * 0.94, W * 0.13, W * 0.06, paint.body)
        s += blob([(L * 0.47, 0), (L * 0.42, -W * 0.03), (L * 0.42, W * 0.03)], "#4a6a84", OUTLINE, 1.0)
    else:
        s += poly([(L * 0.12, -W * 0.06), (-L * 0.22, -W / 2), (-L * 0.32, -W / 2), (-L * 0.26, -W * 0.06), (-L * 0.26, W * 0.06), (-L * 0.32, W / 2),
                   (-L * 0.22, W / 2), (L * 0.12, W * 0.06)], paint.second, OUTLINE, 1.4)
        s += poly([(-L * 0.36, 0), (-L * 0.48, -W * 0.22), (-L * 0.5, -W * 0.22), (-L * 0.46, 0), (-L * 0.5, W * 0.22), (-L * 0.48, W * 0.22)], paint.second, OUTLINE, 1.2)
        s += blob([(L * 0.5, 0), (L * 0.3, -W * 0.06), (-L * 0.46, -W * 0.08), (-L * 0.48, 0), (-L * 0.46, W * 0.08), (L * 0.3, W * 0.06)], paint.body, OUTLINE, 1.5, tension=0.2)
        s += blob([(L * 0.36, 0), (L * 0.24, -W * 0.035), (L * 0.12, -W * 0.03), (L * 0.12, W * 0.03), (L * 0.24, W * 0.035)], "#d8a03a", OUTLINE, 1.0, tension=0.3)
        if moving:
            fl = 6 + (frame % 2) * 4
            s += poly([(-L * 0.48, -W * 0.04), (-L * 0.48 - fl, 0), (-L * 0.48, W * 0.04)], "#ffb84a", None)
    s += rr(-L * 0.2, W * 0.32 if not transport else W * 0.3, L * 0.06, W * 0.08, 1, paint.mark, None)
    s += damage_layer(seed, L * 0.6, W * 0.3, dmg)
    return s


def drone(spec, paint, frame, moving, dmg, seed):
    L, W = spec["L"] * PPM, spec["W"] * PPM
    s = ""
    for sx in (-1, 1):
        for sy in (-1, 1):
            c = (sx * L * 0.32, sy * W * 0.32)
            s += line((0, 0), c, paint.second, 3)
            s += circle(c, L * 0.17, "#20242a", None, extra=' opacity="0.18"')
            a = (frame * 45 + (30 if sx * sy > 0 else 0)) % 180
            s += group(rr(0, 0, L * 0.32, 2.2, 1, "#2a2c30"), c[0], c[1], a, rc=(0, 0))
            s += circle(c, 2, "#3a3c40", OUTLINE, 0.8)
    s += rr(0, 0, L * 0.34, W * 0.26, 4, paint.body)
    s += circle((L * 0.14, 0), 2.4, "#3a8ad0", OUTLINE, 0.8)
    s += rr(-L * 0.08, 0, 3, W * 0.16, 1, paint.mark, None)
    s += damage_layer(seed, L * 0.3, W * 0.26, dmg)
    return s


def boat(spec, paint, frame, moving, dmg, seed):
    L, W = spec["L"] * PPM, spec["W"] * PPM
    style = spec.get("style", "patrol")
    s = ""
    if moving:
        for k in range(3):
            t = ((frame / 4) + k / 3) % 1
            x = -L / 2 - t * L * 0.4
            s += polyline([(x - 4, -W * (0.5 + t * 0.6)), (x + 6, -W * 0.3), (x + 6, W * 0.3), (x - 4, W * (0.5 + t * 0.6))], "#ffffff", 2.0, extra=f' opacity="{f(0.7 * (1 - t))}"')
        s += polyline([(L * 0.52, -W * 0.1), (L * 0.42, -W * 0.62)], "#ffffff", 1.6, extra=' opacity="0.7"') + polyline([(L * 0.52, W * 0.1), (L * 0.42, W * 0.62)], "#ffffff", 1.6, extra=' opacity="0.7"')
    hull = [(L * 0.52, 0), (L * 0.3, -W / 2), (-L / 2, -W * 0.46), (-L / 2, W * 0.46), (L * 0.3, W / 2)]
    if style == "sub":
        hull = [(L / 2, 0), (L * 0.3, -W / 2), (-L * 0.4, -W * 0.46), (-L / 2, 0), (-L * 0.4, W * 0.46), (L * 0.3, W / 2)]
        s += blob(hull, paint.body, OUTLINE, 1.6, tension=0.4)
        s += rr(L * 0.1, 0, L * 0.14, W * 0.42, 4, paint.second, OUTLINE, 1.2)  # sail
        s += poly([(-L * 0.46, 0), (-L * 0.54, -W * 0.5), (-L * 0.52, 0), (-L * 0.54, W * 0.5)], paint.second, OUTLINE, 1.0)
        s += damage_layer(seed, L * 0.8, W * 0.8, dmg)
        return s
    s += blob(hull, paint.body, OUTLINE, 1.6, tension=0.15)
    s += blob([(x * 0.94, y * 0.82) for x, y in hull], shade(paint.body, 0.14), None, tension=0.15)
    if style == "patrol":
        s += rr(L * 0.02, 0, L * 0.28, W * 0.56, 3, paint.second)
        s += rr(L * 0.13, 0, L * 0.05, W * 0.48, 1, "#4a6a84", OUTLINE, 1.0)
        s += rr(L * 0.36, 0, L * 0.08, W * 0.16, 1, "#3a3d36", OUTLINE, 1.0)  # gun
    elif style == "frigate":
        s += rr(-L * 0.06, 0, L * 0.34, W * 0.6, 3, paint.second)
        s += circle((L * 0.3, 0), W * 0.16, paint.second, OUTLINE, 1.2) + rr(L * 0.38, 0, L * 0.1, 3, 1, "#3a3d36")
        s += rr(-L * 0.06, 0, L * 0.08, W * 0.4, 2, "#d8dde2", OUTLINE, 1.0)  # radar mast
        s += rr(-L * 0.36, 0, L * 0.16, W * 0.6, 1, shade(paint.body, -0.1), OUTLINE, 1.0)  # helideck
        s += circle((-L * 0.36, 0), W * 0.18, "none", "#f2f2f2", 1.2)
    elif style == "transport":
        s += rr(-L * 0.34, 0, L * 0.2, W * 0.7, 3, paint.second)
        for i in range(4):
            for j in (-1, 1):
                s += rr(L * 0.06 + i * L * 0.1, j * W * 0.18, L * 0.08, W * 0.3, 1, ["#c03a2a", "#2f5aa8", "#e3a51c", "#3f7a3a"][(i + j) % 4], OUTLINE, 0.9)
    elif style == "civil":
        s += rr(-L * 0.12, 0, L * 0.3, W * 0.56, 4, paint.second)
        s += rr(-L * 0.02, 0, L * 0.06, W * 0.48, 1, "#4a6a84", OUTLINE, 1.0)
    s += rr(-L * 0.3, W * 0.36, L * 0.1, W * 0.08, 1, paint.mark, None)
    s += damage_layer(seed, L * 0.8, W * 0.7, dmg)
    return s


def rover(spec, paint, frame, moving, dmg, seed):
    L, W = spec["L"] * PPM, spec["W"] * PPM
    s = wheels([L * 0.32, 0, -L * 0.32], W, W * 0.26, W * 0.2, frame if moving else 0)
    s += rr(0, 0, L * 0.86, W * 0.62, 6, paint.body)
    s += rr(L * 0.2, 0, L * 0.28, W * 0.5, 4, "#5fb8e8", OUTLINE, 1.2)
    s += circle((-L * 0.22, 0), W * 0.16, paint.second, OUTLINE, 1.2)
    s += rr(-L * 0.22, 0, 2, W * 0.36, 0.5, "#d8dde2", OUTLINE, 0.6)
    s += rr(-L * 0.4, 0, L * 0.06, W * 0.44, 1, paint.mark, None)
    s += damage_layer(seed, L * 0.8, W * 0.6, dmg)
    return s


DRAW = {"tank": tank_hull, "wheeled": wheeled_armor, "truck": truck, "car": car, "bike": bike, "bus": bus, "tractor": tractor,
        "excavator": excavator_body, "heli": heli, "jet": jet, "drone": drone, "boat": boat, "rover": rover}
