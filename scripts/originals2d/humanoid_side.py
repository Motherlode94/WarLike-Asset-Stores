"""Side-view humanoid: a 2D skeleton, layered outfits and a library of animation poses.

The figure faces +x. Angles are in degrees: 0 points straight down, positive turns
toward the facing direction. Proportions come from the person's real height at
64 px = 1 m, so a child, an adult and a tall soldier keep their true scale.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

from core import (OUTLINE, blob, capsule, circle, ellipse, group, ik2, lerp, lerp2, line, poly, polar, polyline,
                  rect, shade, smooth_d, f, mix, PX_PER_METER)

CELL_W, CELL_H = 144, 144
GROUND = 138
ROOT_X = 72

SKIN = {  # light → deep
    "s1": "#f6dcc8", "s2": "#efc6a4", "s3": "#dca57e", "s4": "#c68a5e",
    "s5": "#a86c44", "s6": "#8a5434", "s7": "#6b3e25", "s8": "#4e2c1b",
}
HAIR = {"black": "#1f1a1c", "darkbrown": "#3b2618", "brown": "#6a4126", "auburn": "#8e3b1e", "blond": "#d9b45e",
        "platinum": "#e9e0c4", "gray": "#a7a4a3", "white": "#e8e6e2", "red": "#b4421f", "blue": "#3d5fb8"}


@dataclass
class Person:
    name: str
    height_m: float = 1.75
    build: str = "average"          # slim | average | heavy | muscular
    body: str = "m"                 # m | f (silhouette only: chest, hips)
    age: str = "adult"              # child | teen | adult | elder
    skin: str = "s3"
    hair: str = "short"             # see draw_hair
    hair_color: str = "darkbrown"
    beard: str | None = None        # stubble | full | moustache | goatee
    top: dict = field(default_factory=lambda: {"color": "#4a7fb5", "sleeves": "short"})
    bottom: dict = field(default_factory=lambda: {"color": "#34405a", "type": "pants"})
    shoes: str = "#2b2522"
    boots: bool = False
    gloves: str | None = None
    coat: dict | None = None        # {color, length: 0..1 (fraction of the leg), open: bool}
    vest: dict | None = None        # {color, stripes: color|None, pockets: bool}
    apron: str | None = None
    belt: str | None = None
    headwear: dict | None = None    # {type, color, ...}
    accessories: tuple = ()
    held: str | None = None         # tool in the near hand
    attack: str = "punch"           # punch | swing | thrust | shoot | throw
    glasses: str | None = None
    extra_clips: tuple = ()         # swim, fly, aim, reload
    eye: str = "#2a2230"
    weapon: str | None = None       # military_gear.WEAPONS key
    gear: dict = field(default_factory=dict)  # helmet / plate / pouches / kneepads / armband / radio

    @property
    def H(self):
        return self.height_m * PX_PER_METER

    @property
    def bf(self):
        return {"slim": 0.84, "average": 1.0, "heavy": 1.32, "muscular": 1.18}[self.build]


@dataclass
class Pose:
    lean: float = 3.0
    head: float = 0.0
    far_sh: float = -6.0
    far_el: float = 12.0
    near_sh: float = 6.0
    near_el: float = 12.0
    far_hip: float = -2.0
    far_knee: float = 4.0
    near_hip: float = 2.0
    near_knee: float = 4.0
    far_foot: float | None = None
    near_foot: float | None = None
    air: float = 0.0                 # height above ground (jump)
    dx: float = 0.0
    dy: float = 0.0
    rot: float = 0.0                 # whole body rotation about the ground contact (death, swim)
    rot_dx: float = 0.0
    eyes: str = "open"               # open | shut | wide
    face: str = "neutral"            # neutral | happy | angry | sad | surprised | afraid | pain | focus | effort | talk_open | talk_closed | dead
    near_target: tuple | None = None # IK target for the near hand (cell coords relative to hip)
    far_target: tuple | None = None
    item_angle: float | None = None  # orientation of the held item (deg, 0 = down)
    carry: bool = False
    grounded: bool = True
    tool_glow: float = 0.0
    show_item: bool = True
    wmode: str = "low"               # low | aim | port | reload | down | none
    recoil: float = 0.0
    flash: int = 0
    mag: float = 0.0                 # reload progress 0..1
    near_local: tuple | None = None  # hand target relative to the hip: (px forward, px up)
    far_local: tuple | None = None
    drop: float = 0.0                # weapon falling out of the hands (death) 0..1
    deploy: float = 0.0              # crew weapon unfolded on the ground (tripod, bipod) 0..1
    elbow_down: bool = False         # IK: choose the lower elbow (STYLE["elbow_down"] turns it on for a whole collection)


STYLE = {"head": 1.0, "outline": None, "mature": False}  # a universe can set proportions, line colour, finish
SOCKETS: list = []  # light / tool socket of every drawn frame (filled by draw(), read by the collection builder)


def limb(a, b, w0, w1, fill, light=None, ow=1.3, line_col=OUTLINE, folds=0, fold_col=None):
    """Tapered limb with rounded joints (mature finish): outline pass, fill pass, cylindrical light, cloth folds."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L, dx / L
    shape = lambda e: [(a[0] + nx * (w0 / 2 + e), a[1] + ny * (w0 / 2 + e)), (b[0] + nx * (w1 / 2 + e), b[1] + ny * (w1 / 2 + e)),
                       (b[0] - nx * (w1 / 2 + e), b[1] - ny * (w1 / 2 + e)), (a[0] - nx * (w0 / 2 + e), a[1] - ny * (w0 / 2 + e))]
    s = poly(shape(ow), line_col, None) + circle(a, w0 / 2 + ow, line_col, None) + circle(b, w1 / 2 + ow, line_col, None)
    s += poly(shape(0), fill, None) + circle(a, w0 / 2, fill, None) + circle(b, w1 / 2, fill, None)
    if light:
        side = -1 if ny > 0 else 1
        o0, o1 = w0 * 0.2 * side, w1 * 0.2 * side
        s += line((a[0] + nx * o0, a[1] + ny * o0), (b[0] + nx * o1, b[1] + ny * o1), light, max(1.0, min(w0, w1) * 0.32), extra=' opacity="0.8"')
    if folds and fold_col:
        for k in range(folds):  # short curved creases across the limb near its end (knee / elbow)
            t = 0.62 + 0.12 * k
            cx_, cy_ = a[0] + dx * t, a[1] + dy * t
            w = (w0 + (w1 - w0) * t) * 0.42
            s += f'<path d="M{f(cx_ - nx * w)} {f(cy_ - ny * w)} Q{f(cx_ + dx / L * 2.2)} {f(cy_ + dy / L * 2.2)} {f(cx_ + nx * w)} {f(cy_ + ny * w)}" fill="none" stroke="{fold_col}" stroke-width="0.8" opacity="0.7"/>'
    return s


def dims(p: Person):
    H = p.H
    child = p.age == "child"
    teen = p.age == "teen"
    hh = H * (0.215 if child else 0.18 if teen else 0.168) * STYLE["head"]
    torso = H * (0.28 if child else 0.30)
    thigh = H * (0.23 if child else 0.245)
    shin = H * (0.22 if child else 0.235)
    ankle = H * 0.035
    ua = H * (0.16 if child else 0.17)
    fa = H * (0.15 if child else 0.15)
    b = p.bf
    return dict(H=H, hh=hh, torso=torso, thigh=thigh, shin=shin, ankle=ankle, ua=ua, fa=fa,
                neck=H * 0.028, depth=H * 0.185 * b * (0.95 if child else 1), thigh_w=H * 0.098 * b,
                shin_w=H * 0.077 * b, ua_w=H * 0.068 * b, fa_w=H * 0.06 * b, hand=H * 0.037 * (1.05 if b > 1.1 else 1),
                foot=H * 0.145, foot_h=H * 0.052)


def leg_points(hip, thigh_a, knee_bend, d, foot_angle=None):
    knee = polar(hip, d["thigh"], thigh_a)
    shin_a = thigh_a - knee_bend
    ankle = polar(knee, d["shin"], shin_a)
    fa = 90 if foot_angle is None else foot_angle
    # foot stays roughly flat; follow the shin a little when it swings far back
    return knee, ankle, shin_a, fa


def solve_root(p: Person, pose: Pose, d):
    """Hip position so the lowest foot touches the ground (or floats `air` px above it)."""
    hip0 = (0.0, 0.0)
    lows = []
    for th, kn, ff in ((pose.far_hip, pose.far_knee, pose.far_foot), (pose.near_hip, pose.near_knee, pose.near_foot)):
        k, a, sa, fa = leg_points(hip0, th, kn, d, ff)
        lows.append(a[1] + d["ankle"])
    low = max(lows)
    return (ROOT_X + pose.dx, GROUND - low - pose.air + pose.dy)


# --------------------------------------------------------------------------- parts


def to_world(origin, angle_deg, u, v):
    """Local (u forward, v up) in a frame rotated by `angle_deg` (lean) → world."""
    a = math.radians(angle_deg)
    # up vector leans forward with positive angle
    ux, uy = math.cos(a), math.sin(a)          # forward axis
    vx, vy = math.sin(a), -math.cos(a)         # up axis
    return (origin[0] + u * ux + v * vx, origin[1] + u * uy + v * vy)


def torso_shape(p: Person, d, hip, lean, cloth):
    T, D = d["torso"], d["depth"]
    fem = p.body == "f"
    belly = 0.1 * D if p.build == "heavy" else 0.0
    chest = 0.08 * D if fem and p.age not in ("child",) else (0.05 * D if p.build == "muscular" else 0)
    hipw = 1.06 if fem else 1.0
    local = [(-0.48 * D * hipw, 0.02 * T), (-0.47 * D, 0.42 * T), (-0.52 * D, 0.78 * T), (-0.32 * D, 1.02 * T),
             (0.05 * D, 1.08 * T), (0.36 * D, 0.98 * T), (0.5 * D + chest, 0.76 * T), (0.44 * D + belly, 0.48 * T),
             (0.46 * D * hipw + belly * 0.5, 0.14 * T), (0.3 * D, -0.06 * T), (-0.2 * D, -0.08 * T)]
    return [to_world(hip, lean, u, v) for u, v in local]


def shoe(ankle, angle, d, color, boots=False, outline=OUTLINE):
    L, h = d["foot"], d["foot_h"] * (1.25 if boots else 1)
    a = math.radians(angle - 90)
    ca, sa = math.cos(a), math.sin(a)
    def w(u, v):  # u along the foot (forward), v up
        return (ankle[0] + u * ca + v * sa, ankle[1] + u * sa - v * ca + d["ankle"] * 0.6)
    pts_ = [w(-0.28 * L, h * 0.9), w(-0.3 * L, -0.0), w(0.72 * L, -0.0), w(0.78 * L, h * 0.45), w(0.45 * L, h * 0.85),
            w(0.1 * L, h * (1.6 if boots else 1.0))]
    s = blob(pts_, color, outline, 1.4, tension=0.25)
    sole = [w(-0.3 * L, 0), w(0.76 * L, 0)]
    s += line(sole[0], sole[1], shade(color, -0.45), 1.6)
    return s


def hand(c, r, color):
    return circle(c, r, color, OUTLINE, 1.4) + circle((c[0] - r * 0.25, c[1] - r * 0.3), r * 0.45, shade(color, 0.18), None)


