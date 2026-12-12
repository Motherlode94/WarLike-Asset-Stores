"""BAKER.05: verify tiled masters against the independently decoded V1 variants.

Storage reconstruction uses the documented BAKER.03 reader; the comparison
does not use the capture pipeline or Engine renderer. This is not a browser,
texture-shader or skinning certification.
"""
from contextlib import contextmanager
from pathlib import Path
import math
import json

import numpy as np
from PIL import Image
from large_atlas import reconstruct_frame

GROUPS = {"static": "static", "destroyed": "destroyed", "damagedlight": "damagedLight"}
VIEWS = {"side", "top", "iso"}

@contextmanager
def diagnostic_context(label):
    """Retain the original cause and add the failing package/clip/frame."""
    try:
        yield
    except Exception as exc:
        raise ValueError(f"{label}: {exc}") from exc

def checked_path(base, relative):
    p = (base / relative).resolve()
    if not p.is_relative_to(base.resolve()) or not p.is_file():
        raise ValueError(f"Missing or invalid package file: {relative}")
    return p

def read_image(path):
    with Image.open(path) as im:
        if im.mode != "RGBA" or max(im.size) > 4096:
            raise ValueError(f"Invalid V1 RGBA page: {path.name}")
        return im.copy()

def check_frame(image, mask):
    if image.size != mask.size or image.mode != "RGBA" or mask.mode != "RGBA":
        raise ValueError("Image/mask dimensions or format differ")
    alpha = np.asarray(image)[..., 3]
    ma = np.asarray(mask)
    if not alpha.any():
        raise ValueError("Empty frame")
    if max(alpha[0].max(), alpha[-1].max(), alpha[:,0].max(), alpha[:,-1].max()) > 24:
        raise ValueError("Visible pixels touch cell border")
    for invalid, message in (
        (ma[...,3] > alpha, "Mask alpha exceeds sprite coverage"),
        ((ma[...,3] == 0) & np.any(ma[...,:3] != 0, axis=-1), "Mask colour outside mask coverage"),
    ):
        if invalid.any():
            y, x = np.unravel_index(invalid.argmax(), invalid.shape)
            raise ValueError(f"{message}; first pixel x={x}, y={y}; count={np.count_nonzero(invalid)}")

def compare_sockets(master, runtime, ratio):
    if set(master) != set(runtime):
        raise ValueError("Socket names differ")
    for name in master:
        a, b = master[name], runtime[name]
        for axis in ("x", "y"):
            if not all(math.isfinite(v) for v in (a[axis], b[axis])) or abs(a[axis]*ratio-b[axis]) > .16:
                raise ValueError(f"Socket {name} {axis} differs")
        angle = (a["angle"]-b["angle"]+180)%360-180
        if not math.isfinite(angle) or abs(angle) > .11:
            raise ValueError(f"Socket {name} angle differs")

