# consensus-plan-v2

## Hypothesis
Wave-1 winners were consensus-n3 (19/20 parts, sample-and-vote) and
plan-then-construct (strong plans). Combining them — sample N=3 PLAN+CODE
candidates from the plan-then-construct pipeline, execute all, pick the geometric
consensus — should push single_parts toward 20/20 and lift assemblies too.

## Algorithm
1. For each of N=3 samples (temperature 0.5): PLANNER (mistral-large-4) emits the JSON
   construction plan; EXECUTOR (zai-glm-5-3-flash) writes code from prompt+plan.
2. Execute each candidate sandboxed; signature = (exec_ok, rounded dims, rounded
   volume, solids) for parts / (max interference, joint types, dims) for assemblies.
3. Return the candidate whose signature matches the most others (ties: exec_ok, then
   first). If all fail, return the first.

## Models per step
| step | model | temperature |
|---|---|---|
| plan x3 | mistral-large-4 | 0.5 |
| code x3 | zai-glm-5-3-flash | 0.5 |

## Target
single_parts 20/20; assemblies pass_rate; vs SOTA (ArtiCAD ~98-100% single-part
quality on its benchmark, AssemCAD SR 89.2% assemblies).

## Contract
`MODEL = "mistral-large-4"`, `run_task(task, llm) -> (code, cost, model)`.

## Expected failure modes
- Systematic misreading shared by all 3 samples (e.g. pulley groove) -> wrong majority.
- Plan JSON parse failures -> raw-text fallback degrades to one-shot quality.

## Cost/time budget
6 calls + 3 executions/task, ~$0.05-0.15/task, < 120 s/task.
