"""WAR MILITARY COLLECTION, MIL.07 — 3D models of the military vehicles for the isometric renderer (iso3d.py).

One parametric model per top-down archetype (the same catalogue entries and specs as the top-down collections), so
the iso sheet of a vehicle is the same machine as its top-down sheet. Metres, x forward, y left, z up, origin on the
ground under the hull centre. Turrets and other moving parts are separate models whose origin is their pivot, placed
on the hull at `mounts[slug]`.

    hull(arch, spec, paint, frame, moving, dmg) -> (Mesh, {part_slug: (x, y, z)}, exhaust (x, y, z))
    part(spec, paint, frame, fire, dmg)        -> (Mesh, [muzzle (x, y, z), …], muzzle direction (dx, dy, dz))
"""
from __future__ import annotations

import math

from iso3d import Mesh

DARK = "#2a2a2a"
TRACK = "#26262a"
STEEL = "#3a3d40"
GLASS = "#5a7a94"
TYRE = "#1e1e20"
SAND = "#8a7a5a"
CANVAS = "#6a6a4c"
RED = "#c8302a"


# ---------------------------------------------------------------------------------------------------------- pieces
def tracks(m, L, W, tw, frame, moving, h=0.9, wheels=6, skirt=None):
    for side in (-1, 1):
        y = side * (W / 2 - tw / 2)
        m.prism_x((0, y, 0), L, [(-tw / 2, 0.12), (tw / 2, 0.12), (tw / 2, h - 0.05), (-tw / 2, h - 0.05)], TRACK)
        m.prism_x((0, y, 0), L * 0.86, [(-tw / 2, 0.0), (tw / 2, 0.0), (tw / 2, 0.14), (-tw / 2, 0.14)], TRACK)
        r = min(0.38, h * 0.42)
        for k in range(wheels):
            x = -L * 0.4 + k * L * 0.8 / max(1, wheels - 1)
            m.wheel((x, y + side * tw * 0.51, r + 0.04), r, 0.04, "#3c3c3e", n=8, spin=(frame * 0.8 + k) if moving else k)
        if skirt:
            m.box((0, side * (W / 2 - 0.02), h * 0.45), (L * 0.9, 0.04, h * 0.5), skirt[0], skirt[1])
        # tread links: a dark stripe whose phase moves with the frame
        for k in range(6):
            x = -L * 0.45 + ((k + (frame * 0.25 if moving else 0)) % 6) * L * 0.15
            m.box((x, y, h - 0.05), (0.08, tw * 0.98, 0.01), "#1a1a1c")


def wheels(m, xs, W, r, width, frame, moving, z=None, inset=0.42):
    for x in xs:
        for side in (-1, 1):
            m.wheel((x, side * W * inset, z if z is not None else r), r, width, TYRE, n=10, spin=frame * 0.9 if moving else x)


def scorch(m, dmg, pts, top):
    """Burn marks on the deck (damaged) — more of them on a wreck."""
    if not dmg:
        return
    for i, (x, y, s) in enumerate(pts[: 2 if dmg == 1 else len(pts)]):
        m.box((x, y, top), (s, s * 0.8, 0.012), "#1c1a18")


def antenna(m, x, y, z, h=2.2):
    m.cylinder((x, y, z), (x, y, z + h), 0.025, "#1e1e20", n=4, caps=False)


# ---------------------------------------------------------------------------------------------------------- hulls
def _tank(spec, paint, frame, moving, dmg, H=1.5, wheels_n=6, blade=False, apc=False, amphib=False):
    L, W = spec["L"], spec["W"]
    p, s2, mk = paint
    m = Mesh()
    tw = W * 0.24
    th = 0.95 if not apc else 0.9
    tracks(m, L * 0.96, W, tw, frame, moving, th, wheels_n, skirt=(s2, 2) if spec.get("turret") in ("mbt", "tank") else None)
    hw = W - tw * 1.9
    hb = 0.55
    if amphib:  # boat-like hull above the tracks
        m.box((0, 0, hb), (L * 0.84, W * 0.98, 1.1), p, 1, top=(0.98, 1.0))
        m.box((L * 0.46, 0, hb), (L * 0.12, W * 0.98, 1.1), p, 1, top=(0.2, 1.0), top_shift=(-L * 0.05, 0))
        top = hb + 1.1
    elif apc:
        m.box((0, 0, hb), (L * 0.9, hw + tw * 0.6, H), p, 1, top=(0.94, 0.94))
        m.box((L * 0.47, 0, hb), (L * 0.06, hw + tw * 0.6, H * 0.8), p, 1, top=(0.3, 0.94), top_shift=(-L * 0.04, 0))
        top = hb + H
    else:
        m.box((0, 0, hb), (L * 0.9, hw, H * 0.6), p, 1, top=(0.96, 1.0))
        m.box((L * 0.47, 0, hb), (L * 0.08, hw, H * 0.6), p, 1, top=(0.3, 1.0), top_shift=(-L * 0.04, 0))  # glacis
        top = hb + H * 0.6
    for side in (-1, 1):  # fenders over the tracks
        m.box((0, side * (W / 2 - tw / 2), th - 0.05), (L * 0.97, tw * 1.04, 0.08), s2, 2)
    m.box((-L * 0.36, 0, top), (L * 0.16, hw * 0.5, 0.1), s2, 2)  # engine deck grille
    m.box((L * 0.3, hw * 0.28, top), (L * 0.07, hw * 0.16, 0.02), mk, 3)  # ID panel
    if apc:
        m.box((-L * 0.45, 0, hb + 0.1), (0.06, hw * 0.5, H * 0.7), s2, 2)  # rear ramp
        for side in (-1, 1):
            m.box((L * 0.1, side * hw * 0.25, top), (0.5, 0.4, 0.12), s2, 2)  # hatches
    if blade:  # dozer blade at the front
        m.box((L / 2 + 0.2, 0, 0.05), (0.2, W * 1.02, 0.95), s2, 2, top=(1.0, 1.0), top_shift=(0.14, 0))
    if spec.get("turret") == "casemate":  # the casemate is part of the hull; the gun is the part
        m.box((L * 0.06, 0, top), (L * 0.56, hw * 0.98, 0.8), p, 1, top=(0.76, 0.8), top_shift=(-L * 0.05, 0))
        top += 0.5
    scorch(m, dmg, [(L * 0.1, -hw * 0.2, 0.7), (-L * 0.2, hw * 0.2, 0.5), (L * 0.3, hw * 0.1, 0.4)], top + 0.01)
    return m, top, (-L * 0.44, -hw * 0.3, top)


