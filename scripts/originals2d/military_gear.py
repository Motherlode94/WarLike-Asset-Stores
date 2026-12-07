"""Military kit for the side-view rig: fictional weapons, protective gear, helmets,
camouflage patterns and the soldier animation set (aim, shoot, reload…).

All weapons are generic fictional silhouettes (no real model is reproduced); faction
identities are suggested by camouflage palettes, helmet shapes and equipment layout,
never by real insignia or flags.
"""
from __future__ import annotations

import math
from dataclasses import replace

from core import OUTLINE, blob, circle, ellipse, f, group, line, poly, polyline, rect, rng, shade, mix

# --------------------------------------------------------------------------- camouflage


def camo_pattern(pid: str, colors: list, style: str, seed: str, size=36) -> str:
    """An SVG <pattern> tile. style: blotch | digital | stripe | snow | plain."""
    r = rng("camo", pid, seed)
    body = f'<rect width="{size}" height="{size}" fill="{colors[0]}"/>'
    if style == "plain":
        pass
    elif style == "digital":
        cell = size / 12
        for ci, c in enumerate(colors[1:]):
            for _ in range(26 - ci * 5):
                x, y = r.randrange(12), r.randrange(12)
                w, h = r.choice([1, 2, 2, 3]), r.choice([1, 1, 2])
                for dx in range(w):
                    for dy in range(h):
                        body += f'<rect x="{f(((x + dx) % 12) * cell)}" y="{f(((y + dy) % 12) * cell)}" width="{f(cell + .05)}" height="{f(cell + .05)}" fill="{c}"/>'
    elif style == "stripe":  # tiger / brush strokes
        for ci, c in enumerate(colors[1:]):
            for _ in range(5):
                y = r.uniform(0, size)
                pts = [(x, y + r.uniform(-3, 3) + x * r.uniform(-0.25, 0.25)) for x in (-6, size * .3, size * .6, size + 6)]
                d = "M" + " L".join(f"{f(a)} {f(b)}" for a, b in pts)
                body += f'<path d="{d}" stroke="{c}" stroke-width="{f(r.uniform(2.2, 4.2))}" fill="none" stroke-linecap="round"/>'
    else:  # blotch / snow
        for ci, c in enumerate(colors[1:]):
            for _ in range(7 if style == "blotch" else 5):
                cx, cy = r.uniform(0, size), r.uniform(0, size)
                rad = r.uniform(3, 7) if style == "blotch" else r.uniform(2, 4.5)
                pts = []
                for k in range(7):
                    a = k / 7 * 2 * math.pi
                    rr = rad * r.uniform(0.55, 1.3)
                    pts.append((cx + math.cos(a) * rr * 1.4, cy + math.sin(a) * rr))
                from core import smooth_d
                for ox in (-size, 0, size):
                    for oy in (-size, 0, size):
                        if any(-8 < x + ox < size + 8 and -8 < y + oy < size + 8 for x, y in pts):
                            body += f'<path d="{smooth_d([(x + ox, y + oy) for x, y in pts])}" fill="{c}"/>'
    return f'<pattern id="{pid}" patternUnits="userSpaceOnUse" width="{size}" height="{size}">{body}</pattern>'


ENVIRONMENTS = {
    "foret": ("Forêt", ["#56603c", "#2f3a24", "#7a6a46", "#1e211a"], "blotch"),
    "desert": ("Désert", ["#c8b48a", "#a88a5c", "#e0d2ac", "#8a7250"], "blotch"),
    "urbain": ("Urbain", ["#7d8288", "#4e5358", "#a9adb2", "#2e3134"], "digital"),
    "hiver": ("Hiver", ["#e8ecef", "#b9c2ca", "#ffffff", "#8a949e"], "snow"),
}

# --------------------------------------------------------------------------- weapons
# Local frame: x forward along the barrel, y down. Grip at (0, 0). Units are px at 1.75 m scale.
# Each entry: draw(kind) -> svg, support point (far hand) and butt offset.


