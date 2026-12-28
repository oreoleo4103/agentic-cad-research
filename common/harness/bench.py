"""Benchmark harness CLI.

Usage:
    python common/harness/bench.py <approach> <benchmark> --n N [--offline] [--seed S]

- approach   : name of a folder under approaches/ containing approach.py
- benchmark  : module name under benchmarks/ (single_parts, assemblies)
- --n N      : run the first N tasks
- --offline  : canned-generator mode (no API key needed; tests the plumbing)

Loads the approach, runs it on each task, executes the generated build123d code in a
sandboxed subprocess (venv python, 60 s timeout, network blocked), verifies, and writes
results/<approach>__<bench>.json plus appends one line to results/summary.jsonl.

Approach contract (approaches/<name>/approach.py):
    MODEL = "openrouter/model-id"            # primary model (recorded per run)
    def generate(task, llm) -> str           # returns build123d code
    # optional:
    def run_task(task, llm) -> (code, cost_usd, model)
    def canned_generate(task) -> str          # used in --offline mode if present
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

VENV_PYTHON = Path("/home/leo/Documents/projects/agentic-cad-pipeline/app/server/.venv/bin/python")
EXEC_CHILD = ROOT / "common" / "harness" / "exec_child.py"
TIMEOUT_S = 60


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_benchmark(name: str):
    return load_module(ROOT / "benchmarks" / f"{name}.py", f"bench_{name}")


def load_approach(name: str):
    return load_module(ROOT / "approaches" / name / "approach.py", f"approach_{name}")


def execute(code: str, mode: str) -> dict:
    """Run generated code sandboxed in a subprocess. Returns the child report dict."""
    from common.runner import execute_code
    return execute_code(code, mode, timeout=TIMEOUT_S)


def canned_generate(task: dict) -> str:
    """Deterministic offline generator: a box sized to the task's expected bbox.

    Exercises the full plumbing (execute + verify + results) without an API key.
    Passes tasks whose ground truth is a plain box; fails the rest (expected).
    """
    dims = task.get("dims") or {}
    if "bbox" in dims:
        x, y, z = dims["bbox"]
        return (f"from build123d import *\npart = Solid.make_box({x}, {y}, {z})\n")
    # assemblies: two touching boxes + a rigid joint, zero interference
    parts = task.get("parts") or []
    lines = ["from build123d import *"]
    names = []
    for i, p in enumerate(parts):
        x, y, z = p.get("bbox", [20, 20, 10])
        name = p.get("name", f"b{i}")
        lines.append(f"{name} = Solid.make_box({x}, {y}, {z})")
        names.append(name)
    if len(names) >= 2:
        lines.append(f"j0 = RigidJoint(label='j0', to_part={names[0]})")
        lines.append(f"j1 = RigidJoint(label='j1', to_part={names[1]}, "
                     f"joint_location=Location(({parts[0].get('bbox',[20,20,10])[0]}, 0, 0)))")
        lines.append(f"j0.attach(j1)")
    lines.append("bodies = {" + ", ".join(f'"{n}": {n}' for n in names) + "}")
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("approach")
    ap.add_argument("benchmark")
    ap.add_argument("--n", type=int, default=0, help="number of tasks (0 = all)")
    ap.add_argument("--offline", action="store_true", help="canned generator, no API key")
    ap.add_argument("--only", type=str, default="", help="comma-separated task ids to run")
    args = ap.parse_args()

    bench = load_benchmark(args.benchmark)
    approach = load_approach(args.approach)
    tasks = bench.tasks()
    if args.only:
        wanted = set(args.only.split(","))
        tasks = [t for t in tasks if t["id"] in wanted]
    if args.n:
        tasks = tasks[: args.n]

    mode = getattr(bench, "MODE", "assembly" if args.benchmark.startswith("assembl") else "part")

    llm = None
    if not args.offline:
        from common.llm import default_llm
        llm = default_llm()

    results_dir = ROOT / "results"
    artifacts = results_dir / "artifacts" / f"{args.approach}__{args.benchmark}"
    artifacts.mkdir(parents=True, exist_ok=True)
    results_dir.mkdir(exist_ok=True)

    # What the approach may see: never the ground truth (dims/volume/tolerances/GT files),
    # only id + prompt (+ part names for assemblies).
    SECRET_KEYS = {"dims", "solids", "volume_mm3", "tol", "rest_interference_max_mm3",
                   "sweep_interference_max_mm3", "mates", "ref_stl", "gt_bbox", "cadtests"}

    def task_view(task: dict) -> dict:
        v = {k: val for k, val in task.items() if k not in SECRET_KEYS}
        if "parts" in v:
            v["parts"] = [{"name": p["name"]} for p in task["parts"]]
        if "joints" in v:
            v["joints"] = [{"type": j["type"], "parent": j["parent"], "child": j["child"]}
                           for j in task["joints"]]
        return v

    rows = []
    total_cost = 0.0
    for task in tasks:
        t0 = time.time()
        cost = 0.0
        model = getattr(approach, "MODEL", "canned")
        try:
            if args.offline:
                gen = getattr(approach, "canned_generate", None) or canned_generate
                code = gen(task)
            elif hasattr(approach, "run_task"):
                code, cost, model = approach.run_task(task_view(task), llm)
            else:
                c0 = getattr(llm, "last_cost", 0.0) if llm else 0.0
                code = approach.generate(task_view(task), llm)
                cost = (getattr(llm, "last_cost", 0.0) - c0) if llm else 0.0
        except Exception as e:
            rows.append({"task_id": task["id"], "ok": False, "error": f"approach failed: {e}"})
            continue
        (artifacts / f"{task['id']}.py").write_text(code)
        report = execute(code, mode)
        try:
            ok, detail = bench.verify(task, report)
        except Exception as e:
            ok, detail = False, f"verifier error: {e}"
        extra = {}
        fn = getattr(bench, "extra_metrics", None)
        if fn is not None:
            try:
                extra = fn(task, report, code)
            except Exception as e:
                extra = {"metrics_error": str(e)}
            stl = extra.pop("stl", None) if isinstance(extra, dict) else None
            if stl and Path(stl).exists():
                import shutil
                shutil.copy(stl, artifacts / f"{task['id']}.stl")
        row = {
            "task_id": task["id"], "ok": bool(ok), "detail": detail,
            "model": model, "cost_usd": round(cost, 6),
            "secs": round(time.time() - t0, 2),
            "exec_ok": report.get("ok", False),
            "exec_error": report.get("error", "")[:500] if not report.get("ok") else "",
            "report": {k: report[k] for k in ("dims", "solids", "volume_mm3", "max_interference_mm3",
                                              "min_clearance_mm", "sweep_max_interference_mm3")
                       if k in report},
        }
        if "partition" in task:
            row["partition"] = task["partition"]
        if extra:
            row["metrics"] = extra
        rows.append(row)
        total_cost += cost
        print(f"[{args.approach}/{args.benchmark}] {task['id']}: "
              f"{'PASS' if ok else 'FAIL'} ({rows[-1]['secs']}s, ${cost:.4f}) "
              f"{detail if not ok else ''}", flush=True)
        with (results_dir / "status.jsonl").open("a") as f:  # live progress stream
            f.write(json.dumps({"ts": round(time.time(), 1), "approach": args.approach,
                                "benchmark": args.benchmark, "task_id": task["id"], "ok": bool(ok),
                                "cost_usd": round(cost, 6)}) + "\n")

    summary = bench.summarize(rows)
    agg = getattr(bench, "aggregate_extra", None)
    if agg is not None:
        try:
            summary.update(agg(rows))
        except Exception as e:
            summary["aggregate_error"] = str(e)
    out = {
        "approach": args.approach, "benchmark": args.benchmark, "offline": args.offline,
        "model": getattr(approach, "MODEL", "canned"),
        "n_tasks": len(rows), "total_cost_usd": round(total_cost, 6),
        "summary": summary, "rows": rows,
    }
    (results_dir / f"{args.approach}__{args.benchmark}.json").write_text(json.dumps(out, indent=2))
    with (results_dir / "summary.jsonl").open("a") as f:
        f.write(json.dumps({"approach": args.approach, "benchmark": args.benchmark,
                            "offline": args.offline, "model": out["model"],
                            "total_cost_usd": out["total_cost_usd"], "summary": summary}) + "\n")
    print(json.dumps({"approach": args.approach, "benchmark": args.benchmark, "summary": summary,
                      "cost_usd": round(total_cost, 4)}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
