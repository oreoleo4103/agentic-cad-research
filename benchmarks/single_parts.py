"""single_parts benchmark: text-to-part tasks with ground-truth dims.

tasks()  -> list of task dicts: {id, prompt, dims:{bbox:[x,y,z]}, solids, volume_mm3, tol}
verify(task, report) -> (ok, detail)   report = sandboxed execution report from the harness
summarize(rows) -> aggregate metrics dict

Ground truth (bbox / solids / volume) was measured by executing reference build123d
implementations with the pipeline venv (build123d 0.14.0).
"""
from __future__ import annotations

TASKS = [
  {
    "id": "box_plate",
    "prompt": "A flat rectangular plate 80 x 60 mm, 6 mm thick. Plain solid box, no holes or features.",
    "dims": {
      "bbox": [
        80.0,
        60.0,
        6.0
      ]
    },
    "solids": 1,
    "volume_mm3": 28800.0
  },
  {
    "id": "l_bracket",
    "prompt": "An L-bracket 6 mm thick, footprint 60 x 60 mm: horizontal leg 60 x 10, vertical leg 10 x 60, sharing the corner at the origin. Four through-holes, diameter 5 mm, at (30,5), (45,5), (5,30), (5,45).",
    "dims": {
      "bbox": [
        60.0,
        60.0,
        6.0
      ]
    },
    "solids": 1,
    "volume_mm3": 6128.761
  },
  {
    "id": "spacer",
    "prompt": "A cylindrical spacer: outer diameter 30 mm, height 20 mm, with a concentric through-hole of diameter 10 mm.",
    "dims": {
      "bbox": [
        30.0,
        30.0,
        20.0
      ]
    },
    "solids": 1,
    "volume_mm3": 12566.371
  },
  {
    "id": "flanged_boss",
    "prompt": "A flanged boss: flange cylinder diameter 40 mm and height 10 mm; centered on top of it a boss cylinder diameter 20 mm and height 15 mm (total height 25 mm); concentric through-hole diameter 8 mm.",
    "dims": {
      "bbox": [
        40.0,
        40.0,
        25.0
      ]
    },
    "solids": 1,
    "volume_mm3": 16022.123
  },
  {
    "id": "pocket_box",
    "prompt": "A solid box 60 x 40 x 20 mm with a rectangular pocket in the top face: pocket 40 x 20 mm, 12 mm deep, centered (10 mm wall on every side).",
    "dims": {
      "bbox": [
        60.0,
        40.0,
        20.0
      ]
    },
    "solids": 1,
    "volume_mm3": 38400.0
  },
  {
    "id": "u_channel",
    "prompt": "A U-channel: outer dimensions 50 (X) x 40 (Y) x 30 (Z), base 6 mm thick, side walls 6 mm thick, opening facing +Z, running the full 50 mm length in X.",
    "dims": {
      "bbox": [
        50.0,
        40.0,
        30.0
      ]
    },
    "solids": 1,
    "volume_mm3": 26400.0
  },
  {
    "id": "t_bracket",
    "prompt": "A T-shaped flat bracket 6 mm thick, footprint 60 (X) x 56 (Y): full-width stem 60 x 12 at the bottom, a 12 x 50 bar centered on top of it (x from 24 to 36). Through-holes diameter 6 mm at (30,6) and (30,50).",
    "dims": {
      "bbox": [
        60.0,
        56.0,
        6.0
      ]
    },
    "solids": 1,
    "volume_mm3": 7148.708
  },
  {
    "id": "angle_bracket",
    "prompt": "An angle bracket 6 mm thick, footprint 50 x 50 mm: two legs 50 x 8 each, one along X and one along Y, sharing the corner at the origin. Four through-holes diameter 5 mm at (25,4), (40,4), (4,25), (4,40).",
    "dims": {
      "bbox": [
        50.0,
        50.0,
        6.0
      ]
    },
    "solids": 1,
    "volume_mm3": 3944.761
  },
  {
    "id": "knob",
    "prompt": "A round knob: cylinder diameter 30 mm, height 20 mm, with a centered hexagonal socket on the top face: regular hexagon with circumradius 8 mm (6 sides), 8 mm deep.",
    "dims": {
      "bbox": [
        30.0,
        30.0,
        20.0
      ]
    },
    "solids": 1,
    "volume_mm3": 12806.952
  },
  {
    "id": "pulley",
    "prompt": "A pulley: cylinder diameter 60 mm, width 12 mm, central through-bore diameter 20 mm, and a circumferential rectangular groove centered on the width: 8 mm wide, 4 mm deep (groove floor radius 26 mm).",
    "dims": {
      "bbox": [
        60.0,
        60.0,
        12.0
      ]
    },
    "solids": 1,
    "volume_mm3": 27344.422
  },
  {
    "id": "bearing_block",
    "prompt": "A bearing block 60 x 40 x 25 mm with a half-round saddle cut from the top face: cylinder radius 12 mm bored along Y, axis at (30, 20, 25); plus two vertical mounting through-holes diameter 6 mm at (10,20) and (50,20).",
    "dims": {
      "bbox": [
        60.0,
        40.0,
        25.0
      ]
    },
    "solids": 1,
    "volume_mm3": 49538.496
  },
  {
    "id": "gusset",
    "prompt": "A triangular gusset plate 6 mm thick: right triangle in the XY plane with legs 50 mm along X and 40 mm along Y (vertices (0,0), (50,0), (0,40)), extruded 6 mm in Z; one through-hole diameter 6 mm at (10,8).",
    "dims": {
      "bbox": [
        50.0,
        40.0,
        6.0
      ]
    },
    "solids": 1,
    "volume_mm3": 5830.354
  },
  {
    "id": "tslot_block",
    "prompt": "A block 70 (X) x 30 (Y) x 20 (Z) with a T-slot running the full 70 mm length along X, centered in Y: stem 8 mm wide from the top face down 8 mm (z 12..20), head 16 mm wide below it (z 4..12).",
    "dims": {
      "bbox": [
        70.0,
        30.0,
        20.0
      ]
    },
    "solids": 1,
    "volume_mm3": 28560.0
  },
  {
    "id": "hex_standoff",
    "prompt": "A hexagonal standoff: regular hexagonal prism, circumradius 10 mm (6 sides, across-flats ~17.3 mm), height 15 mm, with a concentric through-hole diameter 6 mm.",
    "dims": {
      "bbox": [
        20.0,
        17.3205,
        15.0
      ]
    },
    "solids": 1,
    "volume_mm3": 3472.999
  },
  {
    "id": "enclosure_lid",
    "prompt": "An enclosure lid 70 x 50 mm, 8 mm thick, with a recessed pocket in the top face: 64 x 44 mm, 5 mm deep, leaving a 3 mm wide rim.",
    "dims": {
      "bbox": [
        70.0,
        50.0,
        8.0
      ]
    },
    "solids": 1,
    "volume_mm3": 13920.0
  },
  {
    "id": "boss_plate",
    "prompt": "A boss plate 50 x 40 x 6 mm with a central through-hole diameter 20 mm and four corner through-holes diameter 5 mm at (6,6), (44,6), (6,34), (44,34).",
    "dims": {
      "bbox": [
        50.0,
        40.0,
        6.0
      ]
    },
    "solids": 1,
    "volume_mm3": 9643.806
  },
  {
    "id": "wedge",
    "prompt": "A wedge: triangular prism. Triangle in the XY plane with vertices (0,0), (60,0), (60,20), extruded 40 mm in Z.",
    "dims": {
      "bbox": [
        60.0,
        20.0,
        40.0
      ]
    },
    "solids": 1,
    "volume_mm3": 24000.0
  },
  {
    "id": "cone_nozzle",
    "prompt": "A conical nozzle (frustum): height 25 mm, base radius 20 mm at z=0, tip radius 8 mm at z=25, with a concentric through-hole: conical bore radius 5 mm at the base tapering to 2.5 mm at the tip.",
    "dims": {
      "bbox": [
        40.0,
        40.0,
        25.0
      ]
    },
    "solids": 1,
    "volume_mm3": 15178.729
  },
  {
    "id": "cross_clamp",
    "prompt": "A cross-shaped clamp plate 8 mm thick, overall 60 x 60 mm: two arms 60 x 16 crossing at the center. Central through-hole diameter 12 mm; four through-holes diameter 4 mm at (30,5), (30,55), (5,30), (55,30).",
    "dims": {
      "bbox": [
        60.0,
        60.0,
        8.0
      ]
    },
    "solids": 1,
    "volume_mm3": 12005.097
  },
  {
    "id": "stepped_shaft",
    "prompt": "A stepped shaft along Z: cylinder radius 8, height 30 (z 0..30), on top a cylinder radius 12, height 10 (z 30..40); concentric through-hole radius 3.",
    "dims": {
      "bbox": [
        24.0,
        24.0,
        40.0
      ]
    },
    "solids": 1,
    "volume_mm3": 9424.778
  },
  {
    "id": "hex_nut",
    "prompt": "A hex nut: regular hexagonal prism circumradius 12 mm (6 sides), height 10, with a concentric through-hole radius 6.5 mm.",
    "dims": {
      "bbox": [
        24.0,
        20.7846,
        10.0
      ]
    },
    "solids": 1,
    "volume_mm3": 2413.907
  },
  {
    "id": "flange_plate",
    "prompt": "A round flange plate: cylinder radius 30, thickness 6, central through-hole radius 8, and four through-holes radius 3 on a bolt circle of radius 22 at 45, 135, 225, 315 degrees.",
    "dims": {
      "bbox": [
        60.0,
        60.0,
        6.0
      ]
    },
    "solids": 1,
    "volume_mm3": 15079.645
  },
  {
    "id": "dovetail_block",
    "prompt": "A block 60 (X) x 30 (Y) x 16 (Z) with a dovetail groove running the full 60 mm along X, centered in Y: opening 7 mm wide at the top (y 11.5..18.5 at z=16), widening to 10 mm at z=8 (y 10..20), i.e. trapezoid cross-section (10,8)-(20,8)-(17,16)-(13,16) in (y,z).",
    "dims": {
      "bbox": [
        60.0,
        30.0,
        16.0
      ]
    },
    "solids": 1,
    "volume_mm3": 25440.0
  },
  {
    "id": "slotted_angle",
    "prompt": "An angle (L in plan) 6 mm thick, footprint 50 x 50 (legs 50 x 12 each sharing the corner at the origin), with a blind slot 20 x 8 in the horizontal leg (x 20..40, y 2..10, through the 6 mm thickness).",
    "dims": {
      "bbox": [
        50.0,
        50.0,
        6.0
      ]
    },
    "solids": 1,
    "volume_mm3": 5376.0
  },
  {
    "id": "grid_plate",
    "prompt": "A plate 60 x 40 x 5 with a 3 x 2 grid of through-holes radius 3: centers at x = 10, 30, 50 and y = 10, 30.",
    "dims": {
      "bbox": [
        60.0,
        40.0,
        5.0
      ]
    },
    "solids": 1,
    "volume_mm3": 11151.77
  },
  {
    "id": "washer",
    "prompt": "A flat washer: outer radius 15, thickness 4, inner hole radius 8.",
    "dims": {
      "bbox": [
        30.0,
        30.0,
        4.0
      ]
    },
    "solids": 1,
    "volume_mm3": 2023.186
  },
  {
    "id": "ring_groove",
    "prompt": "A cylinder radius 20, height 10, with central through-hole radius 10 and a circumferential groove 4 mm wide (z 3..7), 3 mm deep (floor radius 17).",
    "dims": {
      "bbox": [
        40.0,
        40.0,
        10.0
      ]
    },
    "solids": 1,
    "volume_mm3": 8029.911
  },
  {
    "id": "corner_bracket",
    "prompt": "A 3D corner bracket from three 5 mm plates meeting at the origin corner, all sharing the corner edge: base 30 x 30 x 5 (z 0..5); back wall 30 x 5 x 25 (x 0..30, y 0..5, z 5..30); side wall 5 x 25 x 25 (x 0..5, y 5..30, z 5..30), touching the back wall at y=5.",
    "dims": {
      "bbox": [
        30.0,
        30.0,
        30.0
      ]
    },
    "solids": 1,
    "volume_mm3": 11375.0
  },
  {
    "id": "ribbed_plate",
    "prompt": "A ribbed plate: base 60 x 40 x 5 mm; three ribs 5 mm wide (X) x 40 mm (Y) x 4 mm tall on top at x = 15, 30, 45 (total height 9 mm).",
    "dims": {
      "bbox": [
        60.0,
        40.0,
        9.0
      ]
    },
    "solids": 1,
    "volume_mm3": 14400.0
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
    if len(dims) != 3:
        return False, f"expected 3 bbox dims, got {dims}"
    for i, (g, w) in enumerate(zip(dims, want)):
        if abs(g - w) > tol["bbox_mm"]:
            return False, f"bbox axis {i}: got {g:.3f}, want {w:.3f} (+-{tol['bbox_mm']} mm)"
    if report.get("solids") != task.get("solids", 1):
        return False, f"solids: got {report.get('solids')}, want {task.get('solids', 1)}"
    vol = report.get("volume_mm3")
    want_vol = task.get("volume_mm3")
    if want_vol and vol is not None:
        if abs(vol - want_vol) > tol["volume_rel"] * want_vol:
            return False, f"volume: got {vol:.1f} mm^3, want {want_vol:.1f} (+-{tol['volume_rel']*100:.0f}%)"
    return True, "ok"


def summarize(rows: list[dict]) -> dict:
    n = len(rows)
    passed = sum(1 for r in rows if r.get("ok"))
    cost = sum(r.get("cost_usd", 0.0) for r in rows)
    secs = sum(r.get("secs", 0.0) for r in rows)
    exec_ok = sum(1 for r in rows if r.get("exec_ok"))
    return {"n": n, "passed": passed, "pass_rate": round(passed / n, 3) if n else 0.0,
            "exec_ok": exec_ok, "total_cost_usd": round(cost, 4), "total_secs": round(secs, 1),
            "cost_per_task_usd": round(cost / n, 4) if n else 0.0}
