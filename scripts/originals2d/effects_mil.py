"""WAR MILITARY COLLECTION — visual effects kept apart from the vehicle and soldier sprites (collection `effects-military`).

Smoke, fire, explosions, muzzle flashes, sparks, dust and ship wakes, on transparent backgrounds, to attach in Engine
to the sockets of the sheets (`exhaust`, `damage`, `muzzle`…) with Sprite Socket 2D, and to scale, tint or switch off
there. Screen-space effects (smoke, fire, explosions, flashes, sparks) serve every view; dust and wakes lie on the
ground, so they come as a top-down sheet (front +x, Engine turns it) and an isometric sheet in 8 directions.
Identical frames share a cell.
"""
from __future__ import annotations

import math

import iso3d as I
from core import AnimatedSheet, Collection, circle, clean_dir, f, group, rng

G = ("war-military-collection", "iron-defiance", "broken-front")
DIRS = I.DIRS


def puff(x, y, r, fill, op, rim=None):
    s = circle((x, y), r, fill, None, extra=f' opacity="{f(op)}"')
    if rim:
        s += circle((x - r * 0.25, y - r * 0.3), r * 0.55, rim, None, extra=f' opacity="{f(op * 0.6)}"')
    return s


def smoke(frame, n, heavy, w, h):
    """Rising smoke column from (0, 0): puffs grow and fade as they climb; loops over n frames."""
    r = rng("smoke", heavy)
    seeds = [(r.uniform(-0.12, 0.12), r.uniform(0.7, 1.3)) for _ in range(9 if heavy else 6)]
    s = ""
    for k, (dx, sz) in enumerate(seeds):
        t = ((frame / n) + k / len(seeds)) % 1
        y = -t * h * 0.9
        x = dx * w + t * w * 0.18 + math.sin(t * 5 + k) * w * 0.04
        rad = (w * 0.1 + t * w * (0.3 if heavy else 0.22)) * sz
        op = (0.85 if heavy else 0.6) * (1 - t) ** 0.8 * min(1, t * 6 + 0.2)
        s += puff(x, y, rad, "#2e2a28" if heavy else "#8a8682", op, "#4a4542" if heavy else "#b4b0aa")
    return s


def fire(frame, n, w, h):
    s = ""
    for k in range(5):
        ph = (frame + k * 1.7) % n / n
        hx = (k - 2) * w * 0.16
        top = h * (0.55 + 0.35 * abs(math.sin(ph * math.pi * 2 + k)))
        bw = w * (0.22 - abs(k - 2) * 0.03)
        for col, kk in (("#c8401e", 1.0), ("#ff8a2a", 0.75), ("#ffd84a", 0.42)):
            s += (f'<path d="M{f(hx - bw * kk)} 0 Q{f(hx - bw * kk * 0.6)} {f(-top * kk * 0.55)} {f(hx + math.sin(ph * 6 + k) * w * 0.04)} {f(-top * kk)} '
                  f'Q{f(hx + bw * kk * 0.6)} {f(-top * kk * 0.55)} {f(hx + bw * kk)} 0 Z" fill="{col}" opacity="0.92"/>')
    return s


