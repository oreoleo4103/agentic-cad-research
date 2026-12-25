# opgraph-compile-v2

Same as opgraph-compile, with one fix: for a RigidJoint mate the compiler now emits a
RigidJoint on BOTH the parent and the child part (v1 emitted only the child's, so the
verifier's 'joint on parent' check failed for snap_lid / bottle_cap).

## Hypothesis
An OPERATION GRAPH (ordered primitive ops with explicit dims) compiled by a
deterministic Python compiler — not free-form code — removes the LLM's ability to
emit API-invalid or dimensionally inconsistent scripts; the LLM only chooses ops.

## Algorithm
1. PLANNER (mistral-large-4, temp 0): emit ONLY a JSON operation graph:
   - single part: {"part": [ops...]}
   - assembly: {"parts": {"<name>": [ops...]}, "joints": [{parent, child, label,
     type, axis, range, mate_point}]}
   Op vocabulary (each op also accepts "cut": true to subtract):
   {"op":"box","dims":[x,y,z],"pos":[x,y,z]}
   {"op":"cyl","r":r,"h":h,"pos":[x,y,z]}
   {"op":"cone","r1":r1,"r2":r2,"h":h,"pos":[x,y,z]}
   {"op":"poly","pts":[[x,y],...],"h":h,"pos":[x,y,z]}   (polygon in XY, extruded +Z)
   pos = min-corner (box/poly) or axis-base centre (cyl/cone) of the primitive.
2. COMPILER (pure Python, no LLM, in approach.py): validates the graph and emits the
   build123d script deterministically (Pos(...) * Solid.make_box / make_cylinder /
   make_cone / extrude(Polygon(...)); `+=` fuse, `-=` cut; joints per spec).
3. If the planner JSON is invalid, fall back to one executor call writing code
   directly (recorded in the run).

## Models per step
| step | model | temperature |
|---|---|---|
| op graph | mistral-large-4 | 0.0 |
| fallback only | zai-glm-5-3-flash | 0.0 |

## Target
single_parts + assemblies pass_rate vs baseline; expect high exec_ok (compiler
output always parses) and fewer dimensional slips.

## Contract
`MODEL = "mistral-large-4"`, `run_task(task, llm) -> (code, cost, model)`.

## Expected failure modes
- Planner emits ops outside the vocabulary / bad JSON -> fallback path.
- Op ordering wrong (cut before base exists) -> compiler still emits valid code but
  wrong shape -> volume/bbox fail.

## Cost/time budget
1 call/task (~$0.005-0.02), < 60 s/task.
