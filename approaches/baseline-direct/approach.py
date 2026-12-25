"""baseline-direct: one-shot 'LLM writes the build123d script' (see PLAN.md)."""
from __future__ import annotations

MODEL = "mistral-large-4"

SYSTEM = (
    "You are an expert parametric CAD programmer using build123d (algebra mode, "
    "`from build123d import *`). Python stdlib only. No file, network or other I/O. "
    "The script must run in under 60 seconds. Output exactly one fenced python code "
    "block and nothing else."
)

PART_CONTRACT = (
    "Assign the final solid to a module-level variable named `part`."
)

ASSEMBLY_CONTRACT = (
    "Build each part in its rest pose as described, then assign "
    "`bodies = {\"name\": shape, ...}` with exactly the given part names. Also create the "
    "joints with `to_part=<part>` so they appear in `part.joints`: a RevoluteJoint or "
    "LinearJoint on the parent part (with axis/range), a RigidJoint on the child part with "
    "joint_location at the mate point. Do not move parts after building them."
)


def generate(task: dict, llm) -> str:
    from common.llm import extract_code

    is_asm = "parts" in task
    contract = ASSEMBLY_CONTRACT if is_asm else PART_CONTRACT
    user = f"{task['prompt']}\n\nCode contract: {contract}"
    text, _cost = llm.chat(MODEL, [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": user},
    ], temperature=0.0)
    return extract_code(text)
