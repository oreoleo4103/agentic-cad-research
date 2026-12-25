"""repair-2: generate, execute, feed the traceback back for up to 2 repairs. See PLAN.md."""
from __future__ import annotations

MODEL = "zai-glm-5-3-flash"
REPAIR_MODEL = "mistral-large-4"
MAX_REPAIRS = 2

SYSTEM = ("You are an expert build123d programmer (algebra mode, `from build123d import *`). "
          "Python stdlib only, no I/O, < 60 s. Output exactly one fenced python block and nothing else.")

PART_CONTRACT = "Assign the final solid to a module-level variable named `part`."
ASM_CONTRACT = (
    "Build each part in its rest pose; assign `bodies = {\"name\": shape, ...}` with exactly "
    "the given part names; create the joints with `to_part=<part>` (RevoluteJoint/LinearJoint "
    "on the parent part with axis+range, RigidJoint on the child part with joint_location at "
    "the mate point); do not move parts after building."
)


def run_task(task: dict, llm) -> tuple[str, float, str]:
    from common.llm import extract_code
    from common.runner import execute_code

    is_asm = "parts" in task
    mode = "assembly" if is_asm else "part"
    contract = ASM_CONTRACT if is_asm else PART_CONTRACT
    user = f"{task['prompt']}\n\nCode contract: {contract}"
    c0 = llm.last_cost
    text, _ = llm.chat(MODEL, [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": user},
    ], temperature=0.0)
    code = extract_code(text)
    for attempt in range(MAX_REPAIRS + 1):
        report = execute_code(code, mode)
        if report.get("ok"):
            break
        if attempt == MAX_REPAIRS:
            break
        err = str(report.get("error", ""))[-1500:]
        text, _ = llm.chat(REPAIR_MODEL, [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": user},
            {"role": "assistant", "content": code},
            {"role": "user", "content": (
                "The script above failed when executed. Error:\n" + err +
                "\n\nOutput the FULL corrected script (one fenced python block), fixing the "
                "error and keeping the geometry as specified.")},
        ], temperature=0.0)
        code = extract_code(text)
    return code, llm.last_cost - c0, f"{MODEL}+{REPAIR_MODEL}"
