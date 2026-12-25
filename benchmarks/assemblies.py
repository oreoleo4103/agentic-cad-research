"""assemblies benchmark: two-part mechanism tasks, verified by posing build123d joints.

tasks()  -> list of task dicts: {id, prompt, parts:[{name,bbox,solids}], joints:[...],
                                  rest_interference_max_mm3, tol}
verify(task, report) -> (ok, detail)   report = sandboxed execution report (bodies, joints,
                                         interference_mm3 at the rest pose)
summarize(rows) -> aggregate metrics dict

Ground truth measured from reference build123d implementations (build123d 0.14.0).
"""
from __future__ import annotations

TASKS = [
  {
    "id": "hinge",
    "prompt": "A hinge: base plate 60 (X) x 30 (Y) x 5 (Z) with corners at the origin, and an arm 40 x 30 x 8. At rest the arm lies flat on the table next to the base along +X with its end 0.5 mm from the base's +X face (arm z from 1 to 9), attached by a revolute joint about the Y axis through the point (60, 15, 5) with angular range 0..90 degrees (0 = rest pose). Parts: base, arm.\n\nCode contract: write ONE build123d python script (algebra mode, `from build123d import *`, python stdlib only, no file/network I/O, must finish in < 60 s). Build each part in its REST pose exactly as described, then assign `bodies = {\"name\": shape, ...}` with exactly the part names given above (the rest pose is the geometry of `bodies` as built \u2014 do not move parts afterwards). Also create the joints with `to_part=<part>` so they appear in `part.joints`: a RevoluteJoint or LinearJoint on the parent part (with its axis/range), a RigidJoint on the child part with joint_location at the mate point. The verifier reads these joints and measures the rest interference between the bodies (must be < 1 mm^3).",
    "parts": [
      {
        "name": "base",
        "bbox": [
          60.0,
          30.0,
          5.0
        ],
        "solids": 1
      },
      {
        "name": "arm",
        "bbox": [
          40.0,
          30.0,
          8.0
        ],
        "solids": 1
      }
    ],
    "joints": [
      {
        "type": "RevoluteJoint",
        "parent": "base",
        "child": "arm",
        "angular_range": [
          0,
          90
        ]
      }
    ],
    "rest_interference_max_mm3": 1.0,
    "tol": {
      "bbox_mm": 2.0
    }
  },
  {
    "id": "slider",
    "prompt": "A slider: rail 80 (X) x 24 (Y) x 10 (Z) with a slot 12 wide (Y) and 6 deep cut from the top face along the full length (slot y 6..18, z 4..10). Block 20 x 20 x 8 sitting on the rail top (z 10..18) at x 30..50 with a tongue 10 x 10 x 6 hanging down into the slot (x 35..45, y 7..17, z 4..10, 1 mm side clearance). Linear joint along +X through (35, 12, 10), travel 0..40 mm, 0 = rest. Parts: rail, block.\n\nCode contract: write ONE build123d python script (algebra mode, `from build123d import *`, python stdlib only, no file/network I/O, must finish in < 60 s). Build each part in its REST pose exactly as described, then assign `bodies = {\"name\": shape, ...}` with exactly the part names given above (the rest pose is the geometry of `bodies` as built \u2014 do not move parts afterwards). Also create the joints with `to_part=<part>` so they appear in `part.joints`: a RevoluteJoint or LinearJoint on the parent part (with its axis/range), a RigidJoint on the child part with joint_location at the mate point. The verifier reads these joints and measures the rest interference between the bodies (must be < 1 mm^3).",
    "parts": [
      {
        "name": "rail",
        "bbox": [
          80.0,
          24.0,
          10.0
        ],
        "solids": 1
      },
      {
        "name": "block",
        "bbox": [
          20.0,
          20.0,
          14.0
        ],
        "solids": 1
      }
    ],
    "joints": [
      {
        "type": "LinearJoint",
        "parent": "rail",
        "child": "block",
        "linear_range": [
          0,
          40
        ]
      }
    ],
    "rest_interference_max_mm3": 1.0,
    "tol": {
      "bbox_mm": 2.0
    }
  },
  {
    "id": "snap_lid",
    "prompt": "A snap-on lid on a tray: base is a tray 60 x 40 x 12 with 3 mm walls and floor (cavity x 3..57, y 3..37, from z 3 up). Lid: plate 60 x 40 x 4 at z 12..16 plus a border ring around the base's top, ring outer 64.4 x 44.4, inner opening 60.4 x 40.4 (0.2 mm clearance per side around the base), ring z 8..13 (fused to the plate). Rigid joint at rest, rest interference < 1 mm^3. Parts: base, lid.\n\nCode contract: write ONE build123d python script (algebra mode, `from build123d import *`, python stdlib only, no file/network I/O, must finish in < 60 s). Build each part in its REST pose exactly as described, then assign `bodies = {\"name\": shape, ...}` with exactly the part names given above (the rest pose is the geometry of `bodies` as built \u2014 do not move parts afterwards). Also create the joints with `to_part=<part>` so they appear in `part.joints`: a RevoluteJoint or LinearJoint on the parent part (with its axis/range), a RigidJoint on the child part with joint_location at the mate point. The verifier reads these joints and measures the rest interference between the bodies (must be < 1 mm^3).",
    "parts": [
      {
        "name": "base",
        "bbox": [
          60.0,
          40.0,
          12.0
        ],
        "solids": 1
      },
      {
        "name": "lid",
        "bbox": [
          64.4,
          44.4,
          8.0
        ],
        "solids": 2
      }
    ],
    "joints": [
      {
        "type": "RigidJoint",
        "parent": "base",
        "child": "lid"
      }
    ],
    "rest_interference_max_mm3": 1.0,
    "tol": {
      "bbox_mm": 2.0
    }
  },
  {
    "id": "clevis",
    "prompt": "A clevis pin joint: clevis block 30 x 30 x 8 with a fork slot cut from the +Y face (slot x 10..20, y 14..30, full height). Tongue 9 x 10 x 6 inserted in the slot at x 10.5..19.5, y 14..24, z 1..7 (0.5 mm clearance each side). Revolute joint about the Y axis through (15, 24, 4), range 0..60 deg, 0 = rest. Parts: clevis, tongue.\n\nCode contract: write ONE build123d python script (algebra mode, `from build123d import *`, python stdlib only, no file/network I/O, must finish in < 60 s). Build each part in its REST pose exactly as described, then assign `bodies = {\"name\": shape, ...}` with exactly the part names given above (the rest pose is the geometry of `bodies` as built \u2014 do not move parts afterwards). Also create the joints with `to_part=<part>` so they appear in `part.joints`: a RevoluteJoint or LinearJoint on the parent part (with its axis/range), a RigidJoint on the child part with joint_location at the mate point. The verifier reads these joints and measures the rest interference between the bodies (must be < 1 mm^3).",
    "parts": [
      {
        "name": "clevis",
        "bbox": [
          30.0,
          30.0,
          8.0
        ],
        "solids": 1
      },
      {
        "name": "tongue",
        "bbox": [
          9.0,
          10.0,
          6.0
        ],
        "solids": 1
      }
    ],
    "joints": [
      {
        "type": "RevoluteJoint",
        "parent": "clevis",
        "child": "tongue",
        "angular_range": [
          0,
          60
        ]
      }
    ],
    "rest_interference_max_mm3": 1.0,
    "tol": {
      "bbox_mm": 2.0
    }
  },
  {
    "id": "bottle_cap",
    "prompt": "A bottle with a screw cap: bottle neck cylinder OD 28, height 20 (z 0..20) with a flange OD 34, height 3 at the bottom. Cap: cylindrical shell OD 32, height 12, wall 1 mm (inner bore OD 30), seated from z 6 to z 18 over the neck (1 mm radial clearance, no interference). Rigid joint at rest. Parts: bottle, cap.\n\nCode contract: write ONE build123d python script (algebra mode, `from build123d import *`, python stdlib only, no file/network I/O, must finish in < 60 s). Build each part in its REST pose exactly as described, then assign `bodies = {\"name\": shape, ...}` with exactly the part names given above (the rest pose is the geometry of `bodies` as built \u2014 do not move parts afterwards). Also create the joints with `to_part=<part>` so they appear in `part.joints`: a RevoluteJoint or LinearJoint on the parent part (with its axis/range), a RigidJoint on the child part with joint_location at the mate point. The verifier reads these joints and measures the rest interference between the bodies (must be < 1 mm^3).",
    "parts": [
      {
        "name": "bottle",
        "bbox": [
          34.0,
          34.0,
          20.0
        ],
        "solids": 1
      },
      {
        "name": "cap",
        "bbox": [
          32.0,
          32.0,
          12.0
        ],
        "solids": 1
      }
    ],
    "joints": [
      {
        "type": "RigidJoint",
        "parent": "bottle",
        "child": "cap"
      }
    ],
    "rest_interference_max_mm3": 1.0,
    "tol": {
      "bbox_mm": 2.0
    }
  },
  {
    "id": "rocker_link",
    "prompt": "A rocker linkage: pedestal bar 50 (X) x 10 (Y) x 6 (Z) with a through pin hole diameter 6 at (25, 5). Link bar 40 x 10 x 6 resting on top of the pedestal at z 6..12, x 20..60, with a through hole diameter 7 at (25, 5, 9) (1 mm clearance around the pin). Revolute joint about the Y axis through (25, 5, 6), range 0..120 deg, 0 = rest. Parts: pedestal, link.\n\nCode contract: write ONE build123d python script (algebra mode, `from build123d import *`, python stdlib only, no file/network I/O, must finish in < 60 s). Build each part in its REST pose exactly as described, then assign `bodies = {\"name\": shape, ...}` with exactly the part names given above (the rest pose is the geometry of `bodies` as built \u2014 do not move parts afterwards). Also create the joints with `to_part=<part>` so they appear in `part.joints`: a RevoluteJoint or LinearJoint on the parent part (with its axis/range), a RigidJoint on the child part with joint_location at the mate point. The verifier reads these joints and measures the rest interference between the bodies (must be < 1 mm^3).",
    "parts": [
      {
        "name": "pedestal",
        "bbox": [
          50.0,
          10.0,
          6.0
        ],
        "solids": 1
      },
      {
        "name": "link",
        "bbox": [
          40.0,
          10.0,
          6.0
        ],
        "solids": 1
      }
    ],
    "joints": [
      {
        "type": "RevoluteJoint",
        "parent": "pedestal",
        "child": "link",
        "angular_range": [
          0,
          120
        ]
      }
    ],
    "rest_interference_max_mm3": 1.0,
    "tol": {
      "bbox_mm": 2.0
    }
  }
]


