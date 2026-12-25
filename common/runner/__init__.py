"""Thin wrapper around the main pipeline's sandboxed runner.

The pipeline (agentic-cad-pipeline/app/server/cadpipe/runner.py + runner_child.py)
executes part.py in a subprocess and writes report.json. This package re-exports
the pieces the lab harness needs so benchmarks can reuse the exact same execution
semantics, while common/harness/exec_child.py provides the lighter in-lab executor.
"""
from __future__ import annotations

from pathlib import Path

PIPELINE_SERVER = Path("/home/leo/Documents/projects/agentic-cad-pipeline/app/server")
VENV_PYTHON = PIPELINE_SERVER / ".venv" / "bin" / "python"


def execute_code(code: str, mode: str, timeout: int = 60) -> dict:
    """Run generated build123d code sandboxed (venv python, network blocked, timeout).

    mode: "part" (code assigns `part`) or "assembly" (code assigns `bodies` + joints).
    Returns the report dict from common/harness/exec_child.py. Used both by the
    harness and by approaches that execute candidate code themselves (consensus,
    repair loops).
    """
    import json
    import os
    import subprocess
    import tempfile

    exec_child = Path(__file__).resolve().parents[1] / "harness" / "exec_child.py"
    with tempfile.TemporaryDirectory(prefix="cadbench_") as td:
        code_file = Path(td) / "gen.py"
        code_file.write_text(code)
        env = {k: v for k, v in os.environ.items() if k not in ("OPENROUTER_API_KEY", "MISTRAL_API_KEY")}
        try:
            proc = subprocess.run(
                [str(VENV_PYTHON), str(exec_child), mode, str(code_file)],
                capture_output=True, text=True, timeout=timeout, cwd=td, env=env,
            )
        except subprocess.TimeoutExpired:
            return {"ok": False, "error": f"timeout after {timeout}s"}
    for line in proc.stdout.splitlines():
        if line.startswith("__REPORT__"):
            return json.loads(line[len("__REPORT__"):])
    return {"ok": False, "error": "executor crashed", "stderr": proc.stderr[-2000:]}


def pipeline_report(part_dir: Path, printer: dict | None = None, timeout: int = 300) -> dict:
    """Run the pipeline's own runner_child on <part_dir>/part.py and return its report."""
    import json
    import subprocess
    import sys

    proc = subprocess.run(
        [sys.executable, "-m", "cadpipe.runner_child", str(part_dir), json.dumps(printer or {})],
        cwd=PIPELINE_SERVER, capture_output=True, text=True, timeout=timeout,
    )
    report_file = part_dir / "out" / "report.json"
    if report_file.exists():
        return json.loads(report_file.read_text())
    return {"ok": False, "error": "runner crashed", "traceback": proc.stderr[-4000:]}
