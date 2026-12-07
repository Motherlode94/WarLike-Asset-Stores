"""Slime Adventure world: side-view terrain tileset (Engine autotile layouts), parallax layers,
props and inventory icons. Fantasy Isekai palette: warm, saturated, soft outlines."""
from __future__ import annotations

import math

from core import (blob, circle, ellipse, f, group, line, poly, polyline, rect, rng, shade, smooth_d, mix, Atlas,
                  rasterise, svg_document)
from PIL import Image

T = 32  # tile size (Engine tileSize)
OUT = "#2a2030"

TERRAINS = {
    # id: (label, top colour, body colour, speck colour, top kind)
    "herbe": ("Herbe et terre", "#6cc04a", "#a8743e", "#8a5a2c", "grass"),
    "neige": ("Neige et roche", "#f2f8fc", "#7a8aa0", "#5a6a80", "snow"),
    "sable": ("Sable du désert", "#f2d88a", "#d8a85a", "#b8884a", "sand"),
    "pierre": ("Pierre de château", "#9aa4b0", "#7a8490", "#5a6470", "brick"),
    "cristal": ("Grotte de cristal", "#b88af0", "#4a3a6e", "#6a5a9e", "crystal"),
}


def tile_block9(tid, cx, cy, seed):
    """One tile of a 3×3 terrain block: cx/cy 0 = left/top edge, 1 = middle, 2 = right/bottom edge."""
    label, top, body, speck, kind = TERRAINS[tid]
    r = rng("tile", tid, cx, cy, seed)
    s = ""
    x0, x1 = (2.5 if cx == 0 else -1), (T - 2.5 if cx == 2 else T + 1)
    y0, y1 = (6 if cy == 0 else -1), (T - 2.5 if cy == 2 else T + 1)
    rad = 6
    # body
    s += f'<rect x="{f(x0)}" y="{f(y0)}" width="{f(x1-x0)}" height="{f(y1-y0)}" rx="{rad if (cx!=1 or cy!=1) else 0}" fill="{body}"/>'
    if kind == "brick":
        for row in range(4):
            yy = row * 8 + (0 if cy else 6)
            if yy >= y1:
                break
            s += line((max(x0, 0), yy), (min(x1, T), yy), shade(body, -0.3), 1.0)
            for col in range(3):
                xx = (col * 12 + (6 if row % 2 else 0)) % T
                if x0 < xx < x1:
                    s += line((xx, yy), (xx, min(y1, yy + 8)), shade(body, -0.3), 1.0)
    else:
        for _ in range(5):
            px, py = r.uniform(max(x0, 0) + 3, min(x1, T) - 3), r.uniform(max(y0, 0) + 3, min(y1, T) - 3)
            if kind == "crystal" and r.random() < 0.5:
                s += poly([(px, py - 3), (px + 2, py), (px, py + 3), (px - 2, py)], "#d8b8ff", None, extra=' opacity="0.8"')
            else:
                s += ellipse((px, py), r.uniform(1.2, 2.6), r.uniform(0.9, 1.8), speck, None, extra=' opacity="0.8"')
    # outline on outer edges only
    if cx == 0:
        s += line((x0, max(y0, 0) + (rad if cy == 0 else 0)), (x0, min(y1, T) - (rad if cy == 2 else 0)), OUT, 2.2)
    if cx == 2:
        s += line((x1, max(y0, 0) + (rad if cy == 0 else 0)), (x1, min(y1, T) - (rad if cy == 2 else 0)), OUT, 2.2)
    if cy == 2:
        s += line((max(x0, 0) + (rad if cx == 0 else 0), y1), (min(x1, T) - (rad if cx == 2 else 0), y1), OUT, 2.2)
    if cx in (0, 2) and cy == 2:
        cxp = x0 + rad if cx == 0 else x1 - rad
        d = f"M{f(x0 if cx==0 else x1)} {f(y1-rad)} Q{f(x0 if cx==0 else x1)} {f(y1)} {f(cxp)} {f(y1)}"
        s += f'<path d="{d}" fill="none" stroke="{OUT}" stroke-width="2.2"/>'
    # top surface
    if cy == 0:
        cap_y = 4
        left, right = (1 if cx == 0 else -1), (T - 1 if cx == 2 else T + 1)
        if kind == "grass":
            pts = [(left, cap_y + 7)]
            n = 6
            for k in range(n + 1):
                x = left + (right - left) * k / n
                pts.append((x, cap_y + (r.uniform(-1.5, 0.5) if 0 < k < n else 1)))
            pts += [(right, cap_y + 7)]
            for k in range(n, -1, -1):
                x = left + (right - left) * k / n
                pts.append((x, cap_y + 9 + (2.5 if k % 2 else 0)))
            s += f'<path d="{smooth_d(pts, True, 0.3)}" fill="{top}" stroke="{OUT}" stroke-width="2"/>'
            s += line((left + 2, cap_y + 2), (right - 2, cap_y + 2), shade(top, 0.35), 1.6)
            if r.random() < 0.6:
                fx = r.uniform(6, T - 6)
                s += line((fx, cap_y + 1), (fx, cap_y - 4), "#3e8a2e", 1.2) + circle((fx, cap_y - 5), 2, r.choice(["#ff7a9a", "#ffd84a", "#ffffff", "#8ab8ff"]), OUT, 0.8)
        elif kind == "snow":
            s += f'<path d="M{f(left)} {f(cap_y+3)} Q{f(T/2)} {f(cap_y-4)} {f(right)} {f(cap_y+3)} L{f(right)} {f(cap_y+9)} Q{f(T*0.7)} {f(cap_y+13)} {f(T/2)} {f(cap_y+9)} Q{f(T*0.3)} {f(cap_y+13)} {f(left)} {f(cap_y+9)} Z" fill="{top}" stroke="{OUT}" stroke-width="2"/>'
            s += line((left + 4, cap_y + 2), (right - 4, cap_y + 2), "#ffffff", 1.4)
        elif kind == "sand":
            s += f'<path d="M{f(left)} {f(cap_y+2)} Q{f(T/2)} {f(cap_y-1)} {f(right)} {f(cap_y+2)} L{f(right)} {f(cap_y+7)} L{f(left)} {f(cap_y+7)} Z" fill="{top}" stroke="{OUT}" stroke-width="2"/>'
            for k in range(3):
                s += circle((r.uniform(4, T - 4), cap_y + r.uniform(2, 5)), 0.8, shade(top, -0.25), None)
        elif kind == "brick":
            s += rect(left, cap_y, right - left, 6, top, OUT, 2.0, r=1.5) + line((left + 2, cap_y + 1.6), (right - 2, cap_y + 1.6), shade(top, 0.3), 1.2)
        elif kind == "crystal":
            s += rect(left, cap_y + 1, right - left, 5, shade(body, 0.15), OUT, 2.0, r=2)
            if r.random() < 0.7:
                x = r.uniform(6, T - 6)
                s += poly([(x - 4, cap_y + 2), (x - 1, cap_y - 9), (x + 2, cap_y - 6), (x + 4, cap_y + 2)], top, OUT, 1.3) + line((x - 1, cap_y - 7), (x, cap_y), "#f2e2ff", 1.0)
    return s


