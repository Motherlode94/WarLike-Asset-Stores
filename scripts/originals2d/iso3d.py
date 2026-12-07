"""WAR MILITARY COLLECTION, MIL.07 — a small 3D → 2:1 isometric SVG renderer for vehicles and buildings.

Models are lists of flat faces (boxes, frustums, prisms, cylinders) in metres, x forward, y left, z up, each with a
colour and a material slot (1 body paint, 2 secondary, 3 markings, 0 fixed). Faces facing away are culled, the others
are lit by one sun and painted back to front. The key pass paints every face in its slot's key colour, flat, for the
material masks the Store recolours with.
"""
from __future__ import annotations

import math

from core import OUTLINE, circle, f, shade

ELEV = math.atan(0.5)                                   # 2:1 dimetric
VIEW = (math.cos(ELEV) / math.sqrt(2), math.cos(ELEV) / math.sqrt(2), math.sin(ELEV))  # toward the camera
SUN = (-0.35, 0.55, 0.76)
KX, KY = 0.8944, 0.4472
KEYS = {1: "#ff0000", 2: "#00ff00", 3: "#0000ff"}
DIRS = ["e", "se", "s", "sw", "w", "nw", "n", "ne"]


def yaw_of(name):
    """World yaw whose +x (forward) points to the named screen direction (same as iso_rig.facing_angle)."""
    sx, sy = {"e": (1, 0), "se": (1, 1), "s": (0, 1), "sw": (-1, 1), "w": (-1, 0), "nw": (-1, -1), "n": (0, -1), "ne": (1, -1)}[name]
    return math.atan2(-sx / (2 * KX) + sy / (2 * KY), sx / (2 * KX) + sy / (2 * KY))


def _sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def _dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def _cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _norm(a):
    n = math.sqrt(_dot(a, a)) or 1
    return (a[0] / n, a[1] / n, a[2] / n)