def _wheeled(spec, paint, frame, moving, dmg, H=1.4, command=False):
    L, W = spec["L"], spec["W"]
    p, s2, mk = paint
    m = Mesh()
    ax = spec.get("axles", 4)
    r = 0.52 if L > 6 else 0.46
    xs = [L * (0.34 - i * 0.68 / max(1, ax - 1)) for i in range(ax)]
    wheels(m, xs, W, r, 0.36, frame, moving)
    hb = r * 0.75
    m.box((0, 0, hb), (L * 0.95, W * 0.8, H), p, 1, top=(0.92, 0.88))
    m.box((L * 0.47, 0, hb), (L * 0.1, W * 0.8, H * 0.8), p, 1, top=(0.2, 0.88), top_shift=(-L * 0.06, 0))
    top = hb + H
    for side in (-1, 1):
        m.box((0, side * W * 0.43, hb + 0.2), (L * 0.86, 0.05, 0.35), s2, 2)  # side storage / skirts
    if command:
        m.box((-L * 0.18, 0, top), (L * 0.5, W * 0.68, 0.6), s2, 2, top=(0.94, 0.94))
        for k, (x, y) in enumerate(((-L * 0.36, W * 0.3), (-L * 0.36, -W * 0.3), (L * 0.1, W * 0.3))):
            antenna(m, x, y, top + 0.6, 2.6 - 0.4 * k)
        top += 0.6
    m.box((L * 0.18, -W * 0.2, top), (0.8, 0.5, 0.02), mk, 3)
    scorch(m, dmg, [(L * 0.05, W * 0.12, 0.6), (-L * 0.25, -W * 0.1, 0.5), (L * 0.3, 0.0, 0.4)], top + 0.01)
    return m, top, (-L * 0.42, W * 0.3, top)


def _light(spec, paint, frame, moving, dmg, style):
    """Jeeps, pickups, light tactical vehicles, MRAPs."""
    L, W = spec["L"], spec["W"]
    p, s2, mk = paint
    m = Mesh()
    mrap = style == "mrap"
    r = 0.6 if mrap else 0.4
    xs = (L * 0.32, -L * 0.3) if spec.get("axles", 2) == 2 else (L * 0.32, -L * 0.12, -L * 0.34)
    wheels(m, xs, W, r, 0.34, frame, moving)
    hb = r * 0.9
    body_h = 0.95 if mrap else 0.55
    m.box((0, 0, hb), (L * 0.96, W * 0.9, body_h), p, 1, top=(0.98, 0.96))
    if mrap:  # V-hull under the body
        m.prism_x((0, 0, hb - 0.3), L * 0.8, [(-W * 0.4, 0.3), (0, 0.0), (W * 0.4, 0.3)], s2, 2)
    top = hb + body_h
    m.box((L * 0.33, 0, top), (L * 0.28, W * 0.86, 0.14), p, 1, top=(0.9, 0.92))  # bonnet
    if style == "open":
        m.box((L * 0.16, 0, top), (0.05, W * 0.84, 0.45), GLASS)
        for y in (-W * 0.42, W * 0.42):
            m.cylinder((-L * 0.1, y, top), (-L * 0.1, y, top + 0.75), 0.04, STEEL, n=5)
        m.cylinder((-L * 0.1, -W * 0.42, top + 0.75), (-L * 0.1, W * 0.42, top + 0.75), 0.04, STEEL, n=5)
        m.box((-L * 0.1, -W * 0.2, top), (0.5, 0.45, 0.4), s2, 2)
        m.box((-L * 0.1, W * 0.2, top), (0.5, 0.45, 0.4), s2, 2)
        roof = top
    elif style == "pickup":
        m.box((L * 0.06, 0, top), (L * 0.3, W * 0.88, 0.8), p, 1, top=(0.82, 0.92), top_shift=(-0.1, 0))
        m.box((L * 0.2, 0, top + 0.05), (0.04, W * 0.8, 0.6), GLASS)
        m.box((-L * 0.28, 0, top), (L * 0.42, W * 0.88, 0.25), s2, 2)  # bed walls
        roof = top + 0.25  # the gun rides in the bed
    else:  # armoured / hard top / MRAP
        tall = 1.05 if mrap else 0.8
        m.box((-L * 0.08, 0, top), (L * 0.62, W * 0.88, tall), s2 if not mrap else p, 2 if not mrap else 1, top=(0.94, 0.9))
        m.box((L * 0.23, 0, top + 0.05), (0.05, W * 0.78, tall * 0.55), GLASS)
        roof = top + tall
    m.box((L * 0.34, W * 0.2, top + 0.14), (0.35, 0.3, 0.02), mk, 3)
    scorch(m, dmg, [(L * 0.3, -W * 0.15, 0.45), (-L * 0.2, W * 0.1, 0.5), (0, 0, 0.4)], roof + 0.01)
    return m, roof, (-L * 0.48, W * 0.3, hb + 0.2)