# --------------------------------------------------------------------------- head


def draw_head(p: Person, d, center, tilt, eyes="open", expr="neutral"):
    hh = d["hh"]
    skin = SKIN[p.skin]
    hair = HAIR.get(p.hair_color, p.hair_color)
    out = []
    back, front = [], []
    hw = p.headwear or {}
    covered = hw.get("type") in ("helmet_space", "hood", "hijab", "balaclava", "gasmask", "mil_balaclava", "mil_pilot")

    # hair behind the head (long styles)
    if not covered:
        if p.hair in ("long", "long_straight"):
            back.append(blob([(-0.44 * hh, -0.25 * hh), (-0.52 * hh, 0.35 * hh), (-0.42 * hh, 0.9 * hh),
                              (-0.05 * hh, 0.95 * hh), (0.05 * hh, 0.4 * hh), (0.0, -0.4 * hh)], hair, OUTLINE, 1.4))
        elif p.hair == "ponytail":
            back.append(blob([(-0.42 * hh, -0.2 * hh), (-0.78 * hh, 0.1 * hh), (-0.86 * hh, 0.62 * hh),
                              (-0.66 * hh, 0.72 * hh), (-0.6 * hh, 0.25 * hh), (-0.36 * hh, 0.05 * hh)], hair, OUTLINE, 1.4))
        elif p.hair == "braids":
            for k in range(3):
                x = -0.3 * hh - k * 0.07 * hh
                back.append(polyline([(x, 0.0), (x - 0.06 * hh, 0.5 * hh), (x - 0.04 * hh, 0.95 * hh)], OUTLINE, 0.16 * hh + 2.6))
                back.append(polyline([(x, 0.0), (x - 0.06 * hh, 0.5 * hh), (x - 0.04 * hh, 0.95 * hh)], hair, 0.16 * hh))
        elif p.hair == "bun":
            back.append(circle((-0.42 * hh, -0.42 * hh), 0.2 * hh, hair, OUTLINE, 1.4))

    # neck is drawn by the body; skull + face
    face = [(-0.42 * hh, -0.05 * hh), (-0.38 * hh, -0.4 * hh), (-0.05 * hh, -0.58 * hh), (0.3 * hh, -0.46 * hh),
            (0.44 * hh, -0.15 * hh), (0.5 * hh, 0.02 * hh), (0.44 * hh, 0.12 * hh), (0.42 * hh, 0.3 * hh),
            (0.3 * hh, 0.44 * hh), (0.05 * hh, 0.46 * hh), (-0.22 * hh, 0.32 * hh), (-0.38 * hh, 0.2 * hh)]
    if p.age == "child":
        face = [(x * 1.02, y * 0.98) for x, y in face]
    front.append(blob(face, skin, OUTLINE, 1.5, tension=0.55))
    front.append(blob([(0.1 * hh, 0.28 * hh), (0.36 * hh, 0.26 * hh), (0.3 * hh, 0.42 * hh), (0.08 * hh, 0.42 * hh)],
                      shade(skin, -0.12), None, tension=0.6))  # jaw shadow
    # nose
    front.append(poly([(0.44 * hh, -0.06 * hh), (0.56 * hh, 0.1 * hh), (0.43 * hh, 0.13 * hh)], skin, OUTLINE, 1.2))
    # ear
    front.append(ellipse((-0.08 * hh, 0.02 * hh), 0.08 * hh, 0.12 * hh, shade(skin, -0.06), OUTLINE, 1.1))
    # ---- face: eyes, lids, brows and mouth together make the expression
    ex, ey = 0.24 * hh, -0.06 * hh
    er = max(1.3, 0.07 * hh)
    FACE = {  # brow (back dy, front dy, lift) in eye radii · lid 0..1 · eye scale · mouth kind
        "neutral": (0.0, 0.0, 1.0, 0.0, "line"), "happy": (-0.2, -0.3, 1.0, 0.12, "smile"),
        "angry": (-0.5, 0.65, 1.0, 0.3, "frown"), "sad": (0.45, -0.35, 1.0, 0.45, "sad"),
        "surprised": (-0.7, -0.8, 1.2, 0.0, "o"), "afraid": (-0.4, -0.75, 1.2, 0.0, "fear"),
        "pain": (-0.1, 0.6, 1.0, 1.0, "grit"), "focus": (0.0, 0.35, 1.0, 0.35, "line"),
        "effort": (-0.1, 0.45, 1.0, 0.5, "grit"), "talk_open": (-0.1, -0.15, 1.0, 0.0, "talk"),
        "talk_closed": (0.0, 0.0, 1.0, 0.0, "line"), "dead": (0.2, 0.2, 1.0, 1.0, "slack"),
    }
    face = expr if expr in FACE else "neutral"
    bdy0, bdy1, escale, lid, mouth = FACE[face]
    if eyes == "wide":
        escale, lid = max(escale, 1.2), 0.0
    if eyes == "shut":
        lid = 1.0
    ink = shade(skin, -0.55)
    if lid >= 0.95:
        if face in ("pain", "effort"):  # squeezed: a chevron
            front.append(polyline([(ex - er, ey - er * 0.5), (ex + er * 0.5, ey + 0.2), (ex - er, ey + er * 0.7)], OUTLINE, 1.4))
        else:
            front.append(f'<path d="M{f(ex-er)} {f(ey)} q{f(er)} {f(er*0.7)} {f(2*er)} 0" fill="none" stroke="{OUTLINE}" stroke-width="1.4" stroke-linecap="round"/>')
    else:
        ry = er * 1.15 * escale
        front.append(ellipse((ex, ey), er * 0.95 * escale, ry, "#ffffff", None))
        look = 0.3 if face not in ("sad",) else 0.15
        front.append(circle((ex + er * look, ey + er * (0.1 if face != "sad" else 0.35)), er * 0.72 * (0.85 if face in ("surprised", "afraid") else 1), p.eye, None))
        front.append(circle((ex + er * 0.55, ey - er * 0.3), er * 0.25, "#ffffff", None))
        if lid > 0:  # upper eyelid in skin colour
            front.append(rect(ex - er * 1.1 * escale, ey - ry - 0.5, er * 2.2 * escale, ry * 2 * lid + 0.5, skin, None))
            front.append(line((ex - er * 1.05, ey - ry + ry * 2 * lid), (ex + er * 1.05, ey - ry + ry * 2 * lid - (er * 0.25 if face == "angry" else 0)), OUTLINE, 1.1))
    brow = HAIR.get(p.hair_color, p.hair_color) if p.hair not in ("bald",) else shade(skin, -0.35)
    front.append(line((ex - er * 1.3, ey - er * (1.9 - bdy0)), (ex + er * 1.2, ey - er * (2.1 - bdy1)), shade(brow, -0.1), max(1.2, 0.05 * hh)))
    # mouth (profile, facing +x)
    mx0, mx1, my = 0.29 * hh, 0.41 * hh, 0.26 * hh
    if mouth == "smile":
        front.append(f'<path d="M{f(mx0)} {f(my-0.01*hh)} Q{f(0.37*hh)} {f(my+0.06*hh)} {f(mx1+0.02*hh)} {f(my-0.04*hh)}" fill="none" stroke="{ink}" stroke-width="1.4" stroke-linecap="round"/>')
        front.append(ellipse((0.18 * hh, 0.14 * hh), 0.07 * hh, 0.04 * hh, "#ff7a7a", None, extra=' opacity="0.35"'))
    elif mouth == "frown":
        front.append(f'<path d="M{f(mx0)} {f(my+0.02*hh)} Q{f(0.36*hh)} {f(my-0.03*hh)} {f(mx1)} {f(my+0.02*hh)}" fill="none" stroke="{ink}" stroke-width="1.5" stroke-linecap="round"/>')
    elif mouth == "sad":
        front.append(f'<path d="M{f(mx0+0.01*hh)} {f(my+0.03*hh)} Q{f(0.36*hh)} {f(my-0.015*hh)} {f(mx1)} {f(my+0.04*hh)}" fill="none" stroke="{ink}" stroke-width="1.3" stroke-linecap="round"/>')
    elif mouth in ("o", "fear", "talk"):
        rx, ry_ = (0.045, 0.06) if mouth == "o" else (0.06, 0.035) if mouth == "fear" else (0.04, 0.03)
        front.append(ellipse((0.37 * hh, my + 0.01 * hh), rx * hh + 0.4, ry_ * hh + 0.4, "#5a2a2a", OUTLINE, 1.0))
    elif mouth == "grit":
        front.append(rect(mx0, my - 0.03 * hh, mx1 - mx0, 0.07 * hh, "#f6f2ea", OUTLINE, 1.0, r=0.6))
        front.append(line((mx0, my + 0.005 * hh), (mx1, my + 0.005 * hh), OUTLINE, 0.7))
    elif mouth == "slack":
        front.append(ellipse((0.37 * hh, my + 0.02 * hh), 0.04 * hh, 0.025 * hh + 0.3, "#5a2a2a", None))
    else:
        front.append(line((mx0, my), (mx1, my - 0.01 * hh), ink, 1.2))
    if p.age == "elder":
        front.append(polyline([(0.12 * hh, 0.12 * hh), (0.2 * hh, 0.2 * hh)], shade(skin, -0.25), 0.9))
        front.append(polyline([(ex + er * 1.4, ey + er * 0.4), (ex + er * 2.2, ey + er * 1.1)], shade(skin, -0.25), 0.8))
    if p.age in ("adult", "teen") and p.body == "f":
        front.append(line((ex + er * 0.6, ey - er * 1.2), (ex + er * 1.5, ey - er * 1.5), OUTLINE, 1.1))  # lashes
    # beard
    if p.beard and not covered:
        bc = hair
        if p.beard == "full":
            front.append(blob([(-0.12 * hh, 0.05 * hh), (0.1 * hh, 0.12 * hh), (0.42 * hh, 0.18 * hh), (0.45 * hh, 0.35 * hh),
                               (0.3 * hh, 0.55 * hh), (0.02 * hh, 0.52 * hh), (-0.2 * hh, 0.3 * hh)], bc, OUTLINE, 1.3))
            front.append(line((0.3 * hh, 0.3 * hh), (0.4 * hh, 0.3 * hh), shade(bc, -0.4), 1.1))
        elif p.beard == "moustache":
            front.append(blob([(0.28 * hh, 0.18 * hh), (0.46 * hh, 0.16 * hh), (0.44 * hh, 0.24 * hh), (0.28 * hh, 0.25 * hh)], bc, OUTLINE, 1.0))
        elif p.beard == "goatee":
            front.append(blob([(0.26 * hh, 0.32 * hh), (0.42 * hh, 0.3 * hh), (0.36 * hh, 0.52 * hh), (0.24 * hh, 0.46 * hh)], bc, OUTLINE, 1.0))
        elif p.beard == "stubble":
            front.append(blob([(-0.1 * hh, 0.1 * hh), (0.42 * hh, 0.2 * hh), (0.38 * hh, 0.42 * hh), (0.05 * hh, 0.46 * hh), (-0.2 * hh, 0.3 * hh)],
                              shade(skin, -0.28), None, extra=' opacity="0.55"'))
    # glasses
    if p.glasses:
        front.append(rect(ex - er * 1.6, ey - er * 1.3, er * 3.3, er * 2.5, "#bfe3ff" if p.glasses == "goggles" else "none",
                          p.glasses if p.glasses.startswith("#") else OUTLINE, 1.3, r=er * 0.6,
                          extra=' fill-opacity="0.45"'))
        front.append(line((ex - er * 1.6, ey), (-0.05 * hh, ey - er * 0.3), OUTLINE, 1.1))
    # hair on top
    if not covered:
        front.append(draw_hair_top(p, hh, hair))
    if hw:
        front.append(draw_headwear(p, hh, hw))
    body = "".join(back) + "".join(front)
    return group(body, center[0], center[1], tilt, rc=(0, 0))


