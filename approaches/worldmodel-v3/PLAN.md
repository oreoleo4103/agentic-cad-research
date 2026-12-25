# worldmodel-v3

## Hypothesis
Next-state/world-model prediction (cf. PhysCAD's execution-as-evaluation): the planner
must PREDICT the execution report of its own artifact (bbox, volume per part, rest
interference) and the run rejects self-inconsistent predictions (predicted bbox vs
prompt spec off by > 1 mm, or predicted interference > 0.5 mm^3) before compiling —
catching geometric hallucinations without executing.

## Algorithm
1. PLANNER (mistral-large-4, temp 0): emit JSON {artifact: {connectors/parts op graph},
   "predicted": {"bbox": [x,y,z] or per-part, "volume_mm3": ..., "rest_interference_mm3": ...}}.
2. SELF-CONSISTENCY CHECK (deterministic, in code): parse the prompt's stated overall
   dims? No — check internal consistency: predicted bbox must match the artifact's
   implied bbox within 1 mm (compiler can compute exact bbox from ops!); predicted
   interference must be <= 0.5. If inconsistent, one replan with the mismatch fed back.
3. Compile artifact (common/opgraph.compile_graph), execute sandboxed, return.

## Models per step
| step | model | temperature |
|---|---|---|
| artifact + prediction (<=2) | mistral-large-4 | 0.0 |

## Target
single_parts + assemblies_hard; metric: pass_rate and exec_ok.

## Contract
`MODEL = "mistral-large-4"`, `run_task(task, llm) -> (code, cost, model)`.

## Expected failure modes
- Compiler-computed bbox vs predicted mismatch triggers false replans.
- Interference prediction is hard for the LLM -> replan loop burns budget.

## Cost/time budget
1-2 calls + 1 exec/task, ~$0.01-0.05/task.