def _quad(spec, paint, frame, moving, dmg):
    L, W = spec["L"], spec["W"]
    p, s2, mk = paint
    m = Mesh()
    wheels(m, (L * 0.32, -L * 0.32), W, 0.3, 0.24, frame, moving, inset=0.4)
    m.box((0, 0, 0.35), (L * 0.7, W * 0.5, 0.35), p, 1, top=(0.9, 0.9))
    m.box((L * 0.32, 0, 0.55), (L * 0.3, W * 0.85, 0.08), s2, 2)  # front rack
    m.box((-L * 0.32, 0, 0.55), (L * 0.3, W * 0.85, 0.08), s2, 2)  # rear rack
    m.box((-L * 0.05, 0, 0.7), (L * 0.3, W * 0.3, 0.14), DARK)  # seat
    m.cylinder((L * 0.2, -W * 0.3, 0.95), (L * 0.2, W * 0.3, 0.95), 0.025, STEEL, n=4)
    m.box((L * 0.32, W * 0.2, 0.63), (0.18, 0.18, 0.02), mk, 3)
    scorch(m, dmg, [(0, 0, 0.3), (L * 0.2, 0, 0.2)], 0.71)
    return m, 0.7, (-L * 0.4, 0, 0.4)


def _moto(spec, paint, frame, moving, dmg):
    L, W = spec["L"], spec["W"]
    p, s2, mk = paint
    m = Mesh()
    for x in (L * 0.36, -L * 0.36):
        m.wheel((x, 0, 0.32), 0.32, 0.12, TYRE, n=10, spin=frame * 0.9 if moving else 0)
    m.box((0, 0, 0.45), (L * 0.5, 0.26, 0.3), p, 1, top=(0.8, 0.9))  # tank / frame
    m.box((-L * 0.15, 0, 0.75), (L * 0.3, 0.24, 0.08), DARK)  # seat
    m.cylinder((L * 0.36, 0, 0.32), (L * 0.28, 0, 0.95), 0.03, STEEL, n=4)  # fork
    m.cylinder((L * 0.28, -W * 0.45, 0.98), (L * 0.28, W * 0.45, 0.98), 0.025, STEEL, n=4)
    m.box((-L * 0.36, 0, 0.62), (L * 0.2, 0.3, 0.06), s2, 2)  # rear rack
    m.box((L * 0.05, 0, 0.75), (0.15, 0.27, 0.01), mk, 3)
    return m, 0.8, (-L * 0.45, 0.1, 0.35)


