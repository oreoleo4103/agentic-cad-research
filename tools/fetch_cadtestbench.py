"""Fetch CADTestBench (HF dimitrismallis/CADTestBench) + CADPrompt ground-truth STLs.

    python tools/fetch_cadtestbench.py                 # default revision (latest, v1.2)
    python tools/fetch_cadtestbench.py --revision v1.0

Writes:
    data/cadtestbench/{abstract,detailed}.json
        [{sample_id, prompt, gt_stl, gt_bbox, cadtests: [{cadtest_id, ...}]}]
    data/cadtestbench/gt/{sample_id}.stl     (from Kamel773/CAD_Code_Generation CADPrompt)

Prompts/tests come from the public HF dataset via the datasets-server rows API
(no `datasets` dependency). Ground truth: CADTestBench's 200 programs are CADPrompt
items (same ids), whose Ground_Truth.stl is public on GitHub.
"""
from __future__ import annotations

import json
import struct
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "cadtestbench"
DATASET = "dimitrismallis/CADTestBench"
ROWS = "https://datasets-server.huggingface.co/rows"
GT_URL = ("https://raw.githubusercontent.com/Kamel773/CAD_Code_Generation/main/"
          "CADPrompt/{sid}/Ground_Truth.stl")


def _get_json(u: str, tries: int = 6) -> dict:
    import time
    for k in range(tries):
        try:
            return json.loads(urllib.request.urlopen(u, timeout=60).read())
        except urllib.error.HTTPError as e:
            if e.code == 429 and k < tries - 1:
                time.sleep(5 * (k + 1))
                continue
            raise


def api_rows(config: str, split: str, revision: str) -> list[dict]:
    import time
    out, offset = [], 0
    while True:
        u = (f"{ROWS}?dataset={DATASET}&config={config}&split={split}"
             f"&offset={offset}&length=100&revision={revision}")
        d = _get_json(u)
        rows = [r["row"] for r in d.get("rows", [])]
        out.extend(rows)
        total = d.get("num_rows_total", len(out))
        if not rows or len(out) >= total:
            return out
        offset += len(rows)
        time.sleep(1)


def stl_bbox(path: Path) -> list[float]:
    raw = path.read_bytes()
    if raw[:5].lower() == b"solid" and b"facet" in raw[:512]:
        pts = []
        for line in raw.decode("utf-8", "replace").splitlines():
            p = line.split()
            if len(p) == 4 and p[0] == "vertex":
                pts.append(tuple(map(float, p[1:4])))
    else:
        n = struct.unpack("<I", raw[80:84])[0]
        pts = []
        for i in range(n):
            base = 84 + 50 * i + 12
            for k in range(3):
                x, y, z = struct.unpack("<3f", raw[base + 12 * k: base + 12 * k + 12])
                pts.append((x, y, z))
    xs, ys, zs = zip(*pts)
    return [round(max(xs) - min(xs), 3), round(max(ys) - min(ys), 3), round(max(zs) - min(zs), 3)]


def main() -> int:
    revision = "main"
    if "--revision" in sys.argv:
        revision = sys.argv[sys.argv.index("--revision") + 1]
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "gt").mkdir(exist_ok=True)
    for split in ("abstract", "detailed"):
        samples = api_rows("samples", split, revision)
        tests = api_rows("cadtests", split, revision)
        by_id: dict[str, list[dict]] = {}
        for t in tests:
            by_id.setdefault(t["sample_id"], []).append({
                "cadtest_id": t.get("cadtest_id"),
                "cadtest_description": t.get("cadtest_description"),
                "cadtest_code": t.get("cadtest_code"),
                "cadtest_type": t.get("cadtest_type"),
                "requirement_id": t.get("requirement_id"),
                "requirement_description": t.get("requirement_description"),
            })
        out = []
        for s in samples:
            sid = s["sample_id"]
            gt = DATA / "gt" / f"{sid}.stl"
            if not gt.exists():
                try:
                    gt.write_bytes(urllib.request.urlopen(GT_URL.format(sid=sid), timeout=60).read())
                except Exception as e:
                    print(f"  GT missing for {sid}: {e}")
            rec = {"sample_id": sid, "prompt": s["prompt"],
                   "gt_stl": str(gt) if gt.exists() else None,
                   "cadtests": by_id.get(sid, [])}
            if gt.exists():
                rec["gt_bbox"] = stl_bbox(gt)
            out.append(rec)
        (DATA / f"{split}.json").write_text(json.dumps(out, indent=1))
        n_gt = sum(1 for r in out if r.get("gt_stl"))
        print(f"{split}: {len(out)} samples, {n_gt} with GT stl, "
              f"{sum(len(r['cadtests']) for r in out)} cadtests (revision {revision})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