def draw_hair_top(p, hh, hair):
    s = p.hair
    hi = shade(hair, 0.22)
    if s == "bald":
        return ""
    if s == "buzz":
        return blob([(-0.42 * hh, -0.02 * hh), (-0.38 * hh, -0.42 * hh), (-0.02 * hh, -0.6 * hh), (0.3 * hh, -0.48 * hh),
                     (0.36 * hh, -0.36 * hh), (0.0, -0.4 * hh), (-0.24 * hh, -0.2 * hh)], hair, OUTLINE, 1.2)
    if s == "afro":
        b = blob([(-0.62 * hh, 0.0), (-0.66 * hh, -0.48 * hh), (-0.3 * hh, -0.86 * hh), (0.2 * hh, -0.84 * hh),
                  (0.5 * hh, -0.52 * hh), (0.42 * hh, -0.3 * hh), (0.12 * hh, -0.36 * hh), (-0.18 * hh, -0.12 * hh),
                  (-0.3 * hh, 0.18 * hh)], hair, OUTLINE, 1.4, tension=0.7)
        for k in range(6):
            b += circle((-0.45 * hh + k * 0.14 * hh, -0.62 * hh + (k % 2) * 0.1 * hh), 0.06 * hh, hi, None, extra=' opacity="0.5"')
        return b
    if s == "curly":
        b = ""
        for k, (x, y) in enumerate([(-0.4, -0.2), (-0.38, -0.46), (-0.18, -0.6), (0.06, -0.62), (0.28, -0.5), (-0.44, 0.08), (-0.28, -0.12)]):
            b += circle((x * hh, y * hh), 0.17 * hh, hair, OUTLINE, 1.2)
        for k, (x, y) in enumerate([(-0.38, -0.46), (-0.18, -0.6), (0.06, -0.62), (0.28, -0.5)]):
            b += circle((x * hh, y * hh), 0.165 * hh, hair, None)
        return b
    if s in ("long", "long_straight", "ponytail", "bun", "braids"):
        b = blob([(-0.46 * hh, 0.18 * hh), (-0.46 * hh, -0.38 * hh), (-0.1 * hh, -0.66 * hh), (0.3 * hh, -0.54 * hh),
                  (0.42 * hh, -0.3 * hh), (0.22 * hh, -0.36 * hh), (0.04 * hh, -0.26 * hh), (-0.2 * hh, -0.05 * hh),
                  (-0.26 * hh, 0.22 * hh)], hair, OUTLINE, 1.4)
        b += polyline([(-0.25 * hh, -0.5 * hh), (0.15 * hh, -0.52 * hh)], hi, 1.4, extra=' opacity="0.7"')
        return b
    if s == "mohawk":
        return blob([(-0.3 * hh, -0.4 * hh), (-0.2 * hh, -0.82 * hh), (0.05 * hh, -0.84 * hh), (0.2 * hh, -0.56 * hh)], hair, OUTLINE, 1.3)
    if s == "side_part":
        b = blob([(-0.44 * hh, 0.02 * hh), (-0.44 * hh, -0.44 * hh), (-0.08 * hh, -0.68 * hh), (0.34 * hh, -0.6 * hh),
                  (0.5 * hh, -0.36 * hh), (0.28 * hh, -0.4 * hh), (0.0, -0.36 * hh), (-0.22 * hh, -0.12 * hh)], hair, OUTLINE, 1.4)
        b += polyline([(-0.2 * hh, -0.56 * hh), (0.3 * hh, -0.5 * hh)], hi, 1.3, extra=' opacity="0.7"')
        return b
    # short (default)
    b = blob([(-0.44 * hh, 0.0), (-0.44 * hh, -0.42 * hh), (-0.08 * hh, -0.66 * hh), (0.3 * hh, -0.56 * hh),
              (0.42 * hh, -0.36 * hh), (0.18 * hh, -0.4 * hh), (-0.02 * hh, -0.32 * hh), (-0.22 * hh, -0.12 * hh)], hair, OUTLINE, 1.4)
    b += polyline([(-0.22 * hh, -0.52 * hh), (0.18 * hh, -0.52 * hh)], hi, 1.2, extra=' opacity="0.6"')
    return b


def draw_headwear(p, hh, hw):
    t, c = hw.get("type"), hw.get("color", "#555")
    dk, lt = shade(c, -0.3), shade(c, 0.25)
    if t == "cap":  # baseball / police / driver cap with visor
        s = blob([(-0.46 * hh, -0.2 * hh), (-0.4 * hh, -0.56 * hh), (0.02 * hh, -0.72 * hh), (0.36 * hh, -0.52 * hh), (0.36 * hh, -0.24 * hh)], c, OUTLINE, 1.4)
        s += poly([(0.26 * hh, -0.28 * hh), (0.74 * hh, -0.2 * hh), (0.72 * hh, -0.12 * hh), (0.24 * hh, -0.16 * hh)], dk, OUTLINE, 1.3)
        if hw.get("badge"):
            s += circle((0.22 * hh, -0.42 * hh), 0.07 * hh, hw["badge"], OUTLINE, 0.9)
        if hw.get("band"):
            s += line((-0.44 * hh, -0.26 * hh), (0.34 * hh, -0.26 * hh), hw["band"], 0.1 * hh)
        return s
    if t == "peaked":  # officer / police peaked cap
        s = poly([(-0.42 * hh, -0.24 * hh), (-0.5 * hh, -0.62 * hh), (0.42 * hh, -0.66 * hh), (0.36 * hh, -0.24 * hh)], c, OUTLINE, 1.4)
        s += rect(-0.44 * hh, -0.34 * hh, 0.8 * hh, 0.12 * hh, hw.get("band", dk), OUTLINE, 1.1)
        s += poly([(0.3 * hh, -0.24 * hh), (0.64 * hh, -0.16 * hh), (0.3 * hh, -0.14 * hh)], "#1e1e22", OUTLINE, 1.1)
        if hw.get("badge"):
            s += circle((0.2 * hh, -0.47 * hh), 0.08 * hh, hw["badge"], OUTLINE, 0.9)
        return s
    if t == "hardhat":
        s = blob([(-0.52 * hh, -0.22 * hh), (-0.44 * hh, -0.58 * hh), (0.02 * hh, -0.78 * hh), (0.42 * hh, -0.56 * hh), (0.5 * hh, -0.22 * hh)], c, OUTLINE, 1.5)
        s += poly([(-0.6 * hh, -0.24 * hh), (0.66 * hh, -0.24 * hh), (0.66 * hh, -0.16 * hh), (-0.6 * hh, -0.16 * hh)], dk, OUTLINE, 1.2)
        s += line((0.0, -0.76 * hh), (0.02 * hh, -0.26 * hh), lt, 0.1 * hh)
        return s
    if t == "straw":
        s = ellipse((0.02 * hh, -0.32 * hh), 0.86 * hh, 0.12 * hh, c, OUTLINE, 1.3)
        s += blob([(-0.38 * hh, -0.34 * hh), (-0.3 * hh, -0.74 * hh), (0.26 * hh, -0.76 * hh), (0.36 * hh, -0.34 * hh)], c, OUTLINE, 1.3)
        s += line((-0.36 * hh, -0.42 * hh), (0.35 * hh, -0.42 * hh), hw.get("band", "#8a3b2b"), 0.1 * hh)
        return s
    if t == "helmet_fire":
        s = blob([(-0.6 * hh, -0.1 * hh), (-0.5 * hh, -0.6 * hh), (0.0, -0.82 * hh), (0.46 * hh, -0.6 * hh), (0.48 * hh, -0.22 * hh)], c, OUTLINE, 1.5)
        s += poly([(-0.8 * hh, -0.02 * hh), (-0.56 * hh, -0.2 * hh), (-0.5 * hh, 0.06 * hh)], dk, OUTLINE, 1.2)
        s += poly([(0.44 * hh, -0.28 * hh), (0.66 * hh, -0.24 * hh), (0.46 * hh, -0.16 * hh)], dk, OUTLINE, 1.2)
        s += rect(-0.1 * hh, -0.66 * hh, 0.3 * hh, 0.22 * hh, hw.get("badge", "#e8c24a"), OUTLINE, 1.0, r=2)
        s += line((-0.5 * hh, -0.36 * hh), (0.42 * hh, -0.36 * hh), "#e9f27a", 0.08 * hh)
        return s
    if t == "beanie":
        s = blob([(-0.46 * hh, -0.18 * hh), (-0.42 * hh, -0.58 * hh), (0.0, -0.8 * hh), (0.36 * hh, -0.56 * hh), (0.4 * hh, -0.2 * hh)], c, OUTLINE, 1.4)
        s += rect(-0.48 * hh, -0.3 * hh, 0.9 * hh, 0.16 * hh, dk, OUTLINE, 1.1, r=2)
        return s
    if t == "chef":
        s = rect(-0.36 * hh, -0.6 * hh, 0.72 * hh, 0.36 * hh, c, OUTLINE, 1.3)
        s += blob([(-0.42 * hh, -0.6 * hh), (-0.5 * hh, -0.95 * hh), (-0.15 * hh, -1.12 * hh), (0.2 * hh, -1.1 * hh), (0.48 * hh, -0.9 * hh), (0.4 * hh, -0.6 * hh)], c, OUTLINE, 1.3)
        return s
    if t == "hood":
        s = blob([(-0.62 * hh, 0.5 * hh), (-0.66 * hh, -0.4 * hh), (-0.1 * hh, -0.8 * hh), (0.46 * hh, -0.6 * hh), (0.52 * hh, -0.2 * hh),
                  (0.3 * hh, -0.36 * hh), (-0.05 * hh, -0.3 * hh), (-0.2 * hh, 0.0), (-0.1 * hh, 0.5 * hh)], c, OUTLINE, 1.5)
        s += polyline([(0.42 * hh, -0.44 * hh), (0.18 * hh, -0.4 * hh), (-0.08 * hh, -0.18 * hh)], dk, 1.4)
        return s
    if t == "hijab":
        s = blob([(-0.58 * hh, 0.62 * hh), (-0.62 * hh, -0.34 * hh), (-0.12 * hh, -0.72 * hh), (0.4 * hh, -0.56 * hh), (0.5 * hh, -0.16 * hh),
                  (0.38 * hh, -0.3 * hh), (0.1 * hh, -0.36 * hh), (-0.04 * hh, 0.1 * hh), (0.26 * hh, 0.5 * hh), (0.1 * hh, 0.7 * hh)], c, OUTLINE, 1.5)
        s += polyline([(0.4 * hh, -0.32 * hh), (0.06 * hh, -0.34 * hh), (-0.06 * hh, 0.12 * hh), (0.24 * hh, 0.5 * hh)], dk, 1.2)
        return s
    if t == "helmet_space":
        s = circle((0.04 * hh, -0.02 * hh), 0.78 * hh, "#d8e2ea", OUTLINE, 1.6)
        s += blob([(0.1 * hh, -0.42 * hh), (0.6 * hh, -0.36 * hh), (0.68 * hh, 0.14 * hh), (0.3 * hh, 0.34 * hh), (0.06 * hh, 0.0)],
                  hw.get("visor", "#f0a63c"), OUTLINE, 1.3, extra=' fill-opacity="0.92"')
        s += polyline([(0.26 * hh, -0.26 * hh), (0.5 * hh, -0.2 * hh)], "#ffffff", 1.6, extra=' opacity="0.8"')
        s += rect(-0.62 * hh, -0.18 * hh, 0.22 * hh, 0.38 * hh, c, OUTLINE, 1.1, r=2)
        return s
    if t == "bandana":
        s = blob([(-0.44 * hh, -0.2 * hh), (-0.4 * hh, -0.54 * hh), (0.02 * hh, -0.66 * hh), (0.36 * hh, -0.5 * hh), (0.38 * hh, -0.3 * hh)], c, OUTLINE, 1.3)
        s += poly([(-0.42 * hh, -0.3 * hh), (-0.74 * hh, -0.16 * hh), (-0.64 * hh, -0.06 * hh), (-0.4 * hh, -0.2 * hh)], c, OUTLINE, 1.1)
        return s
    if t == "nurse_cap":
        return poly([(-0.3 * hh, -0.52 * hh), (0.2 * hh, -0.6 * hh), (0.24 * hh, -0.42 * hh), (-0.28 * hh, -0.38 * hh)], c, OUTLINE, 1.2) + \
            line((-0.05 * hh, -0.56 * hh), (-0.05 * hh, -0.44 * hh), "#3a8fd0", 1.6) + line((-0.11 * hh, -0.5 * hh), (0.01 * hh, -0.5 * hh), "#3a8fd0", 1.6)
    if t == "wide_hat":  # merchant / traveller
        s = ellipse((0.0, -0.34 * hh), 0.96 * hh, 0.15 * hh, c, OUTLINE, 1.4)
        s += blob([(-0.42 * hh, -0.38 * hh), (-0.34 * hh, -0.82 * hh), (0.3 * hh, -0.84 * hh), (0.4 * hh, -0.38 * hh)], c, OUTLINE, 1.4)
        s += line((-0.4 * hh, -0.46 * hh), (0.39 * hh, -0.46 * hh), hw.get("band", dk), 0.12 * hh)
        return s
    if t == "kerchief":
        s = blob([(-0.46 * hh, 0.05 * hh), (-0.44 * hh, -0.46 * hh), (0.0, -0.66 * hh), (0.34 * hh, -0.52 * hh), (0.36 * hh, -0.3 * hh), (-0.1 * hh, -0.28 * hh)], c, OUTLINE, 1.3)
        s += poly([(-0.44 * hh, -0.06 * hh), (-0.66 * hh, 0.18 * hh), (-0.38 * hh, 0.12 * hh)], c, OUTLINE, 1.1)
        return s
    if t and t.startswith("mil_"):
        import military_gear as mg
        return mg.headwear(t, hh, hw)
    if t == "headphones":
        return polyline([(-0.2 * hh, -0.02 * hh), (-0.24 * hh, -0.62 * hh), (0.1 * hh, -0.7 * hh)], OUTLINE, 3.2) + \
            ellipse((-0.08 * hh, 0.02 * hh), 0.13 * hh, 0.17 * hh, c, OUTLINE, 1.2)
    if t == "gasmask":
        s = blob([(-0.46 * hh, 0.3 * hh), (-0.46 * hh, -0.4 * hh), (0.0, -0.64 * hh), (0.4 * hh, -0.4 * hh), (0.5 * hh, 0.1 * hh), (0.3 * hh, 0.46 * hh)], c, OUTLINE, 1.5)
        s += circle((0.26 * hh, -0.1 * hh), 0.12 * hh, "#9fd0d8", OUTLINE, 1.2)
        s += ellipse((0.5 * hh, 0.26 * hh), 0.14 * hh, 0.18 * hh, dk, OUTLINE, 1.2, rot=-20)
        return s
    return ""