def _truck(spec, paint, frame, moving, dmg, cargo=None, role=None):
    L, W = spec["L"], spec["W"]
    p, s2, mk = paint
    m = Mesh()
    ax = spec.get("axles", 3)
    cab = spec.get("cab", 0.26)
    xs = [L * 0.34] + [L * (-0.04 - i * (0.36 / max(1, ax - 2) if ax > 2 else 0.36)) for i in range(ax - 1)]
    wheels(m, xs, W, 0.5, 0.34, frame, moving, inset=0.4)
    m.box((0, 0, 0.55), (L * 0.96, W * 0.8, 0.3), STEEL)  # chassis
    cx = L / 2 - cab * L / 2
    m.box((cx, 0, 0.85), (cab * L, W * 0.96, 1.55), p, 1, top=(0.84, 0.94), top_shift=(-0.12, 0))  # cab
    m.box((cx + cab * L * 0.36, 0, 1.6), (0.05, W * 0.8, 0.6), GLASS)  # windscreen
    m.box((cx - cab * L * 0.1, -W * 0.25, 2.4), (0.5, 0.4, 0.02), mk, 3)
    cl = L * (1 - cab) - 0.25
    ccx = -L / 2 + cl / 2
    cargo = cargo or spec.get("cargo", "canvas")
    if role == "ambulance":
        cargo = "box"
    elif role in ("workshop", "ew"):
        cargo = "shelter"
    elif role == "supply":
        cargo = "crates"
    top = 0.85
    if cargo == "canvas":
        m.box((ccx, 0, 0.85), (cl, W * 0.96, 0.55), p, 1)
        m.prism_x((ccx, 0, 1.4), cl, [(-W * 0.48, 0), (W * 0.48, 0), (W * 0.42, 0.95), (0, 1.15), (-W * 0.42, 0.95)], s2, 2)
        top = 2.5
    elif cargo in ("box", "shelter"):
        m.box((ccx, 0, 0.85), (cl, W * 0.98, 2.05), s2 if cargo == "shelter" else p, 2 if cargo == "shelter" else 1)
        top = 2.9
        if role == "ambulance":  # red crosses on the box (markings slot)
            for side in (-1, 1):
                m.box((ccx, side * (W * 0.49 + 0.01), 1.6), (0.9, 0.01, 0.3), mk, 3)
                m.box((ccx, side * (W * 0.49 + 0.01), 1.3), (0.3, 0.01, 0.9), mk, 3)
            m.box((ccx, 0, top), (0.9, 0.3, 0.01), mk, 3)
            m.box((ccx, 0, top), (0.3, 0.9, 0.01), mk, 3)
        else:
            m.box((ccx + cl * 0.3, 0, top), (cl * 0.2, W * 0.4, 0.12), STEEL)  # AC unit
            if role == "ew":
                m.cylinder((ccx - cl * 0.3, 0, top), (ccx - cl * 0.3, 0, top + 3.2), 0.1, STEEL, n=6)  # mast
                m.box((ccx - cl * 0.3, 0, top + 3.2), (0.1, 1.6, 0.5), "#c8ccd0")
                m.box((ccx - cl * 0.3, 0, top + 2.4), (0.6, 0.1, 0.6), "#c8ccd0")
                for k in range(3):
                    antenna(m, ccx - cl * (0.1 - 0.15 * k), W * 0.35 * (-1) ** k, top, 1.8)
    elif cargo == "tank":
        m.cylinder((ccx - cl / 2 + 0.2, 0, 1.75), (ccx + cl / 2 - 0.2, 0, 1.75), W * 0.44, s2, 2, n=12)
        top = 1.75 + W * 0.44
    elif cargo == "crates":
        m.box((ccx, 0, 0.85), (cl, W * 0.96, 0.4), p, 1)
        for i, (dx, dy) in enumerate(((-0.3, -0.22), (-0.3, 0.22), (0.05, -0.22), (0.05, 0.22), (0.35, 0.0))):
            m.box((ccx + dx * cl, dy * W, 1.25), (cl * 0.24, W * 0.4, 0.55 + 0.1 * (i % 2)), SAND if i % 2 else "#6a6248")
        top = 1.9
    else:  # flat bed: a weapon system rides on it
        m.box((ccx, 0, 0.85), (cl, W * 0.96, 0.18), "#4a4438")
        top = 1.03
    scorch(m, dmg, [(cx, 0, 0.6), (ccx, W * 0.15, 0.8), (ccx - cl * 0.3, -W * 0.15, 0.6)], max(top, 0.85) + 0.01)
    return m, top, (L / 2 - cab * L, W * 0.45, 2.6)


def _emplacement(spec, paint, frame, moving, dmg):
    """Sandbag ring (open at the back) around a weapon pit."""
    L = spec["L"]
    p, s2, mk = paint
    m = Mesh()
    R = L / 2
    m.cylinder((0, 0, -0.02), (0, 0, 0.02), R * 0.82, "#6a5a40", n=14)  # dug floor
    n = 14
    for k in range(n):
        a = 2 * math.pi * k / n
        if spec.get("gap") and abs(math.atan2(math.sin(a - math.pi), math.cos(a - math.pi))) < 0.5:
            continue
        for lay in range(2):
            a2 = a + (math.pi / n if lay else 0)
            c = (R * 0.9 * math.cos(a2), R * 0.9 * math.sin(a2), lay * 0.28)
            m.add(Mesh().box((0, 0, 0), (0.42, 2 * math.pi * R * 0.9 / n * 0.95, 0.28), SAND, 0, top=(0.8, 0.9)), offset=c, yaw=a2)
    m.box((-R * 0.4, R * 0.45, 0), (0.5, 0.35, 0.3), s2, 2)  # ammo boxes
    m.box((-R * 0.4, R * 0.1, 0), (0.5, 0.35, 0.3), s2, 2)
    m.box((-R * 0.4, R * 0.1, 0.3), (0.2, 0.2, 0.01), mk, 3)
    scorch(m, dmg, [(R * 0.3, 0, 0.6), (-R * 0.2, -R * 0.3, 0.5)], 0.03)
    return m, 0.0, (0, -R * 0.4, 0.2)


