"""WAR MILITARY COLLECTION, MIL.07 — military land vehicles in 2:1 isometric (2.5D), 8 directions (`vehicles-iso`).

The same machines as the top-down collections (vehicles-topdown, armor-topdown, artillery-topdown, robots-topdown),
with the same slugs and specs, modelled in 3D (iso_vehicles_models.py) and drawn by iso3d.py:

- hull sheet: idle / move / idle_damaged / move_damaged / destroyed × 8 directions (`move_se`…), 40 clips;
- one sheet per turret or moving part: idle / attack / idle_damaged / destroyed (+ radar) × 8 directions, so the
  turret turns on its own; its pivot (turret ring) is the cell centre, placed on the hull's socket of the same name
  (one point per hull clip and frame, Sprite Socket 2D), also written as `mount.byDirection`;
- sockets: part mounts and exhaust on the hull, muzzles (with their screen angle) on the parts;
- three recolourable paint slots, the 7 faction presets of the top-down sheets; 32 px = 1 m; pivot on the ground
  under the hull centre (turrets: their ring).
"""
from __future__ import annotations

import math
import sys

import armor_td as A
import artillery_td as AR
import iso3d as I
import iso_vehicles_models as MD
import naval_td as N
import vehicles as VH
import vehicles_td as V
from core import AnimatedSheet, Collection, circle, clean_dir, f, group, rng
from vehicles_td import Paint

PPM = 32
G = ("iron-defiance", "broken-front", "war-military-collection")
LAND_ARCH = {"tank", "wheeled", "truck"}


def catalogue():
    """(slug, name, family, arch, spec, colours, source collection) for every military land vehicle drawn from above."""
    out = []
    for slug, name, family, kind, arch, spec, colors, _games in VH.VEHICLES:
        if kind == VH.M and arch in LAND_ARCH:
            out.append((slug, name, family, arch, dict(spec), colors, "vehicles-topdown"))
    for src, cid in ((A.VEHICLES, "armor-topdown"), (AR.VEHICLES, "artillery-topdown")):
        for slug, name, family, arch, spec, colors in src:
            out.append((slug, name, family, arch, dict(spec), colors, cid))
    for slug, name, arch, spec, colors, parts in N.ROBOTS:
        sp = dict(spec)
        sp["parts_iso"] = [dict(p) for p in parts]
        out.append((slug, name, "Robots", arch, sp, colors, "robots-topdown"))
    return out


def parts_of(spec):
    """(slug, label, part spec) of each moving part."""
    out = []
    if spec.get("turret"):
        out.append((spec.get("part_slug", "tourelle"), spec.get("part_label", "Tourelle"), spec))
    for p in spec.get("parts_iso", []):
        out.append((p["slug"], p["label"], dict(spec, turret=None, robot_part=p.get("robot_part"))))
    return out


# ---------------------------------------------------------------------------------------------------------- effects
def smoke(seed, frame, x, y, level):
    """Smoke rising from a screen point (damaged: grey wisps; destroyed: black column and flames)."""
    if level <= 0:
        return ""
    r = rng("iso-smoke", seed)
    s = ""
    n = 3 + 2 * level
    for k in range(n):
        t = ((frame / 4) + k / n) % 1
        px, py = x + t * 8 * level + r.uniform(-2, 2), y - 4 - t * 26 * level + r.uniform(-2, 2)
        s += circle((px, py), 3 + t * 6 * level, "#3a3634" if level == 2 else "#7a7672", None, extra=f' opacity="{f(0.6 * (1 - t))}"')
    if level == 2:
        for k in range(4):
            fl = (frame + k) % 4
            bx = x + (k - 1.5) * 5
            s += (f'<path d="M{f(bx - 3)} {f(y + 2)} L{f(bx)} {f(y - 7 - fl * 2)} L{f(bx + 3)} {f(y + 2)} Z" fill="#ff8a2a" opacity="0.9"/>'
                  f'<path d="M{f(bx - 1.5)} {f(y + 2)} L{f(bx)} {f(y - 3 - fl)} L{f(bx + 1.5)} {f(y + 2)} Z" fill="#ffd84a"/>')
    return s


def flash(x, y, ang, fire, size=1.0):
    """Muzzle flash along the screen angle `ang` (radians)."""
    if fire not in (1, 2):
        return ""
    k = (1.0 if fire == 1 else 0.55) * size
    c, s = math.cos(ang), math.sin(ang)
    pts = [(x + c * 16 * k, y + s * 16 * k), (x - s * 5 * k + c * 4 * k, y + c * 5 * k + s * 4 * k), (x, y),
           (x + s * 5 * k + c * 4 * k, y - c * 5 * k + s * 4 * k)]
    d = "M" + " L".join(f"{f(a)} {f(b)}" for a, b in pts) + " Z"
    return f'<path d="{d}" fill="#ffb02a" opacity="0.95"/>' + circle((x + c * 4 * k, y + s * 4 * k), 4 * k, "#fff2a0", None)