# --------------------------------------------------------------------------- held items


def draw_item(kind, at, angle, scale=1.0, glow=0.0):
    """Item held at the hand `at`; angle 0 = the item hangs down; local +y is 'along the handle'."""
    k = scale
    b = ""
    if kind == "hammer":
        b = rect(-1.6 * k, -4 * k, 3.2 * k, 24 * k, "#8b5a34", OUTLINE, 1.2, r=1.2) + rect(-6 * k, 18 * k, 12 * k, 7 * k, "#6f7781", OUTLINE, 1.3, r=1.2)
    elif kind == "wrench":
        b = rect(-1.8 * k, -4 * k, 3.6 * k, 22 * k, "#9aa3ad", OUTLINE, 1.2, r=1.4) + \
            f'<path d="M{f(-5*k)} {f(16*k)} L{f(5*k)} {f(16*k)} L{f(5*k)} {f(25*k)} L{f(2*k)} {f(25*k)} L{f(2*k)} {f(20*k)} L{f(-2*k)} {f(20*k)} L{f(-2*k)} {f(25*k)} L{f(-5*k)} {f(25*k)} Z" fill="#9aa3ad" stroke="{OUTLINE}" stroke-width="1.2" stroke-linejoin="round"/>'
    elif kind == "pitchfork":
        b = rect(-1.4 * k, -26 * k, 2.8 * k, 52 * k, "#a87b4a", OUTLINE, 1.1) + rect(-6 * k, 24 * k, 12 * k, 2.6 * k, "#7d858f", OUTLINE, 1.0)
        for x in (-5, 0, 5):
            b += rect((x - 0.9) * k, 25 * k, 1.8 * k, 10 * k, "#7d858f", OUTLINE, 0.9)
    elif kind == "clipboard":
        b = rect(-6 * k, -2 * k, 12 * k, 16 * k, "#b38953", OUTLINE, 1.2, r=1) + rect(-4.5 * k, 1 * k, 9 * k, 11 * k, "#f4f1e8", None) + \
            rect(-2.5 * k, -3.2 * k, 5 * k, 2.6 * k, "#8f949b", OUTLINE, 0.9)
    elif kind == "tablet":
        b = rect(-6 * k, -2 * k, 12 * k, 16 * k, "#2a2f3a", OUTLINE, 1.2, r=1.6) + rect(-4.5 * k, 0, 9 * k, 12 * k, "#5ec8f0", None)
    elif kind == "flask":
        b = rect(-1.8 * k, -2 * k, 3.6 * k, 6 * k, "#dfe9ee", OUTLINE, 1.0) + \
            blob([(-2 * k, 3 * k), (-6 * k, 12 * k), (6 * k, 12 * k), (2 * k, 3 * k)], "#dff3ff", OUTLINE, 1.1, tension=0.2) + \
            blob([(-4.6 * k, 9 * k), (-6 * k, 12 * k), (6 * k, 12 * k), (4.6 * k, 9 * k)], "#7be06a", None, tension=0.2)
    elif kind == "sword":
        b = rect(-1.6 * k, -4 * k, 3.2 * k, 8 * k, "#6a4a2c", OUTLINE, 1.0) + rect(-6 * k, 3 * k, 12 * k, 2.6 * k, "#c9a24a", OUTLINE, 1.0) + \
            poly([(-2 * k, 5.5 * k), (2 * k, 5.5 * k), (1.6 * k, 34 * k), (0, 38 * k), (-1.6 * k, 34 * k)], "#dfe6ee", OUTLINE, 1.1) + \
            line((0.2 * k, 7 * k), (0.2 * k, 33 * k), "#ffffff", 0.9)
    elif kind == "staff":
        b = rect(-1.5 * k, -30 * k, 3 * k, 60 * k, "#7a5634", OUTLINE, 1.1) + circle((0, -32 * k), 4.5 * k, "#8be3ff", OUTLINE, 1.2)
        if glow:
            b += circle((0, -32 * k), 9 * k * glow, "#8be3ff", None, extra=' opacity="0.35"')
    elif kind == "pipe":
        b = rect(-1.9 * k, -4 * k, 3.8 * k, 30 * k, "#7c8288", OUTLINE, 1.2, r=1.2) + rect(-2.6 * k, -4 * k, 5.2 * k, 4 * k, "#5b6066", OUTLINE, 1.0)
    elif kind == "axe":
        b = rect(-1.6 * k, -4 * k, 3.2 * k, 30 * k, "#8b5a34", OUTLINE, 1.2, r=1.2) + \
            blob([(1 * k, 18 * k), (9 * k, 15 * k), (11 * k, 22 * k), (9 * k, 29 * k), (1 * k, 26 * k)], "#c33d2e", OUTLINE, 1.2, tension=0.3)
    elif kind == "hose":
        b = rect(-2.4 * k, -2 * k, 4.8 * k, 14 * k, "#c9a24a", OUTLINE, 1.1, r=1) + rect(-3 * k, 11 * k, 6 * k, 4 * k, "#4b4f55", OUTLINE, 1.0)
    elif kind == "cane":
        b = polyline([(3 * k, -4 * k), (0, -6 * k), (-1 * k, -2 * k), (0, 40 * k)], OUTLINE, 3.8 * k) + polyline([(3 * k, -4 * k), (0, -6 * k), (-1 * k, -2 * k), (0, 40 * k)], "#7a4d2b", 2.2 * k)
    elif kind == "briefcase":
        b = rect(-8 * k, 3 * k, 16 * k, 12 * k, "#4a3426", OUTLINE, 1.2, r=1.6) + rect(-3 * k, 0, 6 * k, 4 * k, "none", OUTLINE, 1.2, r=1)
    elif kind == "basket":
        b = f'<path d="M{f(-6*k)} {f(4*k)} Q0 {f(-6*k)} {f(6*k)} {f(4*k)}" fill="none" stroke="#8c6236" stroke-width="2"/>' + \
            blob([(-9 * k, 4 * k), (9 * k, 4 * k), (7 * k, 14 * k), (-7 * k, 14 * k)], "#c08a4e", OUTLINE, 1.2, tension=0.2) + \
            circle((-3 * k, 3 * k), 3 * k, "#d4473a", OUTLINE, 1.0) + circle((3 * k, 3 * k), 3 * k, "#e7b43c", OUTLINE, 1.0)
    elif kind == "spatula":
        b = rect(-1.4 * k, -4 * k, 2.8 * k, 18 * k, "#2f2a2a", OUTLINE, 1.0) + rect(-4 * k, 13 * k, 8 * k, 10 * k, "#b7bec6", OUTLINE, 1.1, r=1.2)
    elif kind == "scanner":
        b = rect(-3 * k, -2 * k, 6 * k, 10 * k, "#3c4451", OUTLINE, 1.1, r=1.2) + rect(-4.5 * k, 7 * k, 9 * k, 6 * k, "#d7dde4", OUTLINE, 1.1, r=1.4) + \
            rect(-3 * k, 8.5 * k, 6 * k, 3 * k, "#62f0c4", None)
    elif kind == "torch":
        b = rect(-1.8 * k, -4 * k, 3.6 * k, 18 * k, "#2c2f35", OUTLINE, 1.1, r=1.2) + rect(-2.6 * k, 12 * k, 5.2 * k, 4 * k, "#f6e8a0", OUTLINE, 1.0)
    elif kind == "stick":
        b = polyline([(0, -4 * k), (0.5 * k, 16 * k), (-1 * k, 30 * k)], OUTLINE, 4.6 * k) + polyline([(0, -4 * k), (0.5 * k, 16 * k), (-1 * k, 30 * k)], "#8d6239", 2.8 * k)
    return group(b, at[0], at[1], -angle, rc=(0, 0)) if b else ""


