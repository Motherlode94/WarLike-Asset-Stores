"""BAKER.03: lossless, paged master atlas for large RGBA sprites and masks.

Production/archive format only. Never pass this manifest to the Engine V1
sprite importer. The caller supplies the same units as bake_masters.write_pages:
(clip_name, [(RGBA image, RGBA mask, sockets), ...], fps, loop).
"""
from __future__ import annotations

import hashlib
import io
import json
import math
import os
from pathlib import Path
import tempfile

from PIL import Image

SCHEMA = "warlike.tiled.master-atlas.v1"
MAX_FRAME = 8192
MAX_PAGE = 4096


def _png(image):
    buf = io.BytesIO()
    image.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def _digest(data):
    return hashlib.sha256(data).hexdigest()


def write_master_atlas(destination, units, *, cell, pivot, pixels_per_meter,
                       metadata=None, tile_size=1024, page_side=4096,
                       byte_limit=16 * 1024 * 1024):
    """Write a new immutable package; fail without publishing a partial package."""
    width, height = cell
    if not all(type(v) is int and 1 <= v <= MAX_FRAME for v in cell):
        raise ValueError("invalid master cell")
    if not (type(tile_size) is int and type(page_side) is int
            and 1 <= tile_size <= 2048 and tile_size <= page_side <= MAX_PAGE):
        raise ValueError("invalid tile/page size")
    if not (type(byte_limit) is int and byte_limit > 0):
        raise ValueError("invalid page byte limit")
    if not (len(pivot) == 2 and all(math.isfinite(v) for v in pivot)
            and 0 <= pivot[0] <= width and 0 <= pivot[1] <= height):
        raise ValueError("invalid master pivot")
    if not math.isfinite(pixels_per_meter) or pixels_per_meter <= 0:
        raise ValueError("invalid scale")
    destination = Path(destination)
    if destination.exists():
        raise FileExistsError(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    tiles, frames, clips = [], [], []
    tile_ids, frame_ids, clip_names = {}, {}, set()
    with tempfile.TemporaryDirectory(prefix=".master-atlas-", dir=destination.parent) as tmp:
        tmp = Path(tmp)
        spool = tmp / "spool"
        package = tmp / "package"
        spool.mkdir()
        package.mkdir()
        for name, sequence, fps, loop in units:
            if not isinstance(name, str) or not name or name in clip_names:
                raise ValueError("invalid or duplicate clip name")
            if not math.isfinite(fps) or fps <= 0 or not sequence:
                raise ValueError("invalid clip timing")
            clip_names.add(name)
            indices, socket_frames = [], []
            for image, mask, sockets in sequence:
                if image.mode != "RGBA" or mask.mode != "RGBA" or image.size != tuple(cell) or mask.size != tuple(cell):
                    raise ValueError("image/mask mode or dimensions differ from cell")
                placements = []
                for y in range(0, height, tile_size):
                    for x in range(0, width, tile_size):
                        w, h = min(tile_size, width - x), min(tile_size, height - y)
                        bounds = (x, y, x + w, y + h)
                        a, b = image.crop(bounds), mask.crop(bounds)
                        ra, rb = a.tobytes(), b.tobytes()
                        if not any(ra) and not any(rb):
                            continue
                        key = (w, h, _digest(ra), _digest(rb))
                        if key not in tile_ids:
                            index = len(tiles)
                            tile_ids[key] = index
                            tiles.append({"size": [w, h], "rgbaSha256": key[2], "maskSha256": key[3]})
                            (spool / f"{index}.rgba").write_bytes(ra)
                            (spool / f"{index}.mask").write_bytes(rb)
                        placements.append([x, y, tile_ids[key]])
                key = tuple(tuple(p) for p in placements)
                if key not in frame_ids:
                    frame_ids[key] = len(frames)
                    frames.append({"tiles": placements})
                indices.append(frame_ids[key])
                socket_frames.append(sockets)
            clips.append({"name": name, "fps": fps, "loop": bool(loop),
                          "sequence": indices, "durations": [1] * len(indices),
                          "sockets": socket_frames})
        if not clips:
            raise ValueError("no clips")
        pages = []
        columns = page_side // tile_size
        capacity = columns * columns

        def emit(ids):
            cols = min(columns, len(ids))
            rows = math.ceil(len(ids) / cols)
            size = (cols * tile_size, rows * tile_size)
            a, b = Image.new("RGBA", size), Image.new("RGBA", size)
            for k, index in enumerate(ids):
                xy = ((k % cols) * tile_size, (k // cols) * tile_size)
                wh = tuple(tiles[index]["size"])
                a.paste(Image.frombytes("RGBA", wh, (spool / f"{index}.rgba").read_bytes()), xy)
                b.paste(Image.frombytes("RGBA", wh, (spool / f"{index}.mask").read_bytes()), xy)
            ra, rb = _png(a), _png(b)
            if max(len(ra), len(rb)) > byte_limit:
                if len(ids) == 1:
                    raise ValueError("one tile exceeds page byte budget; reduce tile_size")
                mid = len(ids) // 2
                emit(ids[:mid])
                emit(ids[mid:])
                return
            page = len(pages)
            paths = [f"page-{page:05d}.png", f"page-{page:05d}.mask.png"]
            for filename, data in zip(paths, (ra, rb)):
                (package / filename).write_bytes(data)
            pages.append({"image": paths[0], "mask": paths[1], "size": list(size),
                          "bytes": [len(ra), len(rb)], "sha256": [_digest(ra), _digest(rb)]})
            for k, index in enumerate(ids):
                tiles[index]["page"] = page
                tiles[index]["rect"] = [(k % cols) * tile_size, (k // cols) * tile_size, *tiles[index]["size"]]

        for start in range(0, len(tiles), capacity):
            emit(list(range(start, min(start + capacity, len(tiles)))))
        manifest = {"schema": SCHEMA, "cell": list(cell), "pivotPx": list(pivot),
                    "pixelsPerMeter": pixels_per_meter, "tileSize": tile_size,
                    "pageSideLimit": page_side, "pageByteLimit": byte_limit,
                    "metadata": metadata or {}, "pages": pages, "tiles": tiles,
                    "frames": frames, "clips": clips}
        (package / "atlas.json").write_text(json.dumps(manifest, ensure_ascii=False,
            sort_keys=True, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        if destination.exists():
            raise FileExistsError(destination)
        os.rename(package, destination)
    return manifest


def reconstruct_frame(package, frame_index):
    """Reconstruct an exact frame pair; verify referenced PNGs and tile digests."""
    package = Path(package)
    m = json.loads((package / "atlas.json").read_text(encoding="utf-8"))
    if m["schema"] != SCHEMA:
        raise ValueError("unsupported atlas schema")
    width, height = m["cell"]
    edge = m["tileSize"]
    if not (1 <= width <= MAX_FRAME and 1 <= height <= MAX_FRAME and 1 <= edge <= 2048):
        raise ValueError("invalid cell or tile size")
    if not 0 <= frame_index < len(m["frames"]):
        raise ValueError("invalid frame index")
    out = [Image.new("RGBA", (width, height)), Image.new("RGBA", (width, height))]
    cache, seen = {}, set()
    for x, y, index in m["frames"][frame_index]["tiles"]:
        if (x, y) in seen or x % edge or y % edge or not (0 <= x < width and 0 <= y < height):
            raise ValueError("overlapping or invalid tile placement")
        seen.add((x, y))
        if not 0 <= index < len(m["tiles"]):
            raise ValueError("invalid tile index")
        t = m["tiles"][index]
        if t["size"] != [min(edge, width-x), min(edge, height-y)]:
            raise ValueError("incorrect tile extent")
        p = t["page"]
        if not 0 <= p < len(m["pages"]):
            raise ValueError("invalid page index")
        if p not in cache:
            pg = m["pages"][p]
            if not all(1 <= v <= min(MAX_PAGE, m["pageSideLimit"]) for v in pg["size"]):
                raise ValueError("invalid page dimensions")
            cache[p] = []
            for k, filename in enumerate((pg["image"], pg["mask"])):
                if Path(filename).name != filename:
                    raise ValueError("invalid page path")
                data = (package / filename).read_bytes()
                if len(data) != pg["bytes"][k] or len(data) > m["pageByteLimit"] or _digest(data) != pg["sha256"][k]:
                    raise ValueError("corrupt page")
                with Image.open(io.BytesIO(data)) as im:
                    if im.mode != "RGBA" or list(im.size) != pg["size"]:
                        raise ValueError("invalid page image")
                    cache[p].append(im.copy())
        rx, ry, rw, rh = t["rect"]
        if [rw, rh] != t["size"] or rx < 0 or ry < 0 or rx+rw > cache[p][0].width or ry+rh > cache[p][0].height:
            raise ValueError("invalid atlas rectangle")
        for k, digest in enumerate((t["rgbaSha256"], t["maskSha256"])):
            tile = cache[p][k].crop((rx, ry, rx+rw, ry+rh))
            if _digest(tile.tobytes()) != digest:
                raise ValueError("corrupt tile")
            out[k].paste(tile, (x, y))
    return tuple(out)