def tile_platform(kind, slot):
    """platform4: left, middle, right, fill (the fill slot is the solid under the walkway)."""
    s = ""
    if kind == "bois":
        if slot == 3:
            return rect(-1, -1, T + 2, T + 2, "#8a5a32") + line((0, 10), (T, 10), "#6a4224", 1.2) + line((0, 22), (T, 22), "#6a4224", 1.2)
        x0, x1 = (3 if slot == 0 else -1), (T - 3 if slot == 2 else T + 1)
        s += rect(x0, 4, x1 - x0, 10, "#b07a46", OUT, 2.0, r=3 if slot != 1 else 0)
        s += line((max(0, x0 + 2), 7), (min(T, x1 - 2), 7), "#d8a06a", 1.4)
        for xx in (8, 24):
            if x0 < xx < x1:
                s += circle((xx, 9), 1.2, "#5a3a20", None)
        if slot in (0, 2):
            px = 8 if slot == 0 else T - 8
            s += rect(px - 2, 14, 4, 14, "#8a5a32", OUT, 1.4)
    elif kind == "nuage":
        if slot == 3:
            return rect(-1, -1, T + 2, T + 2, "#e8f2ff")
        x0, x1 = (2 if slot == 0 else -2), (T - 2 if slot == 2 else T + 2)
        bumps = [(x0 + (x1 - x0) * k / 3, 8 + (k % 2) * 2) for k in range(4)]
        for bx, by in bumps:
            s += circle((bx, by + 4), 7, "#ffffff", "#9ab8d8", 1.6)
        s += rect(max(x0, -2), 10, x1 - max(x0, -2), 8, "#ffffff", None)
        s += line((max(x0, 0) + 3, 18), (min(x1, T) - 3, 18), "#9ab8d8", 1.6)
    elif kind == "racines":
        if slot == 3:
            return rect(-1, -1, T + 2, T + 2, "#5a3e2a")
        x0, x1 = (3 if slot == 0 else -1), (T - 3 if slot == 2 else T + 1)
        s += rect(x0, 5, x1 - x0, 9, "#6a4a30", OUT, 2.0, r=4 if slot != 1 else 0)
        s += rect(x0, 3, x1 - x0, 4, "#6cc04a", OUT, 1.4, r=2)
        s += polyline([(T * 0.3, 14), (T * 0.36, 22), (T * 0.3, 28)], "#5a3e2a", 2.0)
    return s