def explosion(frame, n, R):
    t = frame / (n - 1)
    s = ""
    r = rng("boom", R)
    smoke_op = min(0.85, max(0.0, t - 0.15) * 1.8) * (1 - t * 0.6)
    for k in range(10):
        a = 2 * math.pi * k / 10 + r.uniform(-0.3, 0.3)
        d = R * (0.3 + 0.6 * t) * r.uniform(0.6, 1.0)
        s += puff(math.cos(a) * d, math.sin(a) * d * 0.8 - t * R * 0.3, R * (0.18 + 0.3 * t), "#3a3634", smoke_op, "#5a5552")
    if t < 0.25:
        s += circle((0, 0), R * (0.25 + t * 2.4), "#fff6c0", None, extra=' opacity="0.95"')
    fire_r = R * (0.3 + 0.7 * min(1, t * 2.2))
    op = max(0.0, 1 - t * 1.3)
    for k in range(9):
        a = 2 * math.pi * k / 9 + r.uniform(-0.2, 0.2)
        d = fire_r * r.uniform(0.25, 0.55)
        s += circle((math.cos(a) * d, math.sin(a) * d * 0.85), fire_r * r.uniform(0.35, 0.5), "#ff8a2a", None, extra=f' opacity="{f(op)}"')
    s += circle((0, 0), fire_r * 0.55, "#ffd84a", None, extra=f' opacity="{f(op)}"')
    for k in range(12):  # debris
        a = 2 * math.pi * k / 12 + r.uniform(-0.2, 0.2)
        d = R * (0.2 + 1.1 * t) * r.uniform(0.7, 1.0)
        if t > 0.05 and t < 0.9:
            s += circle((math.cos(a) * d, math.sin(a) * d - (t * R * 0.2) + (t ** 2) * R * 0.6), max(1.2, R * 0.025), "#1e1c1a", None)
    return s


def flash(frame, L):
    """Muzzle flash along +x from (0, 0)."""
    k = (1.0, 0.8, 0.6, 0.4, 0.2)[frame]
    s = (f'<path d="M0 0 L{f(L * 0.3 * k)} {f(-L * 0.22 * k)} L{f(L * k)} 0 L{f(L * 0.3 * k)} {f(L * 0.22 * k)} Z" fill="#ffb02a" opacity="0.95"/>'
         f'<path d="M0 0 L{f(L * 0.2 * k)} {f(-L * 0.42 * k)} L{f(L * 0.32 * k)} 0 L{f(L * 0.2 * k)} {f(L * 0.42 * k)} Z" fill="#ff8a2a" opacity="0.85"/>')
    s += circle((L * 0.12 * k, 0), L * 0.12 * k, "#fff2a0", None)
    if frame:
        s += circle((L * 0.3 + L * 0.05 * frame, -L * 0.03 * frame), L * 0.06 * frame, "#9a9690", None, extra=f' opacity="{f(0.5 - 0.08 * frame)}"')
    return s


def sparks(frame, n, R):
    r = rng("sparks", R)
    t = frame / (n - 1)
    s = ""
    for k in range(10):
        a = r.uniform(0, 2 * math.pi)
        d = R * t * r.uniform(0.6, 1.0)
        x, y = math.cos(a) * d, math.sin(a) * d + t * t * R * 0.4
        s += f'<path d="M{f(x)} {f(y)} L{f(x - math.cos(a) * R * 0.15)} {f(y - math.sin(a) * R * 0.15)}" stroke="#ffd84a" stroke-width="1.6" stroke-linecap="round" opacity="{f(1 - t)}"/>'
    if frame == 0:
        s += circle((0, 0), R * 0.25, "#fff2a0", None)
    return s


# ground effects: points in metres on the ground (x back from the emitter, y across), projected top-down or iso
def wake_shapes(frame, n, length, beam):
    out = []
    ph = frame / n
    for k in range(5):
        t = (k + ph) / 5
        x = -t * length
        w = beam * (0.5 + t * 1.1)
        out.append(([(x + length * 0.05, -w), (x, -w * 0.88), (x, w * 0.88), (x + length * 0.05, w)], "#f4f8fa", 0.6 * (1 - t)))
    for side in (-1, 1):
        out.append(([(0, side * beam * 0.45), (-length * 0.9, side * beam * (1.6 + 0.08 * (frame % 2))), (-length * 0.9, side * beam * 1.45)], "#f4f8fa", 0.4))
    return out


def dust_shapes(frame, n, length, width):
    r = rng("dust", length)
    out = []
    for k in range(7):
        t = ((frame / n) + k / 7) % 1
        x = -t * length + r.uniform(-0.3, 0.3)
        y = r.uniform(-0.5, 0.5) * width
        rad = width * (0.25 + t * 0.5)
        pts = [(x + rad * math.cos(a), y + rad * math.sin(a)) for a in (2 * math.pi * i / 10 for i in range(10))]
        out.append((pts, "#a8977a", 0.55 * (1 - t)))
    return out