def _rifle_body(k, length, mag="curved", stock="fixed", optic=None, color="#2b2d31", furniture="#2b2d31",
                bipod=False, suppressor=False, scope=False, rail=True):
    s = ""
    L = length
    # stock
    if stock == "fixed":
        s += poly([(-6 * k, -4 * k), (-0.42 * L, -3 * k), (-0.44 * L, 4 * k), (-0.3 * L, 3.5 * k), (-6 * k, 2 * k)], furniture, OUTLINE, 1.2)
    elif stock == "folding":
        s += polyline([(-6 * k, -3 * k), (-0.36 * L, -3 * k), (-0.38 * L, 3 * k), (-0.26 * L, 2 * k)], OUTLINE, 3.4 * k) + \
            polyline([(-6 * k, -3 * k), (-0.36 * L, -3 * k), (-0.38 * L, 3 * k), (-0.26 * L, 2 * k)], furniture, 1.8 * k)
    elif stock == "adjust":
        s += rect(-0.32 * L, -4.5 * k, 0.14 * L, 7.5 * k, furniture, OUTLINE, 1.2, r=1.5) + line((-0.2 * L, -2 * k), (-4 * k, -2 * k), color, 3.2 * k)
    # receiver
    s += rect(-7 * k, -6 * k, 0.36 * L, 7 * k, color, OUTLINE, 1.3, r=1.2)
    # barrel / handguard
    hg = 0.3 * L
    s += rect(0.29 * L - 7 * k, -5.2 * k, hg, 5.6 * k, furniture if not rail else shade(color, 0.12), OUTLINE, 1.2, r=1.2)
    if rail:
        for i in range(4):
            s += line((0.3 * L + i * hg / 4 - 5 * k, -4.6 * k), (0.3 * L + i * hg / 4 - 2 * k, -4.6 * k), shade(color, -0.4), 1.0)
    s += line((0.59 * L - 7 * k, -2.6 * k), (0.66 * L, -2.6 * k), color, 2.6 * k)
    if suppressor:
        s += rect(0.62 * L, -4.6 * k, 0.16 * L, 4.2 * k, "#3a3d42", OUTLINE, 1.1, r=1.6)
    else:
        s += rect(0.64 * L, -3.8 * k, 3.2 * k, 2.6 * k, "#1d1e21", OUTLINE, 0.9)
    # pistol grip
    s += poly([(-2 * k, 0), (2.6 * k, 0), (1.4 * k, 7.5 * k), (-2.6 * k, 7 * k)], furniture, OUTLINE, 1.1)
    # magazine
    if mag == "curved":
        s += f'<path d="M{f(5*k)} {f(0.5*k)} L{f(10*k)} {f(0.5*k)} Q{f(11*k)} {f(8*k)} {f(14*k)} {f(13*k)} L{f(9*k)} {f(14.5*k)} Q{f(6.5*k)} {f(8*k)} {f(5*k)} {f(0.5*k)} Z" fill="{shade(color, -0.1)}" stroke="{OUTLINE}" stroke-width="1.1" stroke-linejoin="round"/>'
    elif mag == "straight":
        s += poly([(5 * k, 0.5 * k), (9.5 * k, 0.5 * k), (10.5 * k, 10 * k), (6 * k, 10.5 * k)], shade(color, -0.1), OUTLINE, 1.1)
    elif mag == "box":
        s += rect(3 * k, 0.5 * k, 10 * k, 9 * k, "#4f5a3c", OUTLINE, 1.2, r=1.4)
    elif mag == "bullpup":
        s += poly([(-9 * k, 0.5 * k), (-5 * k, 0.5 * k), (-4.5 * k, 9.5 * k), (-8.5 * k, 10 * k)], shade(color, -0.1), OUTLINE, 1.1)
    # optic
    if scope:
        s += rect(-2 * k, -11.5 * k, 0.3 * L, 4.4 * k, "#202225", OUTLINE, 1.2, r=2) + rect(-4 * k, -12.5 * k, 4 * k, 6 * k, "#202225", OUTLINE, 1.0, r=1.4) + \
            rect(0.3 * L - 4 * k, -12.8 * k, 4.5 * k, 6.5 * k, "#202225", OUTLINE, 1.0, r=1.4) + line((0.3 * L - 2 * k, -10.5 * k), (0.3 * L, -10.5 * k), "#6ad1ff", 1.2)
    elif optic == "red":
        s += rect(2 * k, -10 * k, 6 * k, 4.4 * k, "#202225", OUTLINE, 1.1, r=1.2) + line((7.6 * k, -8.6 * k), (7.6 * k, -7 * k), "#ff5a4a", 1.1)
    elif optic == "iron":
        s += poly([(0.6 * L - 8 * k, -5 * k), (0.6 * L - 7 * k, -9 * k), (0.6 * L - 6 * k, -5 * k)], color, OUTLINE, 0.9)
    if bipod:
        s += polyline([(0.55 * L, -1 * k), (0.62 * L, 9 * k)], OUTLINE, 2.4 * k) + polyline([(0.55 * L, -1 * k), (0.5 * L, 9 * k)], OUTLINE, 2.4 * k)
    return s


WEAPONS = {
    # key: (label, length px at 1.75 m, support distance from grip, butt distance, two_handed, shoulder_fired)
    "carbine": ("Carabine modulaire", 54, 24, 17, True, False),
    "rifle_curved": ("Fusil d'assaut à chargeur courbe", 58, 22, 19, True, False),
    "bullpup": ("Fusil bullpup", 50, 20, 12, True, False),
    "dmr": ("Fusil de précision", 74, 30, 22, True, False),
    "lmg": ("Mitrailleuse légère", 70, 28, 21, True, False),
    "smg": ("Pistolet-mitrailleur silencieux", 42, 16, 13, True, False),
    "pistol": ("Pistolet", 14, 0, 0, False, False),
    "launcher_at": ("Lance-roquettes antichar", 70, 16, 30, True, True),
    "launcher_aa": ("Lance-missiles sol-air", 92, 20, 40, True, True),
    "detector": ("Détecteur de mines", 70, 26, 0, True, False),
    "crate": ("Caisse de munitions", 0, 0, 0, True, False),
    # Infantry roles added by the WAR MILITARY COLLECTION (infantry.py)
    "rifle_gl": ("Fusil d'assaut avec lance-grenades", 58, 22, 19, True, False),
    "hmg": ("Mitrailleuse lourde sur trépied", 96, 34, 24, True, False),
    "mortar": ("Mortier léger de 60 mm", 60, 30, 0, True, False),
}


def _gl_tube(k, L, c):
    """Under-barrel grenade launcher (40 mm style, fictional): tube, breech and trigger under the handguard."""
    x0, x1 = 0.17 * L, 0.5 * L
    return rect(x0, 0.4 * k, x1 - x0, 4.6 * k, shade(c, 0.08), OUTLINE, 1.2, r=1.6) + \
        rect(x1 - 1.5 * k, 0.1 * k, 2.6 * k, 5.2 * k, shade(c, -0.25), OUTLINE, 1.0, r=0.8) + \
        poly([(x0 + 1 * k, 5 * k), (x0 + 3.6 * k, 5 * k), (x0 + 3 * k, 9 * k), (x0 + 0.4 * k, 8.6 * k)], shade(c, -0.1), OUTLINE, 1.0)


GL_MUZZLE = (0.5, 2.7)  # fraction of the rifle length, k units below the bore


