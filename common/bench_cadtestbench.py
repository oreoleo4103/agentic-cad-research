"""Shared loader for the CADTestBench benchmark modules (abstract / detailed splits).

Tasks come from data/cadtestbench/{split}.json (tools/fetch_cadtestbench.py), each with
a prompt and the public CADPrompt Ground_Truth.stl as reference geometry.

Metric: CD (Chamfer distance, Text2CAD-Bench protocol, x10^3 like the paper's tables),
computed in extra_metrics against the GT mesh. IR/IoU are not reported (user decision).
verify() strict pass = the generated code executed to a valid solid (plumbing check).
"""
from __future__ import annotations

import json
import os
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "cadtestbench"

MODE = "part"


def build(partition: str):
    n = int(os.environ.get("CTB_N", "50"))
    seed = int(os.environ.get("CTB_SEED", "20261228"))
    rows = json.loads((DATA / f"{partition}.json").read_text())
    if n and n < len(rows):
        rows = random.Random(seed).sample(rows, n)
    tasks = []
    for r in sorted(rows, key=lambda r: r["sample_id"]):
        t = {
            "id": r["sample_id"],
            "partition": partition,
            "prompt": (r["prompt"].replace("CADQuery", "build123d").replace("cadquery", "build123d")
                       + "\n\nUse build123d (algebra mode, `from build123d import *`), not CADQuery. "
                       "Assign the final solid to a module-level variable named `part`."),
            "ref_stl": r.get("gt_stl"),
            "source": "cadtestbench+cadprompt-gt",
        }
        if r.get("gt_bbox"):
            t["dims"] = {"bbox": r["gt_bbox"]}
        tasks.append(t)
    return tasks


def verify(task: dict, report: dict) -> tuple[bool, str]:
    if not report.get("ok"):
        return False, "execution failed: " + str(report.get("error", ""))[:200]
    return True, "exec ok (CD is the metric; see metrics)"


def extra_metrics(task: dict, report: dict, code: str) -> dict:
    from common.metrics.cd import compute_cd
    if not report.get("ok") or not task.get("ref_stl"):
        return {"cd": None, "cd_x1e3": None}
    import tempfile
    td = Path(tempfile.mkdtemp(prefix="cd_"))  # kept: bench.py copies gen.stl out of it
    rep = compute_cd(code, task["ref_stl"], workdir=td)
    return {
        "cd": rep.get("cd"),
        "cd_x1e3": rep.get("cd_x1e3"),
        "cd_ok": bool(rep.get("ok")),
        "cd_error": rep.get("error", "")[:200] if not rep.get("ok") else "",
        "stl": rep.get("stl"),
    }


def summarize(rows: list[dict]) -> dict:
    n = len(rows)
    passed = sum(1 for r in rows if r.get("ok"))
    cost = sum(r.get("cost_usd", 0.0) for r in rows)
    secs = sum(r.get("secs", 0.0) for r in rows)
    exec_ok = sum(1 for r in rows if r.get("exec_ok"))
    return {"n": n, "passed": passed, "pass_rate": round(passed / n, 3) if n else 0.0,
            "exec_ok": exec_ok, "total_cost_usd": round(cost, 4), "total_secs": round(secs, 1),
            "cost_per_task_usd": round(cost / n, 4) if n else 0.0}


def aggregate_extra(rows: list[dict]) -> dict:
    vals = [r["metrics"]["cd_x1e3"] for r in rows
            if (r.get("metrics") or {}).get("cd_x1e3") is not None]
    n = len(rows)
    if vals:
        import statistics
        agg = {"cd_mean_x1e3": round(statistics.mean(vals), 4),
               "cd_median_x1e3": round(statistics.median(vals), 4),
               "cd_min_x1e3": round(min(vals), 4), "cd_max_x1e3": round(max(vals), 4),
               "cd_n": len(vals)}
    else:
        agg = {"cd_mean_x1e3": None, "cd_n": 0}
    agg["cd_coverage"] = round(len(vals) / n, 3) if n else 0.0
    return agg