def compare_pixels(master, runtime, ratio):
    if ratio == .5:
        expected = np.asarray(master.convert("RGBa").resize(
            (max(1,master.width//2),max(1,master.height//2)),Image.LANCZOS).convert("RGBA")).copy()
        expected[expected[...,3]<=2] = 0
    elif ratio == 1:
        expected = np.asarray(master)
    else:
        raise ValueError("Unsupported master/runtime scale ratio")
    actual = np.asarray(runtime)
    if expected.shape != actual.shape:
        raise ValueError("Runtime dimensions differ from master scale")
    if not np.array_equal(expected, actual):
        different = np.any(expected != actual, axis=-1)
        y, x = np.unravel_index(different.argmax(), different.shape)
        raise ValueError(f"Runtime RGBA differs from master resampling; first pixel x={x}, y={y}; "
                         f"expected={expected[y,x].tolist()}, actual={actual[y,x].tolist()}; "
                         f"count={np.count_nonzero(different)}")

def verify_tiled(base, rec):
    base = Path(base)
    masters = rec.get("masterAtlases")
    if not isinstance(masters,list) or not masters:
        raise ValueError("No tiled master packages")
    ppm, rts = rec["pixelsPerMeter"]["master"], rec["pixelsPerMeter"]["rts"]
    ratio = rts / ppm
    if ratio not in (.5,1):
        raise ValueError("Unsupported scale pair")
    runtime = {}
    for group in ("static","atlases","destroyed","damagedLight"):
        for entry in rec.get(group,[]):
            with diagnostic_context(f"model={rec.get('id')} group={group} layer={entry.get('layer')} view={entry.get('view')} json={entry.get('json')}"):
                if entry["pixelsPerMeter"] != rts:
                    raise ValueError("Unexpected V1 scale")
                d = json.loads(checked_path(base,entry["json"]).read_text())
                if d["schema"] != "warlike.animated.sprites.v1":
                    raise ValueError("Wrong V1 schema")
                for c in d["spriteAnimation2d"]["clips"]:
                    k = (group,entry["layer"],entry["view"],c["name"])
                    if k in runtime:
                        raise ValueError(f"Duplicate V1 clip: {k}")
                    runtime[k] = (entry,d,c)
    used, packages = set(), set()
    checked = 0
    for m in masters:
        with diagnostic_context(f"model={rec.get('id')} layer={m.get('layer')} view={m.get('view')} manifest={m.get('manifest')}"):
            layer, view = m["layer"],m["view"]
            if (layer,view) in packages or view not in VIEWS or m["pixelsPerMeter"] != ppm:
                raise ValueError("Duplicate or invalid master package")
            packages.add((layer,view))
            group = GROUPS.get(layer,"atlases")
            manifest = checked_path(base,m["manifest"])
            a = json.loads(manifest.read_text())
            if a["schema"] != "warlike.tiled.master-atlas.v1" or a["pixelsPerMeter"] != ppm:
                raise ValueError("Wrong master schema or scale")
            meta = a["metadata"]
            source = rec["source"]
            source_key = {"destroyed":"destroyedSha256","damagedlight":"damagedLightSha256"}.get(layer,"sha256")
            if (meta["model"],meta["layer"],meta["view"],meta["sourceSha256"]) != (rec["id"],layer,view,source[source_key]):
                raise ValueError("Master metadata/source identity differs")
            if not a["frames"] or not a["clips"]:
                raise ValueError("Empty master package")
            w,h = a["cell"]
            if not all(math.isfinite(x) for x in a["pivotPx"]) or not (0<=a["pivotPx"][0]<=w and 0<=a["pivotPx"][1]<=h):
                raise ValueError("Invalid master pivot")
            referenced = set()
            for c in a["clips"]:
                k = (group,layer,view,c["name"])
                if k not in runtime or k in used:
                    raise ValueError(f"Missing or duplicate matching V1 clip: {k}")
                used.add(k)
                e,d,v = runtime[k]
                with diagnostic_context(f"clip={c['name']} atlas={e.get('atlas')} mask={e.get('mask')} json={e.get('json')}"):
                    if abs(e["pivotPx"][0]-a["pivotPx"][0]*ratio)>.11 or abs(e["pivotPx"][1]-a["pivotPx"][1]*ratio)>.11:
                        raise ValueError(f"Pivot differs: {k}")
                    seq, vs = c["sequence"],v["grid"]["sequence"]
                    if not seq or len(seq)!=len(vs) or len(seq)!=len(c["sockets"]) or c["durations"]!=v["grid"]["durations"] or c["fps"]!=v["fps"] or c["loop"]!=v["loop"]:
                        raise ValueError(f"Animation timing differs: {k}")
                    image_path,mask_path = checked_path(base,e["atlas"]),checked_path(base,e["mask"])
                    if max(image_path.stat().st_size,mask_path.stat().st_size)>350*1024:
                        raise ValueError("V1 page exceeds encoded byte budget")
                    img,mask=read_image(image_path),read_image(mask_path)
                    cw,ch=d["cell"]["width"],d["cell"]["height"]
                    cols,rows=v["grid"]["columns"],v["grid"]["rows"]
                    if min(cw,ch,cols,rows)<=0 or img.size!=(cw*cols,ch*rows) or mask.size!=img.size:
                        raise ValueError("Invalid runtime grid")
                    if (cw,ch)!=(max(1,int(w*ratio)),max(1,int(h*ratio))):
                        raise ValueError("Runtime cell dimensions differ")
                    socket_map={name: data["clips"][c["name"]] for name,data in d.get("sockets",{}).items() if c["name"] in data["clips"]}
                    if any(len(frames)!=len(seq) for frames in socket_map.values()):
                        raise ValueError("Runtime socket sequence length differs")
                    for i,(mi,vi) in enumerate(zip(seq,vs)):
                        with diagnostic_context(f"frame={i} masterIndex={mi} runtimeIndex={vi}"):
                            if not isinstance(mi,int) or not 0<=mi<len(a["frames"]) or not isinstance(vi,int) or not 0<=vi<cols*rows:
                                raise ValueError("Invalid frame index")
                            referenced.add(mi)
                            master,mm = reconstruct_frame(manifest.parent,mi)
                            x,y=vi%cols*cw,vi//cols*ch
                            box=(x,y,x+cw,y+ch)
                            ri,rm=img.crop(box),mask.crop(box)
                            with diagnostic_context('master cell'):
                                check_frame(master,mm)
                            with diagnostic_context('runtime cell'):
                                check_frame(ri,rm)
                            compare_pixels(master,ri,ratio)
                            if ratio==1 and mm.tobytes()!=rm.tobytes():
                                raise ValueError("Same-scale mask differs")
                            # At half scale the mask is recomputed from the downsampled key pass.
                            # Coverage is checked above; categorical material fidelity needs separate evidence.
                            compare_sockets(c["sockets"][i],{n:f[i] for n,f in socket_map.items()},ratio)
                            checked+=1
            if referenced!=set(range(len(a["frames"]))):
                raise ValueError("Unreferenced master frames")
    if used!=set(runtime):
        raise ValueError("V1 clips without matching master")
    expected_layers={"static"}|set(rec["layers"])
    if rec["source"].get("destroyed"):
        expected_layers.add("destroyed")
    if rec["source"].get("damagedLight"):
        expected_layers.add("damagedlight")
    if packages!={(layer,view) for layer in expected_layers for view in VIEWS}:
        raise ValueError("Missing or unexpected layer/view packages")
    return {"pairedFrames":checked,"masterPackages":len(packages),
            "maskCertification":"coverage only; categorical fidelity not certified"}
