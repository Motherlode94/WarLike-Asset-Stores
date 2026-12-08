"""Node poses of a GLB master (glTF 2.0) at a clip time, for the sockets of the 2D / 2.5D sprites.

Reads the node hierarchy (translation, rotation, scale) and the clips (translation / rotation / scale channels, LINEAR
or STEP), and returns the world matrix of any node at (clip, time). The sprite capture renders the same clips with
Engine's evaluator; this module only places the sockets (Socket_Muzzle…) on each frame and gives their direction.
"""
from __future__ import annotations

import json
import math
import struct

import numpy as np

COMP = {5126: ("<f", 4), 5123: ("<H", 2), 5121: ("<B", 1), 5122: ("<h", 2), 5120: ("<b", 1), 5125: ("<I", 4)}
NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


class Glb:
    def __init__(self, path):
        raw = open(path, "rb").read()
        n = struct.unpack("<I", raw[12:16])[0]
        self.json = json.loads(raw[20:20 + n])
        off = 20 + n
        self.bin = raw[off + 8:] if len(raw) > off else b""
        self.nodes = self.json["nodes"]
        self.by_name = {nd.get("name"): i for i, nd in enumerate(self.nodes)}
        self.parent = {}
        for i, nd in enumerate(self.nodes):
            for c in nd.get("children", []):
                self.parent[c] = i
        self.anims = {a["name"]: a for a in self.json.get("animations", [])}

    def accessor(self, i):
        a = self.json["accessors"][i]
        bv = self.json["bufferViews"][a["bufferView"]]
        fmt, size = COMP[a["componentType"]]
        k = NCOMP[a["type"]]
        start = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        stride = bv.get("byteStride", size * k)
        out = []
        for j in range(a["count"]):
            o = start + j * stride
            out.append(struct.unpack("<" + fmt[1] * k, self.bin[o:o + size * k]))
        arr = np.array(out, dtype=float)
        if a.get("normalized") and a["componentType"] != 5126:
            arr = arr / {5121: 255, 5123: 65535, 5120: 127, 5122: 32767}[a["componentType"]]
        return arr if k > 1 else arr[:, 0]

    def channels(self, clip):
        a = self.anims.get(clip)
        if not a:
            return {}
        out = {}
        for ch in a["channels"]:
            s = a["samplers"][ch["sampler"]]
            out[(ch["target"]["node"], ch["target"]["path"])] = (self.accessor(s["input"]), self.accessor(s["output"]), s.get("interpolation", "LINEAR"))
        return out

    def duration(self, clip):
        return max((float(t[-1]) for t, _, _ in self.channels(clip).values()), default=0.0)

    def local(self, i, overrides):
        nd = self.nodes[i]
        if "matrix" in nd:
            return np.array(nd["matrix"], dtype=float).reshape(4, 4).T
        t = overrides.get((i, "translation"), nd.get("translation", [0, 0, 0]))
        r = overrides.get((i, "rotation"), nd.get("rotation", [0, 0, 0, 1]))
        s = overrides.get((i, "scale"), nd.get("scale", [1, 1, 1]))
        x, y, z, w = r
        R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                      [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                      [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
        M = np.eye(4)
        M[:3, :3] = R * np.array(s)[None, :]
        M[:3, 3] = t
        return M

    def overrides(self, clip, time, loop=True):
        out = {}
        for (node, path), (ts, vs, interp) in self.channels(clip).items():
            T = float(ts[-1]) if len(ts) else 0.0
            t = (time % T if loop and T > 0 else min(time, T)) if T > 0 else 0.0
            k = int(np.searchsorted(ts, t, side="right")) - 1
            if k < 0:
                v = vs[0]
            elif k >= len(ts) - 1 or interp == "STEP":
                v = vs[min(k, len(vs) - 1)]
            else:
                u = (t - ts[k]) / max(1e-9, ts[k + 1] - ts[k])
                a, b = vs[k], vs[k + 1]
                if path == "rotation":
                    if np.dot(a, b) < 0:
                        b = -b
                    v = a * (1 - u) + b * u
                    v = v / (np.linalg.norm(v) or 1)
                else:
                    v = a * (1 - u) + b * u
            out[(node, path)] = list(map(float, v))
        return out

    def world(self, name, clip=None, time=0.0, loop=True):
        i = self.by_name[name]
        ov = self.overrides(clip, time, loop) if clip else {}
        M = np.eye(4)
        chain = []
        while i is not None:
            chain.append(i)
            i = self.parent.get(i)
        for j in reversed(chain):
            M = M @ self.local(j, ov)
        return M


def socket_pose(glb, name, clip=None, time=0.0, loop=True):
    """World position of a node and its local +Z axis (forward of a muzzle, a light…)."""
    M = glb.world(name, clip, time, loop)
    p = M[:3, 3]
    d = M[:3, 2]
    n = np.linalg.norm(d) or 1
    return tuple(p), tuple(d / n)


def camera(yaw, pitch):
    """Same orthographic camera as WarLike Engine's Sprite Baker (scripts/sprite-baker/capture-math.mjs)."""
    a, b = math.radians(yaw), math.radians(pitch)
    sa, ca, sb, cb = math.sin(a), math.cos(a), math.sin(b), math.cos(b)
    right = (ca, 0.0, -sa)
    up = (-sa * sb, cb, -ca * sb)
    return right, up


def project(p, yaw, pitch, ppm, anchor, pivot=(0, 0, 0)):
    right, up = camera(yaw, pitch)
    d = (p[0] - pivot[0], p[1] - pivot[1], p[2] - pivot[2])
    return (anchor[0] + sum(x * y for x, y in zip(d, right)) * ppm, anchor[1] - sum(x * y for x, y in zip(d, up)) * ppm)


def subtree(glb, root):
    """Names of a node and all its descendants."""
    out, stack = set(), [glb.by_name[root]]
    while stack:
        i = stack.pop()
        out.add(glb.nodes[i].get("name"))
        stack.extend(glb.nodes[i].get("children", []))
    return out


def write_subset(src, dst, keep):
    """Copy of a GLB where only the meshes of the nodes in `keep` remain (transforms, clips and buffers untouched):
    a layer of the model, rendered by the Sprite Baker in the same metres and pivot as the whole model."""
    raw = open(src, "rb").read()
    n = struct.unpack("<I", raw[12:16])[0]
    doc = json.loads(raw[20:20 + n])
    for nd in doc["nodes"]:
        if "mesh" in nd and nd.get("name") not in keep:
            del nd["mesh"]
    js = json.dumps(doc, separators=(",", ":")).encode()
    js += b" " * ((4 - len(js) % 4) % 4)
    rest = raw[20 + n:]
    body = struct.pack("<I", len(js)) + b"JSON" + js + rest
    open(dst, "wb").write(b"glTF" + struct.pack("<II", 2, 12 + len(body)) + body)


def materials_of(glb, keep):
    """Names of the materials used by the meshes of the nodes in `keep`."""
    mats = glb.json.get("materials", [])
    out = set()
    for nd in glb.nodes:
        if nd.get("name") in keep and "mesh" in nd:
            for pr in glb.json["meshes"][nd["mesh"]]["primitives"]:
                if "material" in pr:
                    out.add(mats[pr["material"]].get("name"))
    return out