def tile_single(name):
    s = ""
    if name == "eau-surface":
        s += rect(-1, 8, T + 2, T - 7, "#3f9be8", None, extra=' opacity="0.85"')
        s += f'<path d="M0 9 Q8 5 16 9 T32 9" fill="none" stroke="#c8f2ff" stroke-width="2"/>'
    elif name == "eau":
        s += rect(-1, -1, T + 2, T + 2, "#2f7fc8", None, extra=' opacity="0.85"') + line((6, 12), (12, 12), "#8ad0ff", 1.2, extra=' opacity="0.7"')
    elif name == "lave-surface":
        s += rect(-1, 8, T + 2, T - 7, "#e84a1a") + f'<path d="M0 9 Q8 5 16 9 T32 9" fill="none" stroke="#ffd84a" stroke-width="2.4"/>' + circle((22, 18), 2.4, "#ffb84a", None)
    elif name == "lave":
        s += rect(-1, -1, T + 2, T + 2, "#c8381a") + circle((10, 14), 3, "#e8641a", None) + circle((24, 24), 2, "#ff8a2a", None)
    elif name == "pics":
        for k in range(4):
            x = 4 + k * 8
            s += poly([(x - 4, T), (x, T - 14), (x + 4, T)], "#c8ccd4", OUT, 1.4) + line((x, T - 12), (x - 1, T - 2), "#ffffff", 0.9)
    elif name == "echelle":
        s += line((8, -1), (8, T + 1), "#8a5a32", 3.4) + line((24, -1), (24, T + 1), "#8a5a32", 3.4)
        for y in (6, 22):
            s += line((8, y), (24, y), "#b07a46", 3.0)
    elif name == "pont-corde":
        s += rect(-1, 8, T + 2, 6, "#b07a46", OUT, 1.6) + line((0, 4), (T, 6), "#d8c08a", 1.4) + line((10, 8), (10, 14), "#6a4224", 1.0) + line((22, 8), (22, 14), "#6a4224", 1.0)
    elif name == "caisse":
        s += rect(2, 2, T - 4, T - 4, "#c08a4e", OUT, 2.0, r=2) + line((4, 4), (T - 4, T - 4), "#8a5a32", 2.2) + rect(5, 5, T - 10, T - 10, "none", "#8a5a32", 1.6)
    elif name == "bloc-bonus":
        s += rect(2, 2, T - 4, T - 4, "#f2c230", OUT, 2.0, r=3) + f'<text x="16" y="23" font-family="DejaVu Sans" font-weight="bold" font-size="17" text-anchor="middle" fill="#8a5a10">?</text>'
    elif name == "bloc-vide":
        s += rect(2, 2, T - 4, T - 4, "#a8743e", OUT, 2.0, r=3) + rect(6, 6, T - 12, T - 12, "#8a5a2c", None, r=2)
    elif name == "herbe-haute":
        for k in range(6):
            x = 3 + k * 5
            s += polyline([(x, T), (x + 1, T - 10 - (k % 3) * 3), (x + 3, T - 14 - (k % 2) * 4)], "#4a9a3a", 2.0)
    elif name == "fleurs":
        for k, c in enumerate(["#ff7a9a", "#ffd84a", "#8ab8ff"]):
            x = 6 + k * 10
            s += line((x, T), (x, T - 10), "#3e8a2e", 1.4) + circle((x, T - 12), 3, c, OUT, 1.0) + circle((x, T - 12), 1, "#ffffff", None)
    return s