def weapon_svg(kind: str, k: float, style: dict, flash=0):
    c, fur = style.get("metal", "#2b2d31"), style.get("furniture", "#2b2d31")
    if kind == "rifle_gl":  # the faction's own rifle with a grenade launcher; flash 2 = the launcher fires
        base = style.get("gl_base", "carbine")
        L = WEAPONS[base][1]
        s = weapon_svg(base, k, style, flash if flash == 1 else 0) + _gl_tube(k, L * k, c)
        if flash == 2:
            mx, my = GL_MUZZLE[0] * L * k + 2, GL_MUZZLE[1] * k
            s += blob([(mx, my - 3 * k), (mx + 9 * k, my - 6 * k), (mx + 16 * k, my), (mx + 9 * k, my + 6 * k)], "#e8e2d4", None, extra=' opacity="0.8"')
            s += circle((mx + 3 * k, my), 2.8 * k, "#fff0b8", None)
        return s
    if kind == "hmg":  # heavy receiver, ribbed barrel, rear spade grips, ammunition box on the left
        s = rect(-4 * k, -7 * k, 30 * k, 10 * k, c, OUTLINE, 1.4, r=1.5)
        s += polyline([(-4 * k, -4 * k), (-9 * k, -6 * k), (-9 * k, 2 * k), (-4 * k, 1 * k)], OUTLINE, 3.6 * k) + \
            polyline([(-4 * k, -4 * k), (-9 * k, -6 * k), (-9 * k, 2 * k), (-4 * k, 1 * k)], fur, 2 * k)
        s += rect(26 * k, -4.4 * k, 42 * k, 4.6 * k, shade(c, 0.1), OUTLINE, 1.2, r=1)
        for i in range(6):
            s += circle((30 * k + i * 6 * k, -2.1 * k), 0.9 * k, shade(c, -0.45), None)
        s += line((68 * k, -2.1 * k), (96 * k, -2.1 * k), c, 2.8 * k) + rect(92 * k, -4.2 * k, 5 * k, 4.2 * k, "#1d1e21", OUTLINE, 1.0, r=0.8)
        s += rect(6 * k, 3 * k, 13 * k, 10 * k, "#4f5a3c", OUTLINE, 1.2, r=1.2) + line((6 * k, 6 * k), (19 * k, 6 * k), shade("#4f5a3c", -0.25), 1.0)
        s += rect(2 * k, -11 * k, 8 * k, 4 * k, shade(c, -0.15), OUTLINE, 1.0, r=1)
        if flash:
            x0 = 97 * k
            s += poly([(x0, -2 * k), (x0 + 8 * k, -8 * k), (x0 + 6 * k, -3 * k), (x0 + 17 * k, -2 * k), (x0 + 6 * k, -1 * k), (x0 + 8 * k, 4 * k)], "#ffd75a", None)
            s += circle((x0 + 4 * k, -2 * k), 3.2 * k, "#fff6d0", None)
        return s
    if kind == "mortar":  # tube along +x from the baseplate (x = 0), bipod hinge at 0.55 L
        L = 60 * k
        s = rect(-2 * k, -4.8 * k, L + 2 * k, 6.6 * k, shade(c, 0.12), OUTLINE, 1.3, r=2.4)
        s += line((L - 1 * k, -1.5 * k), (L + 1.5 * k, -1.5 * k), "#1d1e21", 6.6 * k)
        s += rect(0.5 * L, -6.4 * k, 6 * k, 9.6 * k, shade(c, -0.2), OUTLINE, 1.0, r=1)
        s += ellipse((-3 * k, -1.5 * k), 3.2 * k, 9 * k, "#3b3e33", OUTLINE, 1.2)
        if flash:
            s += blob([(L + 2 * k, -6 * k), (L + 14 * k, -11 * k), (L + 24 * k, -1 * k), (L + 13 * k, 9 * k), (L + 3 * k, 3 * k)], "#e8e2d4", None, extra=' opacity="0.85"')
            s += circle((L + 5 * k, -1.5 * k), 4 * k, "#fff0b8", None)
        return s
    if kind == "carbine":
        s = _rifle_body(k, 54 * k, "straight", "adjust", "red", c, fur)
    elif kind == "rifle_curved":
        s = _rifle_body(k, 58 * k, "curved", style.get("stock", "fixed"), "iron", c, style.get("furniture", "#6b4a2c"), rail=False)
    elif kind == "bullpup":
        s = rect(-12 * k, -6 * k, 40 * k, 8 * k, fur, OUTLINE, 1.3, r=2) + rect(-15 * k, -5 * k, 5 * k, 7.5 * k, shade(fur, -0.2), OUTLINE, 1.1, r=1.5)
        s += poly([(-2 * k, 1 * k), (2.6 * k, 1 * k), (1.4 * k, 8 * k), (-2.4 * k, 7.5 * k)], fur, OUTLINE, 1.1)
        s += poly([(-10 * k, 1.5 * k), (-6 * k, 1.5 * k), (-5.5 * k, 10 * k), (-9.5 * k, 10.5 * k)], shade(c, -0.1), OUTLINE, 1.1)
        s += line((28 * k, -3 * k), (36 * k, -3 * k), c, 2.6 * k) + rect(-6 * k, -11.5 * k, 16 * k, 5 * k, style.get("handle", fur), OUTLINE, 1.1, r=2)
    elif kind == "dmr":
        s = _rifle_body(k, 74 * k, "straight", "fixed", None, c, fur, bipod=True, scope=True, rail=False)
    elif kind == "lmg":
        s = _rifle_body(k, 70 * k, "box", "fixed", "iron", c, fur, bipod=True)
        s += rect(-4 * k, -9 * k, 18 * k, 4 * k, c, OUTLINE, 1.1, r=1)
    elif kind == "smg":
        s = _rifle_body(k, 42 * k, "straight", "folding", "red", c, fur, suppressor=True)
    elif kind == "pistol":
        s = rect(-2 * k, -6 * k, 14 * k, 5 * k, c, OUTLINE, 1.2, r=1) + poly([(-2 * k, -1 * k), (2.6 * k, -1 * k), (1.6 * k, 6 * k), (-2.6 * k, 5.5 * k)], c, OUTLINE, 1.1)
    elif kind == "launcher_at":
        s = rect(-30 * k, -6 * k, 52 * k, 6 * k, "#4a5a34", OUTLINE, 1.3, r=2) + \
            blob([(20 * k, -3 * k), (26 * k, -9 * k), (38 * k, -6 * k), (42 * k, -3 * k), (38 * k, 0), (26 * k, 3 * k)], "#5e6b3e", OUTLINE, 1.3, tension=0.3) + \
            poly([(-2 * k, 0), (2.6 * k, 0), (1.4 * k, 7 * k), (-2.6 * k, 6.5 * k)], "#2b2d31", OUTLINE, 1.1) + \
            rect(4 * k, -12 * k, 6 * k, 6 * k, "#2b2d31", OUTLINE, 1.0, r=1) + poly([(-30 * k, -6 * k), (-36 * k, -8 * k), (-36 * k, 2 * k), (-30 * k, 0)], "#3a4428", OUTLINE, 1.1)
    elif kind == "launcher_aa":
        s = rect(-40 * k, -7 * k, 92 * k, 7.5 * k, "#55613f", OUTLINE, 1.3, r=3) + rect(-4 * k, -14 * k, 12 * k, 7 * k, "#2b2d31", OUTLINE, 1.1, r=1.2) + \
            poly([(-2 * k, 0.5 * k), (2.6 * k, 0.5 * k), (1.4 * k, 7.5 * k), (-2.6 * k, 7 * k)], "#2b2d31", OUTLINE, 1.1) + \
            rect(12 * k, -2 * k, 10 * k, 7 * k, "#3a3f46", OUTLINE, 1.1, r=1) + line((44 * k, -7 * k), (44 * k, 0.5 * k), shade("#55613f", -0.3), 1.4)
    elif kind == "detector":
        s = line((-6 * k, -2 * k), (60 * k, 14 * k), "#3a3d42", 3 * k) + ellipse((64 * k, 16 * k), 9 * k, 3 * k, "#d0a83a", OUTLINE, 1.2, rot=12) + \
            rect(-4 * k, -4 * k, 10 * k, 6 * k, "#2b2d31", OUTLINE, 1.0, r=1.2)
    else:
        s = ""
    if flash and kind not in ("detector", "crate"):
        L = {"pistol": 14, "bullpup": 36, "launcher_at": 42, "launcher_aa": 52}.get(kind, WEAPONS[kind][1] * 0.66)
        if kind in ("launcher_at", "launcher_aa"):  # back-blast + exhaust
            s += blob([(-38 * k, -3 * k), (-56 * k, -12 * k), (-64 * k, -2 * k), (-56 * k, 8 * k)], "#ffe9a8", None, extra=' opacity="0.85"')
            s += blob([(-50 * k, -3 * k), (-70 * k, -14 * k), (-80 * k, 0), (-66 * k, 12 * k)], "#c9c2b6", None, extra=' opacity="0.5"')
        else:
            x0 = L * k + 2
            s += poly([(x0, -2.6 * k), (x0 + 6 * k, -7 * k), (x0 + 4 * k, -3.4 * k), (x0 + 13 * k, -2.6 * k), (x0 + 4 * k, -1.8 * k),
                       (x0 + 6 * k, 2 * k)], "#ffd75a", None)
            s += circle((x0 + 3 * k, -2.6 * k), 2.6 * k, "#fff6d0", None)
    return s