# --------------------------------------------------------------------------- body


def draw(p: Person, pose: Pose) -> str:
    d = dims(p)
    if p.age == "elder" and not pose.rot:
        pose = replace(pose, lean=pose.lean + 7, head=pose.head - 5)
    hip = solve_root(p, pose, d)
    skin = SKIN[p.skin]
    top = p.top or {"color": skin, "sleeves": "none"}
    tc = top["color"]
    sleeves = top.get("sleeves", "short")
    bottom = p.bottom or {"color": skin, "type": "none"}
    bc, btype = bottom["color"], bottom.get("type", "pants")
    far_k = -0.22  # far limbs are slightly darker

    T = d["torso"]
    sh = to_world(hip, pose.lean, -0.02 * d["depth"], 0.9 * T)
    if pose.near_local:
        pose = replace(pose, near_target=(hip[0] + pose.near_local[0], hip[1] - pose.near_local[1]))
    if pose.far_local:
        pose = replace(pose, far_target=(hip[0] + pose.far_local[0], hip[1] - pose.far_local[1]))
    weapon_svg, slung_svg, dropped_svg = "", "", ""
    if p.weapon:  # no weapon drawn on this frame: no stale muzzle from the previous one
        import military_gear as mg
        mg.LAST.clear()
    if p.weapon and pose.wmode not in ("none",):
        import military_gear as mg
        if pose.wmode == "slung":
            slung_svg = mg.slung_weapon(p, pose, d, hip, to_world)
        elif pose.wmode == "drop":
            dropped_svg = mg.dropped_weapon(p, pose, d, hip)
        else:
            weapon_svg, grip, support = mg.weapon_in_hands(p, pose, d, hip, to_world)
            pose = replace(pose, near_target=grip, far_target=support if support else pose.far_target)
    hip_far = to_world(hip, pose.lean, -0.06 * d["depth"], 0.0)
    hip_near = to_world(hip, pose.lean, 0.04 * d["depth"], 0.0)

    def limb_colors(region, far):
        k = far_k if far else 0.0
        return shade(region, k), shade(region, k + 0.18)

    def dim(a, b, w, far):
        return line(a, b, "#0e0c18", w, extra=' opacity="0.28"') if far else ""

    def leg(hip_pt, th, kn, foot_a, far):
        knee, ankle, shin_a, fa = leg_points(hip_pt, th, kn, d, foot_a)
        s = ""
        upper = bc if btype in ("pants", "shorts", "skirt", "coverall", "suit") else skin
        lower = bc if btype in ("pants", "coverall", "suit") else skin
        if btype == "shorts":
            mid = lerp2(knee, ankle, 0.0)
            # shorts stop above the knee
            kneecut = lerp2(hip_pt, knee, 0.72)
            c1, l1 = limb_colors(skin, far)
            s += capsule(hip_pt, knee, d["thigh_w"] * 0.86, c1, light=l1)
            c2, l2 = limb_colors(bc, far)
            s += capsule(hip_pt, kneecut, d["thigh_w"] * 1.05, c2, light=l2)
        elif STYLE["mature"]:
            c1, l1 = limb_colors(upper, far)
            s += limb(hip_pt, knee, d["thigh_w"] * 1.12, d["thigh_w"] * 0.84, c1, l1, line_col=STYLE["outline"] or OUTLINE, folds=2 if upper != skin else 0, fold_col=shade(c1, -0.35))
        else:
            c1, l1 = limb_colors(upper, far)
            s += capsule(hip_pt, knee, d["thigh_w"], c1, light=l1) + (dim(hip_pt, knee, d["thigh_w"], far) if c1.startswith("url") else "")
        c2, l2 = limb_colors(lower, far)
        boot_top = lerp2(knee, ankle, 0.55) if p.boots else None
        if STYLE["mature"]:
            s += limb(knee, ankle, d["shin_w"] * 1.02, d["shin_w"] * 0.74, c2, l2, line_col=STYLE["outline"] or OUTLINE, folds=1 if lower != skin else 0, fold_col=shade(c2, -0.35))
        else:
            s += capsule(knee, ankle, d["shin_w"], c2, light=l2) + (dim(knee, ankle, d["shin_w"], far) if c2.startswith("url") else "")
        if p.gear.get("kneepads") and not far:
            s += circle(lerp2(knee, ankle, 0.08), d["shin_w"] * 0.62, p.gear["kneepads"], OUTLINE, 1.2)
        if p.boots:
            bc_ = shade(p.shoes, far_k if far else 0)
            s += capsule(boot_top, ankle, d["shin_w"] * 1.12, bc_, light=shade(bc_, 0.2))
        s += shoe(ankle, fa, d, shade(p.shoes, far_k if far else 0), p.boots)
        return s, knee, ankle

    def arm(sh_pt, sh_a, el_a, target, far):
        if target is not None:
            elbow, wrist = ik2(sh_pt, target, d["ua"], d["fa"], bend=1)
            if pose.elbow_down or STYLE.get("elbow_down"):  # pick the solution whose elbow hangs lower (hands close in front of the chest)
                e2, w2 = ik2(sh_pt, target, d["ua"], d["fa"], bend=-1)
                if e2[1] > elbow[1]:
                    elbow, wrist = e2, w2
        else:
            elbow = polar(sh_pt, d["ua"], sh_a)
            wrist = polar(elbow, d["fa"], sh_a + el_a)
        s = ""
        sleeve_c = top.get("sleeve_color", tc)
        c_sl, l_sl = limb_colors(sleeve_c, far)
        c_sk, l_sk = limb_colors(skin, far)
        if p.coat and p.coat.get("sleeves", True):
            c_sl, l_sl = limb_colors(p.coat["color"], far)
            upper_c, lower_c = (c_sl, l_sl), (c_sl, l_sl)
        elif sleeves == "long":
            upper_c, lower_c = (c_sl, l_sl), (c_sl, l_sl)
        elif sleeves == "short":
            upper_c, lower_c = None, (c_sk, l_sk)
        else:
            upper_c, lower_c = (c_sk, l_sk), (c_sk, l_sk)
        if upper_c is None:  # skin arm + short sleeve over the top half
            s += capsule(sh_pt, elbow, d["ua_w"] * 0.9, c_sk, light=l_sk)
            s += capsule(sh_pt, lerp2(sh_pt, elbow, 0.55), d["ua_w"] * 1.15, c_sl, light=l_sl)
        elif STYLE["mature"]:
            s += limb(sh_pt, elbow, d["ua_w"] * 1.1, d["ua_w"] * 0.86, upper_c[0], upper_c[1], line_col=STYLE["outline"] or OUTLINE, folds=2, fold_col=shade(upper_c[0], -0.35))
        else:
            s += capsule(sh_pt, elbow, d["ua_w"], upper_c[0], light=upper_c[1])
            if upper_c[0].startswith("url"):
                s += dim(sh_pt, elbow, d["ua_w"], far)
        if STYLE["mature"]:
            s += limb(elbow, wrist, d["fa_w"] * 0.98, d["fa_w"] * 0.72, lower_c[0], lower_c[1], line_col=STYLE["outline"] or OUTLINE)
        else:
            s += capsule(elbow, wrist, d["fa_w"], lower_c[0], light=lower_c[1])
        if lower_c[0].startswith("url"):
            s += dim(elbow, wrist, d["fa_w"], far)
        if p.gear.get("armband") and not far:
            s += capsule(lerp2(sh_pt, elbow, 0.42), lerp2(sh_pt, elbow, 0.62), d["ua_w"] * 1.12, p.gear["armband"], cap="butt")
        if top.get("cuff"):
            s += capsule(lerp2(elbow, wrist, 0.82), wrist, d["fa_w"] * 1.12, shade(top["cuff"], far_k if far else 0))
        hc = p.gloves or skin
        s += hand(polar(wrist, d["hand"] * 0.6, (sh_a + el_a) if target is None else math.degrees(math.atan2(wrist[0] - elbow[0], wrist[1] - elbow[1]))),
                  d["hand"], shade(hc, far_k if far else 0))
        return s, elbow, wrist

    layers = []
    socket = None
    named = {}
    # back accessories (behind everything)
    back_pt = to_world(hip, pose.lean, -0.55 * d["depth"], 0.62 * T)
    if "tank" in p.accessories:
        layers.append(group(rect(-0.32 * d["depth"], -0.34 * T, 0.36 * d["depth"], 0.7 * T, "#c9cdd2", OUTLINE, 1.4, r=0.16 * d["depth"]) +
                            rect(-0.26 * d["depth"], -0.42 * T, 0.2 * d["depth"], 0.1 * T, "#5d636b", OUTLINE, 1.1),
                            back_pt[0], back_pt[1], pose.lean))
    if "backpack" in p.accessories or "pack_large" in p.accessories:
        big = "pack_large" in p.accessories
        bcol = p.top.get("pack", "#6b5a3c") if isinstance(p.top, dict) else "#6b5a3c"
        w_, h_ = (0.62 if big else 0.42) * d["depth"], (0.78 if big else 0.56) * T
        layers.append(group(rect(-w_ * 0.8, -h_ * 0.55, w_, h_, bcol, OUTLINE, 1.5, r=w_ * 0.25) +
                            rect(-w_ * 0.95, -h_ * 0.05, w_ * 0.4, h_ * 0.4, shade(bcol, -0.15), OUTLINE, 1.2, r=3) +
                            (rect(-w_ * 0.7, -h_ * 0.72, w_ * 0.7, h_ * 0.2, "#4f6b46", OUTLINE, 1.2, r=4) if big else ""),
                            back_pt[0], back_pt[1], pose.lean))
    if "cape" in p.accessories:
        cc = p.top.get("cape", "#8a2f3a")
        sway = math.sin(math.radians(pose.lean * 3)) * 4
        c0 = to_world(hip, pose.lean, -0.4 * d["depth"], 1.0 * T)
        c1 = to_world(hip, pose.lean, -0.85 * d["depth"] - abs(pose.near_hip) * 0.25, -0.7 * T)
        c2 = to_world(hip, pose.lean, -0.1 * d["depth"], -0.62 * T)
        c3 = to_world(hip, pose.lean, 0.1 * d["depth"], 0.95 * T)
        layers.append(blob([c0, (c1[0] - sway, c1[1]), c2, c3], cc, OUTLINE, 1.5, tension=0.4))
    # long hair falls on the back: drawn with the head later (back part) — fine.

    layers.append(slung_svg)
    # far arm, far leg
    fa_s, far_el_pt, far_w = arm(sh, pose.far_sh, pose.far_el, pose.far_target, True)
    fl_s, far_knee, far_ankle = leg(hip_far, pose.far_hip, pose.far_knee, pose.far_foot, True)
    layers.append(fl_s)
    layers.append(fa_s)
    # torso
    body_c = tc if top.get("type") not in (None,) or True else tc
    tpts = torso_shape(p, d, hip, pose.lean, tc)
    torso_fill = tc if p.top else skin
    if btype in ("coverall", "suit_full"):
        torso_fill = bc
    layers.append(blob(tpts, torso_fill, OUTLINE, 1.6, tension=0.45))
    # waistband / trousers top
    if btype in ("pants", "shorts", "skirt") and not top.get("long"):
        wp = [to_world(hip, pose.lean, u * d["depth"], v * T) for u, v in
              [(-0.5, 0.2), (0.48, 0.2), (0.48, -0.05), (0.28, -0.08), (-0.22, -0.09), (-0.5, 0.02)]]
        layers.append(blob(wp, bc, OUTLINE, 1.4, tension=0.3))
    # torso shading strip (back side in shadow)
    shadow = [to_world(hip, pose.lean, u * d["depth"], v * T) for u, v in [(-0.48, 0.25), (-0.5, 0.8), (-0.3, 0.98), (-0.3, 0.3)]]
    layers.append(blob(shadow, shade(torso_fill, -0.18), None, tension=0.4, extra=' opacity="0.85"'))
    hl = [to_world(hip, pose.lean, u * d["depth"], v * T) for u, v in [(0.18, 0.86), (0.4, 0.74), (0.34, 0.5), (0.16, 0.6)]]
    layers.append(blob(hl, shade(torso_fill, 0.2), None, tension=0.5, extra=' opacity="0.7"'))
    # top details
    W = lambda u, v: to_world(hip, pose.lean, u * d["depth"], v * T)
    if top.get("collar"):
        layers.append(poly([W(0.05, 1.04), W(0.32, 0.92), W(0.2, 0.84), W(0.02, 0.94)], top["collar"], OUTLINE, 1.1))
    if top.get("tie"):
        layers.append(poly([W(0.36, 0.92), W(0.44, 0.88), W(0.5, 0.5), W(0.42, 0.42), W(0.36, 0.52)], top["tie"], OUTLINE, 1.1))
    if top.get("stripe"):
        layers.append(line(W(-0.48, 0.6), W(0.5, 0.6), top["stripe"], 0.07 * T))
    if top.get("hood"):
        layers.append(blob([W(-0.55, 0.85), W(-0.6, 1.05), W(-0.2, 1.12), W(-0.15, 0.95)], shade(tc, -0.1), OUTLINE, 1.3))
    if top.get("cross"):
        cc = W(0.08, 0.68)
        layers.append(rect(cc[0] - 2.6, cc[1] - 0.9, 5.2, 1.8, top["cross"], None) + rect(cc[0] - 0.9, cc[1] - 2.6, 1.8, 5.2, top["cross"], None))
    if top.get("buttons"):
        for v in (0.82, 0.62, 0.42):
            layers.append(circle(W(0.42, v), 0.9, top["buttons"], None))
    if top.get("pattern") == "plaid":
        for v in (0.25, 0.5, 0.75):
            layers.append(line(W(-0.46, v), W(0.46, v), shade(tc, -0.25), 1.2, extra=' opacity="0.7"'))
        for u in (-0.2, 0.15):
            layers.append(line(W(u, 0.05), W(u, 0.98), shade(tc, -0.25), 1.2, extra=' opacity="0.7"'))
    if top.get("panel"):  # chest panel / logo
        c0 = W(0.05, 0.7)
        layers.append(rect(c0[0] - 4, c0[1] - 3, 8, 6, top["panel"], OUTLINE, 1.0, r=1.2))
    # overalls bib
    if bottom.get("bib"):
        layers.append(poly([W(-0.3, 0.0), W(0.44, 0.0), W(0.4, 0.66), W(0.05, 0.7), W(-0.25, 0.62)], bc, OUTLINE, 1.3))
        layers.append(line(W(0.3, 0.66), W(-0.2, 1.0), bc, 2.4))
    # vest
    if p.vest:
        vc = p.vest["color"]
        vpts = [W(-0.52, 0.18), W(-0.54, 0.82), W(-0.3, 0.98), W(0.0, 0.98), W(0.1, 0.8), W(0.5, 0.74), W(0.5, 0.2), W(0.3, 0.12), W(-0.3, 0.12)]
        layers.append(blob(vpts, vc, OUTLINE, 1.5, tension=0.3))
        if p.vest.get("stripes"):
            for v in (0.3, 0.58):
                layers.append(line(W(-0.5, v), W(0.49, v), p.vest["stripes"], 0.05 * T + 0.6))
        if p.vest.get("pockets"):
            for v in (0.32, 0.56):
                layers.append(rect(*W(0.18, v + 0.07), 0.25 * d["depth"], 0.12 * T, shade(vc, -0.15), OUTLINE, 1.0, r=1))
        if p.vest.get("label"):
            c0 = W(-0.15, 0.62)
            layers.append(rect(c0[0] - 5, c0[1] - 2.2, 10, 4.4, p.vest["label"], OUTLINE, 0.9, r=1))
    # apron
    if p.apron:
        apts = [W(-0.05, 0.9), W(0.48, 0.86), W(0.56, -0.2), W(0.5, -0.9), W(0.0, -0.95), W(0.06, -0.2)]
        layers.append(blob(apts, p.apron, OUTLINE, 1.4, tension=0.2))
    # belt
    if p.belt:
        layers.append(line(W(-0.5, 0.16), W(0.5, 0.16), p.belt, 0.075 * T + 1) + line(W(-0.5, 0.16), W(0.5, 0.16), shade(p.belt, -0.35), 0.8))
        bk = W(0.42, 0.16)
        layers.append(rect(bk[0] - 2, bk[1] - 2, 4, 4, "#d8c069", OUTLINE, 0.9, r=0.6))
        if "toolbelt" in p.accessories:
            for u in (-0.3, 0.12):
                layers.append(rect(*W(u, 0.14), 0.3 * d["depth"], 0.18 * T, "#8a5a32", OUTLINE, 1.1, r=1.5))
            layers.append(rect(*W(-0.25, 0.3), 1.8, 7, "#9aa3ad", OUTLINE, 0.8))
        if "holster" in p.accessories:
            layers.append(rect(*W(-0.35, 0.12), 0.28 * d["depth"], 0.24 * T, "#1f1f22", OUTLINE, 1.1, r=1.5))
        if "radio" in p.accessories:
            layers.append(rect(*W(0.26, 0.98), 3.4, 6, "#222", OUTLINE, 0.9, r=0.8) + line(W(0.32, 0.98), W(0.32, 1.12), OUTLINE, 1.0))
    if p.gear:
        import military_gear as mg
        layers.append(mg.torso_gear(p, d, W, T))
    if "badge" in p.accessories:
        layers.append(poly([W(0.3, 0.8), W(0.36, 0.84), W(0.42, 0.8), W(0.4, 0.72), W(0.32, 0.72)], "#e2c454", OUTLINE, 0.9))
    if "idcard" in p.accessories:
        layers.append(rect(*W(0.3, 0.7), 4, 5.4, "#f4f4f4", OUTLINE, 0.8, r=0.6))
    if "scarf" in p.accessories:
        layers.append(blob([W(-0.3, 1.02), W(0.4, 1.0), W(0.42, 0.86), W(-0.3, 0.86)], p.top.get("scarf", "#c0453a"), OUTLINE, 1.3) +
                      poly([W(-0.25, 0.9), W(-0.62, 0.5), W(-0.48, 0.44), W(-0.15, 0.86)], p.top.get("scarf", "#c0453a"), OUTLINE, 1.2))
    if "satchel" in p.accessories:
        layers.append(line(W(-0.35, 1.0), W(0.35, 0.15), "#6f4a2a", 2.4))
        sc = W(0.3, 0.12)
        layers.append(rect(sc[0] - 6, sc[1] - 4, 12, 10, "#7d5533", OUTLINE, 1.2, r=2))
    if "pouch" in p.accessories:
        layers.append(rect(*W(0.3, 0.12), 6, 7, "#a07a3a", OUTLINE, 1.0, r=2))
    if "lifesupport" in p.accessories:
        layers.append(rect(*W(0.0, 0.82), 8, 6, "#3c4652", OUTLINE, 1.1, r=1.4) + circle(W(0.22, 0.68), 1.3, "#62f0c4", None) +
                      circle(W(0.38, 0.68), 1.3, "#f06262", None))
    # near leg
    nl_s, near_knee, near_ankle = leg(hip_near, pose.near_hip, pose.near_knee, pose.near_foot, False)
    layers.append(nl_s)
    # coat / skirt panel over the thighs
    if p.coat or btype == "skirt" or bottom.get("dress"):
        if p.coat:
            cc, length = p.coat["color"], p.coat.get("length", 0.55)
        else:
            cc, length = bc, bottom.get("length", 0.42)
        def along_leg(hp, th, kn, t):
            knee, ankle, _, _ = leg_points(hp, th, kn, d)
            L1 = d["thigh"]
            dist = t * (d["thigh"] + d["shin"])
            return lerp2(hp, knee, min(1, dist / L1)) if dist <= L1 else lerp2(knee, ankle, (dist - L1) / d["shin"])
        fr = along_leg(hip_near, max(pose.near_hip, pose.far_hip), (pose.near_knee if pose.near_hip >= pose.far_hip else pose.far_knee), length)
        bk = along_leg(hip_far, min(pose.near_hip, pose.far_hip), (pose.near_knee if pose.near_hip < pose.far_hip else pose.far_knee), length)
        spread = 0.36 * d["depth"]
        cpts = [W(-0.52, 0.3), W(0.5, 0.3), (fr[0] + spread + 2, fr[1]), (bk[0] - spread - 2, bk[1] + 1)]
        layers.append(blob(cpts, cc, OUTLINE, 1.5, tension=0.18))
        layers.append(line(lerp2(cpts[0], cpts[3], 0.2), lerp2(cpts[0], cpts[3], 0.9), shade(cc, -0.2), 1.4, extra=' opacity="0.6"'))
        if p.coat:
            # coat body over the torso
            cb = [W(-0.53, 0.2), W(-0.55, 0.8), W(-0.32, 1.0), W(0.05, 1.02), W(0.2, 0.86), W(0.36, 0.3), W(0.5, 0.25), W(0.5, 0.1)]
            layers.append(blob(cb, cc, OUTLINE, 1.5, tension=0.3))
            layers.append(polyline([W(0.06, 1.0), W(0.22, 0.8), W(0.38, 0.28)], shade(cc, -0.3), 1.3))
            if p.coat.get("trim"):
                layers.append(polyline([W(-0.52, -0.2), W(0.48, -0.2)], p.coat["trim"], 2.2))
            if p.coat.get("pocket"):
                layers.append(rect(*W(0.08, 0.66), 5, 3.4, shade(cc, -0.12), OUTLINE, 0.9))
    # stethoscope
    if "stethoscope" in p.accessories:
        layers.append(polyline([W(-0.15, 1.02), W(0.12, 0.78), W(0.3, 0.6)], "#3a3f48", 1.6) + circle(W(0.32, 0.56), 2.0, "#c9d1d9", OUTLINE, 1.0))
    # head
    neck_base = to_world(hip, pose.lean, 0.06 * d["depth"], 1.0 * T)
    head_c = to_world(hip, pose.lean + pose.head * 0.3, 0.1 * d["depth"], 1.0 * T + d["neck"] + d["hh"] * 0.42)
    layers.append(capsule(neck_base, lerp2(neck_base, head_c, 0.6), d["ua_w"] * 0.9, shade(skin, -0.1)))
    if top.get("turtleneck") or (top.get("hood") and False):
        layers.append(capsule(neck_base, lerp2(neck_base, head_c, 0.35), d["ua_w"] * 1.05, tc))
    layers.append(draw_head(p, d, head_c, pose.lean * 0.6 + pose.head, pose.eyes, pose.face))
    # carried box (between body and near arm)
    if pose.carry:
        bxc = to_world(hip, pose.lean, 0.95 * d["depth"], 0.55 * T)
        bs = 0.34 * T + 6
        layers.append(rect(bxc[0] - bs / 2, bxc[1] - bs / 2, bs, bs * 0.85, "#c79a5b", OUTLINE, 1.5, r=1.5) +
                      line((bxc[0] - bs / 2, bxc[1] - bs * 0.05), (bxc[0] + bs / 2, bxc[1] - bs * 0.05), "#a87a3e", 2.2) +
                      line((bxc[0] - bs * 0.1, bxc[1] - bs / 2), (bxc[0] - bs * 0.1, bxc[1] + bs * 0.35), "#e8d7a0", 2.2))
    # near arm + held item
    na_s, n_el, n_wr = arm(sh, pose.near_sh, pose.near_el, pose.near_target, False)
    item = ""
    if p.held and pose.show_item:
        fwd = math.degrees(math.atan2(n_wr[0] - n_el[0], n_wr[1] - n_el[1]))
        ang = pose.item_angle if pose.item_angle is not None else fwd
        tip = polar(n_wr, d["hand"] * 0.6, fwd)
        item = draw_item(p.held, tip, ang, p.H / 112.0, pose.tool_glow)
        k_ = p.H / 112.0
        th = math.radians(-ang)
        lens = (tip[0] - 13 * k_ * math.sin(th), tip[1] + 13 * k_ * math.cos(th))   # item local (0, 13k): the lamp / lens
        direction = math.degrees(math.atan2(math.cos(th), -math.sin(th)))        # screen degrees, 0 = +x, clockwise
        socket = [lens, direction]
    else:
        socket = None
    fdir = math.degrees(math.atan2(n_wr[1] - n_el[1], n_wr[0] - n_el[0]))
    far_dir = math.degrees(math.atan2(far_w[1] - far_el_pt[1], far_w[0] - far_el_pt[0]))
    named = {"hand": [polar(n_wr, d["hand"] * 0.6, math.degrees(math.atan2(n_wr[0] - n_el[0], n_wr[1] - n_el[1]))), fdir],
             "hand_far": [polar(far_w, d["hand"] * 0.6, math.degrees(math.atan2(far_w[0] - far_el_pt[0], far_w[1] - far_el_pt[1]))), far_dir],
             "head": [head_c, -90 + pose.lean * 0.6 + pose.head], "body": [W(0.0, 0.55), -90 + pose.lean],
             "back": [W(-0.62, 0.6), -90 + pose.lean], "hip": [W(0.2, 0.12), 90 + pose.lean]}
    if p.weapon:
        import military_gear as mg_
        if not mg_.LAST.get("fixed"):
            for name_, v_ in mg_.LAST.items():  # muzzle, and muzzle_gl for a grenade launcher
                if name_ != "fixed":
                    named[name_] = list(v_)
    layers.append(item)  # behind the hand
    layers.append(weapon_svg)
    layers.append(na_s)
    body = "".join(layers)
    if pose.rot:
        ground_pt = (hip[0], GROUND)
        body = group(group(body, rot=pose.rot, rc=ground_pt), pose.rot_dx, 0)
        a_ = math.radians(pose.rot)
        def turn(sk):  # same rotation as the drawing
            dx_, dy_ = sk[0][0] - ground_pt[0], sk[0][1] - ground_pt[1]
            return [(ground_pt[0] + dx_ * math.cos(a_) - dy_ * math.sin(a_) + pose.rot_dx, ground_pt[1] + dx_ * math.sin(a_) + dy_ * math.cos(a_)), sk[1] + pose.rot]
        socket = turn(socket) if socket else None
        named = {k: turn(v) for k, v in named.items()}
    if p.weapon and mg_.LAST.get("fixed") and mg_.LAST.get("muzzle"):  # a dropped weapon lies where it fell
        named["muzzle"] = list(mg_.LAST["muzzle"])
    if socket:  # the held item's working end: a lamp is a « light », a tool an « item »
        named["light" if p.held in ("flashlight", "candle", "camera", "torch") else "item"] = socket
    # Generic sprite sockets in cell pixels (x from the cell's left, y from its top; angle 0 = +x, clockwise)
    SOCKETS.append({k: {"x": round(v[0][0], 1), "y": round(v[0][1], 1), "angle": round(v[1], 1)} for k, v in named.items()})
    return body + dropped_svg