# ---------------------------------------------------------------------------------------------------------- sheets
def _cell(meshes, pad=(10, 10, 10, 10), centred=False):
    """Cell size and pivot (px) that hold every mesh in every direction; pad = left, top, right, bottom.
    `centred`: the pivot is the cell centre (parts: Engine places an attached sprite by its centre)."""
    xs0, ys0, xs1, ys1 = [], [], [], []
    for m in meshes:
        a, b, c, d = I.bounds(m, PPM)
        xs0.append(a), ys0.append(b), xs1.append(c), ys1.append(d)
    x0, y0, x1, y1 = min(xs0) - pad[0], min(ys0) - pad[1], max(xs1) + pad[2], max(ys1) + pad[3]
    if centred:
        hw, hh = int(math.ceil(max(-x0, x1) / 4) * 4), int(math.ceil(max(-y0, y1) / 4) * 4)
        return (2 * hw, 2 * hh), (hw, hh)
    w, h = int(math.ceil((x1 - x0) / 8) * 8), int(math.ceil((y1 - y0) / 8) * 8)
    return (w, h), (-x0 + (w - (x1 - x0)) / 2, -y0 + (h - (y1 - y0)))


TONE = {0: 0.0, 1: -0.12, 2: -0.42}
HULL_CLIPS = [("idle", False, 0, 1, 1), ("move", True, 0, 4, 10), ("idle_damaged", False, 1, 1, 1),
              ("move_damaged", True, 1, 4, 10), ("destroyed", False, 2, 4, 6)]