def tasks() -> list[dict]:
    return [dict(t) for t in TASKS]


def verify(task: dict, report: dict) -> tuple[bool, str]:
    if not report.get("ok"):
        return False, "execution failed: " + str(report.get("error", ""))[:200]
    tol = task.get("tol", {"bbox_mm": 2.0})
    max_i = task.get("rest_interference_max_mm3", 1.0)
    mi = report.get("max_interference_mm3")
    if mi is None:
        return False, "no interference measurement in report"
    if mi > max_i:
        return False, f"rest interference {mi:.3f} mm^3 > {max_i} mm^3: {report.get('interference_mm3')}"
    bodies = report.get("bodies") or {}
    for p in task["parts"]:
        b = bodies.get(p["name"])
        if b is None:
            return False, f"missing body {p['name']!r} (have {list(bodies)})"
        if b.get("solids") != p.get("solids", 1):
            return False, f"{p['name']}: solids {b.get('solids')} != {p.get('solids', 1)}"
        for i, (g, w) in enumerate(zip(b.get("dims") or [], p["bbox"])):
            if abs(g - w) > tol["bbox_mm"]:
                return False, f"{p['name']} bbox axis {i}: got {g:.3f}, want {w:.3f}"
    joints = report.get("joints") or []
    for j in task.get("joints", []):
        hit = [x for x in joints if x["type"] == j["type"] and x["owner"] == j["parent"]]
        if not hit:
            return False, f"missing joint {j['type']} on {j['parent']} (have {[(x['owner'], x['type']) for x in joints]})"
    return True, f"ok (rest interference {mi:.3f} mm^3)"


def summarize(rows: list[dict]) -> dict:
    n = len(rows)
    passed = sum(1 for r in rows if r.get("ok"))
    cost = sum(r.get("cost_usd", 0.0) for r in rows)
    secs = sum(r.get("secs", 0.0) for r in rows)
    exec_ok = sum(1 for r in rows if r.get("exec_ok"))
    return {"n": n, "passed": passed, "pass_rate": round(passed / n, 3) if n else 0.0,
            "exec_ok": exec_ok, "total_cost_usd": round(cost, 4), "total_secs": round(secs, 1),
            "cost_per_task_usd": round(cost / n, 4) if n else 0.0}
