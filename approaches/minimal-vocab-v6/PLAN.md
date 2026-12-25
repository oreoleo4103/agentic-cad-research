# minimal-vocab-v6

## Hypothesis
Hardcoding more CAD features into the compiler (fillet/chamfer post-ops, ...) is a
losing game — there are always more features. Real performance comes from the model
IMPROVISING with a small primitive vocabulary: box / cyl / cone / poly / rpoly + cut.
A chamfer is just a triangular-prism cut; a fillet an n-gon cut; a revolve a stack of
cyl/cone. Test: can the planner express L3 fillet/chamfer tasks with primitives only?

## Algorithm
Same as repair-compile-v4 (artifact -> deterministic compile -> execute -> repair the
ARTIFACT on exec failure, max 2), but the op vocabulary is restricted to primitives:
box, cyl, cone, poly, rpoly (add/cut only). The prompt explicitly shows how to build a
chamfer from a poly cut and tells the planner to decompose every feature itself.

## Models per step
| step | model | temperature |
|---|---|---|
| artifact (<=3 attempts) | mistral-large-4 | 0.0 |

## Target
single_parts_l3 (10 fillet/chamfer tasks) primarily; single_parts (29) + assemblies_hard
(16) secondarily. Compare vs repair-compile-v5 (which HAS fillet/chamfer ops) and
baseline-direct (free-form).

## Contract
`MODEL = "mistral-large-4"`, `run_task(task, llm) -> (code, cost, model)`.

## Expected failure modes
- Planner emits fillet/chamfer ops anyway -> compiler rejects -> repair loop fixes.
- Poly-cut approximations slightly off -> volume within 3%? borderline.

## Cost/time budget
1-3 calls/task, < 120 s/task.
