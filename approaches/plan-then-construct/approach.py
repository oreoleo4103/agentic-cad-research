"""plan-then-construct: planner model commits to a dimensioned JSON plan, executor
model writes the build123d code from it. See PLAN.md."""
from __future__ import annotations

import json
import re

MODEL = "mistral-large-4"
PLANNER_MODEL = "mistral-large-4"
EXECUTOR_MODEL = "zai-glm-5-3-flash"

SYSTEM = ("You are an expert parametric CAD engineer. You reason in millimetres and commit "
          "to explicit dimensions before any geometry exists.")

CODE_SYSTEM = ("You are an expert build123d programmer (algebra mode, `from build123d import *`). "
               "Python stdlib only, no I/O, must finish < 60 s. Output exactly one fenced python "
               "block and nothing else.")

PART_CONTRACT = "Assign the final solid to a module-level variable named `part`."
ASM_CONTRACT = (
    "Build each part in its rest pose as described; assign `bodies = {\"name\": shape, ...}` "
    "with exactly the given part names; create the joints with `to_part=<part>` (RevoluteJoint "
    "or LinearJoint on the parent part with its axis and range, RigidJoint on the child part "
    "with joint_location at the mate point); do not move parts after building them."
)

PLAN_PROMPT = """Task: {prompt}

Produce a CONSTRUCTION PLAN as a single JSON object (no code, no prose outside the JSON):
- If the task describes ONE part: {{"overall_bbox": [x, y, z],
  "features": [{{"name": ..., "dims": ..., "position": ...}}, ...],
  "build_order": ["..."], "notes": "..."}}
- If the task describes an ASSEMBLY (part names: {part_names}): {{"parts": {{"<name>": {{"bbox": [x,y,z], "features": [...]}}}},
  "mates": [{{"parent": ..., "child": ..., "joint": "RevoluteJoint"|"LinearJoint"|"RigidJoint",
  "axis": [x,y,z], "range": [a,b], "mate_point": [x,y,z], "clearance_mm": ...}}],
  "rest_pose": "..."}}
Every dimension explicit in mm. Compute feature positions so the overall bbox comes out right."""

EXEC_PROMPT = """Task: {prompt}

Construction plan (follow its numbers exactly):
```json
{plan}
```

Code contract: {contract}
Write the build123d script now."""


def _extract_json(text: str):
    m = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    cand = m.group(1) if m else text
    start, end = cand.find("{"), cand.rfind("}")
    if start == -1 or end <= start:
        raise ValueError("no JSON object in planner reply")
    return json.loads(cand[start:end + 1])


def run_task(task: dict, llm) -> tuple[str, float, str]:
    from common.llm import extract_code

    is_asm = "parts" in task
    contract = ASM_CONTRACT if is_asm else PART_CONTRACT
    part_names = ", ".join(p["name"] for p in task["parts"]) if is_asm else ""
    c0 = llm.last_cost
    plan_text, _ = llm.chat(PLANNER_MODEL, [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": PLAN_PROMPT.format(prompt=task["prompt"], part_names=part_names)},
    ], temperature=0.0)
    try:
        plan = json.dumps(_extract_json(plan_text), indent=1)
    except Exception:
        plan = plan_text[:4000]  # fallback: raw planner text
    code_text, _ = llm.chat(EXECUTOR_MODEL, [
        {"role": "system", "content": CODE_SYSTEM},
        {"role": "user", "content": EXEC_PROMPT.format(prompt=task["prompt"], plan=plan, contract=contract)},
    ], temperature=0.0)
    return extract_code(code_text), llm.last_cost - c0, f"{PLANNER_MODEL}+{EXECUTOR_MODEL}"