def _towed(spec, paint, frame, moving, dmg):
    """Gun carriage: axle, two wheels, split trails reaching back (the gun is the part)."""
    L, W = spec["L"], spec["W"]
    p, s2, mk = paint
    m = Mesh()
    wheels(m, (0.0,), W, 0.55, 0.3, frame, moving, inset=0.42)
    m.cylinder((0, -W * 0.42, 0.55), (0, W * 0.42, 0.55), 0.08, STEEL, n=6)
    spread = 0.1 if moving else 0.32  # trails closed for towing, opened in battery
    for side in (-1, 1):
        a = (0.15, side * 0.2, 0.5)
        b = (-L * 0.5, side * W * spread, 0.1)
        m.cylinder(a, b, 0.09, p, 1, n=6)
        m.box((b[0], b[1], 0.0), (0.35, 0.4, 0.12), s2, 2)  # spade
    m.box((0.1, 0, 0.6), (1.0, 0.8, 0.3), p, 1)  # saddle
    m.box((-0.2, 0.25, 0.9), (0.2, 0.2, 0.01), mk, 3)
    scorch(m, dmg, [(-L * 0.2, 0, 0.5)], 0.02)
    return m, 0.9, (0.0, 0.0, 0.4)


def _robot(spec, paint, frame, moving, dmg):
    L, W = spec["L"], spec["W"]
    p, s2, mk = paint
    st = spec.get("style", "tracked")
    m = Mesh()
    if st == "quadruped":
        for k, (x, side) in enumerate(((L * 0.32, 1), (L * 0.32, -1), (-L * 0.32, 1), (-L * 0.32, -1))):
            ph = (frame * math.pi / 2 + (k in (1, 2)) * math.pi) if moving else 0
            sw = 0.14 * math.sin(ph)
            knee = (x + sw * 0.5 + 0.06, side * W * 0.42, 0.3 + 0.05 * max(0, math.cos(ph)))
            m.cylinder((x, side * W * 0.38, 0.55), knee, 0.04, s2, 2, n=5)
            m.cylinder(knee, (x + sw, side * W * 0.42, 0.02), 0.035, DARK, n=5)
        m.box((0, 0, 0.5), (L * 0.85, W * 0.62, 0.18), p, 1, top=(0.92, 0.9))
        m.box((L * 0.46, 0, 0.5), (0.1, W * 0.4, 0.12), DARK)  # sensor head
        m.box((0, W * 0.15, 0.68), (0.2, 0.08, 0.01), mk, 3)
        return m, 0.68, (-L * 0.4, 0, 0.6)
    if st in ("wheeled", "logistics", "recon"):
        ax = 3 if st != "recon" else 2
        r = 0.32 if st != "recon" else 0.16
        xs = [L * (0.34 - i * 0.68 / max(1, ax - 1)) for i in range(ax)]
        wheels(m, xs, W, r, 0.22 if st != "recon" else 0.1, frame, moving, inset=0.4)
        hb = r * 0.8
        h = 0.4 if st != "recon" else 0.14
        m.box((0, 0, hb), (L * 0.86, W * 0.66, h), p, 1, top=(0.94, 0.9))
        top = hb + h
        if st == "logistics":
            m.box((-L * 0.05, 0, top), (L * 0.6, W * 0.64, 0.3), s2, 2)
            m.box((-L * 0.05, 0, top + 0.3), (L * 0.5, W * 0.5, 0.25), SAND)
            top += 0.55
        if st == "recon":
            m.cylinder((L * 0.1, 0, top), (L * 0.1, 0, top + 0.3), 0.02, STEEL, n=4)
            m.box((L * 0.1, 0, top + 0.3), (0.08, 0.12, 0.07), DARK)
        m.box((L * 0.25, W * 0.15, top), (L * 0.1, W * 0.1, 0.01), mk, 3)
        scorch(m, dmg, [(0, 0, L * 0.2)], top + 0.01)
        return m, top, (-L * 0.45, 0, hb + 0.1)
    # tracked / medevac
    tracks(m, L, W, W * 0.24, frame, moving, 0.4, wheels=4)
    m.box((0, 0, 0.22), (L * 0.8, W * 0.5, 0.32), p, 1)
    top = 0.54
    if st == "medevac":
        m.box((-L * 0.05, 0, top), (L * 0.75, W * 0.6, 0.06), s2, 2)  # stretcher bed
        m.box((-L * 0.05, 0, top + 0.06), (L * 0.6, W * 0.38, 0.12), "#d8d4c4")  # stretcher
        m.box((L * 0.2, 0, top + 0.18), (0.3, 0.1, 0.01), mk, 3)
        m.box((L * 0.2, 0, top + 0.18), (0.1, 0.3, 0.01), mk, 3)
    else:
        m.box((-L * 0.15, W * 0.12, top), (L * 0.12, W * 0.1, 0.01), mk, 3)
        m.cylinder((L * 0.3, 0, top), (L * 0.3, 0, top + 0.35), 0.03, STEEL, n=4)
        m.box((L * 0.3, 0, top + 0.35), (0.12, 0.18, 0.1), DARK)  # camera head
    scorch(m, dmg, [(0, 0, L * 0.2)], top + 0.01)
    return m, top, (-L * 0.42, 0, 0.4)


