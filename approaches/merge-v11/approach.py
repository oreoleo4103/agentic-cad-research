"""repair-compile-v3: connector+opgraph artifact -> compile -> execute -> on failure
repair the ARTIFACT (not the code) and recompile. See PLAN.md."""
from __future__ import annotations

import json

MODEL = "mistral-large-4"
PLANNER_MODEL = "mistral-large-4"
FALLBACK_MODEL = "zai-glm-5-3-flash"
MAX_REPAIRS = 2

SYSTEM = ("You are an expert CAD relationships+geometry planner. Decide the mate/connectors "
          "graph FIRST, then part geometry as primitive ops. Output ONLY one JSON object.")

FALLBACK_SYSTEM = ("You are an expert build123d programmer (algebra mode, `from build123d import *`). "
                   "Python stdlib only, no I/O, < 60 s. Output exactly one fenced python block.")

PART_CONTRACT = "Assign the final solid to a module-level variable named `part`."
ASM_CONTRACT = (
    "Build each part in its rest pose; assign `bodies = {\"name\": shape, ...}` with exactly the given "
    "part names; create the joints with `to_part=<part>` and assign `mates = [[parent_label, child_label], ...]`."
)

GRAPH_PROMPT = """Task: {prompt}

Output ONLY one JSON object. For an ASSEMBLY (part names: {part_names}):
{{
 "connectors": [{{"id": "c1", "part_a": <parent>, "part_b": <child>,
   "joint_type": "RevoluteJoint"|"LinearJoint"|"RigidJoint",
   "axis_point": [x,y,z], "axis_dir": [x,y,z], "range": [a,b], "mate_point": [x,y,z], "clearance_mm": c}}],
 "parts": {{"<name>": [op, ...]}}
}}
For a SINGLE part: {{"part": [op, ...]}}.
Op vocabulary (mm; pos = min corner for box/poly, axis-base centre for cyl/cone; "cut": true subtracts):
 {{"op": "box", "dims": [x,y,z], "pos": [x,y,z]}}
 {{"op": "cyl", "r": r, "h": h, "pos": [x,y,z]}}
 {{"op": "cone", "r1": r, "r2": r, "h": h, "pos": [x,y,z]}}
 {{"op": "poly", "pts": [[x,y],...], "h": h, "pos": [x,y,z]}}
 {{"op": "rpoly", "radius": r, "sides": n, "h": h, "pos": [x,y,z]}}   (regular polygon prism, radius = circumradius, centered on pos.xy)
Post-ops on the accumulated solid (use AFTER all add/cut ops for that part):
 {{"op": "fillet", "radius": r, "edges": "vertical"|"top"|"bottom"|"z:<mm>"|"all"}}
 {{"op": "chamfer", "radius": r, "edges": "vertical"|"top"|"bottom"|"z:<mm>"|"all"}}
 ("vertical" = Z-parallel edges, "top"/"bottom" = edges on the max/min Z face, "z:<mm>" = horizontal edges at that height)
Profile prisms (great for dovetails, slots, angled cuts, corner brackets — extrude a 2D
profile along an axis, then intersect or cut; pts are (u,v) in the plane normal to the axis):
 {{"op": "prism_x", "pts": [[u,v],...], "len": L, "pos": [x,y,z]}}   u->Y, v->Z, extruded along X
 {{"op": "prism_y", "pts": [[u,v],...], "len": L, "pos": [x,y,z]}}   u->X, v->Z, extruded along Y
 {{"op": "prism_z", "pts": [[u,v],...], "len": L, "pos": [x,y,z]}}   u->X, v->Y, extruded along Z
 add "cut": true to SUBTRACT the prism, otherwise it is INTERSECTED with the solid.
Rotated cylinders (for saddles, cross-holes, bores along X or Y; base center at pos, length h):
 {{"op": "cyl_x", "r": r, "h": h, "pos": [x,y,z]}}
 {{"op": "cyl_y", "r": r, "h": h, "pos": [x,y,z]}}
SKETCH-FIRST RULE: for any part with an angled, slotted, grooved or cross-bored feature,
first draw the 2D profile in the relevant plane (use prism_x/y/z or cyl_x/cyl_y), then
add/cut the remaining solids. Compute profile points exactly so bbox and volume match the spec.
Base op first, cuts after, post-ops last."""

REPAIR_PROMPT = """Task: {prompt}

Your previous artifact failed to compile/execute:
```json
{artifact}
```
Error:
{error}

Output the CORRECTED artifact as one JSON object (same schema), fixing the error and keeping
the geometry/mates as specified."""


def run_task(task: dict, llm) -> tuple[str, float, str]:
    from common.llm import extract_code
    from common.opgraph import compile_graph, _extract_json
    from common.runner import execute_code

    is_asm = "parts" in task
    mode = "assembly" if is_asm else "part"
    contract = ASM_CONTRACT if is_asm else PART_CONTRACT
    part_names = ", ".join(p["name"] for p in task["parts"]) if is_asm else ""
    c0 = llm.last_cost
    user = GRAPH_PROMPT.format(prompt=task["prompt"], part_names=part_names)
    artifact_text = None
    code = None
    for attempt in range(MAX_REPAIRS + 1):
        if attempt == 0:
            text, _ = llm.chat(PLANNER_MODEL, [
                {"role": "system", "content": SYSTEM}, {"role": "user", "content": user}], temperature=0.0)
        else:
            text, _ = llm.chat(PLANNER_MODEL, [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": REPAIR_PROMPT.format(
                    prompt=task["prompt"], artifact=artifact_text[:4000], error=err[-1200:])},
            ], temperature=0.0)
        artifact_text = text
        if attempt == 0:
            # MERGE step: a second planner pass critiques the artifact against the task
            # spec and emits a corrected artifact (architecture: planner + critic).
            try:
                crit, _ = llm.chat(PLANNER_MODEL, [
                    {"role": "system", "content": SYSTEM},
                    {"role": "user", "content": (
                        "Task: " + task["prompt"] + "\n\nYour earlier artifact:\n```json\n"
                        + artifact_text[:6000] + "\n```\n\nCritique it against the task spec "
                        "(dimensions, profiles, groove/dovetail/slot geometry, mates). Output the "
                        "CORRECTED artifact as one JSON object, same schema. Fix any wrong dims, "
                        "missing cuts, or mis-oriented profiles.")},
                ], temperature=0.0)
                artifact_text = crit
                text = crit
            except Exception:
                pass
        try:
            code = compile_graph(_extract_json(text))
        except Exception as e:
            err = f"compile error: {e}"
            continue
        report = execute_code(code, mode)
        if report.get("ok"):
            break
        err = str(report.get("error", ""))
    if code is None:
        text, _ = llm.chat(FALLBACK_MODEL, [
            {"role": "system", "content": FALLBACK_SYSTEM},
            {"role": "user", "content": f"{task['prompt']}\n\nCode contract: {contract}"},
        ], temperature=0.0)
        return extract_code(text), llm.last_cost - c0, f"{FALLBACK_MODEL}(fallback)"
    return code, llm.last_cost - c0, f"{PLANNER_MODEL}+compiler(repair<={MAX_REPAIRS})"