LAST: dict = {}  # muzzle of the last weapon drawn in the hands (point, direction) — read by the rig's sockets


def muzzle_local(kind, k):
    """Where the shot leaves the weapon, in the weapon's own drawing (x along the barrel, y down); None = no muzzle."""
    if kind in ("detector", "crate") or kind not in WEAPONS:
        return None
    return {"pistol": (13 * k, -3.5 * k), "launcher_at": (42 * k, -3 * k), "launcher_aa": (52 * k, -3.25 * k),
            "hmg": (97 * k, -2.1 * k), "mortar": (61.5 * k, -1.5 * k)}.get(kind, (WEAPONS[kind][1] * 0.66 * k + 3, -2.6 * k))


def extra_muzzles(kind, k, style):
    """Second muzzles of a weapon: the grenade launcher of rifle_gl."""
    if kind == "rifle_gl":
        L = WEAPONS[style.get("gl_base", "carbine")][1] * k
        return {"muzzle_gl": (GL_MUZZLE[0] * L + 2, GL_MUZZLE[1] * k)}
    return {}


def deployed_weapon(p, pose, d, hip):
    """Crew weapon set on the ground in front of a kneeling soldier: the heavy machine gun on its tripod, or the
    mortar on its baseplate and bipod. pose.deploy 0..1 unfolds the tripod / bipod. Returns svg, near and far hand."""
    from humanoid_side import GROUND
    kind = p.weapon
    k = p.H / 112.0
    style = p.gear.get("weapon_style", {})
    u = max(0.0, min(1.0, pose.deploy))
    if kind == "hmg":
        piv = (hip[0] + 0.36 * p.H, GROUND - (0.12 + 0.16 * u) * p.H)
        ang = -2 - 3 * pose.recoil
        a = math.radians(ang)
        origin = (piv[0] - 18 * k * math.cos(a), piv[1] - 18 * k * math.sin(a) - 3 * k)
        legs = [(piv[0] + (6 + 22 * u) * k, GROUND), (piv[0] - (4 + 20 * u) * k, GROUND), (piv[0] - (1 + 8 * u) * k, GROUND)]
        tri = "".join(polyline([piv, g], OUTLINE, 3.4 * k) + polyline([piv, g], "#3a3d36", 1.9 * k) for g in legs)
        tri += circle(piv, 2.6 * k, "#2b2d31", OUTLINE, 1.0)
        s = tri + group(weapon_svg(kind, k, style, pose.flash), origin[0], origin[1], ang, rc=(0, 0))
        LAST["muzzle"] = _tip(origin, ang, muzzle_local(kind, k))
        grip = _tip(origin, ang, (-8 * k, -1 * k))[0]
        support = _tip(origin, ang, (-7 * k, -5 * k))[0]
        return s, grip, support
    # mortar: baseplate on the ground, tube up and forward
    base = (hip[0] + 0.12 * p.H, GROUND - 3 * k)
    ang = -90 + (90 - 62) * u if u < 1 else -62
    s = rect(base[0] - 9 * k, GROUND - 3 * k, 18 * k, 3 * k, "#3b3e33", OUTLINE, 1.2, r=1)
    a = math.radians(ang)
    hinge = (base[0] + 0.55 * 60 * k * math.cos(a), base[1] + 0.55 * 60 * k * math.sin(a))
    foot = (hinge[0] + (2 + 16 * u) * k, GROUND)
    s += polyline([hinge, foot], OUTLINE, 3 * k) + polyline([hinge, foot], "#3a3d36", 1.6 * k)
    s += group(weapon_svg(kind, k, style, pose.flash), base[0], base[1], ang, rc=(0, 0))
    LAST["muzzle"] = _tip(base, ang, muzzle_local(kind, k))
    support = _tip(base, ang, (24 * k, -6 * k))[0]
    grip = pose.near_target
    if pose.mag > 0:  # loading: the near hand holds a round above the muzzle (mag = height, 1 high … 0.2 at the mouth)
        mz = LAST["muzzle"][0]
        rnd = (mz[0] + 1.5 * k, mz[1] - (4 + 16 * pose.mag) * k)
        grip = (rnd[0] - 1 * k, rnd[1] - 9 * k)
        s += group(ellipse((0, 0), 2.6 * k, 6 * k, "#5a6040", OUTLINE, 1.0) + rect(-1.6 * k, -10 * k, 3.2 * k, 4.6 * k, "#3a3d36", OUTLINE, 0.8),
                   rnd[0], rnd[1], 0, rc=(0, 0))
    return s, grip, support