def build_tileset():
    cols = 16
    at = Atlas("tileset-slime-side", "Tileset Slime Adventure · profil", T, T, cols)
    cells = [None] * (cols * 5)
    terrains = []
    for b, tid in enumerate(TERRAINS):
        ox = b * 3
        for cy in range(3):
            for cx in range(3):
                cells[cy * cols + ox + cx] = (f"{TERRAINS[tid][0]} ({['gauche','milieu','droite'][cx]}, {['haut','milieu','bas'][cy]})", tile_block9(tid, cx, cy, b))
        terrains.append({"name": TERRAINS[tid][0], "layout": "block9", "origin": ox, "solid": True})
    for b, kind in enumerate(["bois", "nuage", "racines"]):
        ox = 3 * cols + b * 4
        for slot in range(4):
            cells[ox + slot] = (f"Plateforme {kind} ({['gauche','milieu','droite','remplissage'][slot]})", tile_platform(kind, slot))
        terrains.append({"name": "Plateforme " + kind, "layout": "platform4", "origin": ox, "solid": True})
    singles = ["eau-surface", "eau", "lave-surface", "lave", "pics", "echelle", "pont-corde", "caisse", "bloc-bonus", "bloc-vide", "herbe-haute", "fleurs"]
    pos = [3 * cols + 12, 3 * cols + 13, 3 * cols + 14, 3 * cols + 15] + [4 * cols + k for k in range(8)]
    for name, p in zip(singles, pos):
        cells[p] = (name.replace("-", " ").capitalize(), tile_single(name))
    # the 16th column of rows 0-2 stays empty; fill unused cells with transparent
    solid = []
    for i, c in enumerate(cells):
        if c is None:
            at.add("vide", "")
            continue
        at.add(c[0], c[1])
        row, col = divmod(i, cols)
        if (row < 3 and col < 15) or (row == 3 and col < 12) or c[0] in ("Caisse", "Bloc bonus", "Bloc vide"):
            solid.append(i)
    tile = {"tileSize": T, "atlas": {"columns": cols, "rows": 5, "solidTiles": sorted(set(solid))}, "terrains": terrains,
            "howTo": "Engine → TileMap 2D → onglet TileSet → « Importer atlas PNG » (16 × 5). Puis « ＋ Terrain » sur la première tuile de chaque bloc, avec la disposition indiquée."}
    return at, tile


# --------------------------------------------------------------------------- parallax


def periodic(x, W, seed, octaves=((1, 1.0), (2, 0.5), (5, 0.22), (9, 0.1))):
    r = rng("par", seed)
    phases = [r.uniform(0, 2 * math.pi) for _ in octaves]
    return sum(a * math.sin(2 * math.pi * k * x / W + p) for (k, a), p in zip(octaves, phases))


def parallax_layers(W=1024, H=432):
    layers = []
    # sky
    sky = (f'<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6ab8f0"/><stop offset="0.7" stop-color="#bfe6ff"/><stop offset="1" stop-color="#fff0d0"/></linearGradient>')
    body = f'<rect width="{W}" height="{H}" fill="url(#sky)"/>'
    r = rng("clouds")
    for k in range(7):
        x, y, s_ = (k * W / 7 + r.uniform(0, 60)) % W, r.uniform(30, 180), r.uniform(0.7, 1.4)
        for dx in (-W, 0, W):
            cl = "".join(circle((x + dx + i * 22 * s_, y + (i % 2) * -8 * s_), (18 + (i % 2) * 8) * s_, "#ffffff", None) for i in range(4))
            body += group(cl, opacity=0.9)
    body += circle((W * 0.78, 90), 34, "#fff6c8", None, extra=' opacity="0.9"')
    layers.append(("ciel", "Ciel et nuages", 0.05, rasterise(svg_document(W, H, body, sky))))
    # far mountains
    def ridge(base, amp, seed, col, snow=False, step=8):
        pts = [(x, base - amp * (0.6 + 0.4 * periodic(x, W, seed))) for x in range(0, W + step, step)]
        d = "M0 " + f(H) + " " + " ".join(f"L{f(x)} {f(y)}" for x, y in pts) + f" L{W} {H} Z"
        s = f'<path d="{d}" fill="{col}"/>'
        if snow:
            caps = [(x, y) for x, y in pts if y < base - amp * 0.95]
            for x, y in caps:
                s += poly([(x - 10, y + 12), (x, y), (x + 10, y + 12)], "#f2f8fc", None, extra=' opacity="0.9"')
        return s
    layers.append(("montagnes", "Montagnes lointaines", 0.15, rasterise(svg_document(W, H, ridge(H * 0.62, 150, "m1", "#8aa8d0", snow=True) + ridge(H * 0.7, 80, "m2", "#7a98c0")))))
    # hills with trees
    body = ridge(H * 0.78, 70, "h1", "#7cc070")
    r = rng("trees")
    for k in range(26):
        x = k * W / 26 + r.uniform(-8, 8)
        y = H * 0.78 - 70 * (0.6 + 0.4 * periodic(x, W, "h1")) + 6
        for dx in ((-W, 0, W) if x < 40 or x > W - 40 else (0,)):
            hgt = r.uniform(30, 52)
            body += rect(x + dx - 2, y - hgt * 0.4, 4, hgt * 0.4, "#5a7a4a", None) + circle((x + dx, y - hgt * 0.55), hgt * 0.3, "#5aa85a", None)
    layers.append(("collines", "Collines boisées", 0.35, rasterise(svg_document(W, H, body))))
    # near bushes and flowers
    body = ridge(H * 0.94, 34, "b1", "#4a9a3a", step=6)
    r = rng("bush")
    for k in range(20):
        x = k * W / 20 + r.uniform(-10, 10)
        y = H * 0.94 - 34 * (0.6 + 0.4 * periodic(x, W, "b1"))
        body += circle((x, y + 4), r.uniform(14, 24), "#3e8a2e", None) + circle((x + 10, y + 8), 10, "#4aa03a", None)
        body += circle((x + 4, y - 4), 2.2, r.choice(["#ff7a9a", "#ffd84a", "#ffffff"]), None)
    layers.append(("buissons", "Buissons au premier plan", 0.7, rasterise(svg_document(W, H, body))))
    return layers


