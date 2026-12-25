"""Benchmark runner: python common/harness/bench.py <approach> <benchmark> [--n N] [--offline]

Loads benchmarks/<benchmark>.py (tasks() + verify(task, report)), runs the approach's
generate(task, llm) on each task, executes the generated code sandboxed, verifies,
and writes results/<approach>__<benchmark>.json plus a row in results/summary.jsonl.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "common" / "harness"))

from run_code import run_generated  # noqa: E402


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def offline_generate(task: dict, llm) -> str:
    """Canned generator for smoke-testing the harness without an API key."""
    if task.get("kind") == "assembly":
        return '''from build123d import *
base = Box(40, 40, 6, align=(Align.CENTER, Align.CENTER, Align.MIN))
lid = Box(60, 10, 6, align=(Align.MIN, Align.CENTER, Align.MIN))
RevoluteJoint("hinge", base, axis=Axis((0, 20, 6), (1, 0, 0)), angular_range=(0, 90))
RigidJoint("pin", lid, joint_location=Location((0, 0, 0)))
joints = [{"parent": "base:hinge", "child": "lid:pin", "angle": 30}]
bodies = {"base": base, "lid": lid}
'''
    p = task["params"]
    return f'''from build123d import *
w = {p["w"]}  # width
d = {p["d"]}  # depth
h = {p["h"]}  # height
part = Box(w, d, h, align=(Align.CENTER, Align.CENTER, Align.MIN))
'''


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("approach")
    ap.add_argument("benchmark")
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--model", default=None, help="executor model override")
    args = ap.parse_args()

    bench = load_module(ROOT / "benchmarks" / f"{args.benchmark}.py", f"bench_{args.benchmark}")
    tasks = bench.tasks()[: args.n]

    approach_dir = ROOT / "approaches" / args.approach
    approach = load_module(approach_dir / "approach.py", f"approach_{args.approach}")

    llm = None
    if not args.offline:
        from llm import LLM
        llm = LLM()

    rows, total_cost, t0 = [], 0.0, time.time()
    for i, task in enumerate(tasks):
        try:
            if args.offline:
                code, cost, model = offline_generate(task, None), 0.0, "offline-stub"
            elif hasattr(approach, "run_task"):
                code, cost, model = approach.run_task(task, llm, args.model)
            else:
                code, cost, model = approach.generate(task, llm), 0.0, getattr(approach, "MODEL", "?")
        except Exception as e:  # noqa: BLE001
            rows.append({"task": task.get("id", i), "ok": False, "gen_error": f"{type(e).__name__}: {e}"})
            continue
        total_cost += cost
        report = run_generated(code)
        verdict = bench.verify(task, report)
        rows.append({"task": task.get("id", i), "exec_ok": report.get("ok"),
                     "error": report.get("error"), **verdict})
        print(f"[{i + 1}/{len(tasks)}] {task.get('id', i)}: exec={report.get('ok')} "
              f"score={verdict.get('score')}", flush=True)

    summary = bench.summarize(rows) if hasattr(bench, "summarize") else {
        "n": len(rows), "exec_rate": sum(1 for r in rows if r.get("exec_ok")) / max(1, len(rows)),
        "mean_score": sum(r.get("score", 0) for r in rows) / max(1, len(rows))}
    out = {"approach": args.approach, "benchmark": args.benchmark, "n": len(tasks),
           "offline": args.offline, "cost_usd": round(total_cost, 6),
           "wall_s": round(time.time() - t0, 1), "summary": summary, "rows": rows}
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / f"{args.approach}__{args.benchmark}.json").write_text(json.dumps(out, indent=2))
    with open(ROOT / "results" / "summary.jsonl", "a") as f:
        f.write(json.dumps({"approach": args.approach, "benchmark": args.benchmark,
                            "cost_usd": out["cost_usd"], "summary": summary}) + "\n")
    print(json.dumps({"approach": args.approach, "benchmark": args.benchmark, "summary": summary}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