def _tip(origin, ang, local):
    """A point of the weapon drawing placed at `origin` turned by `ang` (as group(..., origin, ang))."""
    a = math.radians(ang)
    return ((origin[0] + local[0] * math.cos(a) - local[1] * math.sin(a), origin[1] + local[0] * math.sin(a) + local[1] * math.cos(a)), ang)


def weapon_in_hands(p, pose, d, hip, to_world):
    """World-space weapon drawing + grip and support points for the hands."""
    LAST.clear()
    kind = p.weapon
    k = p.H / 112.0
    label, L, sup, butt, two, shoulder = WEAPONS[kind]
    style = p.gear.get("weapon_style", {})
    T, D = d["torso"], d["depth"]
    mode = pose.wmode
    if kind == "crate":
        return "", to_world(hip, pose.lean, 0.9 * D, 0.5 * T), to_world(hip, pose.lean, 0.7 * D, 0.55 * T)
    if mode == "deployed" and kind in ("hmg", "mortar"):
        return deployed_weapon(p, pose, d, hip)
    if kind == "pistol":
        if mode in ("aim",):
            grip = to_world(hip, 0, 0.3 * D + d["ua"] + d["fa"] * 0.8, 0.86 * T)
            ang = -2
        else:
            grip = to_world(hip, pose.lean, 0.55 * D, 0.32 * T)
            ang = 70
        s = group(weapon_svg(kind, k, style, pose.flash), grip[0], grip[1], ang, rc=(0, 0))
        LAST["muzzle"] = _tip(grip, ang, muzzle_local(kind, k))
        return s, grip, (grip[0] - 1, grip[1] + 2) if mode == "aim" else None
    if shoulder:
        if mode in ("aim",):
            shoulder_pt = to_world(hip, pose.lean, 0.1 * D, 1.02 * T)
            ang = -4 if kind == "launcher_at" else -14
        else:
            shoulder_pt = to_world(hip, pose.lean, -0.05 * D, 0.98 * T)
            ang = -30 if mode != "down" else 20
        a = math.radians(ang)
        grip = (shoulder_pt[0] + 6 * k * math.cos(a) - 6 * k * math.sin(a) * -1, shoulder_pt[1] + 6 * k * math.sin(a) + 6 * k)
        g = (shoulder_pt[0] + 4 * k * math.cos(a), shoulder_pt[1] + 4 * k * math.sin(a))
        grip = (g[0] - 6 * k * math.sin(a), g[1] + 6 * k * math.cos(a))
        support = (grip[0] + sup * k * math.cos(a), grip[1] + sup * k * math.sin(a))
        body = weapon_svg(kind, k, style, pose.flash)
        s = group(body, g[0], g[1], ang, rc=(0, 0))
        LAST["muzzle"] = _tip(g, ang, muzzle_local(kind, k))
        return s, grip, support
    # rifles
    if mode == "aim":
        stock = to_world(hip, pose.lean, 0.32 * D, 0.86 * T)
        ang = -1.5 - pose.recoil * 4
        stock = (stock[0] - pose.recoil * 2.5, stock[1])
    elif mode == "port":
        stock = to_world(hip, pose.lean, 0.1 * D, 0.45 * T)
        ang = -42
    elif mode == "reload":
        stock = to_world(hip, pose.lean, 0.28 * D, 0.6 * T)
        ang = 18 + 10 * math.sin(pose.mag * math.pi)
    elif mode == "down":
        stock = to_world(hip, pose.lean, 0.3 * D, 0.5 * T)
        ang = 60
    else:  # low ready
        stock = to_world(hip, pose.lean, 0.3 * D, 0.74 * T)
        ang = 26
    a = math.radians(ang)
    grip = (stock[0] + butt * k * math.cos(a) - 3 * k * math.sin(a) * -1, stock[1] + butt * k * math.sin(a) + 3 * k * math.cos(a))
    origin = (stock[0] + butt * k * math.cos(a), stock[1] + butt * k * math.sin(a))
    support = (origin[0] + sup * k * math.cos(a) - 1.5 * k * math.sin(a) * -1, origin[1] + sup * k * math.sin(a) + 1.5 * k * math.cos(a))
    if mode == "reload":  # the support hand travels to the vest and back with a new magazine
        pouch = to_world(hip, pose.lean, 0.55 * D, 0.42 * T)
        magwell = (origin[0] + 8 * k * math.cos(a) - 6 * k * math.sin(a), origin[1] + 8 * k * math.sin(a) + 6 * k * math.cos(a))
        m = pose.mag
        t = min(1, abs(m - 0.5) * 2)
        support = (pouch[0] + (magwell[0] - pouch[0]) * t, pouch[1] + (magwell[1] - pouch[1]) * t)
    body = weapon_svg(kind, k, style, pose.flash)
    if mode == "reload" and 0.25 < pose.mag < 0.75:  # magazine out
        body = body  # the drawn magazine stays: the new one is in the hand
    s = group(body, origin[0], origin[1], ang, rc=(0, 0))
    if muzzle_local(kind, k):
        LAST["muzzle"] = _tip(origin, ang, muzzle_local(kind, k))
    for name, local in extra_muzzles(kind, k, style).items():
        LAST[name] = _tip(origin, ang, local)
    if mode == "reload" and 0.15 < pose.mag < 0.85:
        s += group(rect(-2.5 * k, -1 * k, 5 * k, 10 * k, "#30333a", OUTLINE, 1.0, r=1), support[0], support[1], ang + 10, rc=(0, 0))
    return s, grip, support


