"""Collection « The Unseen » — horreur paranormale (profil / side-scroller).

Direction artistique propre à cet univers, distincte des autres collections :
- proportions réalistes (têtes plus petites), trait fin bleu nuit au lieu du contour noir épais ;
- étalonnage désaturé et froid, ombres profondes, grain photographique animé (différent à chaque image) ;
- entités paranormales dessinées avec leur propre anatomie (pas le rig humain recoloré) : flou,
  halos, silhouettes qui se dissolvent, apparitions et disparitions ;
- lumière diégétique : lampe torche, bougie, flash d'appareil photo.
"""
from __future__ import annotations

import math
import sys
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from core import (OUTLINE, AnimatedSheet, Atlas, Collection, blob, circle, clean_dir, ellipse, f, group, line, poly,  # noqa: E402
                  polyline, rasterise, rect, rng, shade, smooth_d, svg_document)
import humanoid_side as hs  # noqa: E402
from humanoid_side import Person  # noqa: E402

NIGHT = "#141a2a"  # line colour of the universe
FILTERS = ('<filter id="soft" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="1.4"/></filter>'
           '<filter id="haze" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="4"/></filter>'
           '<filter id="glow" x="-80%" y="-80%" width="260%" height="260%"><feGaussianBlur stdDeviation="6"/></filter>')


