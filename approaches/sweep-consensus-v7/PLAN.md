# sweep-consensus-v7

## Hypothesis
Consensus voting over COMPILED connector artifacts, with the sweep interference in the
vote signature, is the strongest assembly architecture: compiler guarantees valid
joint code, voting picks the geometrically consistent artifact, sweep check rejects
mechanisms that collide in motion.

## Algorithm
N=3 artifacts (mistral-large-4, temp 0.5) -> compile each (common/opgraph) -> execute
sandboxed -> signature includes max rest interference AND max sweep interference ->
majority vote. Fallback: free-form executor call.

## Models per step
| step | model | temperature |
|---|---|---|
| artifact x3 | mistral-large-4 | 0.5 |

## Target
assemblies_hard (16), assemblies, single_parts (29), single_parts_l3 (10).

## Contract
`MODEL = "mistral-large-4"`, `run_task(task, llm) -> (code, cost, model)`.

## Expected failure modes
- Shared misreading across samples -> wrong consensus.
- No compilable sample -> fallback (weak on assemblies).

## Cost/time budget
3 calls + 3 execs/task, < 150 s/task.