# --------------------------------------------------------------------------- gear


def torso_gear(p, d, W, T):
    g = p.gear
    s = ""
    if g.get("plate"):
        c = g["plate"]
        s += blob([W(-0.56, 0.22), W(-0.58, 0.86), W(-0.34, 1.0), W(0.05, 0.98), W(0.18, 0.86), W(0.56, 0.8), W(0.58, 0.24), W(0.3, 0.16), W(-0.3, 0.16)],
                  c, OUTLINE, 1.6, tension=0.25)
        s += line(W(-0.56, 0.5), W(0.57, 0.5), shade(c, -0.25), 1.1, extra=' opacity="0.7"')
        for i in range(g.get("pouches", 3)):
            u = 0.12 + i * 0.16
            if u > 0.55:
                break
            pc = W(u - 0.06, 0.48)
            s += f'<g transform="translate({f(pc[0])} {f(pc[1])})">' + rect(-2.4, -0.5, 4.8 if T > 20 else 4, 0.13 * T, shade(c, -0.12), OUTLINE, 1.0, r=1) + "</g>"
        if g.get("patch"):
            pc = W(0.36, 0.72)
            s += rect(pc[0] - 3, pc[1] - 2, 6, 4, g["patch"], OUTLINE, 0.9, r=0.8)
    if g.get("chestrig"):
        c = g["chestrig"]
        s += blob([W(-0.1, 0.36), W(0.56, 0.32), W(0.56, 0.62), W(-0.05, 0.66)], c, OUTLINE, 1.4, tension=0.2)
        for u in (0.05, 0.22, 0.39):
            pc = W(u, 0.58)
            s += rect(pc[0], pc[1], 0.14 * d["depth"], 0.2 * T, shade(c, -0.15), OUTLINE, 1.0, r=1)
        s += line(W(-0.35, 1.0), W(0.4, 0.4), c, 2.2)
    if g.get("medic"):
        pc = W(0.0, 0.7)
        s += circle(pc, 3.4, g["medic"], OUTLINE, 1.0) + line((pc[0] - 2, pc[1]), (pc[0] + 2, pc[1]), "#ffffff", 1.3) + line((pc[0], pc[1] - 2), (pc[0], pc[1] + 2), "#ffffff", 1.3)
    if g.get("radio"):
        pc = W(-0.62, 0.82)
        s += rect(pc[0] - 3, pc[1] - 1, 6, 0.36 * T, "#3a3f36", OUTLINE, 1.1, r=1.4) + line((pc[0] - 1, pc[1]), (pc[0] - 6, pc[1] - 0.7 * T), OUTLINE, 1.0)
    if g.get("grenades"):
        for u in (0.3, 0.44):
            s += circle(W(u, 0.22), 2.1, "#4a5636", OUTLINE, 0.9)
    if g.get("binoculars"):
        pc = W(0.28, 0.82)
        s += rect(pc[0] - 3, pc[1] - 2, 6, 5, "#2a2c30", OUTLINE, 1.0, r=1)
    if g.get("shovel"):
        pc = W(-0.6, 0.4)
        s += line(pc, (pc[0] - 3, pc[1] - 0.8 * T), "#6b4a2c", 2.4) + rect(pc[0] - 4, pc[1] - 2, 7, 8, "#6a7266", OUTLINE, 1.0, r=1.4)
    if g.get("tube_back"):
        pc = W(-0.6, 0.9)
        s += line(pc, W(-0.62, -0.3), OUTLINE, 6.4) + line(pc, W(-0.62, -0.3), "#55613f", 4.6)
    return s


