# plan-then-construct

## Hypothesis
Forcing the model to commit to a dimensioned construction plan (JSON) BEFORE writing
code reduces hallucinated dimensions and API misuse vs one-shot generation.

## Algorithm
1. PLANNER (mistral-large-4, temp 0): read the task prompt, output a JSON plan:
   - single part: {"overall_bbox": [x,y,z], "features": [{name, dims, position}...],
     "build_order": [1..n], "notes": "..."} — every number explicit, in mm.
   - assembly: {"parts": {name: {"bbox": [...], "features": [...]}},
     "mates": [{parent, child, joint: "RevoluteJoint"|"LinearJoint"|"RigidJoint",
     axis, range, mate_point, clearance_mm}], "rest_pose": "..."}.
   No code in the plan, JSON only.
2. EXECUTOR (zai-glm-5-3-flash, temp 0): original prompt + plan JSON + code contract ->
   one build123d script. Must follow the plan's numbers exactly.

## Models per step
| step | model | temperature |
|---|---|---|
| plan | mistral-large-4 | 0.0 |
| code | zai-glm-5-3-flash | 0.0 |

## Target
single_parts + assemblies pass_rate vs baseline-direct.

## Contract for approach.py
`MODEL = "mistral-large-4"`, `run_task(task, llm) -> (code, cost_usd, model)`.

## Expected failure modes
- Planner emits invalid JSON -> parse fail -> fall back to executor-only (recorded).
- Executor deviates from plan numbers -> bbox/volume fail.
- Assembly mates misread -> interference/joint fail.

## Cost/time budget
2 calls/task (~$0.01-0.03 on Mistral), < 60 s/task.