# --------------------------------------------------------------------------- props & icons


def prop(name):
    s = ""
    if name == "arbre-rond":
        s += rect(28, 40, 9, 24, "#8a5a32", OUT, 1.6) + blob([(10, 40), (12, 18), (32, 6), (52, 16), (56, 38), (40, 48), (22, 48)], "#5ab84a", OUT, 1.8) + \
            blob([(18, 26), (30, 14), (42, 20), (32, 26)], "#8ad870", None)
    elif name == "sapin":
        for k, (w, y) in enumerate([(44, 44), (36, 30), (26, 16)]):
            s += poly([(32 - w / 2, y + 10), (32, y - 12), (32 + w / 2, y + 10)], "#3e8a5a", OUT, 1.6)
        s += rect(29, 54, 6, 10, "#8a5a32", OUT, 1.4)
    elif name == "arbre-cristal":
        s += rect(29, 40, 7, 24, "#6a5a8a", OUT, 1.5)
        for x, y, h in [(32, 8, 30), (20, 22, 20), (44, 20, 22)]:
            s += poly([(x - 7, y + h), (x, y), (x + 7, y + h), (x, y + h + 6)], "#b88af0", OUT, 1.5) + line((x, y + 3), (x - 2, y + h), "#f2e2ff", 1.2)
    elif name == "buisson":
        s += blob([(6, 60), (8, 40), (24, 30), (42, 30), (58, 42), (58, 60)], "#4aa03a", OUT, 1.8) + circle((20, 44), 2.6, "#ff5a6a", OUT, 0.8) + circle((40, 40), 2.6, "#ff5a6a", OUT, 0.8)
    elif name == "champignon-geant":
        s += rect(26, 34, 12, 28, "#f2e2c8", OUT, 1.6, r=4) + blob([(6, 36), (12, 16), (32, 8), (52, 16), (58, 36)], "#e8503a", OUT, 1.8)
        for x, y, r_ in [(22, 22, 4), (38, 18, 3.4), (46, 28, 3)]:
            s += circle((x, y), r_, "#ffffff", None)
    elif name == "rocher":
        s += blob([(6, 60), (10, 38), (28, 24), (48, 30), (58, 50), (54, 60)], "#9aa4b0", OUT, 1.8, tension=0.3) + polyline([(26, 32), (32, 44), (44, 40)], "#7a8490", 1.4)
    elif name == "panneau":
        s += rect(30, 26, 5, 36, "#8a5a32", OUT, 1.4) + poly([(12, 14), (48, 14), (56, 22), (48, 30), (12, 30)], "#c08a4e", OUT, 1.6) + line((18, 22), (42, 22), "#8a5a32", 1.6)
    elif name == "coffre":
        s += rect(12, 30, 40, 26, "#a8743e", OUT, 1.8, r=3) + f'<path d="M12 34 Q32 16 52 34 Z" fill="#c08a4e" stroke="{OUT}" stroke-width="1.8"/>' + rect(29, 34, 6, 8, "#f2c230", OUT, 1.2, r=1)
    elif name == "coffre-ouvert":
        s += rect(12, 30, 40, 26, "#a8743e", OUT, 1.8, r=3) + poly([(12, 30), (16, 12), (52, 12), (52, 30)], "#c08a4e", OUT, 1.8) + \
            circle((26, 30), 5, "#f2c230", OUT, 1.0) + circle((36, 28), 4, "#f2c230", OUT, 1.0) + poly([(42, 30), (46, 22), (50, 30)], "#4ac0f0", OUT, 1.0)
    elif name == "lanterne":
        s += rect(30, 20, 4, 42, "#3a3a44", OUT, 1.2) + rect(24, 10, 16, 14, "#ffd84a", OUT, 1.6, r=2) + circle((32, 17), 10, "#ffe9a8", None, extra=' opacity="0.35"')
    elif name == "cristal":
        for x, h in [(22, 26), (32, 40), (42, 22)]:
            s += poly([(x - 6, 60), (x - 3, 60 - h), (x + 3, 60 - h - 4), (x + 6, 60)], "#7ad8f0", OUT, 1.5) + line((x - 1, 58 - h), (x - 2, 58), "#e8fbff", 1.2)
    elif name == "puits":
        s += rect(14, 40, 36, 20, "#9aa4b0", OUT, 1.8, r=2) + rect(16, 16, 4, 26, "#8a5a32", OUT, 1.2) + rect(44, 16, 4, 26, "#8a5a32", OUT, 1.2) + \
            poly([(10, 18), (32, 6), (54, 18)], "#c8442a", OUT, 1.6) + line((18, 26), (46, 26), "#6a4224", 2)
    elif name == "barriere":
        for x in (8, 32, 56):
            s += rect(x - 3, 30, 6, 30, "#c08a4e", OUT, 1.4)
        s += rect(4, 36, 56, 5, "#d8a06a", OUT, 1.2) + rect(4, 48, 56, 5, "#d8a06a", OUT, 1.2)
    elif name == "portail-magique":
        s += f'<ellipse cx="32" cy="34" rx="20" ry="26" fill="#8a4af0" stroke="{OUT}" stroke-width="2"/>' + f'<ellipse cx="32" cy="34" rx="13" ry="19" fill="#c8a8ff"/>' + \
            rect(8, 54, 48, 8, "#9aa4b0", OUT, 1.6, r=2)
    elif name == "drapeau-checkpoint":
        s += rect(14, 8, 4, 54, "#d8dde2", OUT, 1.3) + poly([(18, 10), (48, 18), (18, 28)], "#ff5a6a", OUT, 1.5)
    elif name == "tonneau":
        s += rect(18, 22, 28, 38, "#a8743e", OUT, 1.8, r=8) + line((18, 32), (46, 32), "#5a5a64", 2.4) + line((18, 50), (46, 50), "#5a5a64", 2.4)
    elif name == "statue-slime":
        s += rect(14, 46, 36, 16, "#9aa4b0", OUT, 1.6, r=2) + blob([(16, 46), (18, 28), (32, 16), (46, 28), (48, 46)], "#b8c0ca", OUT, 1.8) + circle((28, 34), 2.4, OUT, None) + circle((38, 34), 2.4, OUT, None)
    return s


