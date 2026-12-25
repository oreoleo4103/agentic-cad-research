"""consensus-plan-v2: sample 3 plan+code candidates, execute all, geometric consensus.
See PLAN.md."""
from __future__ import annotations

import json
import re

MODEL = "mistral-large-4"
PLANNER_MODEL = "mistral-large-4"
EXECUTOR_MODEL = "zai-glm-5-3-flash"
N = 3

PLAN_SYSTEM = "You are an expert parametric CAD engineer. Commit to explicit mm dimensions in JSON."
CODE_SYSTEM = ("You are an expert build123d programmer (algebra mode, `from build123d import *`). "
               "Python stdlib only, no I/O, < 60 s. Output exactly one fenced python block and nothing else.")

PART_CONTRACT = "Assign the final solid to a module-level variable named `part`."
ASM_CONTRACT = (
    "Build each part in its rest pose; assign `bodies = {\"name\": shape, ...}` with exactly "
    "the given part names; create the joints with `to_part=<part>` (RevoluteJoint/LinearJoint on "
    "the parent part with axis+range, RigidJoint on the child part with joint_location at the "
    "mate point); do not move parts after building."
)

PLAN_PROMPT = """Task: {prompt}

Construction plan as one JSON object (no code): {{"overall_bbox": [x,y,z], "features": [...], "build_order": [...]}}
for one part, or {{"parts": {{name: {{"bbox": [...], "features": [...]}}}}, "mates": [{{"parent","child","joint","axis","range","mate_point","clearance_mm"}}], "rest_pose": "..."}}
for an assembly (part names: {part_names}). Every dimension explicit in mm."""

EXEC_PROMPT = """Task: {prompt}

Plan (follow its numbers exactly):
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
        raise ValueError("no JSON")
    return json.loads(cand[start:end + 1])


def _signature(report: dict) -> tuple:
    if not report.get("ok"):
        return ("fail",)
    if "max_interference_mm3" in report:
        jts = tuple(sorted((j["owner"], j["type"]) for j in report.get("joints", [])))
        dims = tuple(round(d, 1) for b in report["bodies"].values() for d in b["dims"])
        return ("asm", round(report["max_interference_mm3"], 1), jts, dims)
    return ("part", tuple(round(d, 1) for d in report.get("dims", [])),
            round(report.get("volume_mm3", 0) / 100) * 100, report.get("solids"))


def run_task(task: dict, llm) -> tuple[str, float, str]:
    from common.llm import extract_code
    from common.runner import execute_code

    is_asm = "parts" in task
    mode = "assembly" if is_asm else "part"
    contract = ASM_CONTRACT if is_asm else PART_CONTRACT
    part_names = ", ".join(p["name"] for p in task["parts"]) if is_asm else ""
    c0 = llm.last_cost
    candidates = []
    for _ in range(N):
        plan_text, _ = llm.chat(PLANNER_MODEL, [
            {"role": "system", "content": PLAN_SYSTEM},
            {"role": "user", "content": PLAN_PROMPT.format(prompt=task["prompt"], part_names=part_names)},
        ], temperature=0.5)
        try:
            plan = json.dumps(_extract_json(plan_text))
        except Exception:
            plan = plan_text[:3000]
        code_text, _ = llm.chat(EXECUTOR_MODEL, [
            {"role": "system", "content": CODE_SYSTEM},
            {"role": "user", "content": EXEC_PROMPT.format(prompt=task["prompt"], plan=plan, contract=contract)},
        ], temperature=0.5)
        candidates.append(extract_code(code_text))
    scored = [(_signature(execute_code(c, mode)), execute_code(c, mode).get("ok", False), c)
              for c in candidates]
    scored = []
    for code in candidates:
        rep = execute_code(code, mode)
        scored.append((_signature(rep), rep.get("ok", False), code))
    best, best_score = candidates[0], (-1, False)
    sigs = [s[0] for s in scored]
    for i, (sig, ok, code) in enumerate(scored):
        score = (sum(1 for j, s2 in enumerate(sigs) if j != i and s2 == sig), ok)
        if score > best_score:
            best, best_score = code, score
    return best, llm.last_cost - c0, f"{PLANNER_MODEL}+{EXECUTOR_MODEL} x{N}"