def hull_sheet(slug, name, arch, spec, colors):
    paint, key = colors, (V.K1, V.K2, V.K3)
    probe = [MD.hull(arch, spec, paint, 0, mv, 0)[0] for mv in (False, True)]
    top_pad = 70 if spec["L"] > 3 else 50
    (cw, ch), (px, py) = _cell(probe, (12, top_pad, 12, 10))
    cols = max(1, min(16, 4096 // cw))
    sh = AnimatedSheet(slug, f"{name} · isométrique", cw, ch, (px / cw, py / ch), columns=cols)
    sockets = {n: {"clips": {}} for n in [*MD.hull(arch, spec, paint)[1], "exhaust"]}
    kf = []
    for clip, moving, dmg, n, fps in HULL_CLIPS:
        for d in I.DIRS:
            yaw = I.yaw_of(d)
            frames = []
            for fr in range(n):
                m, mounts, ex = MD.hull(arch, spec, paint, fr, moving, dmg)
                km, _, _ = MD.hull(arch, spec, key, fr, moving, dmg)
                ex2 = I.point(ex, yaw, PPM)
                fx = smoke(slug, fr, ex2[0], ex2[1], dmg)
                frames.append(group(I.render(m, yaw, PPM, tone=TONE[dmg]) + fx, px, py))
                kf.append(group(I.render(km, yaw, PPM, key=True, tone=TONE[dmg]) + fx, px, py))
                for sn, p3 in [*mounts.items(), ("exhaust", ex)]:
                    sx, sy = I.point(p3, yaw, PPM)
                    sockets[sn]["clips"].setdefault(f"{clip}_{d}", []).append({"x": round(sx + px, 1), "y": round(sy + py, 1), "angle": 0.0})
            sh.add(f"{clip}_{d}", frames, fps, True)
    sh.key_frames = kf
    sh.materials = [{**s, "default": c} for s, c in zip(VH.SLOTS, colors)]
    sh.sockets = sockets
    return sh, (px, py)


def part_sheet(slug, name, pspec, colors):
    paint, key = colors, (V.K1, V.K2, V.K3)
    radar = pspec.get("turret") == "radar"
    probe = [MD.part(pspec, paint, 0, fire, 0)[0] for fire in (0, 1)]
    (cw, ch), (px, py) = _cell(probe, (24, 24 + (40 if not radar else 50), 24, 24), centred=True)
    cols = max(1, min(16, 4096 // cw))
    sh = AnimatedSheet(slug, name, cw, ch, (px / cw, py / ch), columns=cols)
    nmz = len(MD.part(pspec, paint)[1])
    names = ([] if not nmz else ["muzzle"]) + [f"muzzle_{i + 2}" for i in range(nmz - 1)]
    sockets = {n: {"clips": {}} for n in names}
    clips = [("idle", [(0, 0, 0)], 1), ("attack", [(i, fi, 0) for i, fi in enumerate((1, 2, 3, 0))], 12),
             ("idle_damaged", [(0, 0, 1)], 1), ("destroyed", [(i, 0, 2) for i in range(4)], 6)]
    if radar:
        clips.append(("radar", [(i, -1, 0) for i in range(8)], 8))
    kf = []
    for clip, seq, fps in clips:
        for d in I.DIRS:
            yaw = I.yaw_of(d)
            frames = []
            for fr, fire, dmg in seq:
                m, muz, dirv = MD.part(pspec, paint, fr, fire, dmg)
                km, _, _ = MD.part(pspec, key, fr, fire, dmg)
                a = I.point((0, 0, 0), yaw, PPM)
                b = I.point(dirv, yaw, PPM)
                ang = math.atan2(b[1] - a[1], b[0] - a[0])
                fx = ""
                for mz in muz:
                    sx, sy = I.point(mz, yaw, PPM)
                    fx += flash(sx, sy, ang, fire, 1.3 if pspec.get("turret") in ("tank", "mbt", "artillery", "casemate", "towed_gun") else 0.8)
                fx += smoke(slug, fr, 0, -6, dmg)
                frames.append(group(I.render(m, yaw, PPM, tone=TONE[dmg]) + fx, px, py))
                kf.append(group(I.render(km, yaw, PPM, key=True, tone=TONE[dmg]) + fx, px, py))
                for i, n in enumerate(names):
                    sx, sy = I.point(muz[i], yaw, PPM)
                    sockets[n]["clips"].setdefault(f"{clip}_{d}", []).append(
                        {"x": round(sx + px, 1), "y": round(sy + py, 1), "angle": round(math.degrees(ang), 1)})
            sh.add(f"{clip}_{d}", frames, fps, clip != "attack")
    sh.key_frames = kf
    sh.materials = [{**s, "default": c} for s, c in zip(VH.SLOTS, colors)]
    if names:
        sh.sockets = sockets
    return sh


def build(cid="vehicles-iso", only=None):
    clean_dir(cid)
    col = Collection(cid, "Véhicules militaires isométriques · 8 directions", "iron-defiance / broken-front",
                     "Les blindés, véhicules, pièces d'artillerie, systèmes antiaériens et robots terrestres des collections vues de "
                     "dessus, en 2.5D : mêmes engins, mêmes peintures, états intact / endommagé / détruit.",
                     "Isométrique 2:1, 8 directions (e, se, s, sw, w, nw, n, ne = direction de l'avant à l'écran). Clips « nom_direction ». "
                     "32 px = 1 m, pivot au sol sous le centre de la caisse. Tourelles en feuilles séparées, placées par le socket du "
                     "même nom sur la caisse (« mount.byDirection »). Factions = préréglages des trois emplacements de peinture.")
    col.ppm = PPM
    for slug, name, family, arch, spec, colors, src in catalogue():
        if only and not only(slug):
            continue
        sh, _ = hull_sheet(slug, name, arch, spec, colors)
        hull_id = col.asset_id(slug)
        parts = []
        for pslug, plabel, pspec in parts_of(spec):
            psh = part_sheet(f"{slug}-{pslug}", f"{name} · {plabel} · isométrique", pspec, colors)
            sock = sh.sockets[pslug]["clips"]
            by_dir = {}
            for d in I.DIRS:
                pt = sock[f"idle_{d}"][0]
                by_dir[d] = {"x": round(pt["x"] - sh.pivot[0] * sh.cell_w, 1), "y": round(pt["y"] - sh.pivot[1] * sh.cell_h, 1)}
            mount = {"socket": pslug, "relativeTo": hull_id, "units": "px", "byDirection": by_dir,
                     "note": "position du pivot de la pièce par rapport au pivot de la caisse, selon la direction de la caisse"}
            if arch == "towed":
                mount["travelRotation"] = 180
            if spec.get("traverse"):
                mount["traverseDegrees"] = spec["traverse"]
            e = col.write_animated(psh, category="Vehicles", kind="part", perspective="iso", family=family,
                                   tags=("vehicule", "piece", "militaire", "isometrique", "8-directions", *G), facing="8 directions",
                                   recipe={"model": "iso_vehicles_models.part", "spec": pspec, "paint": colors, "directions": I.DIRS})
            e["mount"] = mount
            e["directions"] = I.DIRS
            e["factionPaints"] = {fid: dict(zip(("paint", "secondary", "markings"), c)) for fid, c in A.FACTION_PAINTS.items()}
            parts.append({"id": e["id"], "kind": "turret" if pspec.get("turret") else pspec.get("robot_part"), "mount": mount})
        collider = {"shape": "box", "units": "m", "width": spec["L"], "height": spec["W"], "plane": "ground",
                    "note": "empreinte au sol dans l'axe du véhicule (monde), à projeter en isométrique"}
        e = col.write_animated(sh, category="Vehicles", kind="vehicle", perspective="iso", family=family,
                               tags=("vehicule", "militaire", arch, "isometrique", "8-directions", *G), facing="8 directions",
                               collider=collider, scale_m=spec["L"],
                               recipe={"model": "iso_vehicles_models.hull", "archetype": arch, "spec": spec, "paint": colors,
                                       "sameAs": f"free-wlo2d-{src}-{slug}", "directions": I.DIRS})
        e["directions"] = I.DIRS
        e["topdown"] = f"free-wlo2d-{src}-{slug}"
        if parts:
            e["parts"] = parts
        e["factionPaints"] = {fid: dict(zip(("paint", "secondary", "markings"), c)) for fid, c in A.FACTION_PAINTS.items()}
    return col.finish()


if __name__ == "__main__":
    flt = None
    if len(sys.argv) > 1:
        want = set(sys.argv[1].split(","))
        flt = lambda s: s in want
    info = build(only=flt)
    print(info["id"], info["assetCount"])
