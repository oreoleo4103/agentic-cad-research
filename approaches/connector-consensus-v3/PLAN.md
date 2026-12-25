# connector-consensus-v3

## Hypothesis
Combine the two wave-1/2 winners: sample N=3 connector-graph + op-graph artifacts
(relationships FIRST), compile each deterministically (compiler => valid joint code),
execute all, and pick the GEOMETRIC CONSENSUS (including sweep interference for
assemblies). Voting over compiled artifacts fixes the "all samples crash" failure of
consensus-n3/plan-v2 on assemblies.

## Algorithm
1. N=3 samples (mistral-large-4, temperature 0.5): each emits ONE JSON with
   "connectors" (mates) + "parts" op graph (vocabulary in common/opgraph.py).
2. Compile each with common.opgraph.compile_graph (deterministic; invalid -> skip).
3. Execute each sandboxed (mode part/assembly). Signature: parts ->
   (dims, volume, solids); assemblies -> (max rest interference, sweep max, joint
   types, dims).
4. Return the candidate whose signature matches the most others (ties: exec_ok,
   then lower interference). If no candidate compiles/executes, fall back to one
   free-form executor call.

## Models per step
| step | model | temperature |
|---|---|---|
| artifact x3 | mistral-large-4 | 0.5 |
| fallback | zai-glm-5-3-flash | 0.0 |

## Target
assemblies_hard (new, with motion sweep) + assemblies + single_parts, vs
relationships-first-v2 (wave-2 winner).

## Contract
`MODEL = "mistral-large-4"`, `run_task(task, llm) -> (code, cost, model)`.

## Expected failure modes
- All 3 artifacts share the same geometric misreading -> wrong consensus.
- Compiler rejects all samples -> fallback free-form (weak on assemblies).

## Cost/time budget
3 calls + 3 execs/task, ~$0.05-0.2/task, < 120 s/task.