# --------------------------------------------------------------------------- animation library


def frames(fn, n):
    return [fn(i, n, 2 * math.pi * i / n) for i in range(n)]


def idle(i, n, t, p=None):
    b = math.sin(t)
    return Pose(lean=2 + b * 0.6, head=-1 + b, far_sh=-5 + b, far_el=10 + b * 2, near_sh=5 - b, near_el=10 + b * 2,
                far_hip=-3, near_hip=3, far_knee=4, near_knee=4, dy=-b * 0.7, eyes="shut" if i == n - 2 else "open")


def walk(i, n, t, p=None):
    s, c = math.sin(t), math.cos(t)
    return Pose(lean=5, head=-2, near_hip=24 * s, far_hip=-24 * s,
                near_knee=6 + 42 * max(0, c), far_knee=6 + 42 * max(0, -c),
                near_foot=90 - 22 * max(0, -s) * max(0, c) * 2, far_foot=90 - 22 * max(0, s) * max(0, -c) * 2,
                near_sh=-22 * s, far_sh=22 * s, near_el=14 + 14 * max(0, -s), far_el=14 + 14 * max(0, s))


def run(i, n, t, p=None):
    s, c = math.sin(t), math.cos(t)
    return Pose(lean=13, head=-6, near_hip=40 * s + 8, far_hip=-40 * s + 8,
                near_knee=22 + 78 * max(0, c), far_knee=22 + 78 * max(0, -c),
                near_foot=80, far_foot=80,
                near_sh=-46 * s, far_sh=46 * s, near_el=78, far_el=78, air=4 * max(0, math.sin(2 * t + 0.6)))


