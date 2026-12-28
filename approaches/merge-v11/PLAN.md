# merge-v11

## Hypothesis
A second planner pass that CRITIQUES the first artifact against the task spec
(planner + critic architecture) catches wrong dims / missing cuts / mis-oriented
profiles before compilation — targeting the universal misses (pulley groove,
dovetail taper) without adding tools.

## Algorithm
sketch-first-v10 pipeline + one extra mistral-large-4 call after the first artifact:
"critique this artifact against the task spec, output corrected JSON". Then compile,
execute, artifact-repair (max 2) as before.

## Models per step
| step | model | temperature |
|---|---|---|
| artifact + critique (<=4 calls) | mistral-large-4 | 0.0 |

## Target
single_parts (29) hard tasks; l3; assemblies_hard.

## Contract
`MODEL = "mistral-large-4"`, `run_task(task, llm) -> (code, cost, model)`.
