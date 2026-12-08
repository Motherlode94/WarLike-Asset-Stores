"""2:1 isometric projection shared by the 2.5D sheets: 8 screen directions, ground and model points to screen pixels.

World axes: x forward, y left, z up, in metres. Screen: x right, y down.
"""
from __future__ import annotations

import math

KX, KY = 0.8944, 0.4472  # 2:1 dimetric
DIRS = ["e", "se", "s", "sw", "w", "nw", "n", "ne"]


def yaw_of(name):
    """World yaw whose +x (forward) points to the named screen direction."""
    sx, sy = {"e": (1, 0), "se": (1, 1), "s": (0, 1), "sw": (-1, 1), "w": (-1, 0), "nw": (-1, -1), "n": (0, -1), "ne": (1, -1)}[name]
    return math.atan2(-sx / (2 * KX) + sy / (2 * KY), sx / (2 * KX) + sy / (2 * KY))


def project(p, ppm):
    x, y, z = p
    return ((x - y) * KX * ppm, ((x + y) * KY - z) * ppm)


def point(p, yaw, ppm):
    """Screen position of a point turned by `yaw` about the vertical axis."""
    x, y, z = p
    c, s = math.cos(yaw), math.sin(yaw)
    return project((x * c - y * s, x * s + y * c, z), ppm)
