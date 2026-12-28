"""Export a lab results file into the CADTestBench Viewer folder format.

    python tools/export_viewer.py results/<approach>__cadtestbench_abstract.json [--label myrun]

Writes eval/{YYYYMMDD_HHMMSS}_{label}_{partition}/ with config.json,
evaluation_summary.json and samples/{id}/{summary.json, generated.stl} — drag that
folder into https://cadtestbench-viewer.vercel.app/ to inspect parts (incl. failures).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import statistics
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def load_benchmark(name: str):
    spec = importlib.util.spec_from_file_location(f"bench_{name}", ROOT / "benchmarks" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("results_json")
    ap.add_argument("--label", default=None)
    ap.add_argument("--out", default=str(ROOT / "eval"))
    args = ap.parse_args()

    res = json.loads(Path(args.results_json).read_text())
    approach, bench_name = res["approach"], res["benchmark"]
    partition = bench_name.rsplit("cadtestbench_", 1)[-1] if "cadtestbench_" in bench_name else "abstract"
    label = args.label or approach
    prompts = {t["id"]: t["prompt"] for t in load_benchmark(bench_name).tasks()}
    artifacts = ROOT / "results" / "artifacts" / f"{approach}__{bench_name}"

    run_dir = Path(args.out) / f"{datetime.now():%Y%m%d_%H%M%S}_{label}_{partition}"
    samples_dir = run_dir / "samples"
    samples_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "config.json").write_text(json.dumps({
        "run_label": label, "partition": partition, "approach": approach,
        "benchmark": bench_name, "dataset": "dimitrismallis/CADTestBench@main (CADPrompt GT stl)",
        "metric": "cd_x1e3 (Text2CAD-Bench CD protocol)", "source_results": args.results_json,
    }, indent=2))

    cds = []
    for row in res["rows"]:
        sid = row["task_id"]
        sdir = samples_dir / sid
        sdir.mkdir(exist_ok=True)
        m = row.get("metrics") or {}
        cd_val = m.get("cd_x1e3")
        if cd_val is not None:
            cds.append(cd_val)
        stl_name = None
        stl_src = artifacts / f"{sid}.stl"
        if stl_src.exists():
            shutil.copy(stl_src, sdir / "generated.stl")
            stl_name = "generated.stl"
        (sdir / "summary.json").write_text(json.dumps({
            "sample_id": sid,
            "prompt_text": prompts.get(sid, ""),
            "generated_stl": stl_name,
            "evaluation_time": row.get("secs"),
            "timestamp": datetime.now().isoformat(),
            "error_message": None if row.get("exec_ok") else row.get("exec_error", ""),
            "metrics": {"cd": {"value": cd_val, "success": m.get("cd_ok", False),
                               "metadata": {"cd_raw": m.get("cd"), "ok": row.get("ok")},
                               "error": m.get("cd_error") or m.get("metrics_error")}},
        }, indent=2))

    summary = {
        "evaluation_info": {"dataset": "dimitrismallis/CADTestBench@main", "partition": partition,
                            "output_dir": str(run_dir), "timestamp": datetime.now().isoformat(),
                            "approach": approach, "benchmark": bench_name},
        "statistics": {"total_samples": len(res["rows"]),
                       "total_time_seconds": res.get("summary", {}).get("total_secs", 0.0),
                       "average_time_per_sample": round(res.get("summary", {}).get("total_secs", 0.0)
                                                        / max(1, len(res["rows"])), 3)},
        "aggregate_metrics": {"cd": {
            "mean": round(statistics.mean(cds), 4) if cds else None,
            "median": round(statistics.median(cds), 4) if cds else None,
            "std": round(statistics.stdev(cds), 4) if len(cds) > 1 else 0.0,
            "min": round(min(cds), 4) if cds else None,
            "max": round(max(cds), 4) if cds else None,
            "count": len(cds),
            "success_rate": round(len(cds) / max(1, len(res["rows"])), 3),
        }},
    }
    (run_dir / "evaluation_summary.json").write_text(json.dumps(summary, indent=2))
    print(f"wrote {run_dir}")
    print(f"drag it into https://cadtestbench-viewer.vercel.app/  (cd mean x1e3: {summary['aggregate_metrics']['cd']['mean']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
