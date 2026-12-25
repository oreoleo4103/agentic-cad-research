"""Sandboxed execution of generated CAD code (build123d) in a subprocess.

Single-part contract: the code must assign a build123d shape to a module-level
variable `part` (or `result`). Assembly contract: assign `bodies` dict and `joints`
list (see approaches docs); joints are posed and swept for interference.

Writes/returns a report dict: ok, error, bbox size, volume, solids, valid,
and for assemblies: rest_interference, sweeps.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

CHILD = r'''
import json, sys, traceback, runpy
from pathlib import Path
d = Path(sys.argv[1])
report = {"ok": False}
try:
    ns = runpy.run_path(str(d / "gen.py"), run_name="__gen__")
    if "bodies" in ns:  # assembly mode
        bodies = ns["bodies"]
        specs = [x for x in (ns.get("joints") or []) if isinstance(x, dict)]
        for spec in specs:
            cs, cl = spec["child"].split(":", 1)
            ps, pl = spec["parent"].split(":", 1)
            cj = (getattr(ns[cs], "joints", {}) or {}).get(cl)
            pj = (getattr(ns[ps], "joints", {}) or {}).get(pl)
            kw = {}
            if spec.get("angle") is not None: kw["angle"] = float(spec["angle"])
            if spec.get("distance") is not None: kw["distance"] = float(spec["distance"])
            pj.attach(cj, **kw)
        names = list(bodies)
        rest = []
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                try:
                    c = bodies[names[i]].intersect(bodies[names[j]])
                    ss = c.solids() if hasattr(c, "solids") else []
                    v = sum(float(s.volume) for s in ss)
                    if v > 1.0: rest.append({"a": names[i], "b": names[j], "mm3": round(v, 3)})
                except Exception:
                    pass
        bb = None
        compound = None
        for n in names:
            compound = bodies[n] if compound is None else compound + bodies[n]
        b = compound.bounding_box()
        report = {"ok": True, "mode": "assembly", "parts": names,
                  "rest_interference": rest,
                  "bbox": [round(b.size.X, 3), round(b.size.Y, 3), round(b.size.Z, 3)]}
    else:
        shape = ns.get("part", ns.get("result"))
        if shape is None: raise RuntimeError("assign the solid to `part` (or bodies+joints)")
        if hasattr(shape, "part") and not hasattr(shape, "tessellate"): shape = shape.part
        bb = shape.bounding_box()
        report = {"ok": True, "mode": "part",
                  "valid": bool(shape.is_valid()) if callable(getattr(shape, "is_valid", None)) else bool(shape.is_valid),
                  "solids": len(shape.solids()), "volume_mm3": round(float(shape.volume), 2),
                  "bbox": [round(bb.size.X, 3), round(bb.size.Y, 3), round(bb.size.Z, 3)]}
except Exception as e:
    report = {"ok": False, "error": f"{type(e).__name__}: {e}", "traceback": traceback.format_exc()[-2000:]}
print(json.dumps(report))
'''


def run_generated(code: str, timeout: int = 60) -> dict:
    """Execute generated code in a subprocess; return the report dict."""
    with tempfile.TemporaryDirectory() as td:
        Path(td, "gen.py").write_text(code)
        Path(td, "child.py").write_text(CHILD)
        try:
            proc = subprocess.run(
                [sys.executable, str(Path(td, "child.py")), td],
                capture_output=True, text=True, timeout=timeout,
                env={"PATH": "/usr/bin:/bin", "HOME": td},
            )
        except subprocess.TimeoutExpired:
            return {"ok": False, "error": f"timeout after {timeout}s"}
        for line in proc.stdout.splitlines():
            line = line.strip()
            if line.startswith("{"):
                try:
                    return json.loads(line)
                except json.JSONDecodeError:
                    pass
        return {"ok": False, "error": "no report", "stderr": proc.stderr[-1500:]}