def headwear(t, hh, hw):
    c = hw.get("color", "#4a5236")
    dk = shade(c, -0.3) if not c.startswith("url") else "#22261c"
    s = ""
    if t == "mil_modular":  # high-cut modular helmet with rails and NVG mount
        s += blob([(-0.56 * hh, -0.1 * hh), (-0.52 * hh, -0.56 * hh), (-0.02 * hh, -0.82 * hh), (0.42 * hh, -0.6 * hh), (0.46 * hh, -0.32 * hh), (0.1 * hh, -0.3 * hh), (-0.2 * hh, -0.02 * hh)], c, OUTLINE, 1.5)
        s += rect(-0.32 * hh, -0.42 * hh, 0.42 * hh, 0.1 * hh, dk, OUTLINE, 1.0, r=1)
        s += rect(0.3 * hh, -0.66 * hh, 0.14 * hh, 0.16 * hh, "#2a2c30", OUTLINE, 1.0, r=1)
        if hw.get("nvg"):
            s += rect(0.36 * hh, -0.6 * hh, 0.3 * hh, 0.18 * hh, "#26292d", OUTLINE, 1.0, r=2)
        if hw.get("headset"):
            s += ellipse((-0.08 * hh, 0.02 * hh), 0.15 * hh, 0.2 * hh, "#2a2c30", OUTLINE, 1.1)
    elif t == "mil_classic":  # rounded full-cut helmet, cover
        s += blob([(-0.62 * hh, -0.04 * hh), (-0.56 * hh, -0.58 * hh), (0.0, -0.84 * hh), (0.48 * hh, -0.6 * hh), (0.56 * hh, -0.2 * hh), (0.46 * hh, -0.24 * hh), (0.0, -0.3 * hh), (-0.4 * hh, -0.08 * hh)], c, OUTLINE, 1.5)
        s += polyline([(-0.5 * hh, -0.3 * hh), (0.48 * hh, -0.3 * hh)], dk, 1.2)
        if hw.get("goggles"):
            s += rect(-0.3 * hh, -0.62 * hh, 0.6 * hh, 0.16 * hh, "#8a7a5a", OUTLINE, 1.0, r=2)
        s += line((-0.3 * hh, -0.06 * hh), (0.3 * hh, 0.42 * hh), OUTLINE, 1.1)  # chin strap
    elif t == "mil_brim":  # rounded helmet with a pronounced brim (eastern style)
        s += blob([(-0.66 * hh, -0.06 * hh), (-0.56 * hh, -0.6 * hh), (0.0, -0.86 * hh), (0.5 * hh, -0.62 * hh), (0.66 * hh, -0.26 * hh), (0.48 * hh, -0.26 * hh), (0.0, -0.32 * hh), (-0.44 * hh, -0.12 * hh)], c, OUTLINE, 1.5)
        s += line((-0.66 * hh, -0.06 * hh), (0.66 * hh, -0.26 * hh), dk, 1.6)
        s += line((-0.3 * hh, -0.06 * hh), (0.3 * hh, 0.42 * hh), OUTLINE, 1.1)
    elif t == "mil_beret":
        s += blob([(-0.48 * hh, -0.28 * hh), (-0.4 * hh, -0.66 * hh), (0.16 * hh, -0.74 * hh), (0.56 * hh, -0.5 * hh), (0.4 * hh, -0.38 * hh), (-0.4 * hh, -0.2 * hh)], c, OUTLINE, 1.4)
        s += circle((0.22 * hh, -0.5 * hh), 0.07 * hh, hw.get("badge", "#d8c069"), OUTLINE, 0.8)
    elif t == "mil_boonie":
        s += ellipse((0.0, -0.32 * hh), 0.86 * hh, 0.14 * hh, c, OUTLINE, 1.3)
        s += blob([(-0.42 * hh, -0.34 * hh), (-0.36 * hh, -0.74 * hh), (0.3 * hh, -0.76 * hh), (0.4 * hh, -0.34 * hh)], c, OUTLINE, 1.3)
    elif t == "mil_cap":  # patrol cap
        s += poly([(-0.46 * hh, -0.2 * hh), (-0.44 * hh, -0.7 * hh), (0.34 * hh, -0.7 * hh), (0.38 * hh, -0.24 * hh)], c, OUTLINE, 1.4)
        s += poly([(0.3 * hh, -0.28 * hh), (0.7 * hh, -0.2 * hh), (0.3 * hh, -0.16 * hh)], dk, OUTLINE, 1.1)
    elif t == "mil_officer":  # peaked service cap
        s += poly([(-0.42 * hh, -0.24 * hh), (-0.58 * hh, -0.66 * hh), (0.48 * hh, -0.7 * hh), (0.36 * hh, -0.24 * hh)], c, OUTLINE, 1.4)
        s += rect(-0.44 * hh, -0.36 * hh, 0.82 * hh, 0.13 * hh, hw.get("band", dk), OUTLINE, 1.0)
        s += poly([(0.3 * hh, -0.24 * hh), (0.66 * hh, -0.16 * hh), (0.3 * hh, -0.13 * hh)], "#1b1b1e", OUTLINE, 1.0)
        s += circle((0.2 * hh, -0.5 * hh), 0.08 * hh, hw.get("badge", "#d8c069"), OUTLINE, 0.8)
    elif t == "mil_tank":  # padded crew helmet
        s += blob([(-0.56 * hh, 0.2 * hh), (-0.56 * hh, -0.5 * hh), (0.0, -0.78 * hh), (0.4 * hh, -0.56 * hh), (0.42 * hh, -0.26 * hh), (0.0, -0.24 * hh), (-0.12 * hh, 0.22 * hh)], c, OUTLINE, 1.5)
        for x in (-0.3, -0.05, 0.2):
            s += line((x * hh, -0.7 * hh), (x * hh - 0.1 * hh, -0.28 * hh), dk, 1.4)
        s += ellipse((-0.1 * hh, 0.02 * hh), 0.16 * hh, 0.2 * hh, dk, OUTLINE, 1.1)
    elif t == "mil_pilot":
        s += circle((-0.02 * hh, -0.12 * hh), 0.66 * hh, c, OUTLINE, 1.6)
        s += blob([(0.12 * hh, -0.42 * hh), (0.62 * hh, -0.3 * hh), (0.62 * hh, 0.06 * hh), (0.2 * hh, 0.06 * hh)], hw.get("visor", "#3a4a6a"), OUTLINE, 1.2)
        s += polyline([(0.3 * hh, -0.3 * hh), (0.52 * hh, -0.24 * hh)], "#ffffff", 1.4, extra=' opacity="0.7"')
        s += blob([(0.2 * hh, 0.1 * hh), (0.56 * hh, 0.14 * hh), (0.5 * hh, 0.44 * hh), (0.22 * hh, 0.4 * hh)], "#5a5f66", OUTLINE, 1.2)
        s += polyline([(0.3 * hh, 0.4 * hh), (0.0, 0.7 * hh), (-0.3 * hh, 0.6 * hh)], "#2a2c30", 2.2)
    elif t == "mil_balaclava":
        s += blob([(-0.48 * hh, 0.2 * hh), (-0.46 * hh, -0.46 * hh), (0.0, -0.66 * hh), (0.42 * hh, -0.5 * hh), (0.52 * hh, 0.06 * hh), (0.44 * hh, 0.42 * hh), (0.02 * hh, 0.5 * hh)], "#26282b", OUTLINE, 1.5)
        s += rect(0.1 * hh, -0.16 * hh, 0.38 * hh, 0.16 * hh, "#c79a7a", None, r=2) + circle((0.3 * hh, -0.08 * hh), 0.05 * hh, "#1a1a1a", None)
        s += blob([(-0.6 * hh, -0.08 * hh), (-0.52 * hh, -0.62 * hh), (0.0, -0.86 * hh), (0.44 * hh, -0.62 * hh), (0.46 * hh, -0.34 * hh), (0.1 * hh, -0.36 * hh), (-0.2 * hh, -0.06 * hh)], c, OUTLINE, 1.5)
        s += rect(0.34 * hh, -0.54 * hh, 0.34 * hh, 0.2 * hh, "#1f2124", OUTLINE, 1.0, r=2) + rect(0.36 * hh, -0.24 * hh, 0.22 * hh, 0.18 * hh, "#2a2c30", OUTLINE, 0.9, r=1)
    return s


