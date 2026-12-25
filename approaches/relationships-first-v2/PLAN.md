# relationships-first-v2

## Hypothesis
Hybrid of the two SOTA recipes: the LLM writes the RELATIONSHIP artifact (connector /
mate graph, AssemCAD-style ports+mates, ArtiCAD-style Connector) AND an operation
graph per part; a DETERMINISTIC compiler emits the joints (so joint code is always
API-valid — v1 of relationships-first lost assemblies 1/6 because free-form joint code
crashed) and the geometry. Relationships still come before geometry.

## Algorithm
1. PLANNER (mistral-large-4, temp 0): one JSON reply with BOTH:
   - "connectors": [{id, part_a, part_b, joint_type, axis_point, axis_dir, range,
     mate_point, clearance_mm}] (part_a = parent, joint stays fixed)
   - "parts": {name: [ops...]} with the same op vocabulary as opgraph-compile
     (box/cyl/cone/poly, "cut": true to subtract, pos = min corner / axis base).
   Connector is decided FIRST (it constrains part geometry: mate points, clearances).
2. COMPILER (pure Python, no LLM): emits `bodies` + joints exactly as in
   opgraph-compile-v2 (RigidJoint on BOTH parts for rigid mates, RevoluteJoint /
   LinearJoint on the parent + RigidJoint on the child otherwise). Geometry from ops.
3. Invalid JSON -> fallback single executor call.

## Models per step
| step | model | temperature |
|---|---|---|
| connectors + op graph | mistral-large-4 | 0.0 |
| fallback only | zai-glm-5-3-flash | 0.0 |

## Target
assemblies pass_rate (SOTA: AssemCAD SR 89.2% / APR 87.5% on their text-to-assembly
benchmark) and single_parts pass_rate vs wave-1 winners (consensus-n3 19/20,
relationships-first 19/20).

## Contract
`MODEL = "mistral-large-4"`, `run_task(task, llm) -> (code, cost, model)`.

## Expected failure modes
- Connector mate points inconsistent with op-graph geometry -> interference fail.
- Planner merges the two artifacts badly -> fallback path.

## Cost/time budget
1 call/task, < 60 s/task, ~$0.01-0.03/task.
