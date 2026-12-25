# consensus-n3

## Hypothesis
Sampling N=3 independent generations, executing all of them, and picking the
GEOMETRIC CONSENSUS (the candidate whose shape signature is closest to the majority)
filters out one-shot outliers better than a single sample.

## Algorithm
1. Sample N=3 code candidates from the executor model (zai-glm-5-3-flash,
   temperature 0.4 for diversity; separate calls).
2. Execute each candidate sandboxed (common.runner.execute_code, mode part/assembly).
3. Signature of a candidate: exec_ok, rounded dims, rounded volume, solids
   (parts) / max interference + joint types (assemblies).
4. Pick the candidate whose signature matches the most other candidates
   (majority cluster); tie-break: exec_ok first, then lowest interference/closest
   to median volume. If all fail to execute, return the first candidate.

## Models per step
| step | model | temperature |
|---|---|---|
| sample x3 | zai-glm-5-3-flash | 0.4 |

## Target
single_parts + assemblies pass_rate vs baseline-direct; cost per task ~3x a
single call but still cheap on the flash model.

## Contract
`MODEL = "zai-glm-5-3-flash"`, `run_task(task, llm) -> (code, cost, model)`.

## Expected failure modes
- All 3 samples wrong in the same way (systematic bias) -> consensus picks a wrong
  majority.
- Signature collisions between different shapes -> mispick.

## Cost/time budget
3 calls + 3 executions per task, ~$0.005-0.02/task, < 90 s/task.
