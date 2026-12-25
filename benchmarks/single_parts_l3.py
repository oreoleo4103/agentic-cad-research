"""single_parts_l3 benchmark: fillet/chamfer (advanced-feature) text-to-part tasks.

Same schema/verify as single_parts (bbox +-0.5 mm, solids, volume +-3%), but the tasks
need fillet/chamfer ops — Text2CAD-Bench L3 territory where public SOTA IR is 4-35%.
MODE = "part". Ground truth measured from reference build123d impls.
"""
from __future__ import annotations

MODE = "part"
TASKS = [
  {
    "id": "fillet_plate",
    "prompt": "A plate 60 x 40 x 8 mm with all four vertical edges filleted with radius 3 mm.",
    "dims": {
      "bbox": [
        60.0,
        40.0,
        8.0
      ]
    },
    "solids": 1,
    "volume_mm3": 19138.195
  },
  {
    "id": "chamfer_plate",
    "prompt": "A plate 50 x 30 x 10 mm with the four top perimeter edges chamfered 2 mm (45 deg).",
    "dims": {
      "bbox": [
        50.0,
        30.0,
        10.0
      ]
    },
    "solids": 1,
    "volume_mm3": 14690.667
  },
  {
    "id": "fillet_boss",
    "prompt": "A flanged boss: flange cylinder diameter 40, height 10; boss cylinder diameter 20, height 15 on top (total height 25). The circular edge where the boss meets the flange top is filleted radius 2 mm.",
    "dims": {
      "bbox": [
        40.0,
        40.0,
        25.0
      ]
    },
    "solids": 1,
    "volume_mm3": 17229.643
  },
  {
    "id": "chamfer_nozzle",
    "prompt": "A conical nozzle (frustum): height 25, base radius 20, tip radius 8. The circular tip edge (radius 8 at z=25) is chamfered 1.5 mm.",
    "dims": {
      "bbox": [
        40.0,
        40.0,
        25.0
      ]
    },
    "solids": 1,
    "volume_mm3": 16287.109
  },
  {
    "id": "fillet_pocket",
    "prompt": "A box 60 x 40 x 20 with a pocket 40 x 20 x 12 cut from the top (pocket floor at z=8). The four bottom edges of the pocket are filleted radius 2 mm.",
    "dims": {
      "bbox": [
        60.0,
        40.0,
        20.0
      ]
    },
    "solids": 1,
    "volume_mm3": 38499.941
  },
  {
    "id": "fillet_cyl",
    "prompt": "A cylinder radius 18, height 14, with the circular top rim edge filleted radius 2.5 mm.",
    "dims": {
      "bbox": [
        36.0,
        36.0,
        14.0
      ]
    },
    "solids": 1,
    "volume_mm3": 14103.277
  },
  {
    "id": "chamfer_all_top",
    "prompt": "A box 40 x 40 x 12 with the four top perimeter edges chamfered 1.5 mm.",
    "dims": {
      "bbox": [
        40.0,
        40.0,
        12.0
      ]
    },
    "solids": 1,
    "volume_mm3": 19024.5
  },
  {
    "id": "fillet_channel",
    "prompt": "A U-channel: outer 50 x 40 x 24, base 6 thick, walls 6 thick, opening +Z (full 50 mm length in X). The two inner bottom edges (where the walls meet the base, at z=6) are filleted radius 3 mm.",
    "dims": {
      "bbox": [
        50.0,
        40.0,
        24.0
      ]
    },
    "solids": 1,
    "volume_mm3": 22993.142
  },
  {
    "id": "chamfer_cone_base",
    "prompt": "A frustum cone: base radius 18, tip radius 9, height 22. The circular base edge (radius 18 at z=0) is chamfered 2 mm.",
    "dims": {
      "bbox": [
        34.4855,
        34.4855,
        22.0
      ]
    },
    "solids": 1,
    "volume_mm3": 12864.078
  },
  {
    "id": "chamfer_standoff",
    "prompt": "A hexagonal standoff: regular hexagon circumradius 10 mm (6 sides), height 15. The six top edges are chamfered 1 mm.",
    "dims": {
      "bbox": [
        20.0,
        17.3205,
        15.0
      ]
    },
    "solids": 1,
    "volume_mm3": 3868.269
  }
]


DEFAULT_TOL = {"bbox_mm": 0.5, "volume_rel": 0.03}


def tasks() -> list[dict]:
    return [dict(t, tol=dict(DEFAULT_TOL)) for t in TASKS]


def verify(task: dict, report: dict) -> tuple[bool, str]:
    if not report.get("ok"):
        return False, "execution failed: " + str(report.get("error", ""))[:200]
    tol = task.get("tol", DEFAULT_TOL)
    dims = report.get("dims") or []
    want = task["dims"]["bbox"]
    for i, (g, w) in enumerate(zip(dims, want)):
        if abs(g - w) > tol["bbox_mm"]:
            return False, f"bbox axis {i}: got {g:.3f}, want {w:.3f}"
    if report.get("solids") != task.get("solids", 1):
        return False, f"solids: got {report.get('solids')}, want {task.get('solids', 1)}"
    vol, want_vol = report.get("volume_mm3"), task.get("volume_mm3")
    if want_vol and vol is not None and abs(vol - want_vol) > tol["volume_rel"] * want_vol:
        return False, f"volume: got {vol:.1f}, want {want_vol:.1f}"
    return True, "ok"


def summarize(rows: list[dict]) -> dict:
    n = len(rows)
    passed = sum(1 for r in rows if r.get("ok"))
    cost = sum(r.get("cost_usd", 0.0) for r in rows)
    return {"n": n, "passed": passed, "pass_rate": round(passed / n, 3) if n else 0.0,
            "exec_ok": sum(1 for r in rows if r.get("exec_ok")),
            "total_cost_usd": round(cost, 4),
            "cost_per_task_usd": round(cost / n, 4) if n else 0.0}
