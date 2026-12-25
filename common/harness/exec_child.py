"""Sandboxed executor child: runs generated build123d code with no network, prints a JSON report.

Usage: exec_child.py <part|assembly> <code_file.py>

The parent (bench.py) invokes this with the build123d venv interpreter in a fresh
subprocess with a timeout. Network is disabled by patching socket before runpy.

Contracts for generated code (stdlib + build123d only, no I/O):
- part mode:     assign the final solid to module-level `part` (or `result`).
- assembly mode: assign `bodies = {"name": shape, ...}` and pose joints with
                 parent_joint.attach(child_joint) at the REST pose. Joints are
                 created with to_part=<part> so each part's `.joints` dict is
                 populated (part.joints[label]).
"""
from __future__ import annotations

import json
import runpy
import sys
import traceback


def _block_network() -> None:
    """Disable outbound network without breaking library imports: wrap the methods
    that actually open connections instead of replacing the socket class."""
    import socket

    def _blocked(*a, **k):
        raise RuntimeError("network access is disabled in the benchmark sandbox")

    socket.socket.connect = _blocked  # type: ignore[assignment]
    socket.socket.connect_ex = _blocked  # type: ignore[assignment]
    socket.create_connection = _blocked  # type: ignore[assignment]
    socket.getaddrinfo = _blocked  # type: ignore[assignment]
    socket.gethostbyname = _blocked  # type: ignore[assignment]
    socket.gethostbyname_ex = _blocked  # type: ignore[assignment]


def _shape_of(obj):
    if obj is None:
        return None
    if hasattr(obj, "part") and not hasattr(obj, "tessellate"):  # BuildPart context
        obj = obj.part
    return obj


def _bbox(shape):
    bb = shape.bounding_box()
    return {"min": [bb.min.X, bb.min.Y, bb.min.Z], "max": [bb.max.X, bb.max.Y, bb.max.Z]}


def _interference(a, b) -> float:
    try:
        common = a.intersect(b)
    except Exception:
        return 0.0
    if common is None:
        return 0.0
    try:
        solids = common.solids() if hasattr(common, "solids") else []
        vols = [float(s.volume) for s in solids]
        return max(0.0, sum(vols)) if vols else max(0.0, float(getattr(common, "volume", 0.0)))
    except Exception:
        return 0.0


def run_part(path: str) -> dict:
    ns = runpy.run_path(path, run_name="__bench__")
    shape = _shape_of(ns.get("part", ns.get("result")))
    if shape is None:
        return {"ok": False, "error": "code must assign the final solid to `part`"}
    bb = _bbox(shape)
    return {
        "ok": True,
        "bbox": bb,
        "dims": [bb["max"][i] - bb["min"][i] for i in range(3)],
        "solids": len(shape.solids()),
        "volume_mm3": round(float(shape.volume), 3),
        "area_mm2": round(float(shape.area), 3),
    }


def run_assembly(path: str) -> dict:
    ns = runpy.run_path(path, run_name="__bench__")
    bodies = ns.get("bodies")
    if not isinstance(bodies, dict) or not bodies:
        return {"ok": False, "error": "code must assign `bodies = {name: shape, ...}`"}
    report: dict = {"ok": True, "bodies": {}, "joints": [], "interference_mm3": {}}
    shapes = {}
    for name, obj in bodies.items():
        shape = _shape_of(obj)
        if shape is None:
            return {"ok": False, "error": f"body {name!r} is not a shape"}
        shapes[name] = shape
        bb = _bbox(shape)
        joints = []
        for label, joint in (getattr(shape, "joints", None) or {}).items():
            joints.append({
                "owner": name,
                "label": label,
                "type": type(joint).__name__,
                "angular_range": list(getattr(joint, "angular_range", []) or []),
                "linear_range": (list(getattr(joint, "linear_range", []) or [])
                                 if getattr(joint, "linear_range", None) else None),
            })
        report["joints"].extend(joints)
        report["bodies"][name] = {
            "bbox": bb,
            "dims": [bb["max"][i] - bb["min"][i] for i in range(3)],
            "solids": len(shape.solids()),
            "volume_mm3": round(float(shape.volume), 3),
            "joints": [j["label"] for j in joints],
        }
    names = list(shapes)
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            vol = _interference(shapes[names[i]], shapes[names[j]])
            report["interference_mm3"][f"{names[i]}|{names[j]}"] = round(vol, 4)
    report["max_interference_mm3"] = max(report["interference_mm3"].values(), default=0.0)
    return report


def main() -> int:
    mode, path = sys.argv[1], sys.argv[2]
    _block_network()
    try:
        report = run_part(path) if mode == "part" else run_assembly(path)
    except Exception:
        report = {"ok": False, "error": traceback.format_exc(limit=8)[-2000:]}
    print("__REPORT__" + json.dumps(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