ICONS = [
    ("potion-vie", "Potion de vie"), ("potion-mana", "Potion de mana"), ("potion-poison", "Antidote"), ("potion-force", "Potion de force"),
    ("gemme-rubis", "Rubis"), ("gemme-saphir", "Saphir"), ("gemme-emeraude", "Émeraude"), ("gemme-topaze", "Topaze"), ("gemme-amethyste", "Améthyste"),
    ("piece-or", "Pièce d'or"), ("piece-argent", "Pièce d'argent"), ("sac-pieces", "Bourse"), ("cle-or", "Clé d'or"), ("cle-argent", "Clé d'argent"),
    ("pomme", "Pomme"), ("pain", "Pain"), ("viande", "Viande grillée"), ("champignon", "Champignon"), ("herbe", "Herbe médicinale"), ("miel", "Pot de miel"),
    ("parchemin", "Parchemin"), ("livre-sorts", "Grimoire"), ("carte", "Carte au trésor"), ("bouclier", "Bouclier"), ("epee", "Épée"), ("baton", "Bâton magique"),
    ("arc", "Arc"), ("anneau", "Anneau"), ("amulette", "Amulette"), ("coeur", "Cœur"), ("etoile", "Étoile"), ("plume", "Plume"),
    ("bois", "Bois"), ("pierre", "Pierre"), ("minerai-fer", "Minerai de fer"), ("lingot", "Lingot"),
] + [(f"gelee-{el}", f"Gelée de slime ({lab})") for el, lab in
     [("feu", "feu"), ("eau", "eau"), ("terre", "terre"), ("vent", "vent"), ("foudre", "foudre"), ("glace", "glace"), ("poison", "poison"), ("lumiere", "lumière"), ("ombre", "ombre"), ("nature", "nature")]]

GEM = {"rubis": "#e8303a", "saphir": "#2f6ae8", "emeraude": "#2fb85a", "topaze": "#f2b42a", "amethyste": "#9a4af0"}
JELLY = {"feu": "#f0653a", "eau": "#3f9be8", "terre": "#a07a4e", "vent": "#7fd8b8", "foudre": "#f2c62e", "glace": "#8fd6f2", "poison": "#9a5ad0",
         "lumiere": "#ffe9a8", "ombre": "#4a3a6e", "nature": "#6cc04a"}