class Mesh:
    def __init__(self):
        self.faces = []  # (points, colour, slot, extra)

    def face(self, pts, color, slot=0, extra=None, inside=None):
        """Add a polygon; with `inside` (a point within the solid) the winding is fixed so the normal points out."""
        if inside is not None and len(pts) >= 3:
            n = _cross(_sub(pts[1], pts[0]), _sub(pts[2], pts[0]))
            cen = tuple(sum(q[i] for q in pts) / len(pts) for i in range(3))
            if _dot(n, _sub(cen, inside)) < 0:
                pts = list(reversed(pts))
        self.faces.append((pts, color, slot, extra or {}))
        return self

    def add(self, other, offset=(0, 0, 0), yaw=0.0, pitch=0.0):
        """Merge another mesh, turned (pitch about y, then yaw about z) and moved."""
        for pts, c, s, e in other.faces:
            self.faces.append(([_place(p, offset, yaw, pitch) for p in pts], c, s, e))
        return self

    # ------------------------------------------------------------------ primitives
    def box(self, c, size, color, slot=0, top=None, top_shift=(0, 0), bottom=True):
        """Box centred at c (x, y, z of the bottom face centre), size (lx, ly, lz). `top` = (sx, sy) scale of the
        top face (a frustum: sloped glacis, turret), shifted by top_shift metres."""
        cx, cy, cz = c
        lx, ly, lz = size
        tx, ty = top or (1, 1)
        b = [(cx + sx * lx / 2, cy + sy * ly / 2, cz) for sx, sy in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
        t = [(cx + top_shift[0] + sx * lx * tx / 2, cy + top_shift[1] + sy * ly * ty / 2, cz + lz) for sx, sy in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
        mid = (cx + top_shift[0] / 2, cy + top_shift[1] / 2, cz + lz / 2)
        self.face(t, color, slot, inside=mid)
        if bottom:
            self.face(b, color, slot, inside=mid)
        for i in range(4):
            j = (i + 1) % 4
            self.face([b[i], b[j], t[j], t[i]], color, slot, inside=mid)
        return self

    def prism_x(self, c, length, profile, color, slot=0):
        """Prism along x: `profile` is a list of (y, z) points (counter-clockwise seen from +x), extruded over length."""
        cx, cy, cz = c
        f_ = [(cx + length / 2, cy + y, cz + z) for y, z in profile]
        b_ = [(cx - length / 2, cy + y, cz + z) for y, z in profile]
        my, mz = sum(y for y, _ in profile) / len(profile), sum(z for _, z in profile) / len(profile)
        mid = (cx, cy + my, cz + mz)
        self.face(f_, color, slot, inside=mid)
        self.face(b_, color, slot, inside=mid)
        n = len(profile)
        for i in range(n):
            j = (i + 1) % n
            self.face([b_[i], b_[j], f_[j], f_[i]], color, slot, inside=mid)
        return self

    def cylinder(self, a, b, r, color, slot=0, n=10, caps=True):
        """Cylinder between points a and b."""
        ax = _norm(_sub(b, a))
        ref = (0, 0, 1) if abs(ax[2]) < 0.9 else (1, 0, 0)
        u = _norm(_cross(ax, ref))
        v = _cross(ax, u)
        ring = lambda p: [(p[0] + r * (math.cos(t) * u[0] + math.sin(t) * v[0]), p[1] + r * (math.cos(t) * u[1] + math.sin(t) * v[1]),
                           p[2] + r * (math.cos(t) * u[2] + math.sin(t) * v[2])) for t in (2 * math.pi * k / n for k in range(n))]
        ra, rb = ring(a), ring(b)
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2)
        for i in range(n):
            j = (i + 1) % n
            self.face([ra[i], ra[j], rb[j], rb[i]], color, slot, inside=mid)
        if caps:
            self.face(ra, color, slot, inside=mid)
            self.face(rb, color, slot, inside=mid)
        return self

    def wheel(self, c, r, width, color="#1e1e20", n=10, spin=0.0):
        """Wheel on the y axis at c; `spin` turns a hub mark so motion reads."""
        a, b = (c[0], c[1] - width / 2, c[2]), (c[0], c[1] + width / 2, c[2])
        self.cylinder(a, b, r, color, 0, n)
        hub = [(c[0] + r * 0.55 * math.cos(spin + k * math.pi / 2), c[1] + width / 2 + 0.01, c[2] + r * 0.55 * math.sin(spin + k * math.pi / 2)) for k in range(4)]
        self.face(hub, "#5a5a5c", 0, inside=c)
        return self


def _place(p, off, yaw, pitch):
    x, y, z = p
    if pitch:
        cp, sp = math.cos(pitch), math.sin(pitch)
        x, z = x * cp - z * sp, x * sp + z * cp
    if yaw:
        cy, sy = math.cos(yaw), math.sin(yaw)
        x, y = x * cy - y * sy, x * sy + y * cy
    return (x + off[0], y + off[1], z + off[2])


def project(p, ppm):
    x, y, z = p
    return ((x - y) * KX * ppm, ((x + y) * KY - z) * ppm)


def render(mesh, yaw, ppm, key=False, tone=0.0, outline=0.8):
    """SVG of the mesh turned by `yaw`, at `ppm` px per metre, pivot (0, 0, 0) at the SVG origin.
    `tone` darkens every colour (damage: -0.15, wreck: -0.45)."""
    faces = []
    for pts, color, slot, extra in mesh.faces:
        w = [_place(p, (0, 0, 0), yaw, 0) for p in pts]
        if len(w) < 3:
            continue
        n = _norm(_cross(_sub(w[1], w[0]), _sub(w[2], w[0])))
        if _dot(n, VIEW) <= 1e-4:
            continue
        cen = tuple(sum(q[i] for q in w) / len(w) for i in range(3))
        d = _dot(cen, VIEW)
        if key:
            fill = KEYS.get(slot, color)
            if slot == 0:
                fill = shade(color, tone)
        else:
            light = 0.72 + 0.4 * max(0.0, _dot(n, SUN))
            fill = shade(color, (light - 1.0) + tone)
        pts2 = [project(q, ppm) for q in w]
        path = "M" + " L".join(f"{f(x)} {f(y)}" for x, y in pts2) + " Z"
        stroke = "" if key else f' stroke="{OUTLINE}" stroke-width="{outline}" stroke-linejoin="round"'
        faces.append((d, f'<path d="{path}" fill="{fill}"{stroke}/>'))
    faces.sort(key=lambda t: t[0])
    return "".join(s for _, s in faces)


def point(p, yaw, ppm):
    """Screen position of a model point (sockets, turret mounts)."""
    return project(_place(p, (0, 0, 0), yaw, 0), ppm)


def bounds(mesh, ppm):
    """Screen bounding box of the mesh over the 8 directions (to size a cell)."""
    xs, ys = [], []
    for name in DIRS:
        yaw = yaw_of(name)
        for pts, *_ in mesh.faces:
            for p in pts:
                x, y = point(p, yaw, ppm)
                xs.append(x)
                ys.append(y)
    return min(xs), min(ys), max(xs), max(ys)