def sprint(i, n, t, p=None):
    s, c = math.sin(t), math.cos(t)
    return Pose(lean=22, head=-12, near_hip=52 * s + 12, far_hip=-52 * s + 12,
                near_knee=30 + 96 * max(0, c), far_knee=30 + 96 * max(0, -c), near_foot=74, far_foot=74,
                near_sh=-64 * s, far_sh=64 * s, near_el=88, far_el=88, air=7 * max(0, math.sin(2 * t + 0.6)), face="effort")


def jump(i, n, t, p=None):
    if i == 0:  # crouch to take off
        return Pose(lean=16, head=-8, near_hip=50, far_hip=40, near_knee=92, far_knee=84, near_sh=-40, far_sh=-30, near_el=30, far_el=30)
    return Pose(lean=4, head=-10, near_hip=34, far_hip=-14, near_knee=56, far_knee=22, near_foot=60, far_foot=70,
                near_sh=118, far_sh=104, near_el=24, far_el=26, air=18, grounded=False, face="focus")


def fall(i, n, t, p=None):
    w = math.sin(t) * 6
    return Pose(lean=-2, head=4, near_hip=18 + w, far_hip=-8 - w, near_knee=30, far_knee=26, near_foot=70, far_foot=74,
                near_sh=118 + w, far_sh=104 - w, near_el=-20, far_el=-24, air=20, eyes="wide", grounded=False, face="surprised")


def land(i, n, t, p=None):
    k = [1.0, 0.45][i]
    return Pose(lean=14 * k + 3, head=-6 * k, near_hip=50 * k + 3, far_hip=40 * k - 3, near_knee=92 * k + 4, far_knee=84 * k + 4,
                near_sh=-30 * k + 5, far_sh=-40 * k - 5, near_el=30 * k + 10, far_el=30 * k + 10)


def crouch(i, n, t, p=None):
    b = math.sin(t) * 0.8
    return Pose(lean=18, head=-10, near_hip=70, far_hip=36, near_knee=128, far_knee=104, near_foot=88, far_foot=94,
                near_sh=30, far_sh=10, near_el=50, far_el=40, dy=-b)


def interact(i, n, t, p=None):
    """Reach a switch / door handle in front at chest height with the bare hand, press, release."""
    H = p.H if p else 112
    reach = [0.15, 0.6, 0.92, 1.0, 1.0, 0.5][i]
    press = [0, 0, 0, 0.03, 0.03, 0][i] * H
    u = 0.12 * H + reach * 0.26 * H + press
    v = 0.06 * H + reach * 0.18 * H
    return Pose(lean=3 + reach * 4, head=4 * reach, near_local=(u, v), far_sh=-4, far_el=14,
                near_hip=6, far_hip=-6, near_knee=6, far_knee=4, show_item=False, face="focus")


def climb(i, n, t, p=None):
    """Climbing a ladder / ledge seen from the side: hands alternate on the rungs in front."""
    H = p.H if p else 112
    s = math.sin(t)
    return Pose(lean=-2, head=-12, near_local=(0.24 * H, 0.5 * H + 0.1 * H * s), far_local=(0.24 * H, 0.5 * H - 0.1 * H * s),
                near_hip=40 + 34 * max(0, s), far_hip=40 + 34 * max(0, -s), near_knee=60 + 60 * max(0, s), far_knee=60 + 60 * max(0, -s),
                near_foot=95, far_foot=95, show_item=False, face="effort")


def carry(i, n, t, p=None):
    s, c = math.sin(t), math.cos(t)
    base = walk(i, n, t)
    base.lean = 2
    base.near_sh, base.near_el, base.far_sh, base.far_el = -62, 58, -54, 62
    base.carry = True
    base.face = "effort"
    base.show_item = False
    base.near_hip *= 0.8
    base.far_hip *= 0.8
    return base


def gather(i, n, t, p=None):
    k = [0.3, 0.8, 1.0, 0.5][i]
    return Pose(lean=10 + 48 * k, head=-6 - 6 * k, near_hip=10 + 50 * k, far_hip=-4 + 34 * k, near_knee=10 + 60 * k, far_knee=8 + 40 * k,
                near_sh=-20 - 40 * k, far_sh=-10 - 30 * k, near_el=10 + 10 * k, far_el=10 + 12 * k, face="focus")


def attack(i, n, t, p: Person):
    return replace(_attack(i, n, t, p), face="angry")


