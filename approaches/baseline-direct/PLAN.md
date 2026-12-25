# baseline-direct

## Hypothesis
A single one-shot call to a strong coder model ("write the build123d script for this
spec") is the reference point every other approach must beat.

## Algorithm
1. Build one prompt: system role (build123d expert, algebra mode, stdlib only, output one
   fenced python block) + the task's `prompt` + the code contract (`part` for single
   parts, `bodies` + joints for assemblies).
2. One call to `MODEL` at temperature 0. Extract the largest python code block.

## Models per step
| step | model | temperature |
|---|---|---|
| generate | mistral-large-4 (Mistral API) | 0.0 |

## Target
Both benchmarks (single_parts pass_rate, assemblies pass_rate); lower bound for all
other approaches.

## Contract for approach.py
- `MODEL = "mistral-large-4"`
- `generate(task, llm) -> str` (build123d code)

## Expected failure modes
- Syntax/API errors (build123d API misuse) -> execution fails.
- Wrong dimensions / missing features -> bbox/volume check fails.
- Assemblies: wrong joint types or intersecting rest pose -> interference check fails.

## Cost/time budget
~1 call/task, a few thousand tokens -> well under $0.05/task on Mistral Large 4;
< 30 s/task wall time including the sandboxed execution.