def hull(arch, spec, paint, frame=0, moving=False, dmg=0):
    """Hull mesh, part mounts {slug: (x, y, z)} and exhaust point."""
    if arch == "tank":
        m, top, ex = _tank(spec, paint, frame, moving, dmg)
    elif arch == "apc_tracked":
        m, top, ex = _tank(spec, paint, frame, moving, dmg, H=1.35, wheels_n=5, apc=True)
    elif arch == "engineer":
        m, top, ex = _tank(spec, paint, frame, moving, dmg, H=1.4, blade=True, apc=True)
    elif arch == "amphibious":
        m, top, ex = _tank(spec, paint, frame, moving, dmg, wheels_n=6, amphib=True)
    elif arch == "wheeled":
        m, top, ex = _wheeled(spec, paint, frame, moving, dmg)
    elif arch == "command":
        m, top, ex = _wheeled(spec, paint, frame, moving, dmg, H=1.5, command=True)
    elif arch in ("jeep", "pickup", "mrap"):
        style = "mrap" if arch == "mrap" else "pickup" if arch == "pickup" else spec.get("style", "open")
        m, top, ex = _light(spec, paint, frame, moving, dmg, style)
    elif arch == "quad":
        m, top, ex = _quad(spec, paint, frame, moving, dmg)
    elif arch == "moto_mil":
        m, top, ex = _moto(spec, paint, frame, moving, dmg)
    elif arch in ("truck", "truck_mil"):
        m, top, ex = _truck(spec, paint, frame, moving, dmg, role=spec.get("role"))
    elif arch == "ew_truck":
        m, top, ex = _truck(spec, paint, frame, moving, dmg, role="ew")
    elif arch == "emplacement":
        m, top, ex = _emplacement(spec, paint, frame, moving, dmg)
    elif arch == "towed":
        m, top, ex = _towed(spec, paint, frame, moving, dmg)
    elif arch == "robot":
        m, top, ex = _robot(spec, paint, frame, moving, dmg)
    else:
        raise KeyError(arch)
    mounts = {}
    if spec.get("turret"):
        mounts[spec.get("part_slug", "tourelle")] = (spec.get("mount", 0) * spec["L"], 0.0, top)
    for part in spec.get("parts_iso", []):
        mounts[part["slug"]] = (part.get("x", 0) * spec["L"], part.get("y", 0) * spec["W"], top)
    return m, mounts, ex


# ---------------------------------------------------------------------------------------------------------- parts
def _barrel(m, x0, length, z, r, color, slot, pitch=0.0, y=0.0, brake=True):
    c, s = math.cos(pitch), math.sin(pitch)
    a, b = (x0, y, z), (x0 + length * c, y, z + length * s)
    m.cylinder(a, b, r, color, slot, n=7)
    if brake:
        m.cylinder((x0 + (length - 0.4) * c, y, z + (length - 0.4) * s), b, r * 1.7, STEEL, 0, n=7)
    return b


