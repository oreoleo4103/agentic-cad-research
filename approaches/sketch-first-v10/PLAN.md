# sketch-first-v10

## Hypothesis
The remaining hard parts (bearing_block saddle, dovetail taper, pulley groove) need
SKETCH-FIRST decomposition: draw the 2D profile in the plane of the feature and
extrude/cut it (prism_x/y/z, cyl_x/cyl_y), instead of stacking axis-aligned boxes.
v8 had the ops but the planner didn't use them; v10 makes sketch-first an explicit rule
and adds rotated cylinders.

## Algorithm
decompose-v8 pipeline (artifact -> compile -> execute -> repair artifact, max 2) with
vocabulary box/cyl/cone/poly/rpoly/prism_x/y/z/cyl_x/cyl_y/fillet/chamfer + explicit
sketch-first instruction in the prompt.

## Models per step
| step | model | temperature |
|---|---|---|
| artifact (<=3) | mistral-large-4 | 0.0 |

## Target
single_parts (29) hard tasks; l3 (10); assemblies_hard (16).

## Contract
`MODEL = "mistral-large-4"`, `run_task(task, llm) -> (code, cost, model)`.

## Expected failure modes
- Planner still stacks boxes -> same fails as v8.
- Profile point arithmetic errors -> repair loop.

## Cost/time budget
1-3 calls/task, < 120 s/task.
