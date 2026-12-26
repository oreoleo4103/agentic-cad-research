# decompose-v8

## Hypothesis
v5's failures (dovetail_block, slotted_angle, corner_bracket) need PROFILE-BASED
construction, not more feature ops: extrude a 2D profile along X/Y/Z and intersect
or cut (prism_x/y/z ops). This is a different decomposition architecture (profile
prisms), still compiled deterministically with CAD-tool-level ops.

## Algorithm
Same as repair-compile-v5 (artifact -> compile -> execute -> repair artifact, max 2),
vocabulary extended with prism_x/prism_y/prism_z (intersect by default, "cut": true to
subtract). Prompt explicitly teaches profile-prism decomposition for angled/slot/corner
geometry.

## Models per step
| step | model | temperature |
|---|---|---|
| artifact (<=3) | mistral-large-4 | 0.0 |

## Target
single_parts (29) — especially dovetail/slot/corner/pulley/bearing_block; l3 (10);
assemblies_hard (16).

## Contract
`MODEL = "mistral-large-4"`, `run_task(task, llm) -> (code, cost, model)`.

## Expected failure modes
- Planner mis-orients prism profiles -> wrong bbox -> repair loop.
- Intersect-vs-cut confusion -> repair.

## Cost/time budget
1-3 calls/task, < 120 s/task.
