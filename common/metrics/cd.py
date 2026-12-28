"""Parent-side wrapper: compute Text2CAD-Bench-style CD for generated code vs a
reference STL, in the build123d venv (numpy lives there, not in the parent)."""
from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VENV_PYTHON = Path("/home/leo/Documents/projects/agentic-cad-pipeline/app/server/.venv/bin/python")
CD_CHILD = ROOT / "common" / "harness" / "cd_child.py"


def compute_cd(code: str, ref_stl: str | Path, workdir: Path | None = None) -> dict:
    """Run generated build123d code and score it against ref_stl with CD.

    Returns {"ok": bool, "cd": float|None, "cd_x1e3": float|None, "stl": path|None, ...}.
    If workdir is given, the generated STL is kept at workdir/"gen.stl".
    """
    own = workdir is None
    td = workdir or Path(tempfile.mkdtemp(prefix="cd_"))
    td.mkdir(parents=True, exist_ok=True)
    gen = td / "gen.py"
    gen.write_text(code)
    out_stl = td / "gen.stl"
    try:
        proc = subprocess.run(
            [str(VENV_PYTHON), str(CD_CHILD), str(gen), str(ref_stl), str(out_stl)],
            capture_output=True, text=True, timeout=180, cwd=td,
        )
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "cd timeout after 180s", "stl": None}
    for line in proc.stdout.splitlines():
        if line.startswith("__CD__"):
            rep = json.loads(line[len("__CD__"):])
            rep["stl"] = str(out_stl) if out_stl.exists() else None
            return rep
    return {"ok": False, "error": "cd child crashed", "stderr": proc.stderr[-1500:], "stl": None}
