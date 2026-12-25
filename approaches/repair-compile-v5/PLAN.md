# repair-compile-v5

v4 + fillet/chamfer post-ops in the op vocabulary (edge selectors: vertical/top/bottom/z:<mm>/all),
targeting the single_parts_l3 fillet/chamfer benchmark where the compiler previously fell back.

v3 + extended op vocabulary: `rpoly` (regular-polygon prism) so hex standoffs, hex sockets
and polygon bosses compile instead of falling back to free-form code.

## Hypothesis
relationships-first-v2 (connector graph + op graph + deterministic compiler) is the
best wave-2 approach, but a bad artifact still yields a broken part. Adding a REPAIR
loop on top — when execution fails, feed the traceback back to mistral-large-4 to fix
the ARTIFACT (not the code), recompile — should push assemblies_hard and single_parts
closer to 100% without giving up the compiler's guarantees.

## Algorithm
1. PLANNER (mistral-large-4, temp 0) emits connectors + op graph JSON (as in
   relationships-first-v2).
2. compile_graph (common/opgraph.py) -> code; execute sandboxed.
3. If execution fails: send the artifact JSON + truncated traceback to the planner with
   "fix the artifact" (max 2 repairs), recompile, re-execute. Return last code.
4. Fallback: free-form executor call if all compiles fail.

## Models per step
| step | model | temperature |
|---|---|---|
| artifact (<=3 attempts) | mistral-large-4 | 0.0 |
| fallback | zai-glm-5-3-flash | 0.0 |

## Target
assemblies_hard + assemblies + single_parts vs relationships-first-v2.

## Contract
`MODEL = "mistral-large-4"`, `run_task(task, llm) -> (code, cost, model)`.

## Expected failure modes
- Repair edits the wrong part of the artifact -> same error twice.
- Compiler-valid but geometrically wrong artifact -> repair can't see it (exec ok).

## Cost/time budget
1-3 calls + 1-3 execs/task, ~$0.02-0.1/task, < 120 s/task.