def part(spec, paint, frame=0, fire=0, dmg=0):
    """Turret / weapon mesh around its pivot, its muzzles and the direction they fire along."""
    kind = spec.get("turret") or spec.get("robot_part")
    p, s2, mk = paint
    L, W = spec["L"], spec["W"]
    tr = spec.get("turret_size", 0.4) * W
    recoil = (0.0, 0.35, 0.15, 0.05)[fire % 4] if fire else 0.0
    m = Mesh()
    muzzles, pitch = [], 0.0
    if kind in ("tank", "mbt"):
        mbt = kind == "mbt"
        m.box((0, 0, 0), (tr * (2.4 if mbt else 2.0), tr * (1.9 if mbt else 1.7), 0.72), p, 1, top=(0.86 if mbt else 0.8, 0.82), top_shift=(-0.08, 0))
        m.box((-tr * (1.3 if mbt else 1.1), 0, 0.08), (tr * 0.5, tr * 1.4, 0.5), s2, 2)  # bustle
        m.cylinder((-tr * 0.25, tr * 0.42, 0.72), (-tr * 0.25, tr * 0.42, 0.95), 0.24, p, 1, n=8)  # cupola
        m.box((tr * 0.15, -tr * 0.55, 0.72), (tr * 0.35, tr * 0.18, 0.02), mk, 3)
        bl = spec.get("barrel", 0.6) * L
        muzzles.append(_barrel(m, tr * 0.85 - recoil, bl * 0.95, 0.38, max(0.07, spec.get("barrel_w", 0.06) * W * 0.4), p, 1))
    elif kind == "casemate":
        bl = spec.get("barrel", 0.6) * L
        m.box((0, 0, -0.2), (0.6, 0.7, 0.4), s2, 2)  # mantlet
        muzzles.append(_barrel(m, 0.2 - recoil, bl * 0.75, 0.0, 0.08, p, 1))
    elif kind == "ifv":
        m.box((0, 0, 0), (tr * 1.8, tr * 1.5, 0.55), p, 1, top=(0.8, 0.8))
        m.box((-tr * 0.2, tr * 0.6, 0.55), (0.4, 0.3, 0.2), DARK)  # sight
        for side in (-1, 1):
            m.box((-tr * 0.1, side * tr * 0.9, 0.15), (0.6, 0.25, 0.3), s2, 2)  # missile pods
        m.box((0, -tr * 0.3, 0.55), (0.3, 0.3, 0.01), mk, 3)
        muzzles.append(_barrel(m, tr * 0.8 - recoil * 0.5, 2.4, 0.3, 0.05, STEEL, 0))
    elif kind in ("mg", "rws"):
        m.box((0, 0, 0), (0.7, 0.55, 0.38), p, 1, top=(0.85, 0.85))
        m.box((-0.05, 0.3, 0.2), (0.3, 0.12, 0.2), DARK)  # optics
        m.box((-0.3, -0.2, 0.0), (0.3, 0.25, 0.25), s2, 2)  # ammo box
        muzzles.append(_barrel(m, 0.3 - recoil * 0.3, 1.2, 0.22, 0.035, STEEL, 0, brake=False))
    elif kind == "artillery":
        m.box((0, 0, 0), (tr * 2.6, tr * 2.0, 1.1), p, 1, top=(0.94, 0.9))
        m.box((-tr * 0.6, tr * 0.6, 1.1), (0.6, 0.5, 0.2), s2, 2)
        m.box((tr * 0.3, -tr * 0.5, 1.1), (tr * 0.4, 0.2, 0.01), mk, 3)
        pitch = math.radians(14)
        muzzles.append(_barrel(m, tr * 1.1 - recoil, spec.get("barrel", 0.7) * L * 0.95, 0.65, 0.1, p, 1, pitch))
    elif kind == "aa":
        m.box((0, 0, 0), (tr * 1.8, tr * 1.7, 0.9), p, 1, top=(0.85, 0.85))
        m.cylinder((-tr * 0.7, 0, 0.9), (-tr * 0.7, 0, 1.3), 0.08, STEEL, n=5)
        m.box((-tr * 0.7, 0, 1.3), (0.1, 1.2, 0.6), "#c8ccd0")  # search radar
        m.box((tr * 0.2, 0, 0.9), (0.4, 0.4, 0.01), mk, 3)
        pitch = math.radians(25)
        for side in (-1, 1):
            muzzles.append(_barrel(m, tr * 0.5 - recoil * 0.4, 2.4, 0.55, 0.05, STEEL, 0, pitch, y=side * tr * 1.0, brake=False))
    elif kind == "crane":
        m.box((0, 0, 0), (1.2, 1.2, 0.6), p, 1)
        pitch = math.radians(28)
        tip = _barrel(m, 0.2, L * 0.5, 0.4, 0.14, s2, 2, pitch, brake=False)
        m.cylinder(tip, (tip[0], tip[1], tip[2] - 1.0), 0.02, DARK, n=4)
        m.box((tip[0], tip[1], tip[2] - 1.15), (0.2, 0.2, 0.15), "#e3a51c")  # hook
        m.box((-0.3, 0.3, 0.6), (0.3, 0.3, 0.01), mk, 3)
        return m, [], (0, 0, -1)
    elif kind == "launcher":
        m.box((0, 0, 0), (1.0, 1.4, 0.4), STEEL)
        m.cylinder((0, 0, 0.4), (0, 0, 1.0), 0.2, STEEL, n=6)  # elevation post
        pitch = math.radians(20 + (0 if not fire else 0))
        pod = Mesh()
        pod.box((0, 0, -0.55), (L * 0.36, W * 0.8, 1.1), p, 1)
        for i in range(3):
            for j in range(2):  # tube ends
                pod.box((L * 0.18 + 0.01, (i - 1) * W * 0.24, -0.4 + j * 0.5), (0.02, W * 0.18, 0.3), DARK)
        pod.box((0, -W * 0.2, 0.55), (0.6, 0.4, 0.01), mk, 3)
        m.add(pod, offset=(0, 0, 1.3), pitch=pitch)
        cp, sp = math.cos(pitch), math.sin(pitch)
        for i in range(3):
            for j in range(2):
                x, z = L * 0.18, -0.4 + j * 0.5 + 0.15
                muzzles.append((x * cp - z * sp, (i - 1) * W * 0.24, 1.3 + x * sp + z * cp))
    elif kind == "mortar_tube":
        m.cylinder((0, 0, 0.0), (0, 0, 0.08), 0.45, STEEL, n=8)  # baseplate
        pitch = math.radians(55)
        ln = spec.get("tube", 0.9) * (1.3 if spec["L"] > 3.0 else 1.1)
        muzzles.append(_barrel(m, -recoil * 0.3, ln, 0.1, 0.07 + 0.02 * (ln > 1.3), p, 1, pitch, brake=False))
        m.cylinder((ln * 0.4, -0.25, 0.0), (ln * 0.35, 0, ln * 0.35), 0.025, STEEL, n=4)  # bipod
        m.cylinder((ln * 0.4, 0.25, 0.0), (ln * 0.35, 0, ln * 0.35), 0.025, STEEL, n=4)
    elif kind == "towed_gun":
        m.box((0.2, 0, 0.0), (0.12, W * 0.8, 0.9), p, 1, top=(1.0, 0.9))  # shield
        m.box((0.0, 0, 0.0), (1.4, 0.5, 0.35), s2, 2)  # cradle
        m.box((0.2, W * 0.3, 0.6), (0.01, 0.3, 0.2), mk, 3)
        pitch = math.radians(8)
        muzzles.append(_barrel(m, 0.3 - recoil, spec.get("barrel", 0.6) * L * 0.9, 0.3, 0.09, p, 1, pitch))
    elif kind == "aa_gun":
        m.cylinder((0, 0, 0), (0, 0, 0.5), 0.35, STEEL, n=8)
        m.box((0, 0, 0.5), (1.0, 1.1, 0.35), p, 1)
        m.box((-0.45, 0, 0.85), (0.35, 0.4, 0.25), DARK)  # seat
        m.box((0, -0.35, 0.85), (0.3, 0.2, 0.01), mk, 3)
        pitch = math.radians(30)
        for side in (-1, 1):
            muzzles.append(_barrel(m, 0.3 - recoil * 0.3, 2.2, 0.75, 0.045, STEEL, 0, pitch, y=side * 0.3, brake=False))
    elif kind in ("sam_short", "sam_medium", "sam_long", "radar"):
        if kind == "radar":
            m.box((0, 0, 0), (1.2, 1.2, 0.5), p, 1)
            m.cylinder((0, 0, 0.5), (0, 0, 2.0), 0.1, STEEL, n=6)
            spin = frame * math.pi / 4 if fire == -1 else 0.0
            panel = Mesh().box((0, 0, -0.9), (0.15, 3.0, 1.8), "#c8ccd0", 0, top=(1, 1))
            panel.box((0.08, 0, -0.1), (0.01, 0.6, 0.2), mk, 3)
            m.add(panel, offset=(0, 0, 2.9), yaw=spin, pitch=-math.radians(12))
            return m, [], (1, 0, 0)
        m.box((0, 0, 0), (1.4, 1.4, 0.5 if kind != "sam_short" else 0.8), p, 1, top=(0.9, 0.9))
        if kind == "sam_short":
            pitch = math.radians(15)
            m.cylinder((-0.3, 0, 0.8), (-0.3, 0, 1.2), 0.06, STEEL, n=5)
            m.box((-0.3, 0, 1.2), (0.08, 1.0, 0.5), "#c8ccd0")
            for side in (-1, 1):
                for j in range(2):
                    for i in range(2):
                        y, z = side * (0.9 + i * 0.28), 0.3 + j * 0.28
                        m.cylinder((-0.4, y, z), (1.0, y, z + 1.4 * math.tan(pitch)), 0.12, s2, 2, n=6)
                        muzzles.append((1.0, y, z + 1.4 * math.tan(pitch)))
            m.box((0.2, 0, 0.8), (0.3, 0.3, 0.01), mk, 3)
        else:
            n = 3 if kind == "sam_medium" else 4
            pitch = math.radians(30 if kind == "sam_medium" else 55)
            ln = 4.2 if kind == "sam_medium" else 6.0
            r = 0.26 if kind == "sam_medium" else 0.34
            cp, sp = math.cos(pitch), math.sin(pitch)
            for i in range(n):
                y = (i - (n - 1) / 2) * r * 2.1
                a = (-ln * 0.3 * cp, y, 0.5 + r)
                b = (a[0] + ln * cp, y, a[2] + ln * sp)
                m.cylinder(a, b, r, s2, 2, n=8)
                m.cylinder((b[0] - 0.02 * cp, y, b[2] - 0.02 * sp), b, r * 0.85, DARK, 0, n=8)  # canister lid
                muzzles.append(b)
            m.box((0, 0, 0.5), (0.3, 0.3, 0.01), mk, 3)
    elif kind == "arm":
        m.cylinder((0, 0, 0), (0, 0, 0.2), 0.1, STEEL, n=6)
        a = (0.0, 0.0, 0.15)
        e = (L * 0.28, 0, 0.65 + (0.1 if fire else 0))
        w = (L * 0.6, 0, 0.35 - (0.1 if fire else 0))
        m.cylinder(a, e, 0.05, s2, 2, n=5)
        m.cylinder(e, w, 0.04, s2, 2, n=5)
        g = 0.06 if fire in (1, 2) else 0.1
        for side in (-1, 1):
            m.box((w[0] + 0.08, side * g, w[2] - 0.06), (0.16, 0.025, 0.12), DARK)
        return m, [(w[0] + 0.16, 0, w[2])], (1, 0, 0)
    else:
        raise KeyError(kind)
    c, s = math.cos(pitch), math.sin(pitch)
    return m, muzzles, (c, 0, s)