def grade(img: Image.Image, strength=1.0, seed=7) -> Image.Image:
    """The Unseen look: desaturated, cold, crushed shadows, animated film grain (alpha untouched)."""
    a = np.asarray(img).astype(np.float32)
    rgb, alpha = a[..., :3] / 255.0, a[..., 3:]
    lum = (rgb * [0.2126, 0.7152, 0.0722]).sum(axis=2, keepdims=True)
    rgb = lum + (rgb - lum) * (1 - 0.55 * strength)          # desaturate
    rgb = rgb * [0.9, 0.97, 1.08]                             # cold
    rgb = np.clip((rgb - 0.04) * 1.08, 0, 1) ** 1.12          # deeper shadows
    noise = np.random.default_rng(seed).normal(0, 0.035 * strength, rgb.shape[:2])[..., None]
    rgb = np.clip(rgb + noise, 0, 1)
    out = np.concatenate([rgb * 255, alpha], axis=2).astype(np.uint8)
    # 256-colour palette (the grade is already low-saturation): keeps sheets under Engine's 1 MB import limit
    q = Image.fromarray(out, "RGBA").quantize(colors=256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
    return q.convert("RGBA")


# --------------------------------------------------------------------------- light sources held by the people

_base_item = hs.draw_item


def draw_item(kind, at, angle, scale=1.0, glow=0.0):
    k = scale
    if kind == "flashlight":
        beam = (f'<path d="M{f(-3*k)} {f(14*k)} L{f(-30*k)} {f(110*k)} L{f(30*k)} {f(110*k)} L{f(3*k)} {f(14*k)} Z" fill="url(#beam)" opacity="{f(0.55+0.35*glow)}"/>')
        b = beam + rect(-2.2 * k, -2 * k, 4.4 * k, 15 * k, "#2a2e36", NIGHT, 1.0, r=1.2) + rect(-3 * k, 11 * k, 6 * k, 4 * k, "#fff3c4", NIGHT, 0.9, r=1)
        return group(b, at[0], at[1], -angle, rc=(0, 0))
    if kind == "candle":
        fl = 1 + 0.25 * glow
        b = circle((0, -9 * k), 16 * k * fl, "#ffcf7a", None, extra=' opacity="0.22" filter="url(#glow)"')
        b += rect(-4 * k, -2 * k, 8 * k, 4 * k, "#8a7a5a", NIGHT, 0.9, r=1) + rect(-2 * k, -9 * k, 4 * k, 8 * k, "#efe6d0", NIGHT, 0.9, r=1)
        b += blob([(0, -16 * k * fl), (2 * k, -11 * k), (0, -9 * k), (-2 * k, -11 * k)], "#ffd56a", None, tension=0.5)
        return group(b, at[0], at[1], 0)
    if kind == "camera":
        b = rect(-6 * k, -1 * k, 12 * k, 9 * k, "#2a2c30", NIGHT, 1.0, r=1.6) + circle((2 * k, 3.5 * k), 3 * k, "#4a5a6a", NIGHT, 0.9) + rect(-5 * k, -3.5 * k, 4 * k, 3 * k, "#d8dde2", NIGHT, 0.8)
        if glow > 0.5:
            b += circle((-3 * k, -3 * k), 26 * k * glow, "#ffffff", None, extra=' opacity="0.75" filter="url(#glow)"')
        return group(b, at[0], at[1], -angle, rc=(0, 0))
    return _base_item(kind, at, angle, scale, glow)


hs.draw_item = draw_item
BEAM = ('<linearGradient id="beam" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff6cf" stop-opacity="0.9"/>'
        '<stop offset="1" stop-color="#fff6cf" stop-opacity="0"/></linearGradient>')

P = Person
PEOPLE = [
    ("enqueteuse", "Enquêtrice", P("Enquêtrice", 1.69, "slim", "f", "adult", "s2", "long", "darkbrown", None,
        top={"color": "#4a4f5c", "sleeves": "long", "cuff": "#3a3e48", "turtleneck": True}, bottom={"color": "#2c2f38", "type": "pants"}, boots=True, shoes="#1f1c1c",
        coat={"color": "#5a4a3c", "length": 0.62, "pocket": True}, held="flashlight", attack="punch", extra_clips=("swim",))),
    ("medium", "Médium", P("Médium", 1.63, "average", "f", "elder", "s6", "braids", "gray", None,
        top={"color": "#4a3a52", "sleeves": "long", "scarf": "#6a2a3a"}, bottom={"color": "#2e2632", "type": "skirt", "length": 0.92}, shoes="#1f1c1c",
        accessories=("scarf",), glasses="#6a5a3a", held="candle", attack="punch")),
    ("photographe", "Photographe", P("Photographe", 1.81, "slim", "m", "adult", "s4", "curly", "black", "stubble",
        top={"color": "#3a4a3e", "sleeves": "long", "hood": True}, bottom={"color": "#2a2d33", "type": "pants"}, boots=True, shoes="#1f1c1c",
        accessories=("backpack",), held="camera", attack="punch")),
]


def person_clips(p):
    clips = hs.build_clips(p)
    out = []
    for name, frames, fps, loop in clips:
        out.append((name, frames, fps, loop))
    return out


# --------------------------------------------------------------------------- paranormal entities


def spectre(t, mode, k, cell):
    """La Dame pâle: floating figure, long hair over the face, dress dissolving into wisps."""
    W, H = cell
    cx, base = W * 0.45, H - 18
    bob = math.sin(t * 2 * math.pi) * 3
    lean = {"move": 10, "attack": 18}.get(mode, 0)
    s = ""
    # wisps
    for i in range(5):
        ph = (t + i * 0.2) % 1
        x0 = -14 + i * 7
        s += f'<path d="M{f(x0)} 40 q{f(-6+4*math.sin(ph*6.28))} 16 {f(-4+i)} {f(30+10*ph)}" stroke="#cfe0ea" stroke-width="{f(5-i*0.6)}" fill="none" opacity="{f(0.35*(1-ph*0.6))}" stroke-linecap="round" filter="url(#soft)"/>'
    dress = [(-26, 48), (-15, 4), (-9, -30), (9, -30), (15, 4), (28, 46), (12, 54), (0, 48), (-12, 55)]
    s += blob(dress, "#d8e4ea", NIGHT, 1.1, tension=0.4, extra=' opacity="0.82"')
    s += blob([(x * 0.6, y) for x, y in dress[1:5]] + [(0, 10)], "#ffffff", None, extra=' opacity="0.35" filter="url(#soft)"')
    # arms
    reach = 1.0 if mode == "attack" else 0.0
    for side, ph in ((1, 0), (-1, 0.5)):
        ax = 8 * side
        hx, hy = ax + side * 4 + reach * 26 * (side > 0), 8 - reach * 18 * (side > 0)
        s += polyline([(ax, -26), (ax + side * 3 + reach * 14 * (side > 0), -6 - reach * 10 * (side > 0)), (hx, hy)], "#c8d6de", 4.2)
        s += polyline([(hx, hy), (hx + 2, hy + 6), (hx - 1, hy + 7)], "#c8d6de", 1.6)
    # head + hair
    s += ellipse((0, -40), 9, 11, "#e2ecf0", NIGHT, 1.0)
    hair = [(-11, -46), (-6, -54), (6, -54), (11, -46), (12, -16 + 3 * math.sin(t * 6.28)), (7, -14), (5, -34), (-1, -36), (-6, -18), (-13, -16 - 3 * math.sin(t * 6.28))]
    s += blob(hair, "#0c0d12", None, tension=0.4)
    s += blob([(-1, -44), (4, -46), (5, -36), (0, -34)], "#eef4f6", None, tension=0.5) + circle((3, -41), 1.0, "#0a0a0f", None)  # a sliver of face
    if mode == "attack":  # the hair parts: a dark open mouth and eyes
        s += ellipse((3, -40), 3, 5, "#0a0a0f", None) + circle((-2, -45), 1.4, "#f2f6ff", None) + circle((6, -45), 1.4, "#f2f6ff", None)
    body = group(s, cx, base - 52 + bob, lean, rc=(0, 0))
    return body


def ombre(t, mode, k, cell):
    W, H = cell
    cx, base = W * 0.45, H - 6
    sway = math.sin(t * 2 * math.pi) * 2
    stretch = 1.15 if mode == "attack" else 1.0
    s = ""
    pts = [(-10, 0), (-12, -60), (-16, -110 * stretch), (-9, -140 * stretch), (0, -150 * stretch), (9, -140 * stretch), (16, -110 * stretch), (12, -60), (10, 0)]
    s += blob(pts, "#05060a", None, tension=0.35, extra=' filter="url(#soft)"')
    s += blob([(x * 1.25, y) for x, y in pts], "#0a0c14", None, tension=0.35, extra=' opacity="0.45" filter="url(#haze)"')
    arm = 46 if mode == "attack" else 0
    s += polyline([(10, -118 * stretch), (22 + arm, -90 * stretch - arm * 0.3), (26 + arm * 1.4, -60 * stretch - arm * 0.5)], "#05060a", 5)
    s += polyline([(-10, -118 * stretch), (-20, -86), (-22 + sway, -50)], "#05060a", 5)
    e = 1.0 if mode != "hit" else 0.4
    s += circle((3, -138 * stretch), 2.4 * e, "#f4f6ff", None) + circle((9, -138 * stretch), 2.4 * e, "#f4f6ff", None)
    s += circle((6, -138 * stretch), 9, "#c8d0ff", None, extra=' opacity="0.25" filter="url(#glow)"')
    return group(s, cx + sway, base)


def rampant(t, mode, k, cell):
    """Contorted pale crawler on all fours, long limbs, head twisted toward the viewer."""
    W, H = cell
    cx, base = W * 0.42, H - 6
    ph = t * 2 * math.pi
    lunge = 18 if mode == "attack" else 0
    s = ""
    skin, dark = "#cfd4cc", "#8a9088"
    body_y = -34 + 2 * math.sin(ph * 2)
    hip, sh = (-20, body_y + 2), (16 + lunge, body_y - 6)
    limbs = [(hip, 0.0, -1), (sh, 0.5, -1), (hip, 0.5, 1), (sh, 0.0, 1)]
    for (jx, jy), off, depth in limbs:
        a = math.sin(ph + off * 2 * math.pi)
        foot = (jx + a * 12 + (12 if jx > 0 else -4), 0)
        knee = (jx + a * 6 + (8 if jx > 0 else -10), jy - 22 + max(0, a) * -6)  # joints bent the wrong way, above the body
        col = skin if depth > 0 else dark
        s += polyline([(jx, jy), knee, foot], NIGHT, 8.4) + polyline([(jx, jy), knee, foot], col, 6.0)
        s += circle(knee, 2.6, shade(col, -0.15), None)
        for fgr in (-3, 0, 3):
            s += polyline([foot, (foot[0] + 6 + fgr, foot[1] + 1)], col, 1.6)
    s += blob([(hip[0] - 8, hip[1] + 6), (hip[0] - 6, hip[1] - 12), (-2, body_y - 18), (sh[0] + 6, sh[1] - 12), (sh[0] + 10, sh[1] + 6), (0, body_y + 10)], skin, NIGHT, 1.2, tension=0.45)
    s += blob([(hip[0] - 6, hip[1] + 6), (hip[0] + 4, hip[1] + 2), (hip[0] + 2, hip[1] + 10)], "#5a5e58", None, tension=0.4)  # torn cloth
    for i in range(4):  # ribs and spine
        s += polyline([(hip[0] + 10 + i * 7, body_y - 15), (hip[0] + 12 + i * 7, body_y - 4)], dark, 1.0)
        s += circle((hip[0] + 9 + i * 8 + lunge * i / 5, body_y - 16 - math.sin(i) * 1.5), 1.8, dark, None)
    s += f'<path d="M{f(hip[0]-4)} {f(body_y-12)} q-6 -14 4 -22" stroke="#1a1a1e" stroke-width="3" fill="none"/>'  # hair trailing over the back
    hx, hy = sh[0] + 13, sh[1] + 6
    s += polyline([(sh[0] + 4, sh[1] - 4), (hx, hy)], skin, 5)
    s += group(ellipse((0, 0), 8, 9, skin, NIGHT, 1.1) + blob([(-8, -2), (-6, -10), (6, -10), (8, -4), (4, -6), (-4, -6)], "#1a1a1e", None) +
               circle((-2, 1), 1.6, "#0a0a0a", None) + circle((4, 1), 1.6, "#0a0a0a", None) + ellipse((1, 6), 2.4 if mode != "attack" else 3.6, 1.2 if mode != "attack" else 3, "#1a0a0a", None),
               hx, hy, 160 if mode != "hit" else 140, rc=(0, 0))
    return group(s, cx, base)


def poupee(t, mode, k, cell):
    """Porcelain doll: cracked face, head tilt, tiny jerky steps."""
    W, H = cell
    cx, base = W * 0.45, H - 6
    tilt = {"idle": 14 * math.sin(t * 6.28) ** 3, "attack": -8}.get(mode, 6 * math.sin(t * 6.28))
    step = math.sin(t * 2 * math.pi) * 3 if mode == "move" else 0
    s = ""
    s += polyline([(-4, -14), (-5 + step, 0)], "#e8e0d8", 3.4) + polyline([(4, -14), (5 - step, 0)], "#e8e0d8", 3.4)
    s += rect(-7, 0 - 3, 6, 3, "#2a1a1a", NIGHT, 0.8, r=1) + rect(1, -3, 6, 3, "#2a1a1a", NIGHT, 0.8, r=1)
    s += blob([(-12, -12), (-8, -34), (8, -34), (12, -12), (0, -9)], "#7a2a3a", NIGHT, 1.1, tension=0.3)
    s += polyline([(-10, -12), (10, -12)], "#e8dcd0", 2.2)
    reach = 8 if mode == "attack" else 0
    s += polyline([(-8, -30), (-12, -18)], "#e8e0d8", 2.8) + polyline([(8, -30), (12 + reach, -20 - reach)], "#e8e0d8", 2.8)
    head = ellipse((0, 0), 10, 11, "#f2ece6", NIGHT, 1.1) + blob([(-11, -2), (-8, -12), (8, -12), (11, -2), (12, 8), (8, 2), (-8, 2), (-12, 8)], "#6a3a1e", NIGHT, 0.9)
    head += circle((-4, 1), 2.2, "#1a2a3a", None) + circle((4, 1), 2.2, "#1a2a3a", None) + circle((-3.5, 0.5), 0.6, "#ffffff", None)
    head += polyline([(3, -6), (5, -1), (3, 3), (6, 7)], "#5a4a48", 0.8)  # crack
    head += ellipse((0, 6), 1.6, 1.0 if mode != "attack" else 3.0, "#5a1a2a", None)
    s += group(head, 0, -44, tilt, rc=(0, 8))
    return group(s, cx, base)


def poltergeist(t, mode, k, cell):
    W, H = cell
    cx, cy = W * 0.5, H * 0.52
    s = circle((0, 0), 16 + 4 * math.sin(t * 6.28), "#aac0d8", None, extra=' opacity="0.25" filter="url(#glow)"')
    objs = ["chair", "book", "plate", "frame", "book", "cup"]
    spin = t * 360
    r_ = 34 if mode != "attack" else 20
    for i, o in enumerate(objs):
        a = math.radians(spin + i * 60)
        x, y = math.cos(a) * r_ * 1.3, math.sin(a) * r_ * 0.7
        if mode == "attack" and i == 0:
            x, y = 40 + t * 30, -4
        rot = spin * (1 if i % 2 else -1) + i * 30
        if o == "chair":
            b = rect(-6, -8, 2.4, 16, "#5a4030", NIGHT, 0.8) + rect(-6, 0, 12, 2.4, "#5a4030", NIGHT, 0.8) + rect(4, 0, 2.4, 8, "#5a4030", NIGHT, 0.8)
        elif o == "book":
            b = rect(-5, -4, 10, 8, "#5a2a2a", NIGHT, 0.8, r=1) + rect(-4, -3, 1.5, 6, "#e8dcc0", None)
        elif o == "plate":
            b = ellipse((0, 0), 6, 2.4, "#e6e8ea", NIGHT, 0.8)
        elif o == "frame":
            b = rect(-5, -6, 10, 12, "#8a6a3a", NIGHT, 0.8) + rect(-3, -4, 6, 8, "#4a5a5a", None)
        else:
            b = rect(-3, -3, 6, 6, "#d8dde2", NIGHT, 0.8, r=1)
        s += group(b, x, y, rot, rc=(0, 0))
    return group(s, cx, cy)


def veilleur(t, mode, k, cell):
    """Le Veilleur (boss): towering robed wraith, elongated arms, a cluster of eyes."""
    W, H = cell
    cx, base = W * 0.45, H - 8
    bob = math.sin(t * 2 * math.pi) * 4
    s = ""
    robe = [(-40, 0), (-30, -120), (-22, -200), (22, -200), (30, -120), (46, 0), (20, -10), (0, 4), (-20, -8)]
    s += blob(robe, "#1a1c26", NIGHT, 1.4, tension=0.35)
    for i in range(6):
        x = -36 + i * 15
        s += polyline([(x, -4), (x + 3, 10 + (i % 2) * 6 + 3 * math.sin(t * 6.28 + i))], "#1a1c26", 5)
    sweep = {"attack": 1.0}.get(mode, 0.0)
    for side in (1, -1):
        a0 = (-190, -160) if side > 0 else (-188, -150)
        el = (side * 50 + sweep * 40 * (side > 0), -150 + sweep * -40 * (side > 0))
        hand = (side * 70 + sweep * 90 * (side > 0), -70 + sweep * -60 * (side > 0) + bob)
        sx_ = side * 22
        s += polyline([(sx_, -186), el, hand], NIGHT, 7.4) + polyline([(sx_, -186), el, hand], "#2a2e3a", 5)
        for fgr in range(4):
            s += polyline([hand, (hand[0] + side * (8 + fgr * 2), hand[1] + 10 + fgr * 4)], "#c8ccd4", 1.4)
    s += blob([(-26, -196), (-20, -238), (0, -250), (20, -238), (26, -196), (0, -186)], "#10121a", NIGHT, 1.4)
    glow = 1.4 if mode in ("summon", "attack") else 1.0
    for i, (ex, ey) in enumerate([(-8, -224), (6, -228), (-2, -214), (10, -214), (-12, -210), (2, -236)]):
        blink = (mode == "idle" and int(t * 8 + i) % 7 == 0)
        s += circle((ex, ey), 4 * glow, "#ff3a2a", None, extra=' opacity="0.35" filter="url(#soft)"')
        s += ellipse((ex, ey), 2.2, 0.4 if blink else 1.8, "#ffe2d0", None)
    if mode == "summon":
        s += circle((0, -120), 60 + t * 30, "none", "#7a1a2a", 2.4, extra=f' opacity="{f(0.7*(1-t))}"')
    return group(s, cx, base + bob)


ENTITIES = [
    ("spectre", "La Dame pâle (spectre)", spectre, (128, 144), "Spectres"),
    ("ombre", "L'Ombre (silhouette)", ombre, (128, 176), "Ombres"),
    ("rampant", "Le Rampant (apparition)", rampant, (176, 96), "Apparitions"),
    ("poupee", "La Poupée", poupee, (80, 96), "Objets hantés"),
    ("poltergeist", "Poltergeist", poltergeist, (160, 128), "Esprits frappeurs"),
    ("veilleur", "Le Veilleur (boss)", veilleur, (288, 288), "Boss"),
]


def entity_clips(fn, cell):
    def F(mode, t, alpha=1.0, flicker=0.0, shift=0.0):
        body = fn(t, mode if mode in ("idle", "move", "attack", "hit", "summon") else "idle", 1, cell)
        if flicker:
            body = group(body, shift, 0) + group(body, -shift * 1.5, 0, opacity=0.35)
        return group(body, opacity=alpha) if alpha < 1 else body
    out = [("idle", [F("idle", i / 8) for i in range(8)], 8, True), ("move", [F("move", i / 8) for i in range(8)], 10, True),
           ("appear", [F("idle", i / 6, alpha=a, flicker=1 if i % 2 else 0, shift=3) for i, a in enumerate([0.08, 0.2, 0.15, 0.45, 0.7, 1.0])], 10, False),
           ("vanish", [F("idle", i / 6, alpha=a, flicker=1 if i % 2 == 0 else 0, shift=4) for i, a in enumerate([1.0, 0.7, 0.85, 0.4, 0.18, 0.04])], 10, False),
           ("attack", [F("attack", i / 6) for i in range(6)], 12, False),
           ("hit", [F("hit", 0, flicker=1, shift=5), F("hit", 0.3, alpha=0.6, flicker=1, shift=-4), F("idle", 0.5)], 14, False),
           ("death", [F("hit", i / 6, alpha=max(0.0, 1 - i / 5), flicker=1, shift=2 + i * 2) for i in range(6)], 9, False)]
    if fn is veilleur:
        out.append(("summon", [F("summon", i / 6) for i in range(6)], 8, False))
    return out


# --------------------------------------------------------------------------- environment


T = 32


def wood_tile(cx, cy, seed):
    r = rng("wood", cx, cy, seed)
    x0, x1 = (2 if cx == 0 else -1), (T - 2 if cx == 2 else T + 1)
    y0, y1 = (4 if cy == 0 else -1), (T - 2 if cy == 2 else T + 1)
    s = rect(x0, y0, x1 - x0, y1 - y0, "#3a2c24", None)
    for row in range(5):
        y = y0 + 3 + row * 7
        if y >= y1:
            break
        s += line((max(0, x0), y), (min(T, x1), y), "#22180f", 1.2)
        s += line((max(0, x0) + r.uniform(0, 10), y + 3), (min(T, x1) - r.uniform(0, 10), y + 3), "#4a3a2c", 0.8, extra=' opacity="0.7"')
    for _ in range(2):
        s += circle((r.uniform(4, T - 4), r.uniform(max(y0, 0) + 4, min(y1, T) - 4)), r.uniform(1, 2.4), "#1a120c", None)
    if cy == 0:
        s += rect(max(-1, x0 - 1), 2, min(T + 1, x1 + 1) - max(-1, x0 - 1), 4, "#5a463a", NIGHT, 1.2)
        if r.random() < 0.4:
            s += polyline([(r.uniform(4, 28), 3), (r.uniform(4, 28), 6)], "#0e0a08", 1.4)  # cracked board
    if cx in (0, 2):
        xx = x0 if cx == 0 else x1
        s += line((xx, max(y0, 0)), (xx, min(y1, T)), NIGHT, 1.6)
    if cy == 2:
        s += line((max(x0, 0), y1), (min(x1, T), y1), NIGHT, 1.6)
    return s


def wall_tile(kind, seed):
    r = rng("wall", kind, seed)
    s = rect(-1, -1, T + 2, T + 2, "#3e4648")
    for x in range(0, T, 8):  # wallpaper stripes
        s += line((x + 2, 0), (x + 2, T), "#465052", 2.4)
    for _ in range(3):
        s += circle((r.uniform(0, T), r.uniform(0, T)), 1.2, "#5a6466", None)
    if kind == "dechire":
        s += blob([(6, 4), (20, 2), (26, 14), (14, 22), (4, 16)], "#5a4a3c", None, tension=0.3) + polyline([(6, 4), (20, 2), (26, 14)], "#2a3032", 1.2)
    if kind == "moisi":
        s += blob([(2, 18), (14, 12), (30, 20), (22, 31), (6, 30)], "#2e3a2c", None, extra=' opacity="0.7"')
    if kind == "fenetre":
        s = rect(-1, -1, T + 2, T + 2, "#3e4648") + rect(4, 3, 24, 26, "#1a2436", NIGHT, 1.4) + rect(5, 4, 22, 24, "#3a5a7a", None, extra=' opacity="0.6"')
        s += line((16, 4), (16, 28), "#2a2420", 2) + line((5, 16), (27, 16), "#2a2420", 2) + circle((22, 9), 3, "#e8eef2", None, extra=' opacity="0.8"')
        s += polyline([(8, 6), (14, 14), (10, 24)], "#d8e4ea", 0.6, extra=' opacity="0.6"')
    if kind == "porte":
        s = rect(-1, -1, T + 2, T + 2, "#3e4648") + rect(5, 0, 22, T + 1, "#2a1e18", NIGHT, 1.4) + circle((23, 18), 1.6, "#a88a4a", None)
    if kind == "toile":
        s += polyline([(0, 0), (16, 16)], "#c8d0d4", 0.6) + polyline([(0, 0), (6, 20)], "#c8d0d4", 0.6) + polyline([(0, 0), (20, 6)], "#c8d0d4", 0.6)
        for rr_ in (5, 10, 15):
            s += f'<path d="M{rr_*0.95} {rr_*0.3} Q{rr_*0.75} {rr_*0.75} {rr_*0.3} {rr_*0.95}" stroke="#c8d0d4" stroke-width="0.6" fill="none"/>'
    return s


def shelf_tile(slot):
    if slot == 3:
        return rect(-1, -1, T + 2, T + 2, "#2a201a")
    x0, x1 = (3 if slot == 0 else -1), (T - 3 if slot == 2 else T + 1)
    s = rect(x0, 6, x1 - x0, 6, "#4a3a2c", NIGHT, 1.4)
    if slot == 1:
        s += polyline([(10, 6), (13, 9), (11, 12)], "#0e0a08", 1.0)  # split
    if slot in (0, 2):
        bx = 6 if slot == 0 else T - 6
        s += poly([(bx - 2, 12), (bx + 2, 12), (bx + (6 if slot == 0 else -6), 22)], "#3a2c22", NIGHT, 1.0)
    return s


def build_tileset():
    cols = 12
    at = Atlas("tileset-unseen-interieur", "Intérieur abandonné · tileset", T, T, cols)
    cells = [None] * (cols * 4)
    for cy in range(3):
        for cx in range(3):
            cells[cy * cols + cx] = (f"Plancher ({['gauche','milieu','droite'][cx]}, {['haut','milieu','bas'][cy]})", wood_tile(cx, cy, 1), True)
    for slot in range(4):
        cells[3 + slot] = (f"Étagère ({['gauche','milieu','droite','remplissage'][slot]})", shelf_tile(slot), True)
    for i, kind in enumerate(["uni", "dechire", "moisi", "fenetre", "porte", "toile"]):
        cells[cols + 3 + i] = (f"Mur · {kind}", wall_tile(kind, i), False)
    solid = [i for i, c in enumerate(cells) if c and c[2]]
    for c in cells:
        at.add(c[0] if c else "vide", c[1] if c else "")
    tile = {"tileSize": T, "atlas": {"columns": cols, "rows": 4, "solidTiles": solid},
            "terrains": [{"name": "Plancher", "layout": "block9", "origin": 0, "solid": True}, {"name": "Étagère", "layout": "platform4", "origin": 3, "solid": True}],
            "backgroundTiles": [cols + 3 + i for i in range(6)],
            "howTo": "TileMap 2D : importer l'atlas (12 × 4). Les murs (rangée 2) se peignent sur un second TileMap placé derrière, sans collision."}
    return at, tile


def prop(name):
    s = ""
    if name == "fauteuil-a-bascule":
        s += f'<path d="M8 58 Q32 64 56 58" stroke="#3a2a20" stroke-width="3" fill="none"/>' + rect(18, 20, 6, 32, "#4a3626", NIGHT, 1.2) + rect(16, 36, 30, 6, "#4a3626", NIGHT, 1.2) + rect(42, 36, 4, 20, "#4a3626", NIGHT, 1.0)
    elif name == "miroir-brise":
        s += rect(18, 6, 28, 50, "#5a4a32", NIGHT, 1.4, r=3) + rect(22, 10, 20, 42, "#5a6a74", None) + polyline([(26, 14), (34, 30), (28, 44), (38, 50)], "#c8d4dc", 1.0) + polyline([(34, 30), (40, 22)], "#c8d4dc", 0.8)
    elif name == "chandelier":
        s += rect(30, 26, 4, 34, "#6a5a3a", NIGHT, 1.0) + rect(20, 56, 24, 4, "#6a5a3a", NIGHT, 1.0) + polyline([(18, 30), (32, 36), (46, 30)], "#6a5a3a", 2.2)
        for x in (18, 32, 46):
            s += rect(x - 2, 18 if x == 32 else 22, 4, 9, "#efe6d0", NIGHT, 0.8) + circle((x, 15 if x == 32 else 19), 5, "#ffcf7a", None, extra=' opacity="0.4" filter="url(#soft)"') + ellipse((x, 15 if x == 32 else 19), 1.4, 2.6, "#ffd56a", None)
    elif name == "televiseur":
        s += rect(10, 18, 44, 34, "#3a3026", NIGHT, 1.4, r=4) + rect(14, 22, 30, 26, "#9aa8b0", NIGHT, 1.0, r=3)
        r_ = rng("tv")
        for _ in range(26):
            s += rect(14 + r_.uniform(0, 28), 22 + r_.uniform(0, 24), 2, 1, r_.choice(["#ffffff", "#2a2a2a", "#cfd8dc"]), None)
        s += circle((49, 28), 1.6, "#2a2a2a", None) + polyline([(26, 18), (20, 6)], "#2a2a2a", 1.2) + polyline([(32, 18), (40, 6)], "#2a2a2a", 1.2)
    elif name == "horloge":
        s += rect(22, 4, 20, 58, "#3a2a20", NIGHT, 1.4, r=3) + circle((32, 16), 7, "#d8d0b8", NIGHT, 1.0) + line((32, 16), (32, 11), NIGHT, 1.0) + line((32, 16), (35, 18), NIGHT, 1.0) + \
            rect(28, 30, 8, 22, "#1a1410", None) + circle((32, 46), 3, "#a88a4a", None)
    elif name == "portrait":
        s += rect(14, 8, 36, 44, "#6a5232", NIGHT, 1.6) + rect(18, 12, 28, 36, "#2e3438", None) + ellipse((32, 26), 7, 9, "#8a8478", None) + rect(24, 34, 16, 14, "#2a2020", None) + \
            circle((29, 25), 1.0, "#e8e0d0", None) + circle((35, 25), 1.0, "#e8e0d0", None)
    elif name == "bibliotheque":
        s += rect(10, 4, 44, 58, "#3a2a20", NIGHT, 1.4)
        r_ = rng("books")
        for row, y in enumerate((8, 26, 44)):
            x = 13
            while x < 50:
                w = r_.uniform(3, 6)
                s += rect(x, y + r_.uniform(0, 3), w, 15, r_.choice(["#4a2a2a", "#2a3a4a", "#3a4a2a", "#5a4a32"]), None)
                x += w + 0.6
    elif name == "table-bougies":
        s += rect(8, 34, 48, 5, "#3a2a20", NIGHT, 1.2) + rect(12, 39, 4, 22, "#3a2a20", NIGHT, 1.0) + rect(48, 39, 4, 22, "#3a2a20", NIGHT, 1.0)
        for x in (22, 32, 42):
            s += rect(x - 2, 25, 4, 9, "#efe6d0", NIGHT, 0.8) + circle((x, 22), 6, "#ffcf7a", None, extra=' opacity="0.35" filter="url(#soft)"') + ellipse((x, 22), 1.3, 2.4, "#ffd56a", None)
    elif name == "planche-spirite":
        s += rect(8, 40, 48, 18, "#8a6a42", NIGHT, 1.3, r=3)
        for i, x in enumerate(range(12, 54, 6)):
            s += rect(x, 44, 3, 3, "#3a2a1a", None)
        s += poly([(30, 50), (38, 46), (40, 54)], "#d8c8a8", NIGHT, 1.0)
    elif name == "caisse-brisee":
        s += rect(12, 30, 40, 30, "#5a4430", NIGHT, 1.4) + line((12, 30), (52, 60), "#3a2c1e", 2) + poly([(30, 30), (36, 22), (40, 30)], "#5a4430", NIGHT, 1.0)
    elif name == "lanterne-tempete":
        s += rect(26, 26, 12, 22, "#2a2c30", NIGHT, 1.2, r=2) + rect(28, 30, 8, 14, "#ffcf7a", None) + circle((32, 37), 12, "#ffcf7a", None, extra=' opacity="0.3" filter="url(#glow)"') + \
            f'<path d="M26 26 Q32 16 38 26" stroke="#2a2c30" stroke-width="2" fill="none"/>'
    elif name == "berceau":
        s += f'<path d="M10 40 Q32 62 54 40 Z" fill="#4a3a2c" stroke="{NIGHT}" stroke-width="1.4"/>' + polyline([(14, 40), (14, 24)], "#4a3a2c", 2.4) + polyline([(50, 40), (50, 24)], "#4a3a2c", 2.4) + \
            polyline([(14, 26), (50, 26)], "#4a3a2c", 2)
    return s


PROPS = ["fauteuil-a-bascule", "miroir-brise", "chandelier", "televiseur", "horloge", "portrait", "bibliotheque", "table-bougies",
         "planche-spirite", "caisse-brisee", "lanterne-tempete", "berceau"]


def parallax(W=1024, H=432):
    def periodic(x, W, seed, octaves=((1, 1.0), (2, 0.5), (5, 0.22), (9, 0.1))):
        r_ = rng("par", seed)
        ph = [r_.uniform(0, 2 * math.pi) for _ in octaves]
        return sum(a * math.sin(2 * math.pi * k * x / W + p) for (k, a), p in zip(octaves, ph))  # loops every W px
    layers = []
    sky = ('<linearGradient id="nsky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#05070f"/><stop offset="0.7" stop-color="#141c2c"/>'
           '<stop offset="1" stop-color="#1e2a38"/></linearGradient>')
    body = f'<rect width="{W}" height="{H}" fill="url(#nsky)"/>' + circle((W * 0.72, 92), 30, "#dfe6ea", None) + circle((W * 0.72, 92), 70, "#9fb0c0", None, extra=' opacity="0.12" filter="url(#glow)"')
    r = rng("stars")
    for _ in range(90):
        body += circle((r.uniform(0, W), r.uniform(0, H * 0.6)), r.uniform(0.4, 1.1), "#cfd8e8", None, extra=f' opacity="{f(r.uniform(0.3, 0.9))}"')
    layers.append(("ciel", "Ciel nocturne", 0.03, rasterise(svg_document(W, H, body, sky + FILTERS))))

    def dead_trees(base, hmin, hmax, col, seed, n):
        r = rng("trees", seed)
        s = ""
        for i in range(n):
            x = i * W / n + r.uniform(-10, 10)
            h = r.uniform(hmin, hmax)
            for dx in ((-W, 0, W) if x < 60 or x > W - 60 else (0,)):
                s += polyline([(x + dx, base), (x + dx + r.uniform(-4, 4), base - h)], col, r.uniform(3, 6))
                for b in range(4):
                    y = base - h * r.uniform(0.4, 0.95)
                    s += polyline([(x + dx, y), (x + dx + r.choice([-1, 1]) * r.uniform(12, 30), y - r.uniform(8, 26))], col, r.uniform(1, 2.4))
        return s
    ground = lambda base, amp, seed, col: f'<path d="M0 {H} ' + " ".join(f"L{x} {f(base - amp * periodic(x, W, seed))}" for x in range(0, W + 8, 8)) + f' L{W} {H} Z" fill="{col}"/>'
    layers.append(("arbres-lointains", "Forêt morte lointaine", 0.15, rasterise(svg_document(W, H, dead_trees(H * 0.8, 80, 150, "#1a2230", "far", 34) + ground(H * 0.82, 10, "g1", "#1a2230")))))
    fog = "".join(ellipse((x, H * 0.78 + 10 * math.sin(x / 90)), 160, 26, "#8a9cae", None, extra=' opacity="0.16" filter="url(#haze)"') for x in range(-40, W + 120, 140))
    layers.append(("brume", "Nappe de brume", 0.3, rasterise(svg_document(W, H, fog, FILTERS))))
    layers.append(("arbres-proches", "Arbres morts au premier plan", 0.7, rasterise(svg_document(W, H, dead_trees(H, 220, 360, "#0a0d14", "near", 9) + ground(H * 0.97, 8, "g2", "#0a0d14")))))
    return layers


def vfx_clips(kind, cell):
    W, H = cell
    cx, cy = W / 2, H / 2
    def apparition(t):
        return circle((cx, cy), 8 + t * 40, "none", "#cfe0ea", 3 * (1 - t), extra=f' opacity="{f(1-t)}" filter="url(#soft)"') + \
            circle((cx, cy), 20 * (1 - t) + 4, "#e8f2f8", None, extra=f' opacity="{f(0.6*(1-t))}" filter="url(#glow)"')
    def brume(t):
        s = ""
        for i in range(4):
            x = (i * W / 3 + t * W) % (W + 60) - 30
            s += ellipse((x, cy + 10 * math.sin(i)), 50, 14, "#9fb0c0", None, extra=' opacity="0.3" filter="url(#haze)"')
        return s
    def orbes(t):
        s = ""
        for i in range(5):
            ph = (t + i / 5) % 1
            x, y = cx + 30 * math.sin(i * 1.7 + ph * 6.28), cy + 20 * math.cos(i * 1.3 + ph * 6.28) - ph * 10
            s += circle((x, y), 6, "#dfeaf2", None, extra=f' opacity="{f(0.25+0.4*math.sin(ph*3.14))}" filter="url(#soft)"') + circle((x, y), 1.6, "#ffffff", None)
        return s
    def dissipation(t):
        r = rng("diss")
        s = ""
        for i in range(18):
            a, d = r.uniform(0, 6.28), r.uniform(4, 40) * t
            s += circle((cx + math.cos(a) * d, cy + math.sin(a) * d - t * 14), 2.4 * (1 - t) + 0.4, "#2a2e3a" if i % 2 else "#cfd8e2", None, extra=f' opacity="{f(1-t)}"')
        return s
    fn = {"apparition": apparition, "brume": brume, "orbes": orbes, "dissipation": dissipation}[kind]
    n = 8
    return [(kind if kind != "brume" else "loop", [fn(i / n) for i in range(n)], 10, kind in ("brume", "orbes"))]


def build():
    cid = "the-unseen"
    clean_dir(cid)
    col = Collection(cid, "The Unseen", "the-unseen",
                     "Horreur paranormale : proportions réalistes, trait fin bleu nuit, étalonnage désaturé et froid, grain animé, "
                     "lumières diégétiques (torche, bougie, flash), entités au flou spectral.",
                     "Profil (side-scroller), regard vers la droite. 64 px = 1 m. Le grain change à chaque image : c'est voulu (effet pellicule).")
    hs.STYLE["head"] = 0.86
    try:
        defs_people = FILTERS + BEAM
        for slug, label, person in PEOPLE:
            sh = AnimatedSheet(slug, person.name, hs.CELL_W, hs.CELL_H, (0.5, hs.GROUND / hs.CELL_H), columns=8, defs=defs_people)
            for name, frames, fps, loop in person_clips(person):
                if name == "attack":
                    frames = [hs.draw(person, replace(hs.attack(i, 5, 0, person), tool_glow=[0, 0.3, 1, 0.6, 0.2][i])) for i in range(5)]
                sh.add(name, [fr.replace(OUTLINE, NIGHT) for fr in frames], fps, loop)
            sh.key_frames = [fr.replace(OUTLINE, NIGHT) for _, frames, _, _ in person_clips(hs.keyed_person(person)) for fr in frames]
            # attack frames of the keyed pass must match the graded pass frame for frame
            kp = hs.keyed_person(person)
            names = [c[0] for c in person_clips(person)]
            sh.key_frames = []
            for name, frames, fps, loop in person_clips(kp):
                if name == "attack":
                    frames = [hs.draw(kp, replace(hs.attack(i, 5, 0, kp), tool_glow=[0, 0.3, 1, 0.6, 0.2][i])) for i in range(5)]
                sh.key_frames += [fr.replace(OUTLINE, NIGHT) for fr in frames]
            sh.materials = hs.material_slots(person)
            sh.post = lambda img: grade(img, 1.0, 11)
            d = hs.dims(person)
            collider = {"shape": "capsule", "units": "px", "offsetX": 0, "offsetY": round(-person.H / 2, 1), "width": round(d["depth"] * 1.1, 1),
                        "height": round(person.H * 0.96, 1)}
            col.write_animated(sh, category="Characters", kind="actor", perspective="side", family="Protagonistes",
                               tags=("the-unseen", "horreur", "protagoniste", person.held), recipe={"rig": "humanoid_side", "style": "unseen", "person": asdict(person)},
                               collider=collider, scale_m=person.height_m)
    finally:
        hs.STYLE["head"] = 1.0
    for slug, label, fn, cell, family in ENTITIES:
        sh = AnimatedSheet(slug, label, cell[0], cell[1], (0.45, 1.0 - 8 / cell[1]), columns=max(1, min(8, 4096 // cell[0])), defs=FILTERS)
        for name, frames, fps, loop in entity_clips(fn, cell):
            sh.add(name, frames, fps, loop)
        sh.post = lambda img: grade(img, 0.7, 23)
        col.write_animated(sh, category="Monsters", kind="actor", perspective="side", family=family, tags=("the-unseen", "horreur", "entite", "paranormal"),
                           recipe={"entity": slug, "generator": "unseen.py"})
    at, tile = build_tileset()
    at.defs = FILTERS
    col.write_atlas(at, category="Terrain", kind="tileset", perspective="side", family="Tilesets", tags=("the-unseen", "tileset", "interieur"), tile=tile)
    pa = Atlas("decors-unseen", "Décors de maison hantée", 64, 64, 6, defs=FILTERS)
    for name in PROPS:
        pa.add(name.replace("-", " ").capitalize(), prop(name), pivot={"x": 0.5, "y": 1.0})
    col.write_atlas(pa, category="Props", kind="prop", perspective="side", family="Décors", tags=("the-unseen", "decor", "maison-hantee"))
    for slug, label, factor, img in parallax():
        col.write_image(f"parallaxe-{slug}", f"Parallaxe nocturne · {label}", img, category="Backgrounds", kind="background", perspective="side",
                        family="Parallaxe", tags=("the-unseen", "parallaxe", "nuit", "boucle"), meta={"parallax": {"factor": factor, "repeatX": True}})
    for kind, label, cell in (("apparition", "Apparition", (128, 128)), ("brume", "Brume rampante", (192, 96)), ("orbes", "Orbes spectraux", (128, 128)),
                              ("dissipation", "Dissipation", (128, 128))):
        sh = AnimatedSheet(f"vfx-{kind}", f"Effet · {label}", cell[0], cell[1], (0.5, 0.5), columns=8, defs=FILTERS)
        for name, frames, fps, loop in vfx_clips(kind, cell):
            sh.add(name, frames, fps, loop)
        col.write_animated(sh, category="Effects", kind="vfx", perspective="fx", family="Effets", tags=("the-unseen", "vfx", "paranormal"))
    return col.finish()


if __name__ == "__main__":
    info = build()
    print(info["id"], info["assetCount"])
