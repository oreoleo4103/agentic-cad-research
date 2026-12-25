# repair-2

## Hypothesis
One-shot code fails mostly on execution errors (build123d API misuse) and small
dimensional slips; feeding the actual traceback back for up to 2 repair iterations
fixes a large share of these (self-repair / coder-reviewer loop from the pipeline).

## Algorithm
1. EXECUTOR (zai-glm-5-3-flash, temp 0) writes code from prompt + contract.
2. Execute sandboxed (common.runner.execute_code). If ok, return.
3. Otherwise send the error (truncated traceback / verifier-style message) back to a
   REPAIR model (mistral-large-4, temp 0): "fix this exact error, output full corrected
   script". Max 2 repairs; return the last code regardless.

## Models per step
| step | model | temperature |
|---|---|---|
| initial code | zai-glm-5-3-flash | 0.0 |
| repair (<=2) | mistral-large-4 | 0.0 |

## Target
single_parts + assemblies pass_rate and exec_ok rate vs baseline-direct.

## Contract
`MODEL = "zai-glm-5-3-flash"`, `run_task(task, llm) -> (code, cost, model)`.

## Expected failure modes
- Error message not informative enough for repair -> repeated failure.
- Repair "fixes" the error but breaks dimensions -> bbox/volume fail.

## Cost/time budget
1-3 calls + 1-3 executions per task, ~$0.01-0.05/task, < 120 s/task.