def _attack(i, n, t, p: Person):
    style = p.attack
    if style == "swing":
        a = [150, 175, 60, -20, 10][i]
        return Pose(lean=[-4, -6, 14, 18, 8][i], head=[-6, -8, -2, 2, 0][i], near_sh=-a, near_el=[30, 20, 10, 8, 14][i],
                    far_sh=-20, far_el=40, near_hip=[2, 6, 18, 20, 10][i], far_hip=[-6, -10, -14, -14, -8][i], near_knee=[4, 6, 20, 24, 12][i],
                    far_knee=6)
    if style == "thrust":
        r = [0.0, -0.2, 1.0, 0.9, 0.3][i]
        return Pose(lean=6 + 10 * r, head=-4, near_sh=-70 - 20 * r, near_el=70 - 70 * max(0, r), far_sh=-60 - 18 * r, far_el=50 - 30 * max(0, r),
                    near_hip=10 + 14 * r, far_hip=-12 - 8 * r, near_knee=14 + 10 * r, far_knee=6, item_angle=95 - 5 * r)
    if style == "throw":
        a = [140, 165, 40, -10, 0][i]
        return Pose(lean=[-6, -8, 14, 16, 6][i], near_sh=-a, near_el=24, far_sh=-40, far_el=30, near_hip=[0, 4, 16, 18, 8][i], far_hip=-10,
                    near_knee=8, far_knee=8)
    # punch
    r = [0.0, 0.4, 1.0, 0.8, 0.2][i]
    return Pose(lean=6 + 10 * r, head=-4, near_sh=-30 - 60 * r, near_el=110 - 104 * r, far_sh=-50, far_el=110, near_hip=12, far_hip=-14,
                near_knee=14, far_knee=10)


def hit(i, n, t, p=None):
    k = [1.0, 0.7, 0.3][i]
    return Pose(lean=-14 * k + 2, head=10 * k, near_sh=20 * k + 5, far_sh=30 * k - 5, near_el=40 * k + 10, far_el=46 * k + 10,
                near_hip=-6 * k, far_hip=10 * k, near_knee=12, far_knee=10, dx=-3 * k, eyes="shut" if i < 2 else "open", face="pain")


def death(i, n, t, p=None):
    H = p.H if p else 112
    rot = -[0, 8, 26, 58, 86, 90][i]
    knee = [10, 40, 50, 30, 10, 6][i]
    return Pose(lean=-[6, 12, 18, 12, 6, 2][i], head=[8, 14, 18, 14, 10, 8][i], near_sh=[20, 40, 60, 50, 30, 22][i], far_sh=[10, 30, 50, 44, 26, 16][i],
                near_el=[20, 30, 30, 20, 10, 6][i], far_el=[20, 30, 30, 22, 12, 8][i], near_hip=[0, 18, 24, 20, 12, 10][i], far_hip=[0, 6, 10, 8, 4, 2][i],
                near_knee=knee, far_knee=knee * 0.8, rot=rot, rot_dx=[0, 0.04, 0.14, 0.32, 0.48, 0.53][i] * H, eyes="shut" if i > 1 else "wide", face="pain" if i < 3 else "dead")


def swim(i, n, t, p=None):
    s = math.sin(t)
    return Pose(lean=0, head=-80, near_sh=-180 * (i / n) + 40, far_sh=-180 * ((i / n + 0.5) % 1) + 40, near_el=10, far_el=10,
                near_hip=10 * s, far_hip=-10 * s, near_knee=14, far_knee=14, rot=-78, rot_dx=0.4 * (p.H if p else 112), dy=-18, grounded=False)


def fly(i, n, t, p=None):
    s = math.sin(t)
    return Pose(lean=10, head=-4, near_hip=10 + 4 * s, far_hip=-6 - 4 * s, near_knee=20, far_knee=26, near_foot=40, far_foot=40,
                near_sh=20 + 6 * s, far_sh=10 - 6 * s, near_el=30, far_el=30, air=30 + 4 * s, grounded=False)


def emote(kind, i, n, p=None):
    """Emotion clips: face + body language (they also read under a helmet or a visor)."""
    t = 2 * math.pi * i / n
    b = math.sin(t)
    if kind == "happy":
        return Pose(lean=-2, head=-8, near_sh=-150 + 20 * b, near_el=-30, far_sh=-20, far_el=20, near_hip=4, far_hip=-4, dy=-2 * max(0, b),
                    face="happy", eyes="shut" if i == 2 else "open", show_item=False)
    if kind == "angry":
        return Pose(lean=10, head=6, near_sh=-30 + 6 * b, near_el=110, far_sh=-40 - 6 * b, far_el=110, near_hip=12, far_hip=-12, near_knee=10,
                    far_knee=8, dx=1.5 * b, face="angry")
    if kind == "sad":
        return Pose(lean=9, head=18 + 2 * b, near_sh=8, near_el=4, far_sh=4, far_el=4, near_hip=2, far_hip=-2, dy=0.4 * b, face="sad",
                    eyes="shut" if i == n - 1 else "open")
    if kind == "afraid":
        return Pose(lean=-12 + 2 * b, head=-6, near_sh=-120, near_el=60, far_sh=-110, far_el=70, near_hip=-6, far_hip=14, near_knee=16,
                    far_knee=12, dx=-2 + b, face="afraid", eyes="wide", show_item=False)
    # talk: mouth opens and closes, the free hand gestures
    return Pose(lean=3, head=-2 + b, near_sh=-40 - 20 * max(0, b), near_el=70, far_sh=-6, far_el=12, near_hip=3, far_hip=-3,
                face="talk_open" if i % 2 == 0 else "talk_closed", show_item=False)


EMOTES = (("emote_happy", "happy", 4, 6), ("emote_angry", "angry", 4, 8), ("emote_sad", "sad", 4, 4), ("emote_afraid", "afraid", 4, 10),
          ("talk", "talk", 6, 8))


def emote_clips(p: Person, pose_fn=None):
    """[(name, [poses], fps, loop)] — pose_fn lets the soldiers sling their weapon first."""
    out = []
    for name, kind, n, fps in EMOTES:
        poses = [emote(kind, i, n, p) for i in range(n)]
        if pose_fn:
            poses = [pose_fn(x) for x in poses]
        out.append((name, poses, fps, True))
    return out


def build_clips(p: Person):
    """The clip list shared by every side-view humanoid (+ the person's extras)."""
    clips = [
        ("idle", [draw(p, idle(i, 6, 2 * math.pi * i / 6)) for i in range(6)], 6, True),
        ("walk", [draw(p, walk(i, 8, 2 * math.pi * i / 8)) for i in range(8)], 10, True),
        ("run", [draw(p, run(i, 8, 2 * math.pi * i / 8)) for i in range(8)], 14, True),
        ("sprint", [draw(p, sprint(i, 6, 2 * math.pi * i / 6)) for i in range(6)], 16, True),
        ("jump", [draw(p, jump(i, 2, 0)) for i in range(2)], 8, False),
        ("fall", [draw(p, fall(i, 2, math.pi * i)) for i in range(2)], 6, True),
        ("land", [draw(p, land(i, 2, 0)) for i in range(2)], 12, False),
        ("crouch", [draw(p, crouch(i, 2, math.pi * i)) for i in range(2)], 3, True),
        ("interact", [draw(p, interact(i, 6, 0, p)) for i in range(6)], 9, False),
        ("climb", [draw(p, climb(i, 6, 2 * math.pi * i / 6, p)) for i in range(6)], 8, True),
        ("carry", [draw(p, carry(i, 8, 2 * math.pi * i / 8)) for i in range(8)], 9, True),
        ("gather", [draw(p, gather(i, 4, 0)) for i in range(4)], 6, True),
        ("attack", [draw(p, attack(i, 5, 0, p)) for i in range(5)], 14, False),
        ("hit", [draw(p, hit(i, 3, 0)) for i in range(3)], 12, False),
        ("death", [draw(p, death(i, 6, 0, p)) for i in range(6)], 9, False),
    ]
    clips += [(name, [draw(p, x) for x in poses], fps, loop) for name, poses, fps, loop in emote_clips(p)]
    if "swim" in p.extra_clips:
        clips.append(("swim", [draw(p, swim(i, 6, 2 * math.pi * i / 6, p)) for i in range(6)], 8, True))
    if "fly" in p.extra_clips:
        clips.append(("fly", [draw(p, fly(i, 4, 2 * math.pi * i / 4)) for i in range(4)], 8, True))
    return clips


# --------------------------------------------------------------------------- material slots

KEY1, KEY2, KEY3 = "#ff0000", "#00ff00", "#0000ff"


def material_slots(p: Person, military=False):
    """Slot descriptions (label + default colour used as the luminance reference)."""
    def solid(c, fallback):
        return c if isinstance(c, str) and c.startswith("#") else fallback
    if military:
        cam = p.gear.get("camo_default", "#6b6a4a")
        return [{"id": "uniform", "label": "Uniforme / camouflage", "default": solid((p.top or {}).get("color"), cam)},
                {"id": "gear", "label": "Équipement (gilet, plaques, sac)", "default": solid(p.gear.get("plate") or p.gear.get("chestrig"), "#5a5f4a")},
                {"id": "faction", "label": "Signe de faction (brassard, béret)", "default": solid(p.gear.get("armband"), "#c03a2a")}]
    hw = (p.headwear or {}).get("color") if p.headwear else None
    acc = (p.vest or {}).get("color") if p.vest else (p.apron or hw or "#888888")
    return [{"id": "top", "label": "Haut (chemise, veste, manteau)", "default": solid((p.coat or {}).get("color") if p.coat else (p.top or {}).get("color"), "#888888")},
            {"id": "bottom", "label": "Bas (pantalon, jupe, combinaison)", "default": solid((p.bottom or {}).get("color"), "#555555")},
            {"id": "accent", "label": "Accessoires (couvre-chef, gilet, tablier)", "default": solid(acc, "#888888")}]


def keyed_person(p: Person, military=False) -> Person:
    """Same person with every material slot painted in its key colour (for the mask pass)."""
    import copy
    k = copy.deepcopy(p)
    if k.top:
        for key in ("color", "cuff", "sleeve_color", "cape", "scarf"):
            if key in k.top and isinstance(k.top[key], str):
                k.top[key] = KEY1
        if "pack" in k.top:
            k.top["pack"] = KEY2 if military else k.top["pack"]
    if k.coat:
        k.coat["color"] = KEY1
    if k.bottom:
        k.bottom["color"] = KEY1 if military else KEY2
    if military:
        for key in ("plate", "chestrig"):
            if k.gear.get(key):
                k.gear[key] = KEY2
        if k.gear.get("armband"):
            k.gear["armband"] = KEY3
        if k.headwear and isinstance(k.headwear.get("color"), str):
            c = k.headwear["color"]
            if c.startswith("url("):
                pass  # camo helmet follows the uniform pattern (keyed in the defs)
            elif k.headwear.get("type") in ("mil_beret", "mil_officer"):
                k.headwear["color"] = KEY3
    else:
        if k.headwear and isinstance(k.headwear.get("color"), str) and k.headwear.get("type") not in ("helmet_space",):
            k.headwear["color"] = KEY3
        if k.vest:
            k.vest["color"] = KEY3
        if k.apron:
            k.apron = KEY3
    return k


SOCKET_NAMES = ("hand", "hand_far", "head", "body", "back", "hip", "item", "muzzle", "muzzle_gl", "light", "risers")


def sheet_sockets(clips, log):
    """{name: {clips: {clip: [frame | None]}}} from the per-frame SOCKETS log of `clips` (same order)."""
    names = [n for n in SOCKET_NAMES if any(n in fr for fr in log)]
    out = {n: {"clips": {}} for n in names}
    i = 0
    for name, frames, *_ in clips:
        for n in names:
            out[n]["clips"][name] = [fr.get(n) for fr in log[i:i + len(frames)]]
        i += len(frames)
    assert i == len(log), (i, len(log))
    return out
