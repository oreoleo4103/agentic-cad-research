"""relationships-first: relationship artifact (connectors / constraints) written
BEFORE geometry, then the executor realizes it. See PLAN.md."""
from __future__ import annotations

import json
import re

MODEL = "mistral-large-4"
PLANNER_MODEL = "mistral-large-4"
EXECUTOR_MODEL = "zai-glm-5-3-flash"

REL_SYSTEM = ("You are a CAD relationships expert. You define HOW PARTS AND FEATURES "
              "RELATE before any geometry exists. Output JSON only.")

CODE_SYSTEM = ("You are an expert build123d programmer (algebra mode, `from build123d import *`). "
               "Python stdlib only, no I/O, < 60 s. Output exactly one fenced python block and nothing else.")

PART_CONTRACT = "Assign the final solid to a module-level variable named `part`."
ASM_CONTRACT = (
    "Build each part in its rest pose; assign `bodies = {\"name\": shape, ...}` with exactly "
    "the given part names; create the joints with `to_part=<part>` exactly as the connector "
    "graph says (RevoluteJoint/LinearJoint on the parent part with axis+range, RigidJoint on "
    "the child part with joint_location at its mate point); respect the stated clearances; "
    "do not move parts after building."
)

REL_PROMPT = """Task: {prompt}

Write the RELATIONSHIP ARTIFACT as one JSON object, BEFORE any geometry. No code, no prose.
- ASSEMBLY (part names: {part_names}): {{"connectors": [{{"id": "c1", "part_a": ..., "part_b": ...,
  "joint_type": "RevoluteJoint"|"LinearJoint"|"RigidJoint", "axis": [x,y,z], "range_deg_or_mm": [a, b],
  "mate_point_a": [x,y,z], "mate_point_b": [x,y,z], "clearance_mm": c}}],
  "parts": {{"<name>": {{"role": "...", "bbox": [x,y,z]}}}}}}
  part_a is the parent (its joint stays fixed), part_b moves/attaches.
- SINGLE PART: {{"datums": ["origin corner", "..."],
  "constraints": [{{"feature": "hole d5 at (30,5)", "dim": 5.0, "ref_datum": "...", "position": [x,y,z]}}, ...],
  "feature_order": ["base plate", "holes", "..."]}}
Every mate point / position explicit in mm, consistent with the prose rest pose."""

EXEC_PROMPT = """Task: {prompt}

Relationship artifact (realize it EXACTLY — same joints, mate points, clearances, feature order):
```json
{artifact}
```

Code contract: {contract}
Write the build123d script now."""


def _extract_json(text: str):
    m = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    cand = m.group(1) if m else text
    start, end = cand.find("{"), cand.rfind("}")
    if start == -1 or end <= start:
        raise ValueError("no JSON object in reply")
    return json.loads(cand[start:end + 1])


def run_task(task: dict, llm) -> tuple[str, float, str]:
    from common.llm import extract_code

    is_asm = "parts" in task
    contract = ASM_CONTRACT if is_asm else PART_CONTRACT
    part_names = ", ".join(p["name"] for p in task["parts"]) if is_asm else ""
    c0 = llm.last_cost
    rel_text, _ = llm.chat(PLANNER_MODEL, [
        {"role": "system", "content": REL_SYSTEM},
        {"role": "user", "content": REL_PROMPT.format(prompt=task["prompt"], part_names=part_names)},
    ], temperature=0.0)
    try:
        artifact = json.dumps(_extract_json(rel_text), indent=1)
    except Exception:
        artifact = rel_text[:4000]
    code_text, _ = llm.chat(EXECUTOR_MODEL, [
        {"role": "system", "content": CODE_SYSTEM},
        {"role": "user", "content": EXEC_PROMPT.format(prompt=task["prompt"], artifact=artifact, contract=contract)},
    ], temperature=0.0)
    return extract_code(code_text), llm.last_cost - c0, f"{PLANNER_MODEL}+{EXECUTOR_MODEL}"
