"""Benchmark: two-part assemblies with a joint. Locally synthesized tasks.

Each task: id, kind='assembly', prompt, joint spec (type, range), expected parts.
verify(): exec ok, >=2 bodies, rest interference below 1 mm^3. The harness's child
runner poses the declared joints; sweep results can be added by the approach itself.
"""
from __future__ import annotations


def tasks() -> list[dict]:
    return [
        {"id": "hinge-lid", "kind": "assembly",
         "prompt": "A base plate 40x40x6 mm and a lid 60x10x6 mm hinged to the base's long "
                   "edge, rotating 0-90 deg about X. Pin/hinge joint, no interference.",
         "joint": {"type": "revolute", "range": [0, 90]}, "min_parts": 2},
        {"id": "slider-block", "kind": "assembly",
         "prompt": "A base rail 80x20x6 mm with a slider block 20x20x10 mm that translates "
                   "along X by 0-40 mm. Prismatic joint, 0.2 mm sliding clearance.",
         "joint": {"type": "linear", "range": [0, 40]}, "min_parts": 2},
        {"id": "snap-lid", "kind": "assembly",
         "prompt": "A box 50x40x20 mm (open top) and a lid 50x40x4 mm that snaps onto the "
                   "box rim. Rigid mate, lid sits flush on top, 0.1 mm press clearance.",
         "joint": {"type": "rigid"}, "min_parts": 2},
        {"id": "hinge-door", "kind": "assembly",
         "prompt": "A door frame plate 60x50x4 mm and a door 50x40x3 mm hinged on one "
                   "vertical edge, rotating 0-100 deg. Revolute joint about Z.",
         "joint": {"type": "revolute", "range": [0, 100]}, "min_parts": 2},
    ]


def verify(task: dict, report: dict) -> dict:
    if not report.get("ok"):
        return {"score": 0.0, "reason": report.get("error", "exec failed")[:200]}
    parts = report.get("parts") or []
    rest = report.get("rest_interference") or []
    score = 0.0
    if len(parts) >= task.get("min_parts", 2):
        score += 0.5
    if not rest:
        score += 0.5
    return {"score": round(score, 3), "parts": parts,
            "rest_interference_mm3": sum(r["mm3"] for r in rest)}


def summarize(rows: list[dict]) -> dict:
    n = max(1, len(rows))
    return {"n": len(rows),
            "exec_rate": round(sum(1 for r in rows if r.get("exec_ok")) / n, 3),
            "mean_score": round(sum(r.get("score", 0) for r in rows) / n, 3)}
