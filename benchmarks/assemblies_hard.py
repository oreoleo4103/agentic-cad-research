"""assemblies_hard benchmark: mechanisms with MOTION SWEEP verification.

Same task schema as assemblies.py plus "mates" (movable joint pairs) and a sweep check:
the harness re-poses each mate over its range via parent_joint.attach(child_joint) and
measures interference — the mechanism must move without colliding.

MODE = "assembly"
tasks() / verify(task, report) / summarize(rows) as in assemblies.py.
Ground truth measured from reference build123d impls (build123d 0.14.0).
"""
from __future__ import annotations

MODE = "assembly"

TASKS = [
  {
    "id": "hinge_sweep",
    "prompt": "A hinge that opens: base plate 60 x 30 x 5 (x 0..60, y 0..30, z 0..5) and an arm 40 x 30 x 8 lying horizontal at rest, x 60.5..100.5, y 0..30, z 5..13 (0.5 mm gap from the base's +X face). Revolute joint about the Y axis through (60, 15, 5), range 0..-90 deg (arm swings up away from the base), 0 = rest. The arm must not hit the base over the whole sweep. Parts: base, arm. Joints: revolute 'hinge' on base, rigid 'hinge_c' on arm.\n\nCode contract: write ONE build123d python script (algebra mode, `from build123d import *`, python stdlib only, no file/network I/O, < 60 s). Build each part in its REST pose as described, assign `bodies = {\"name\": shape, ...}` with exactly the given part names. Create joints with `to_part=<part>` (RevoluteJoint/LinearJoint on the parent part with its axis and range; RigidJoint on the child part with joint_location at the mate point) and also assign `mates = [[parent_joint_label, child_joint_label], ...]` for every MOVABLE joint so the verifier can sweep it. Do not move parts after building.",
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
          -90
        ]
      }
    ],
    "mates": [
      [
        "hinge",
        "hinge_c"
      ]
    ],
    "rest_interference_max_mm3": 1.0,
    "sweep_interference_max_mm3": 5.0,
    "tol": {
      "bbox_mm": 2.0
    }
  },
  {
    "id": "slider_sweep",
    "prompt": "A slider that travels: rail 80 x 24 x 10 with a slot 12 wide (y 6..18), 6 deep (z 4..10) along the full length. Block body 20 x 20 x 8 on the rail top at x 30..50 (z 10..18) with tongue 10 x 10 x 6 down into the slot (x 35..45, y 7..17, z 4..10). Linear joint along +X through (35, 12, 10), range 0..40 mm, 0 = rest. Parts: rail, block. Joints: linear 'slide' on rail, rigid 'slide_c' on block.\n\nCode contract: write ONE build123d python script (algebra mode, `from build123d import *`, python stdlib only, no file/network I/O, < 60 s). Build each part in its REST pose as described, assign `bodies = {\"name\": shape, ...}` with exactly the given part names. Create joints with `to_part=<part>` (RevoluteJoint/LinearJoint on the parent part with its axis and range; RigidJoint on the child part with joint_location at the mate point) and also assign `mates = [[parent_joint_label, child_joint_label], ...]` for every MOVABLE joint so the verifier can sweep it. Do not move parts after building.",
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
    "mates": [
      [
        "slide",
        "slide_c"
      ]
    ],
    "rest_interference_max_mm3": 1.0,
    "sweep_interference_max_mm3": 5.0,
    "tol": {
      "bbox_mm": 2.0
    }
  },
  {
    "id": "door",
    "prompt": "A door on a jamb: frame jamb 8 x 50 x 70 (x 0..8, y 0..50, z 0..70) and a door panel 40 x 4 x 70 at rest x 8.5..48.5, y 0..4, z 0..70 (0.5 mm gap from the jamb). Revolute about the Z axis through (8, 25, 0), range 0..110 deg, 0 = rest. Parts: frame, door. Joints: revolute 'pivot' on frame, rigid 'pivot_c' on door.\n\nCode contract: write ONE build123d python script (algebra mode, `from build123d import *`, python stdlib only, no file/network I/O, < 60 s). Build each part in its REST pose as described, assign `bodies = {\"name\": shape, ...}` with exactly the given part names. Create joints with `to_part=<part>` (RevoluteJoint/LinearJoint on the parent part with its axis and range; RigidJoint on the child part with joint_location at the mate point) and also assign `mates = [[parent_joint_label, child_joint_label], ...]` for every MOVABLE joint so the verifier can sweep it. Do not move parts after building.",
    "parts": [
      {
        "name": "frame",
        "bbox": [
          8.0,
          50.0,
          70.0
        ],
        "solids": 1
      },
      {
        "name": "door",
        "bbox": [
          40.0,
          4.0,
          70.0
        ],
        "solids": 1
      }
    ],
    "joints": [
      {
        "type": "RevoluteJoint",
        "parent": "frame",
        "child": "door",
        "angular_range": [
          0,
          110
        ]
      }
    ],
    "mates": [
      [
        "pivot",
        "pivot_c"
      ]
    ],
    "rest_interference_max_mm3": 1.0,
    "sweep_interference_max_mm3": 5.0,
    "tol": {
      "bbox_mm": 2.0
    }
  },
  {
    "id": "double_link",
    "prompt": "A double link: ground bar 70 x 10 x 6 (z 0..6); linkA 48 x 8 x 5 lying on top at rest (x 2..50, y 1..9, z 6..11); linkB 30 x 8 x 5 attached at linkA's far end at a higher level (x 50..80, y 1..9, z 11..16). Revolute 'jA' on ground, axis Y through (2, 5, 6), range 0..-30; revolute 'jB' on linkA, axis Y through (50, 5, 11), range 0..-30. Rigid 'jA_c' on linkA, 'jB_c' on linkB. 0 = rest for both; both sweeps must stay collision-free. Parts: ground, linkA, linkB.\n\nCode contract: write ONE build123d python script (algebra mode, `from build123d import *`, python stdlib only, no file/network I/O, < 60 s). Build each part in its REST pose as described, assign `bodies = {\"name\": shape, ...}` with exactly the given part names. Create joints with `to_part=<part>` (RevoluteJoint/LinearJoint on the parent part with its axis and range; RigidJoint on the child part with joint_location at the mate point) and also assign `mates = [[parent_joint_label, child_joint_label], ...]` for every MOVABLE joint so the verifier can sweep it. Do not move parts after building.",
    "parts": [
      {
        "name": "ground",
        "bbox": [
          70.0,
          10.0,
          6.0
        ],
        "solids": 1
      },
      {
        "name": "linkA",
        "bbox": [
          48.0,
          8.0,
          5.0
        ],
        "solids": 1
      },
      {
        "name": "linkB",
        "bbox": [
          30.0,
          8.0,
          5.0
        ],
        "solids": 1
      }
    ],
    "joints": [
      {
        "type": "RevoluteJoint",
        "parent": "ground",
        "child": "linkA",
        "angular_range": [
          0,
          -30
        ]
      },
      {
        "type": "RevoluteJoint",
        "parent": "linkA",
        "child": "linkB",
        "angular_range": [
          0,
          -30
        ]
      }
    ],
    "mates": [
      [
        "jA",
        "jA_c"
      ],
      [
        "jB",
        "jB_c"
      ]
    ],
    "rest_interference_max_mm3": 1.0,
    "sweep_interference_max_mm3": 5.0,
    "tol": {
      "bbox_mm": 2.0
    }
  },
  {
    "id": "vise",
    "prompt": "A vise jaw: base 70 x 40 x 12 with a slot 12 wide (y 14..26), 8 deep (z 4..12) along the full X length. Jaw 16 x 10 x 10 on top at x 20..36, y 15..25, z 12..22 with tongue 8 x 10 x 8 down into the slot (x 24..32, y 15..25, z 4..12). Linear joint along +X through (28, 20, 12), range 0..25 mm. Parts: base, jaw. Joints: linear 'travel' on base, rigid 'travel_c' on jaw.\n\nCode contract: write ONE build123d python script (algebra mode, `from build123d import *`, python stdlib only, no file/network I/O, < 60 s). Build each part in its REST pose as described, assign `bodies = {\"name\": shape, ...}` with exactly the given part names. Create joints with `to_part=<part>` (RevoluteJoint/LinearJoint on the parent part with its axis and range; RigidJoint on the child part with joint_location at the mate point) and also assign `mates = [[parent_joint_label, child_joint_label], ...]` for every MOVABLE joint so the verifier can sweep it. Do not move parts after building.",
    "parts": [
      {
        "name": "base",
        "bbox": [
          70.0,
          40.0,
          12.0
        ],
        "solids": 1
      },
      {
        "name": "jaw",
        "bbox": [
          16.0,
          10.0,
          18.0
        ],
        "solids": 1
      }
    ],
    "joints": [
      {
        "type": "LinearJoint",
        "parent": "base",
        "child": "jaw",
        "linear_range": [
          0,
          25
        ]
      }
    ],
    "mates": [
      [
        "travel",
        "travel_c"
      ]
    ],
    "rest_interference_max_mm3": 1.0,
    "sweep_interference_max_mm3": 5.0,
    "tol": {
      "bbox_mm": 2.0
    }
  },
  {
    "id": "pawl",
    "prompt": "A pawl on a base: base 40 x 30 x 10; pawl 6 x 12 x 18 standing on the base top at x 23..29, y 10..22, z 10..28. Revolute about the Y axis through (23, 16, 10), range 0..-45 deg, 0 = rest. Parts: base, pawl. Joints: revolute 'pivot' on base, rigid 'pivot_c' on pawl.\n\nCode contract: write ONE build123d python script (algebra mode, `from build123d import *`, python stdlib only, no file/network I/O, < 60 s). Build each part in its REST pose as described, assign `bodies = {\"name\": shape, ...}` with exactly the given part names. Create joints with `to_part=<part>` (RevoluteJoint/LinearJoint on the parent part with its axis and range; RigidJoint on the child part with joint_location at the mate point) and also assign `mates = [[parent_joint_label, child_joint_label], ...]` for every MOVABLE joint so the verifier can sweep it. Do not move parts after building.",
    "parts": [
      {
        "name": "base",
        "bbox": [
          40.0,
          30.0,
          10.0
        ],
        "solids": 1
      },
      {
        "name": "pawl",
        "bbox": [
          6.0,
          12.0,
          18.0
        ],
        "solids": 1
      }
    ],
    "joints": [
      {
        "type": "RevoluteJoint",
        "parent": "base",
        "child": "pawl",
        "angular_range": [
          0,
          -45
        ]
      }
    ],
    "mates": [
      [
        "pivot",
        "pivot_c"
      ]
    ],
    "rest_interference_max_mm3": 1.0,
    "sweep_interference_max_mm3": 5.0,
    "tol": {
      "bbox_mm": 2.0
    }
  },
  {
    "id": "crank_rod",
    "prompt": "A base with two independent rocker links: base 80 x 20 x 6 (z 0..6); linkL 25 x 8 x 5 at rest x 5..30, y 6..14, z 6..11; linkR 25 x 8 x 5 at rest x 50..75, y 6..14, z 6..11. Revolute 'jL' on base, axis Y through (5, 10, 6), range 0..-40; revolute 'jR' on base, axis Y through (75, 10, 6), range 0..40. Rigid 'jL_c' on linkL, 'jR_c' on linkR. Both links must swing without hitting the base or each other. Parts: base, linkL, linkR.\n\nCode contract: write ONE build123d python script (algebra mode, `from build123d import *`, python stdlib only, no file/network I/O, < 60 s). Build each part in its REST pose as described, assign `bodies = {\"name\": shape, ...}` with exactly the given part names. Create joints with `to_part=<part>` (RevoluteJoint/LinearJoint on the parent part with its axis and range; RigidJoint on the child part with joint_location at the mate point) and also assign `mates = [[parent_joint_label, child_joint_label], ...]` for every MOVABLE joint so the verifier can sweep it. Do not move parts after building.",
    "parts": [
      {
        "name": "base",
        "bbox": [
          80.0,
          20.0,
          6.0
        ],
        "solids": 1
      },
      {
        "name": "linkL",
        "bbox": [
          25.0,
          8.0,
          5.0
        ],
        "solids": 1
      },
      {
        "name": "linkR",
        "bbox": [
          25.0,
          8.0,
          5.0
        ],
        "solids": 1
      }
    ],
    "joints": [
      {
        "type": "RevoluteJoint",
        "parent": "base",
        "child": "linkL",
        "angular_range": [
          0,
          -40
        ]
      },
      {
        "type": "RevoluteJoint",
        "parent": "base",
        "child": "linkR",
        "angular_range": [
          0,
          40
        ]
      }
    ],
    "mates": [
      [
        "jL",
        "jL_c"
      ],
      [
        "jR",
        "jR_c"
      ]
    ],
    "rest_interference_max_mm3": 1.0,
    "sweep_interference_max_mm3": 5.0,
    "tol": {
      "bbox_mm": 2.0
    }
  },
  {
    "id": "hook",
    "prompt": "A base plate 40 x 30 x 6 and an L-shaped hook (no motion, rigid mate): vertical leg 8 x 10 x 20 at x 45..53, y 10..20, z 0..20 (0.5+ mm clear of the base which spans x 0..40) plus a barb 14 x 6 x 8 at x 45..59, y 20..26, z 12..20, fused to the leg. Rigid joint 'hook' on base, rigid 'hook_c' on hook. Parts: base, hook.\n\nCode contract: write ONE build123d python script (algebra mode, `from build123d import *`, python stdlib only, no file/network I/O, < 60 s). Build each part in its REST pose as described, assign `bodies = {\"name\": shape, ...}` with exactly the given part names. Create joints with `to_part=<part>` (RevoluteJoint/LinearJoint on the parent part with its axis and range; RigidJoint on the child part with joint_location at the mate point) and also assign `mates = [[parent_joint_label, child_joint_label], ...]` for every MOVABLE joint so the verifier can sweep it. Do not move parts after building.",
    "parts": [
      {
        "name": "base",
        "bbox": [
          40.0,
          30.0,
          6.0
        ],
        "solids": 1
      },
      {
        "name": "hook",
        "bbox": [
          14.0,
          16.0,
          20.0
        ],
        "solids": 1
      }
    ],
    "joints": [
      {
        "type": "RigidJoint",
        "parent": "base",
        "child": "hook"
      }
    ],
    "mates": [],
    "rest_interference_max_mm3": 1.0,
    "sweep_interference_max_mm3": 5.0,
    "tol": {
      "bbox_mm": 2.0
    }
  },
  {
    "id": "latch",
    "prompt": "A latch: base 50 x 30 x 8 with a catch slot 14 x 6 cut through (x 30..44, y 12..18, full height); pawl 6 x 6 x 16 standing on the base top at the slot, x 33..39, y 12..18, z 8..24. Revolute 'pivot' on base, axis Y through (33, 15, 8), range 0..-40, 0 = rest; sweep must stay clear. Parts: base, pawl. Rigid 'pivot_c' on pawl.\n\nCode contract: write ONE build123d python script (algebra mode, `from build123d import *`, python stdlib only, no file/network I/O, < 60 s). Build each part in its REST pose as described, assign `bodies = {\"name\": shape, ...}` with exactly the given part names. Create joints with `to_part=<part>` (RevoluteJoint/LinearJoint on the parent part with its axis and range; RigidJoint on the child part with joint_location at the mate point) and also assign `mates = [[parent_joint_label, child_joint_label], ...]` for every MOVABLE joint so the verifier can sweep it. Do not move parts after building.",
    "parts": [
      {
        "name": "base",
        "bbox": [
          50.0,
          30.0,
          8.0
        ],
        "solids": 1
      },
      {
        "name": "pawl",
        "bbox": [
          6.0,
          6.0,
          16.0
        ],
        "solids": 1
      }
    ],
    "joints": [
      {
        "type": "RevoluteJoint",
        "parent": "base",
        "child": "pawl",
        "angular_range": [
          0,
          -40
        ]
      }
    ],
    "mates": [
      [
        "pivot",
        "pivot_c"
      ]
    ],
    "rest_interference_max_mm3": 1.0,
    "sweep_interference_max_mm3": 5.0,
    "tol": {
      "bbox_mm": 2.0
    }
  },
  {
    "id": "press",
    "prompt": "A press: base 60 x 40 x 10 with a through hole radius 7 at (30, 20); plunger cylinder radius 6, height 30, at rest with its tip 0.5 mm above the base top (z 10.5..40.5). Linear joint 'press' on base along +Z through (30, 20, 10), range 0..20 mm (plunger tip enters the hole, 1 mm radial clearance). Parts: base, plunger. Rigid 'press_c' on plunger.\n\nCode contract: write ONE build123d python script (algebra mode, `from build123d import *`, python stdlib only, no file/network I/O, < 60 s). Build each part in its REST pose as described, assign `bodies = {\"name\": shape, ...}` with exactly the given part names. Create joints with `to_part=<part>` (RevoluteJoint/LinearJoint on the parent part with its axis and range; RigidJoint on the child part with joint_location at the mate point) and also assign `mates = [[parent_joint_label, child_joint_label], ...]` for every MOVABLE joint so the verifier can sweep it. Do not move parts after building.",
    "parts": [
      {
        "name": "base",
        "bbox": [
          60.0,
          40.0,
          10.0
        ],
        "solids": 1
      },
      {
        "name": "plunger",
        "bbox": [
          12.0,
          12.0,
          30.0
        ],
        "solids": 1
      }
    ],
    "joints": [
      {
        "type": "LinearJoint",
        "parent": "base",
        "child": "plunger",
        "linear_range": [
          0,
          20
        ]
      }
    ],
    "mates": [
      [
        "press",
        "press_c"
      ]
    ],
    "rest_interference_max_mm3": 1.0,
    "sweep_interference_max_mm3": 5.0,
    "tol": {
      "bbox_mm": 2.0
    }
  },
  {
    "id": "toggle",
    "prompt": "A toggle switch: base 60 x 24 x 8; lever 6 x 8 x 30 standing on the base top at the +X end (x 57..63, y 8..16, z 8..38). Revolute 'toggle' on base, axis Y through (57, 12, 8), range 0..-60, 0 = rest; sweep must stay clear of the base. Parts: base, lever. Rigid 'toggle_c' on lever.\n\nCode contract: write ONE build123d python script (algebra mode, `from build123d import *`, python stdlib only, no file/network I/O, < 60 s). Build each part in its REST pose as described, assign `bodies = {\"name\": shape, ...}` with exactly the given part names. Create joints with `to_part=<part>` (RevoluteJoint/LinearJoint on the parent part with its axis and range; RigidJoint on the child part with joint_location at the mate point) and also assign `mates = [[parent_joint_label, child_joint_label], ...]` for every MOVABLE joint so the verifier can sweep it. Do not move parts after building.",
    "parts": [
      {
        "name": "base",
        "bbox": [
          60.0,
          24.0,
          8.0
        ],
        "solids": 1
      },
      {
        "name": "lever",
        "bbox": [
          6.0,
          8.0,
          30.0
        ],
        "solids": 1
      }
    ],
    "joints": [
      {
        "type": "RevoluteJoint",
        "parent": "base",
        "child": "lever",
        "angular_range": [
          0,
          -60
        ]
      }
    ],
    "mates": [
      [
        "toggle",
        "toggle_c"
      ]
    ],
    "rest_interference_max_mm3": 1.0,
    "sweep_interference_max_mm3": 5.0,
    "tol": {
      "bbox_mm": 2.0
    }
  },
  {
    "id": "swing_arm",
    "prompt": "A swing arm: base 50 x 26 x 8; arm 8 x 6 x 34 standing on the base top at x 20..28, y 10..16, z 8..42, pivot at its bottom edge. Revolute 'swing' on base, axis Y through (20, 13, 8), range 0..-50, 0 = rest; sweep clear. Parts: base, arm. Rigid 'swing_c' on arm.\n\nCode contract: write ONE build123d python script (algebra mode, `from build123d import *`, python stdlib only, no file/network I/O, < 60 s). Build each part in its REST pose as described, assign `bodies = {\"name\": shape, ...}` with exactly the given part names. Create joints with `to_part=<part>` (RevoluteJoint/LinearJoint on the parent part with its axis and range; RigidJoint on the child part with joint_location at the mate point) and also assign `mates = [[parent_joint_label, child_joint_label], ...]` for every MOVABLE joint so the verifier can sweep it. Do not move parts after building.",
    "parts": [
      {
        "name": "base",
        "bbox": [
          50.0,
          26.0,
          8.0
        ],
        "solids": 1
      },
      {
        "name": "arm",
        "bbox": [
          8.0,
          6.0,
          34.0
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
          -50
        ]
      }
    ],
    "mates": [
      [
        "swing",
        "swing_c"
      ]
    ],
    "rest_interference_max_mm3": 1.0,
    "sweep_interference_max_mm3": 5.0,
    "tol": {
      "bbox_mm": 2.0
    }
  },
  {
    "id": "jackscrew",
    "prompt": "A jack screw: base 50 x 30 x 10; screw cylinder radius 5, height 26 at (25, 15), rest z 10.5..36.5 (0.5 mm above base). Linear joint 'lift' on base along +Z through (25, 15, 10), range 0..15 mm. Parts: base, screw. Rigid 'lift_c' on screw.\n\nCode contract: write ONE build123d python script (algebra mode, `from build123d import *`, python stdlib only, no file/network I/O, < 60 s). Build each part in its REST pose as described, assign `bodies = {\"name\": shape, ...}` with exactly the given part names. Create joints with `to_part=<part>` (RevoluteJoint/LinearJoint on the parent part with its axis and range; RigidJoint on the child part with joint_location at the mate point) and also assign `mates = [[parent_joint_label, child_joint_label], ...]` for every MOVABLE joint so the verifier can sweep it. Do not move parts after building.",
    "parts": [
      {
        "name": "base",
        "bbox": [
          50.0,
          30.0,
          10.0
        ],
        "solids": 1
      },
      {
        "name": "screw",
        "bbox": [
          10.0,
          10.0,
          26.0
        ],
        "solids": 1
      }
    ],
    "joints": [
      {
        "type": "LinearJoint",
        "parent": "base",
        "child": "screw",
        "linear_range": [
          0,
          15
        ]
      }
    ],
    "mates": [
      [
        "lift",
        "lift_c"
      ]
    ],
    "rest_interference_max_mm3": 1.0,
    "sweep_interference_max_mm3": 5.0,
    "tol": {
      "bbox_mm": 2.0
    }
  },
  {
    "id": "double_hinge",
    "prompt": "A double hinge (3 parts): base 70 x 20 x 6 (z 0..6); leafA 25 x 8 x 5 on top at x 5..30, y 6..14, z 6..11; leafB 25 x 8 x 5 at x 30..55, y 6..14, z 11..16. Revolute 'hA' on base, axis Y through (5, 10, 6), range 0..-35; revolute 'hB' on leafA, axis Y through (30, 10, 11), range 0..-35. Rigid 'hA_c' on leafA, 'hB_c' on leafB. Parts: base, leafA, leafB.\n\nCode contract: write ONE build123d python script (algebra mode, `from build123d import *`, python stdlib only, no file/network I/O, < 60 s). Build each part in its REST pose as described, assign `bodies = {\"name\": shape, ...}` with exactly the given part names. Create joints with `to_part=<part>` (RevoluteJoint/LinearJoint on the parent part with its axis and range; RigidJoint on the child part with joint_location at the mate point) and also assign `mates = [[parent_joint_label, child_joint_label], ...]` for every MOVABLE joint so the verifier can sweep it. Do not move parts after building.",
    "parts": [
      {
        "name": "base",
        "bbox": [
          70.0,
          20.0,
          6.0
        ],
        "solids": 1
      },
      {
        "name": "leafA",
        "bbox": [
          25.0,
          8.0,
          5.0
        ],
        "solids": 1
      },
      {
        "name": "leafB",
        "bbox": [
          25.0,
          8.0,
          5.0
        ],
        "solids": 1
      }
    ],
    "joints": [
      {
        "type": "RevoluteJoint",
        "parent": "base",
        "child": "leafA",
        "angular_range": [
          0,
          -35
        ]
      },
      {
        "type": "RevoluteJoint",
        "parent": "leafA",
        "child": "leafB",
        "angular_range": [
          0,
          -35
        ]
      }
    ],
    "mates": [
      [
        "hA",
        "hA_c"
      ],
      [
        "hB",
        "hB_c"
      ]
    ],
    "rest_interference_max_mm3": 1.0,
    "sweep_interference_max_mm3": 5.0,
    "tol": {
      "bbox_mm": 2.0
    }
  },
  {
    "id": "v_slider",
    "prompt": "A vertical slider: rail 30 x 24 x 60 with a vertical slot 12 x 12 (x 9..21, y 6..18) through the full height; block 10 x 10 x 16 inside the slot at z 30..46 with a tongue 10 x 10 x 6 below it (z 24..30). Linear joint 'vslide' on rail along +Z through (15, 12, 30), range 0..20 mm, 0 = rest. Parts: rail, block. Rigid 'vslide_c' on block.\n\nCode contract: write ONE build123d python script (algebra mode, `from build123d import *`, python stdlib only, no file/network I/O, < 60 s). Build each part in its REST pose as described, assign `bodies = {\"name\": shape, ...}` with exactly the given part names. Create joints with `to_part=<part>` (RevoluteJoint/LinearJoint on the parent part with its axis and range; RigidJoint on the child part with joint_location at the mate point) and also assign `mates = [[parent_joint_label, child_joint_label], ...]` for every MOVABLE joint so the verifier can sweep it. Do not move parts after building.",
    "parts": [
      {
        "name": "rail",
        "bbox": [
          30.0,
          24.0,
          60.0
        ],
        "solids": 1
      },
      {
        "name": "block",
        "bbox": [
          10.0,
          10.0,
          22.0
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
          20
        ]
      }
    ],
    "mates": [
      [
        "vslide",
        "vslide_c"
      ]
    ],
    "rest_interference_max_mm3": 1.0,
    "sweep_interference_max_mm3": 5.0,
    "tol": {
      "bbox_mm": 2.0
    }
  },
  {
    "id": "snap_lid",
    "prompt": "A snap-on lid on a tray: base tray 60 x 40 x 12, 3 mm walls/floor (cavity x 3..57, y 3..37, z 3..12). Lid: plate 60 x 40 x 4 at z 12..16 plus a border ring around the base top: outer 64.4 x 44.4, inner opening 60.4 x 40.4 (0.2 mm clearance per side), ring z 8..13, fused to the plate. Rigid joint 'snap' on base, rigid 'snap_c' on lid (no motion). Parts: base, lid.\n\nCode contract: write ONE build123d python script (algebra mode, `from build123d import *`, python stdlib only, no file/network I/O, < 60 s). Build each part in its REST pose as described, assign `bodies = {\"name\": shape, ...}` with exactly the given part names. Create joints with `to_part=<part>` (RevoluteJoint/LinearJoint on the parent part with its axis and range; RigidJoint on the child part with joint_location at the mate point) and also assign `mates = [[parent_joint_label, child_joint_label], ...]` for every MOVABLE joint so the verifier can sweep it. Do not move parts after building.",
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
    "mates": [],
    "rest_interference_max_mm3": 1.0,
    "sweep_interference_max_mm3": 5.0,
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
        return False, f"rest interference {mi:.3f} mm^3 > {max_i}: {report.get('interference_mm3')}"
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
    smax = task.get("sweep_interference_max_mm3")
    sweep = report.get("sweep_max_interference_mm3") or {}
    if smax is not None and task.get("mates"):
        if not sweep:
            return False, "no sweep measured (missing `mates`?)"
        bad = {k: v for k, v in sweep.items() if isinstance(v, (int, float)) and v > smax}
        if bad:
            return False, f"sweep interference too high: {bad} (max allowed {smax} mm^3)"
    return True, f"ok (rest {mi:.3f} mm^3, sweep {max((v for v in sweep.values() if isinstance(v,(int,float))), default=0):.3f} mm^3)"


def summarize(rows: list[dict]) -> dict:
    n = len(rows)
    passed = sum(1 for r in rows if r.get("ok"))
    cost = sum(r.get("cost_usd", 0.0) for r in rows)
    secs = sum(r.get("secs", 0.0) for r in rows)
    exec_ok = sum(1 for r in rows if r.get("exec_ok"))
    return {"n": n, "passed": passed, "pass_rate": round(passed / n, 3) if n else 0.0,
            "exec_ok": exec_ok, "total_cost_usd": round(cost, 4), "total_secs": round(secs, 1),
            "cost_per_task_usd": round(cost / n, 4) if n else 0.0,
            "min_clearance_mm": (lambda cl: round(min(cl), 3) if cl else None)(
                [r["report"]["min_clearance_mm"] for r in rows
                 if isinstance(r.get("report"), dict) and "min_clearance_mm" in r["report"]])}