def icon(key):
    s = ""
    if key.startswith("potion"):
        c = {"potion-vie": "#e8303a", "potion-mana": "#3a6ae8", "potion-poison": "#5ac03a", "potion-force": "#f2a02a"}[key]
        s += rect(20, 6, 8, 8, "#c08a4e", OUT, 1.4, r=1) + blob([(19, 14), (10, 26), (12, 40), (36, 40), (38, 26), (29, 14)], "#e8f6ff", OUT, 1.6, tension=0.3)
        s += blob([(12, 28), (14, 39), (34, 39), (36, 28)], c, None, tension=0.3) + ellipse((18, 26), 2.4, 5, "#ffffff", None, extra=' opacity="0.8"')
    elif key.startswith("gemme"):
        c = GEM[key.split("-")[1]]
        s += poly([(12, 18), (18, 8), (30, 8), (36, 18), (24, 40)], c, OUT, 1.6) + poly([(12, 18), (36, 18), (24, 40)], shade(c, -0.2), None) + poly([(18, 8), (22, 18), (14, 18)], shade(c, 0.5), None)
    elif key in ("piece-or", "piece-argent"):
        c = "#f2c230" if key == "piece-or" else "#c8ccd4"
        s += circle((24, 24), 15, c, OUT, 1.8) + circle((24, 24), 10, "none", shade(c, -0.3), 1.6) + f'<text x="24" y="30" font-family="DejaVu Sans" font-weight="bold" font-size="15" text-anchor="middle" fill="{shade(c,-0.4)}">W</text>'
    elif key == "sac-pieces":
        s += blob([(16, 14), (8, 32), (14, 42), (34, 42), (40, 32), (32, 14)], "#a8743e", OUT, 1.6) + line((16, 14), (32, 14), "#6a4224", 2.4) + circle((24, 30), 5, "#f2c230", OUT, 1.0)
    elif key.startswith("cle"):
        c = "#f2c230" if key == "cle-or" else "#c8ccd4"
        s += circle((15, 16), 8, "none", OUT, 6.4) + circle((15, 16), 8, "none", c, 3.6) + line((20, 21), (38, 39), OUT, 6) + line((20, 21), (38, 39), c, 3.4) + line((32, 33), (28, 37), c, 3.4) + line((36, 37), (32, 41), c, 3.4)
    elif key == "pomme":
        s += blob([(24, 14), (12, 16), (8, 30), (16, 42), (24, 40), (32, 42), (40, 30), (36, 16)], "#e8303a", OUT, 1.6) + line((24, 14), (26, 6), "#6a4224", 2) + ellipse((30, 8), 5, 2.4, "#5ac03a", OUT, 1.0, rot=-20)
    elif key == "pain":
        s += blob([(6, 30), (10, 18), (24, 12), (38, 18), (42, 30), (38, 36), (10, 36)], "#d8a05a", OUT, 1.6) + polyline([(16, 18), (14, 28)], "#a8743e", 1.6) + polyline([(26, 16), (24, 28)], "#a8743e", 1.6)
    elif key == "viande":
        s += blob([(10, 18), (22, 10), (36, 16), (38, 30), (26, 36), (12, 32)], "#b8442a", OUT, 1.6) + rect(30, 30, 12, 5, "#f2ece0", OUT, 1.2, r=2) + ellipse((20, 22), 5, 3, "#d86a4a", None)
    elif key == "champignon":
        s += rect(20, 24, 8, 16, "#f2e2c8", OUT, 1.4, r=3) + blob([(8, 26), (14, 12), (24, 8), (34, 12), (40, 26)], "#e8503a", OUT, 1.6) + circle((18, 18), 2.4, "#ffffff", None) + circle((30, 16), 2, "#ffffff", None)
    elif key == "herbe":
        for a in (-30, 0, 30):
            s += group(blob([(0, 0), (-5, -12), (0, -24), (5, -12)], "#5ac03a", OUT, 1.3), 24, 40, a, rc=(0, 0))
    elif key == "miel":
        s += rect(12, 16, 24, 26, "#f2b42a", OUT, 1.6, r=5) + rect(12, 10, 24, 8, "#c8442a", OUT, 1.4, r=2) + rect(16, 24, 16, 10, "#f2ece0", OUT, 1.0, r=1)
    elif key == "parchemin":
        s += rect(12, 10, 24, 28, "#f2e2b8", OUT, 1.6) + rect(8, 6, 32, 6, "#d8c08a", OUT, 1.4, r=3) + rect(8, 36, 32, 6, "#d8c08a", OUT, 1.4, r=3) + line((16, 20), (32, 20), "#a8743e", 1.2) + line((16, 26), (30, 26), "#a8743e", 1.2)
    elif key == "livre-sorts":
        s += rect(10, 8, 28, 34, "#6a3aa8", OUT, 1.6, r=2) + rect(34, 10, 4, 30, "#f2ece0", None) + circle((22, 24), 6, "#f2c230", OUT, 1.2) + poly([(22, 19), (24, 24), (22, 29), (20, 24)], "#fff6c8", None)
    elif key == "carte":
        s += poly([(6, 12), (18, 8), (30, 12), (42, 8), (42, 36), (30, 40), (18, 36), (6, 40)], "#f2e2b8", OUT, 1.6) + polyline([(12, 32), (20, 24), (26, 28), (34, 18)], "#c8442a", 1.6, extra=' stroke-dasharray="3 2"') + \
            line((32, 14), (38, 20), "#c8442a", 2) + line((38, 14), (32, 20), "#c8442a", 2)
    elif key == "bouclier":
        s += f'<path d="M24 6 L40 12 L38 28 Q34 38 24 43 Q14 38 10 28 L8 12 Z" fill="#3a6ae8" stroke="{OUT}" stroke-width="1.8"/>' + f'<path d="M24 12 L34 16 L32 28 Q29 34 24 37 Z" fill="#f2c230"/>'
    elif key == "epee":
        s += group(rect(-2.4, -18, 4.8, 26, "#dfe6ee", OUT, 1.4) + rect(-8, 7, 16, 4, "#c9a24a", OUT, 1.2) + rect(-2, 10, 4, 9, "#6a4a2c", OUT, 1.0), 24, 24, 45, rc=(0, 0))
    elif key == "baton":
        s += line((12, 42), (34, 12), OUT, 5) + line((12, 42), (34, 12), "#8a5a32", 3) + circle((36, 10), 6, "#8be3ff", OUT, 1.4)
    elif key == "arc":
        s += f'<path d="M14 6 Q40 24 14 42" fill="none" stroke="{OUT}" stroke-width="5"/><path d="M14 6 Q40 24 14 42" fill="none" stroke="#a8743e" stroke-width="3"/>' + line((14, 6), (14, 42), "#e8e8e8", 1.2)
    elif key == "anneau":
        s += circle((24, 28), 11, "none", OUT, 7) + circle((24, 28), 11, "none", "#f2c230", 4.4) + poly([(20, 16), (24, 9), (28, 16), (24, 20)], "#e8303a", OUT, 1.2)
    elif key == "amulette":
        s += polyline([(10, 6), (24, 22), (38, 6)], "#c9a24a", 1.8) + circle((24, 30), 9, "#c9a24a", OUT, 1.6) + circle((24, 30), 5, "#4ac0f0", None)
    elif key == "coeur":
        s += f'<path d="M24 40 L8 24 Q4 12 14 10 Q22 9 24 16 Q26 9 34 10 Q44 12 40 24 Z" fill="#e8303a" stroke="{OUT}" stroke-width="1.8"/>' + ellipse((15, 17), 3, 2, "#ffffff", None, extra=' opacity="0.8"')
    elif key == "etoile":
        pts_ = [(24 + (16 if k % 2 == 0 else 7) * math.sin(k * math.pi / 5), 26 - (16 if k % 2 == 0 else 7) * math.cos(k * math.pi / 5)) for k in range(10)]
        s += poly(pts_, "#f2c230", OUT, 1.6)
    elif key == "plume":
        s += blob([(12, 40), (16, 24), (28, 10), (38, 8), (34, 20), (22, 34)], "#e8f2ff", OUT, 1.5) + line((12, 40), (36, 10), "#9ab8d8", 1.4)
    elif key == "bois":
        for y in (18, 30):
            s += rect(8, y - 5, 32, 10, "#a8743e", OUT, 1.5, r=5) + circle((38, y), 4, "#d8b088", OUT, 1.1)
    elif key == "pierre":
        s += blob([(8, 36), (10, 22), (22, 12), (36, 16), (40, 32), (30, 40)], "#9aa4b0", OUT, 1.6, tension=0.3)
    elif key == "minerai-fer":
        s += blob([(8, 36), (10, 22), (22, 12), (36, 16), (40, 32), (30, 40)], "#7a7470", OUT, 1.6, tension=0.3) + circle((18, 24), 3, "#d89a6a", None) + circle((30, 30), 2.6, "#d89a6a", None)
    elif key == "lingot":
        s += poly([(8, 34), (14, 20), (34, 20), (40, 34)], "#c8ccd4", OUT, 1.6) + poly([(14, 20), (34, 20), (30, 26), (18, 26)], "#e8ecf0", None)
    elif key.startswith("gelee"):
        c = JELLY[key.split("-")[1]]
        s += blob([(8, 38), (8, 26), (16, 14), (24, 10), (32, 14), (40, 26), (40, 38)], c, shade(c, -0.6), 1.8) + ellipse((17, 20), 4, 2.4, "#ffffff", None, rot=-30, extra=' opacity="0.8"')
    return s
