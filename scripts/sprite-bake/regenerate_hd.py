"""BAKER.04c: frozen regeneration batch; outputs are staging, not catalogue publication."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
STORE = HERE.parent.parent

def git_head(root):
    return subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()

def save_json(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(path)

def choose(rows, expected):
    if any(not row.get("ok") for row in rows):
        raise ValueError("Legacy plan has failed rows; resolve them before freezing the batch")
    low = [r for r in rows if r["masterPpm"] < 64]
    keys = [r["id"] for r in low]
    if len(keys) != expected or len(set(keys)) != expected:
        raise ValueError(f"Expected {expected} unique low-resolution masters, found {len(keys)}; review scope")
    if any(not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", k) for k in keys):
        raise ValueError("Unsafe model ID")
    return sorted(low, key=lambda r: r["id"])

def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024*1024), b""):
            h.update(chunk)
    return h.hexdigest()

def inventory(root):
    files = sorted(p for p in root.rglob("*") if p.is_file())
    return {p.relative_to(root).as_posix(): digest(p) for p in files}

def inspect_stage(root, row):
    from PIL import Image
    from large_atlas import reconstruct_frame
    base = root / ("glb-" + row["collection"])
    doc = json.loads((base / (row["id"] + ".sprites2d.json")).read_text())
    if doc["pixelsPerMeter"]["master"] != 64 or doc["pixelsPerMeter"]["rts"] != 32:
        raise ValueError("Expected 64/32 px per metre")
    groups = {"static", "atlases"}
    if doc["source"].get("destroyed"):
        groups.add("destroyed")
    if doc["source"].get("damagedLight"):
        groups.add("damagedLight")
    required_views = {"side", "top", "iso"}
    masters = doc.get("masterAtlases", [])
    if not masters:
        raise ValueError("Missing tiled master atlas")
    for group in groups:
        entries = doc.get(group, [])
        if not entries or not required_views.issubset({e["view"] for e in entries}):
            raise ValueError("Missing runtime views: " + group)
        for e in entries:
            if e["pixelsPerMeter"] != 32:
                raise ValueError("Wrong runtime scale")
            for kind in ("atlas", "mask"):
                p = (base / e[kind]).resolve()
                if not p.is_relative_to(base.resolve()):
                    raise ValueError("Path outside staging collection")
                if p.stat().st_size > 350 * 1024:
                    raise ValueError("Runtime PNG exceeds budget")
                with Image.open(p) as im:
                    if max(im.size) > 4096:
                        raise ValueError("Runtime image exceeds page dimensions")
    for m in masters:
        p = (base / m["manifest"]).resolve()
        if not p.is_relative_to(base.resolve()):
            raise ValueError("Master path outside collection")
        atlas = json.loads(p.read_text())
        if atlas["pixelsPerMeter"] != 64 or not atlas["frames"]:
            raise ValueError("Invalid master scale or frames")
        for i in range(len(atlas["frames"])):
            reconstruct_frame(p.parent, i)
    for layer in ("static", "destroyed", "damagedlight"):
        if (layer == "static" or (layer == "destroyed" and "destroyed" in groups)
                or (layer == "damagedlight" and "damagedLight" in groups)):
            if not required_views.issubset({m["view"] for m in masters if m["layer"] == layer}):
                raise ValueError("Missing master views: " + layer)
    return {"files": inventory(root), "masterAtlases": len(masters), "source": doc["source"]}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--engine", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--execute", action="store_true", help="Run the frozen batch; default only discovers")
    p.add_argument("--timeout", type=int, default=3600, help="Seconds per model")
    args = p.parse_args()
    engine, out = args.engine.resolve(), args.out.resolve()
    if any(out.is_relative_to(root) for root in (engine, STORE.resolve())):
        p.error("Output must be outside both checkouts")
    if args.timeout <= 0:
        p.error("Timeout must be positive")
    env = dict(os.environ, WARLIKE_ENGINE=str(engine))
    for k in ("WARLIKE_FORCE_PPM", "WARLIKE_SKIP", "WARLIKE_FRAME_PAD", "WARLIKE_HD_PILOT", "WARLIKE_OUT"):
        env.pop(k, None)
    pins = {"engine": git_head(engine), "store": git_head(STORE)}
    freeze = out / "batch.json"
    if not args.execute:
        out.mkdir(parents=True, exist_ok=False)
        subprocess.run([sys.executable, str(HERE / "plan_all.py"), "--json", str(out / "legacy-plan.json")],
                       env=env, check=True)
        rows = choose(json.loads((out / "legacy-plan.json").read_text()), 38)
        save_json(freeze, {"schema": "warlike.baker04c.batch.v1", "pins": pins, "models": rows})
        print("Frozen 38 models; review batch.json before --execute")
        return 0
    batch = json.loads(freeze.read_text())
    if batch.get("schema") != "warlike.baker04c.batch.v1" or batch["pins"] != pins:
        raise ValueError("Batch schema or source commits changed")
    rows = choose(batch["models"], 38)
    models_dir = out / "models"
    logs = out / "logs"
    models_dir.mkdir(exist_ok=True)
    logs.mkdir(exist_ok=True)
    report = {}
    for row in rows:
        key = row["id"]
        dest = models_dir / key
        try:
            if not dest.exists():
                with (logs / (key + ".log")).open("w") as log:
                    subprocess.run([sys.executable, str(HERE / "bake_masters.py"), key],
                        env=dict(env, WARLIKE_HD_PILOT="1", WARLIKE_OUT=str(dest)),
                        stdout=log, stderr=subprocess.STDOUT, check=True, timeout=args.timeout)
            report[key] = {"status": "staged", **inspect_stage(dest, row)}
        except Exception as exc:
            report[key] = {"status": "failed", "error": str(exc)}
        save_json(out / "report.json", {"pins": pins, "models": report})
        print(key, report[key]["status"], flush=True)
    good = sum(r["status"] == "staged" for r in report.values())
    print(f"{good}/38 staged; independent visual/runtime certification remains mandatory")
    return 0 if good == 38 else 1

if __name__ == "__main__":
    sys.exit(main())