def ground_svg(shapes, ppm, yaw=None):
    s = ""
    for pts, col, op in shapes:
        q = [(x * ppm, -y * ppm) for x, y in pts] if yaw is None else [I.point((x, y, 0.0), yaw, ppm) for x, y in pts]
        s += f'<path d="M{" L".join(f"{f(a)} {f(b)}" for a, b in q)} Z" fill="{col}" opacity="{f(op)}"/>'
    return s


def cols_for(n, cw, ch):
    """Columns of a near-square atlas of n cells, at most 4096 px wide."""
    return max(1, min(n, 4096 // cw, math.ceil(math.sqrt(n * ch / cw))))


def screen_sheet(slug, name, cw, ch, pivot, clips):
    sh = AnimatedSheet(slug, name, cw, ch, pivot, columns=cols_for(sum(len(c[1]) for c in clips), cw, ch))
    sh.dedupe = True
    px, py = pivot[0] * cw, pivot[1] * ch
    for cname, frames, fps, loop in clips:
        sh.add(cname, [group(fr, px, py) for fr in frames], fps, loop)
    return sh


def ground_sheets(slug, name, shapes_fn, n, fps, back, half_w, ppm=32, iso_ppm=32):
    """Top-down sheet (+x, Engine turns it) and isometric sheet (8 directions) of one ground effect."""
    pad = 6
    cw = int(math.ceil((back * ppm + 2 * pad) / 8) * 8)
    ch = int(math.ceil((2 * half_w * ppm + 2 * pad) / 8) * 8)
    td = AnimatedSheet(f"{slug}-dessus", f"{name} · vue de dessus", cw, ch, ((cw - pad) / cw, 0.5), columns=cols_for(n, cw, ch))
    td.dedupe = True
    td.add("loop", [group(ground_svg(shapes_fn(i, n), ppm), cw - pad, ch / 2) for i in range(n)], fps, True)
    corners = [I.point((x, y, 0.0), I.yaw_of(d), iso_ppm) for d in DIRS for x in (0.0, -back) for y in (-half_w, half_w)]
    xs0, ys0 = min(c[0] for c in corners), min(c[1] for c in corners)
    xs1, ys1 = max(c[0] for c in corners), max(c[1] for c in corners)
    hw, hh = int(math.ceil(max(-xs0, xs1) / 4) * 4) + pad, int(math.ceil(max(-ys0, ys1) / 4) * 4) + pad
    iso = AnimatedSheet(f"{slug}-iso", f"{name} · isométrique", 2 * hw, 2 * hh, (0.5, 0.5), columns=cols_for(8 * n, 2 * hw, 2 * hh))
    iso.dedupe = True
    for d in DIRS:
        yaw = I.yaw_of(d)
        iso.add(f"loop_{d}", [group(ground_svg(shapes_fn(i, n), iso_ppm, yaw), hw, hh) for i in range(n)], fps, True)
    return (td, ppm), (iso, iso_ppm)


def build(cid="effects-military"):
    clean_dir(cid)
    col = Collection(cid, "Effets militaires · fumées, feux, explosions, sillages", "iron-defiance / broken-front",
                     "Effets séparés des sprites : fumées, feux, explosions, éclairs de tir, étincelles, poussière et sillages, sur fond "
                     "transparent, à attacher aux sockets des véhicules et des soldats (Sprite Socket 2D) et à régler dans Engine.",
                     "Effets écran (toutes vues) : pivot au point d'émission. Effets au sol : feuille de dessus (avant +x, pivot à "
                     "l'émetteur) et feuille isométrique 8 directions (clips « loop_direction »). 32 px = 1 m (sillage isométrique : "
                     "16 px = 1 m, indiqué dans la feuille) ; à mettre à l'échelle dans Engine. Les cases identiques sont partagées.")
    col.ppm = 32
    S = []
    n = 8
    S.append((screen_sheet("fumee-legere", "Fumée légère (véhicule endommagé)", 96, 176, (0.5, 0.94),
                           [("loop", [smoke(i, n, False, 96, 176) for i in range(n)], 10, True)]), "damage", "Fumée"))
    S.append((screen_sheet("fumee-epaisse", "Fumée épaisse (épave)", 160, 288, (0.5, 0.95),
                           [("loop", [smoke(i, n, True, 160, 288) for i in range(n)], 10, True)]), "damage", "Fumée"))
    S.append((screen_sheet("echappement", "Fumée d'échappement", 48, 64, (0.5, 0.9),
                           [("loop", [smoke(i, 6, False, 40, 56) for i in range(6)], 12, True)]), "exhaust", "Fumée"))
    S.append((screen_sheet("feu", "Feu", 64, 96, (0.5, 0.96), [("loop", [fire(i, n, 64, 90) for i in range(n)], 14, True)]), "damage", "Feu"))
    S.append((screen_sheet("incendie", "Incendie (grand feu)", 128, 176, (0.5, 0.97), [("loop", [fire(i, n, 128, 168) for i in range(n)], 12, True)]), "damage", "Feu"))
    S.append((screen_sheet("explosion-petite", "Explosion petite", 128, 128, (0.5, 0.5), [("play", [explosion(i, 10, 56) for i in range(10)], 16, False)]), None, "Explosion"))
    S.append((screen_sheet("explosion-grande", "Explosion grande (véhicule)", 256, 256, (0.5, 0.5), [("play", [explosion(i, 12, 116) for i in range(12)], 14, False)]), None, "Explosion"))
    S.append((screen_sheet("eclair-tir-leger", "Éclair de tir léger (fusil, mitrailleuse)", 40, 24, (0.05, 0.5), [("play", [flash(i, 36) for i in range(5)], 40, False)]), "muzzle", "Tir"))
    S.append((screen_sheet("eclair-tir-lourd", "Éclair de tir lourd (canon)", 112, 64, (0.04, 0.5), [("play", [flash(i, 104) for i in range(5)], 30, False)]), "muzzle", "Tir"))
    S.append((screen_sheet("etincelles", "Étincelles d'impact", 64, 64, (0.5, 0.5), [("play", [sparks(i, 6, 28) for i in range(6)], 20, False)]), None, "Impact"))
    ground = [ground_sheets("sillage", "Sillage (largeur 4 m, longueur 24 m)", lambda i, nn: wake_shapes(i, nn, 24, 2.0), 6, 10, 26, 3.6, iso_ppm=16),
              ground_sheets("poussiere", "Poussière de roulage", lambda i, nn: dust_shapes(i, nn, 6, 1.6), 6, 10, 7.2, 1.8)]
    for sh, socket, family in S:
        e = col.write_animated(sh, category="Effects", kind="effect", perspective="fx", family=family,
                               tags=("effet", "fx", "militaire", *G), facing="+x" if family == "Tir" else "any",
                               recipe={"generator": "effects_mil", "slug": sh.slug})
        if socket:
            e["attachTo"] = {"socket": socket, "note": "socket des feuilles WarLike Originals où accrocher cet effet (Sprite Socket 2D)"}
    for td, iso in ground:
        for (sh, ppm), persp in ((td, "topdown"), (iso, "iso")):
            col.ppm = ppm
            e = col.write_animated(sh, category="Effects", kind="effect", perspective=persp, family="Sol",
                                   tags=("effet", "fx", "militaire", persp, *G), facing="+x" if persp == "topdown" else "8 directions",
                                   recipe={"generator": "effects_mil", "slug": sh.slug})
            e["attachTo"] = {"socket": "exhaust" if "poussiere" in sh.slug else None, "pivot": "émetteur (poupe du navire, arrière du véhicule)"}
            if persp == "iso":
                e["directions"] = DIRS
    col.ppm = 32
    return col.finish()


if __name__ == "__main__":
    info = build()
    print(info["id"], info["assetCount"])
