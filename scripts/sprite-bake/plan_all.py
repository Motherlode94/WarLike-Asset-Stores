"""Dry plan of every master model of the Engine checkout (no browser, no image): does the Sprite Baker pipeline cover it?

For each warlike.master-models.v1 collection (military, civil, agricultural, rail, naval, air, sci-fi, structures...) it runs
bake_masters.plan_model and reports: layers, clips, number of capture jobs, the master / Engine scales actually reachable,
and the models whose master falls below 64 px/m because Engine's Sprite Baker captures at most 2048 px per frame.
Layer GLBs are written to <Engine>/.sprite-bake-layers (temporary, never committed).

Usage: WARLIKE_ENGINE=<Engine checkout> python3 scripts/sprite-bake/plan_all.py [--json out.json]
Exit code 1 when a model cannot be planned."""
from __future__ import annotations

import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bake_masters as B  # noqa: E402


def main(argv):
    meta = B.load_meta()
    rows = []
    for key, mt in meta.items():
        try:
            plan, glb, clips, cams, sockets, layers, node_layer, rings = B.plan_model(key, mt)
            rows.append({"id": key, "collection": mt[0], "ok": True, "layers": list(layers), "clips": len(clips),
                         "jobs": sum(len(v["jobs"]) for v in plan["variants"]), "masterPpm": B.MASTER_PPM, "rtsPpm": B.RTS_PPM,
                         "maxFramePx": max(max(c["width"], c["height"]) for c in cams.values()), "sockets": len(sockets)})
        except Exception as e:  # noqa: BLE001 - reported per model
            rows.append({"id": key, "collection": mt[0], "ok": False, "error": f"{type(e).__name__}: {e}"[:200]})
    ok = [r for r in rows if r["ok"]]
    print(f"{len(rows)} masters, {len(ok)} planned, {len(rows) - len(ok)} failed")
    per = collections.defaultdict(lambda: collections.Counter())
    for r in ok:
        per[r["collection"]][r["masterPpm"]] += 1
    for c, cnt in sorted(per.items()):
        print(f"  {c}: {sum(cnt.values())} models, master px/m {dict(sorted(cnt.items(), reverse=True))}")
    low = [r["id"] for r in ok if r["masterPpm"] < 64]
    print(f"master below 64 px/m (capture frame limit 2048 px): {len(low)}")
    for r in rows:
        if not r["ok"]:
            print("  FAIL", r["id"], r["error"])
    if "--json" in argv:
        json.dump(rows, open(argv[argv.index("--json") + 1], "w"), indent=1)
    return 0 if len(ok) == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
