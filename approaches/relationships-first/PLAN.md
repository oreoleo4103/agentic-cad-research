# relationships-first

## Hypothesis
Writing the RELATIONSHIP artifact (mates/connector graph for assemblies; datum +
feature-constraint intent for single parts) BEFORE any geometry — the AssemCAD /
ArtiCAD / LMBuild finding — beats code-first on fit-critical tasks (assemblies,
parts with holes/pockets).

## Algorithm
1. RELATIONSHIP PLANNER (mistral-large-4, temp 0): output ONLY a JSON relationship
   artifact, no geometry:
   - assembly: {"connectors": [{id, part_a, part_b, joint_type, axis, range,
     mate_point_a, mate_point_b, clearance_mm}], "parts": {name: {"role", "bbox"}}}
   - single part: {"datums": [...], "constraints": [{feature, dim, ref_datum,
     position}], "feature_order": [...]}
2. GEOMETRY EXECUTOR (zai-glm-5-3-flash, temp 0): implement build123d code that
   realizes the artifact exactly: for assemblies, create the joints from the
   connectors (RevoluteJoint/LinearJoint on parent_a with axis+range, RigidJoint on
   part_b at mate_point_b) and build `bodies` in the rest pose with the stated
   clearances; for parts, build features in the stated order at the stated positions.

## Models per step
| step | model | temperature |
|---|---|---|
| relationships | mistral-large-4 | 0.0 |
| geometry | zai-glm-5-3-flash | 0.0 |

## Target
assemblies pass_rate first, single_parts second, vs baseline-direct.

## Contract
`MODEL = "mistral-large-4"`, `run_task(task, llm) -> (code, cost, model)`.

## Expected failure modes
- Connector graph inconsistent with prose (wrong mate point) -> interference fail.
- Executor ignores the artifact -> same failures as baseline.
- Single-part constraint lists that don't close dimensionally -> bbox fail.

## Cost/time budget
2 calls/task, < 60 s/task, ~$0.01-0.03/task on Mistral.