def slung_weapon(p, pose, d, hip, to_world):
    """Weapon stowed: rifles and launchers on the back (muzzle up), pistol in its holster."""
    LAST.clear()  # the muzzle socket follows the stowed weapon (none for a holstered pistol)
    kind = p.weapon
    k = p.H / 112.0
    style = p.gear.get("weapon_style", {})
    T, D = d["torso"], d["depth"]
    if kind in ("crate",):
        return ""
    if kind == "pistol":
        at = to_world(hip, pose.lean, -0.38 * D, 0.1 * T)
        return group(rect(-3.2 * k, -2 * k, 6.4 * k, 11 * k, "#26272a", OUTLINE, 1.1, r=1.6) + rect(-2.4 * k, -5 * k, 4.8 * k, 4 * k, "#2b2d31", OUTLINE, 1.0, r=1),
                     at[0], at[1], pose.lean, rc=(0, 0))
    at = to_world(hip, pose.lean, -0.72 * D, 0.38 * T)
    ang = pose.lean - 108 if kind not in ("launcher_at", "launcher_aa", "detector") else pose.lean - 96
    if kind == "hmg":  # too long to hang muzzle up: it rests on the shoulder, barrel forward
        at = to_world(hip, pose.lean, -0.62 * D, 0.78 * T)
        ang = pose.lean - 14
    strap = line(to_world(hip, pose.lean, -0.4 * D, 1.0 * T), to_world(hip, pose.lean, 0.35 * D, 0.15 * T), "#3a3528", 2.2)
    if muzzle_local(kind, k):
        LAST["muzzle"] = _tip(at, ang, muzzle_local(kind, k))
    return group(weapon_svg(kind, k, style), at[0], at[1], ang, rc=(0, 0)) + strap


def dropped_weapon(p, pose, d, hip):
    """The weapon leaves the hands and falls to the ground in front (independent of the body's fall)."""
    from humanoid_side import GROUND, ROOT_X
    LAST.clear()
    kind = p.weapon
    k = p.H / 112.0
    style = p.gear.get("weapon_style", {})
    t = max(0.0, min(1.0, pose.drop))
    e = t * t
    x0, y0 = ROOT_X + 0.22 * p.H, GROUND - 0.5 * p.H
    x1, y1 = ROOT_X + 0.1 * p.H, GROUND - (4 if kind == "pistol" else 9) * k
    x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * e
    a0, a1 = 26, 180 + 4 if kind in ("launcher_at", "launcher_aa") else 4
    ang = a0 + (a1 - a0) * min(1, t * 1.1)
    if kind == "crate":
        s = rect(-8 * k, -7 * k, 16 * k, 14 * k, "#5e6b3e", OUTLINE, 1.4, r=1.5) + rect(-8 * k, -2 * k, 16 * k, 3 * k, "#3e4a2a", OUTLINE, 1.0)
        return group(s, x, GROUND - 7 * k - (1 - e) * 0.4 * p.H, (1 - t) * 20, rc=(0, 0))
    if muzzle_local(kind, k):  # on the ground, not turned with the falling body
        LAST["muzzle"] = _tip((x, y), ang, muzzle_local(kind, k))
        LAST["fixed"] = True
    return group(weapon_svg(kind, k, style), x, y, ang, rc=(0, 0))
