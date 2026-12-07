"""Slime Adventure — 10 slime elements × 3 evolutions, animated (side view).

Fantasy Isekai: warm, colourful, expressive. Each element has its own silhouette feature
(flame crest, water tip, rock plates, leaves…) and its own attack effect; each evolution
stage changes size, features and adds a crown / aura for the third stage.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from core import (blob, circle, ellipse, f, group, line, poly, polyline, rect, rng, shade, smooth_d, mix)

ELEMENTS = {
    # id: (label, base, light, feature, effect)
    "feu": ("Feu", "#f0653a", "#ffc36a", "#ffd84a", "#ff8a2a"),
    "eau": ("Eau", "#3f9be8", "#a8e2ff", "#e8fbff", "#6ccaff"),
    "terre": ("Terre", "#a07a4e", "#d8b88a", "#7a6a5c", "#b89268"),
    "vent": ("Vent", "#7fd8b8", "#e2fff2", "#ffffff", "#c8fff0"),
    "foudre": ("Foudre", "#f2c62e", "#fff3a0", "#6a5af0", "#fff27a"),
    "glace": ("Glace", "#8fd6f2", "#f2fdff", "#ffffff", "#c8f2ff"),
    "poison": ("Poison", "#9a5ad0", "#d8a8ff", "#8af05a", "#b0f070"),
    "lumiere": ("Lumière", "#ffe9a8", "#fffdf0", "#ffd24a", "#fff6c0"),
    "ombre": ("Ombre", "#4a3a6e", "#8a74c0", "#d04aa0", "#7a4ac0"),
    "nature": ("Nature", "#6cc04a", "#c8f29a", "#3e8a2e", "#9ae06a"),
}
STAGES = {  # name, size (px body width), cell (w,h)
    1: ("Bébé", 34, (96, 72)),
    2: ("Adulte", 54, (128, 96)),
    3: ("Ancien", 86, (192, 144)),
}


@dataclass
class SlimePose:
    sx: float = 1.0
    sy: float = 1.0
    y: float = 0.0       # lift above ground (px)
    x: float = 0.0
    lean: float = 0.0    # deg
    eyes: str = "open"   # open | blink | angry | hurt | dead | happy
    flash: float = 0.0   # white overlay
    glow: float = 0.0    # evolution glow
    melt: float = 0.0    # death 0..1
    alpha: float = 1.0
    fx: str | None = None
    fx_t: float = 0.0
    sparkle: float = 0.0


def body_points(el, stage, w, h):
    """Silhouette in local coords: origin bottom centre, y up is negative."""
    pts = [(-0.5 * w, -0.04 * h), (-0.52 * w, -0.3 * h), (-0.42 * w, -0.68 * h), (-0.2 * w, -0.94 * h), (0.0, -1.0 * h),
           (0.22 * w, -0.94 * h), (0.43 * w, -0.68 * h), (0.53 * w, -0.3 * h), (0.5 * w, -0.04 * h), (0.3 * w, 0.0), (-0.3 * w, 0.0)]
    if el == "eau":  # droplet tip, leaning back
        pts[3] = (-0.18 * w, -1.0 * h)
        pts[4] = (-0.12 * w, -1.28 * h - 0.06 * h * stage)
        pts[5] = (0.12 * w, -0.98 * h)
    if el == "glace":  # faceted
        return [(-0.5 * w, -0.02 * h), (-0.52 * w, -0.4 * h), (-0.34 * w, -0.8 * h), (0.0, -1.06 * h), (0.36 * w, -0.82 * h),
                (0.54 * w, -0.38 * h), (0.5 * w, -0.02 * h)], 0.15
    if el == "terre":
        pts[4] = (0.0, -0.92 * h)
    return pts, 0.5


def draw_slime(el, stage, pose: SlimePose, cell, gid):
    label, base, light, feat, fxc = ELEMENTS[el]
    W, H = cell
    size = STAGES[stage][1]
    w, h = size * pose.sx, size * 0.82 * pose.sy
    cx, gy = W * 0.38 + pose.x, H - 4
    outline = shade(base, -0.6)
    out = []
    # shadow on the ground
    sh_w = w * (0.55 - min(0.3, pose.y / 120))
    out.append(ellipse((cx, gy - 1), sh_w, 3 + stage, "#000000", None, extra=' opacity="0.18"'))
    body = []
    if pose.melt > 0:
        m = pose.melt
        w2, h2 = w * (1 + 0.7 * m), h * (1 - 0.82 * m)
        pts, ten = body_points(el, stage, w2, h2)
        pts = [(x, y) for x, y in pts]
    else:
        pts, ten = body_points(el, stage, w, h)
    hh = h * (1 - 0.82 * pose.melt)
    # element features behind the body
    back = []
    if el == "feu":
        for k, (dx, hgt) in enumerate([(-0.25, 0.42), (0.02, 0.62), (0.26, 0.4)][: stage + 0 if stage < 3 else 3]):
            fl = [(dx * w - 0.12 * w, -0.82 * hh), (dx * w - 0.04 * w, -(1 + hgt) * hh), (dx * w + 0.03 * w, -(0.98 + hgt * 0.6) * hh),
                  (dx * w + 0.1 * w, -(1 + hgt * 0.9) * hh), (dx * w + 0.14 * w, -0.8 * hh)]
            back.append(blob(fl, "#ff9a2a", shade("#ff7a1a", -0.5), 1.4, tension=0.35))
            back.append(blob([(x * 0.7 + dx * w * 0.3, y * 0.85 - 0.1 * hh) for x, y in fl], "#ffd84a", None, tension=0.35))
    if el == "nature":
        for k in range(stage):
            a = -30 + k * 30
            leaf = [(0, 0), (-5 - 2 * stage, -8 - 3 * stage), (0, -16 - 5 * stage), (5 + 2 * stage, -8 - 3 * stage)]
            back.append(group(blob(leaf, "#3e8a2e", shade("#3e8a2e", -0.5), 1.3, tension=0.4) + line((0, 0), (0, -12 - 4 * stage), "#2e6a22", 1.2),
                              (k - (stage - 1) / 2) * 0.24 * w, -0.94 * hh, a, rc=(0, 0)))
    if el == "foudre" and stage >= 2:
        for s_ in (-1, 1):
            back.append(poly([(s_ * 0.18 * w, -0.9 * hh), (s_ * 0.34 * w, -1.25 * hh), (s_ * 0.22 * w, -1.18 * hh), (s_ * 0.3 * w, -1.45 * hh),
                              (s_ * 0.1 * w, -1.08 * hh), (s_ * 0.2 * w, -1.1 * hh)], "#fff27a", "#8a6a10", 1.3))
    if el == "ombre":
        for k in range(stage + 1):
            x0 = (-0.4 + k * 0.8 / max(1, stage)) * w
            back.append(polyline([(x0, -0.2 * hh), (x0 - 6, -0.6 * hh - 4 * stage), (x0 + 2, -0.95 * hh - 6 * stage)], "#2a1e44", 3 + stage, extra=' opacity="0.75"'))
    if el == "lumiere" and stage >= 2:
        back.append(ellipse((0, -1.18 * hh), 0.3 * w, 0.07 * w, "none", "#ffd24a", 2.4))
    if el == "vent":
        for k in range(stage):
            back.append(f'<path d="M{f(-0.7*w)} {f(-(0.3+0.22*k)*hh)} q{f(0.25*w)} {f(-0.12*hh)} {f(0.5*w)} 0 t{f(0.5*w)} 0" fill="none" stroke="#ffffff" stroke-width="2" stroke-linecap="round" opacity="0.8"/>')
    body += back
    # body with gradient fill
    body.append(f'<path d="{smooth_d(pts, True, ten)}" fill="url(#{gid})" stroke="{outline}" stroke-width="{f(1.6 + 0.3 * stage)}" stroke-linejoin="round"/>')
    # inner details
    if el == "terre":
        for k, (dx, dy, r_) in enumerate([(-0.22, -0.72, 0.16), (0.12, -0.84, 0.13), (0.3, -0.5, 0.1), (-0.32, -0.36, 0.09)][: 1 + stage]):
            body.append(blob([(dx * w + r_ * w * math.cos(a), dy * hh + r_ * w * 0.8 * math.sin(a)) for a in [0, 1.3, 2.5, 3.7, 5.0]],
                             "#7a6a5c", shade("#7a6a5c", -0.5), 1.2, tension=0.1))
    if el == "poison":
        for k in range(2 + stage):
            r_ = rng("bubble", stage, k)
            body.append(circle((r_.uniform(-0.3, 0.3) * w, r_.uniform(-0.75, -0.2) * hh), r_.uniform(1.5, 2.5 + stage), "#d8a8ff", "#6a3a90", 1.0, extra=' opacity="0.8"'))
    if el == "glace":
        body.append(polyline([(-0.34 * w, -0.8 * hh), (-0.1 * w, -0.5 * hh), (0.36 * w, -0.82 * hh)], "#ffffff", 1.2, extra=' opacity="0.7"'))
    if el == "ombre":
        for k in range(stage * 3):
            r_ = rng("star", stage, k)
            body.append(circle((r_.uniform(-0.35, 0.35) * w, r_.uniform(-0.8, -0.2) * hh), 0.9, "#f2d8ff", None, extra=' opacity="0.85"'))
    if el == "foudre":
        body.append(polyline([(-0.3 * w, -0.5 * hh), (-0.1 * w, -0.62 * hh), (0.0, -0.42 * hh), (0.18 * w, -0.56 * hh)], "#fff9c8", 1.6, extra=' opacity="0.9"'))
    # gloss
    body.append(ellipse((-0.2 * w, -0.72 * hh), 0.14 * w, 0.08 * hh + 1, "#ffffff", None, rot=-28, extra=' opacity="0.75"'))
    body.append(circle((-0.05 * w, -0.84 * hh), 0.03 * w + 0.6, "#ffffff", None, extra=' opacity="0.8"'))
    # face (looking right)
    ey = -0.48 * hh
    er = 0.085 * size + 0.8
    if pose.melt < 0.6:
        for ex in (0.08 * w, 0.3 * w):
            if pose.eyes in ("blink", "happy"):
                d = f"M{f(ex-er)} {f(ey)} q{f(er)} {f(-er*1.1 if pose.eyes=='happy' else er*0.4)} {f(2*er)} 0"
                body.append(f'<path d="{d}" fill="none" stroke="{outline}" stroke-width="{f(1.4+0.25*stage)}" stroke-linecap="round"/>')
            elif pose.eyes == "hurt":
                body.append(polyline([(ex - er, ey - er), (ex + er * 0.6, ey), (ex - er, ey + er)], outline, 1.5 + 0.2 * stage))
            elif pose.eyes == "dead":
                body.append(line((ex - er, ey - er), (ex + er, ey + er), outline, 1.4) + line((ex - er, ey + er), (ex + er, ey - er), outline, 1.4))
            else:
                body.append(ellipse((ex, ey), er * 0.9, er * 1.2, "#ffffff", outline, 1.1))
                body.append(ellipse((ex + er * 0.25, ey + er * 0.15), er * 0.6, er * 0.82, "#2a1f3a", None))
                body.append(circle((ex + er * 0.42, ey - er * 0.25), er * 0.28, "#ffffff", None))
                if pose.eyes == "angry":
                    body.append(line((ex - er * 1.1, ey - er * 1.6), (ex + er * 0.9, ey - er * 1.0), outline, 1.6 + 0.2 * stage))
        # mouth
        mx, my = 0.2 * w, -0.24 * hh
        if pose.eyes == "angry":
            body.append(f'<path d="M{f(mx-er*0.7)} {f(my)} q{f(er*0.7)} {f(-er*0.6)} {f(er*1.4)} 0" fill="none" stroke="{outline}" stroke-width="1.4" stroke-linecap="round"/>')
        elif pose.eyes in ("hurt", "dead"):
            body.append(ellipse((mx, my), er * 0.45, er * 0.35, shade(base, -0.6), None))
        else:
            body.append(f'<path d="M{f(mx-er*0.6)} {f(my)} q{f(er*0.6)} {f(er*0.7)} {f(er*1.2)} 0" fill="{shade(base,-0.45)}" stroke="{outline}" stroke-width="1.2"/>')
            if stage >= 1:
                body.append(ellipse((-0.02 * w, -0.3 * hh), er * 0.7, er * 0.35, "#ff7a9a", None, extra=' opacity="0.45"'))  # blush
    # crown for the third stage
    if stage == 3 and pose.melt < 0.3:
        cw = 0.38 * w
        crown = [(-cw / 2, -0.98 * hh), (-cw / 2 - 2, -1.18 * hh), (-cw / 4, -1.06 * hh), (0, -1.26 * hh), (cw / 4, -1.06 * hh), (cw / 2 + 2, -1.18 * hh), (cw / 2, -0.98 * hh)]
        body.append(poly(crown, "#ffd24a", "#8a5a10", 1.5) + circle((0, -1.08 * hh), 2.6, feat if el != "lumiere" else "#ff5a8a", "#8a5a10", 1.0))
    if pose.flash > 0:
        body.append(f'<path d="{smooth_d(pts, True, ten)}" fill="#ffffff" opacity="{f(pose.flash)}"/>')
    if pose.glow > 0:
        body.insert(0, ellipse((0, -0.5 * hh), w * (0.8 + 0.4 * pose.glow), hh * (0.9 + 0.4 * pose.glow), light, None, extra=f' opacity="{f(0.35 * pose.glow)}"'))
    gbody = group("".join(body), cx, gy - pose.y, pose.lean, rc=(0, 0))
    out.append(gbody if pose.alpha >= 1 else group(gbody, opacity=pose.alpha))
    # sparkles (transform / death)
    if pose.sparkle > 0:
        r_ = rng("sp", el, stage, int(pose.sparkle * 100))
        for k in range(6 + 2 * stage):
            a = r_.uniform(0, 2 * math.pi)
            d = (0.4 + pose.sparkle * 0.9) * size
            px, py = cx + math.cos(a) * d * 0.9, gy - pose.y - 0.5 * hh + math.sin(a) * d * 0.6
            s = 1.5 + r_.uniform(0, 2.2) * (1 - pose.sparkle * 0.5)
            out.append(poly([(px, py - 2 * s), (px + 0.6 * s, py - 0.6 * s), (px + 2 * s, py), (px + 0.6 * s, py + 0.6 * s), (px, py + 2 * s),
                             (px - 0.6 * s, py + 0.6 * s), (px - 2 * s, py), (px - 0.6 * s, py - 0.6 * s)], light if k % 2 else "#ffffff", None))
    if pose.fx:
        out.append(attack_fx(el, stage, pose.fx_t, cx + 0.5 * w, gy - pose.y - 0.45 * hh, size, W, H, gy))
    return "".join(out)


def attack_fx(el, stage, t, x, y, size, W, H, gy):
    """Element attack projected in front of the slime (t: 0..1 across the attack frames)."""
    label, base, light, feat, c = ELEMENTS[el]
    reach = (W - x - 4) * min(1, t * 1.6)
    a = max(0.0, 1 - max(0, t - 0.7) / 0.3)
    s = ""
    if reach < 2:
        return ""
    if el == "feu":
        s += blob([(x, y - 3), (x + reach * 0.5, y - 6 - stage * 2), (x + reach, y - 2), (x + reach * 0.95, y + 5), (x + reach * 0.5, y + 6 + stage * 2), (x, y + 3)], "#ff8a2a", None, tension=0.4)
        s += blob([(x, y - 1.5), (x + reach * 0.6, y - 3), (x + reach * 0.8, y), (x + reach * 0.6, y + 3), (x, y + 1.5)], "#ffe27a", None, tension=0.4)
    elif el == "eau":
        s += polyline([(x, y), (x + reach * 0.5, y - 2), (x + reach, y + 1)], "#3f9be8", 4 + stage * 1.5) + polyline([(x, y), (x + reach * 0.5, y - 2), (x + reach, y + 1)], "#c8f2ff", 1.6 + stage * 0.6)
        for k in range(4):
            s += circle((x + reach - k * 4, y + (k % 2 - 0.5) * 6), 1.6 + stage * 0.4, "#a8e2ff", "#3f7fc8", 0.8)
    elif el == "terre":
        for k in range(2 + stage):
            px = x + reach * (k + 1) / (2 + stage)
            hgt = (8 + stage * 6) * min(1, t * 2) * (0.7 + 0.3 * (k % 2))
            s += poly([(px - 4 - stage, gy), (px, gy - hgt), (px + 4 + stage, gy)], "#8a7a6a", "#4a3a2c", 1.3)
    elif el == "vent":
        for k in range(2):
            r = 4 + stage * 2 + k * 3
            s += f'<path d="M{f(x+reach*0.6)} {f(y)} a{f(r)} {f(r)} 0 1 1 {f(r*0.8)} {f(r*0.6)}" fill="none" stroke="#e2fff2" stroke-width="2" opacity="0.9"/>'
        s += polyline([(x, y - 3), (x + reach, y - 5)], "#ffffff", 1.6, extra=' opacity="0.8"') + polyline([(x, y + 3), (x + reach * 0.8, y + 5)], "#c8fff0", 1.6, extra=' opacity="0.8"')
    elif el == "foudre":
        pts_ = [(x, y)]
        r_ = rng("bolt", stage, int(t * 10))
        n = 5
        for k in range(1, n + 1):
            pts_.append((x + reach * k / n, y + r_.uniform(-6, 6)))
        s += polyline(pts_, "#6a5af0", 4 + stage) + polyline(pts_, "#fff9c8", 1.6 + stage * 0.4)
    elif el == "glace":
        for k in range(2 + stage):
            px = x + reach * (k + 1) / (3 + stage)
            s += poly([(px - 5, y - 2 + k % 2 * 4), (px + 6, y + k % 2 * 4), (px - 5, y + 2 + k % 2 * 4)], "#e8fbff", "#5aa8d0", 1.1)
    elif el == "poison":
        for k in range(3 + stage):
            px = x + reach * (k + 1) / (3 + stage)
            s += circle((px, y + math.sin(k * 1.7) * 4), 2 + stage * 0.8, "#b0f070", "#4a7a20", 1.0, extra=' opacity="0.9"')
    elif el == "lumiere":
        s += polyline([(x, y), (x + reach, y)], "#ffd24a", 6 + stage * 2, extra=' opacity="0.6"') + polyline([(x, y), (x + reach, y)], "#ffffff", 2 + stage)
    elif el == "ombre":
        s += f'<path d="M{f(x)} {f(y)} q{f(reach*0.3)} {f(-10-stage*3)} {f(reach*0.6)} 0 t{f(reach*0.4)} {f(-4)}" fill="none" stroke="#2a1e44" stroke-width="{f(4+stage*1.4)}" stroke-linecap="round"/>' + \
            circle((x + reach, y - 4), 2 + stage, "#d04aa0", None)
    elif el == "nature":
        s += f'<path d="M{f(x)} {f(y)} q{f(reach*0.3)} {f(-12-stage*3)} {f(reach*0.6)} -2 t{f(reach*0.4)} 4" fill="none" stroke="#2e6a22" stroke-width="{f(3+stage)}" stroke-linecap="round"/>'
        s += blob([(x + reach, y + 2), (x + reach - 6, y - 4), (x + reach + 4, y - 6)], "#6cc04a", "#2e6a22", 1.0)
    return group(s, opacity=a) if a < 1 else s


def gradient(gid, el):
    label, base, light, feat, c = ELEMENTS[el]
    return (f'<radialGradient id="{gid}" cx="0.36" cy="0.3" r="0.8"><stop offset="0" stop-color="{light}"/>'
            f'<stop offset="0.55" stop-color="{base}"/><stop offset="1" stop-color="{shade(base, -0.28)}"/></radialGradient>')


def clips(el, stage, cell, gid):
    D = lambda **kw: draw_slime(el, stage, SlimePose(**kw), cell, gid)
    out = []
    out.append(("idle", [D(sx=1 - 0.04 * math.sin(2 * math.pi * i / 6), sy=1 + 0.05 * math.sin(2 * math.pi * i / 6), eyes="blink" if i == 4 else "open") for i in range(6)], 7, True))
    hop = [(1.18, 0.82, 0), (0.9, 1.14, 4), (0.94, 1.08, 12), (1.0, 1.0, 16), (0.98, 1.04, 13), (0.94, 1.08, 6), (1.16, 0.84, 0), (1.06, 0.94, 0)]
    out.append(("move", [D(sx=a, sy=b, y=c * (0.6 + 0.2 * stage), lean=4 if c else 0) for a, b, c in hop], 12, True))
    out.append(("jump", [D(sx=1.24, sy=0.76), D(sx=0.82, sy=1.22, y=10), D(sx=0.9, sy=1.12, y=22, eyes="happy")], 10, False))
    out.append(("fall", [D(sx=0.92, sy=1.1, y=20), D(sx=0.9, sy=1.12, y=18)], 6, True))
    out.append(("land", [D(sx=1.3, sy=0.72), D(sx=0.92, sy=1.08), D(sx=1.04, sy=0.97)], 12, False))
    att = [D(sx=1.16, sy=0.86, x=-3, lean=-6, eyes="angry"), D(sx=1.2, sy=0.8, x=-5, lean=-8, eyes="angry"),
           D(sx=0.86, sy=1.12, x=4, lean=8, eyes="angry", fx="a", fx_t=0.25), D(sx=0.92, sy=1.06, x=5, lean=6, eyes="angry", fx="a", fx_t=0.55),
           D(sx=0.96, sy=1.02, x=3, lean=3, eyes="angry", fx="a", fx_t=0.85), D(sx=1.02, sy=0.98, eyes="open", fx="a", fx_t=1.0)]
    out.append(("attack", att, 12, False))
    out.append(("hit", [D(sx=0.84, sy=1.12, x=-4, lean=-10, eyes="hurt", flash=0.7), D(sx=1.14, sy=0.88, x=-3, eyes="hurt"), D(sx=1.02, sy=0.98)], 12, False))
    out.append(("death", [D(eyes="hurt", flash=0.5), D(sx=1.1, sy=0.9, eyes="dead"), D(eyes="dead", melt=0.35), D(eyes="dead", melt=0.6),
                          D(eyes="dead", melt=0.85, sparkle=0.3), D(eyes="dead", melt=0.95, alpha=0.35, sparkle=0.8)], 9, False))
    out.append(("transform", [D(glow=0.2, eyes="happy"), D(glow=0.45, sparkle=0.1, eyes="happy"), D(glow=0.7, sparkle=0.3, sx=1.06, sy=1.06),
                              D(glow=1.0, sparkle=0.5, sx=1.12, sy=1.12, flash=0.6), D(glow=1.0, sparkle=0.7, sx=1.18, sy=1.18, flash=0.9),
                              D(glow=0.7, sparkle=0.85, sx=1.1, sy=1.1, flash=0.4, eyes="happy"), D(glow=0.4, sparkle=1.0, eyes="happy"),
                              D(glow=0.1, eyes="happy")], 10, False))
    return out
