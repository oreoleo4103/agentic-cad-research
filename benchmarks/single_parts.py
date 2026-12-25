"""Benchmark: single parts. Locally synthesized tasks (no downloads needed).

Each task: id, kind='part', prompt, params (ground-truth dims), required features.
verify() executes nothing itself (bench.py already ran the code) — it checks the
report against the spec: bbox within tolerance, single valid solid.
"""
from __future__ import annotations

TOL = 0.5  # mm


def tasks() -> list[dict]:
    out = []
    shapes = [
        ("plate", "A flat rectangular plate {w} x {d} x {h} mm with a {hole} mm through-hole in the centre"),
        ("box", "An open-top box, outer {w} x {d} x {h} mm, wall 2 mm"),
        ("flange", "A cylindrical flange, diameter {w} mm, thickness {h} mm, central hole {hole} mm"),
        ("lbracket", "An L-bracket: two legs {w} mm and {d} mm long, {h} mm thick, joined at a right angle"),
    ]
    i = 0
    for name, tmpl in shapes:
        for w, d, h, hole in [(40, 30, 6, 5), (60, 40, 10, 8), (80, 50, 4, 10), (30, 25, 8, 3)]:
            i += 1
            out.append({"id": f"{name}-{i}", "kind": "part",
                        "prompt": tmpl.format(w=w, d=d, h=h, hole=hole),
                        "params": {"w": w, "d": d, "h": h, "hole": hole}, "shape": name})
    return out


def verify(task: dict, report: dict) -> dict:
    if not report.get("ok"):
        return {"score": 0.0, "reason": report.get("error", "exec failed")[:200]}
    p = task["params"]
    size = report.get("bbox") or [0, 0, 0]
    exp = {"plate": [p["w"], p["d"], p["h"]], "box": [p["w"], p["d"], p["h"]],
           "flange": [p["w"], p["w"], p["h"]], "lbracket": [p["w"], p["d"], p["h"]]}[task["shape"]]
    dims_ok = all(abs(size[k] - exp[k]) <= TOL for k in range(3))
    single = report.get("solids") == 1
    valid = report.get("valid", False)
    score = 0.0
    if dims_ok:
        score += 0.6
    if single and valid:
        score += 0.4
    return {"score": round(score, 3), "bbox": size, "dims_ok": dims_ok,
            "single_valid": bool(single and valid)}


def summarize(rows: list[dict]) -> dict:
    n = max(1, len(rows))
    return {"n": len(rows),
            "exec_rate": round(sum(1 for r in rows if r.get("exec_ok")) / n, 3),
            "mean_score": round(sum(r.get("score", 0) for r in rows) / n, 3),
            "dims_ok_rate": round(sum(1 for r in rows if r.get("dims_ok")) / n, 3)}
