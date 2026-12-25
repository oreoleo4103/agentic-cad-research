"""consensus-n3: sample 3 candidates, execute all, pick the geometric consensus.
See PLAN.md."""
from __future__ import annotations

MODEL = "zai-glm-5-3-flash"
N = 3

SYSTEM = ("You are an expert build123d programmer (algebra mode, `from build123d import *`). "
          "Python stdlib only, no I/O, < 60 s. Output exactly one fenced python block and nothing else.")

PART_CONTRACT = "Assign the final solid to a module-level variable named `part`."
ASM_CONTRACT = (
    "Build each part in its rest pose; assign `bodies = {\"name\": shape, ...}` with exactly "
    "the given part names; create the joints with `to_part=<part>` (RevoluteJoint/LinearJoint "
    "on the parent part with axis+range, RigidJoint on the child part with joint_location at "
    "the mate point); do not move parts after building."
)


def _signature(report: dict) -> tuple:
    if not report.get("ok"):
        return ("fail",)
    if "max_interference_mm3" in report:
        jts = tuple(sorted((j["owner"], j["type"]) for j in report.get("joints", [])))
        dims = tuple(round(d, 1) for b in report["bodies"].values() for d in b["dims"])
        return ("asm", round(report["max_interference_mm3"], 1), jts, dims)
    return ("part", tuple(round(d, 1) for d in report.get("dims", [])),
            round(report.get("volume_mm3", 0) / 100) * 100, report.get("solids"))


def run_task(task: dict, llm) -> tuple[str, float, str]:
    from common.llm import extract_code
    from common.runner import execute_code

    is_asm = "parts" in task
    mode = "assembly" if is_asm else "part"
    contract = ASM_CONTRACT if is_asm else PART_CONTRACT
    c0 = llm.last_cost
    candidates = []
    for _ in range(N):
        text, _ = llm.chat(MODEL, [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": f"{task['prompt']}\n\nCode contract: {contract}"},
        ], temperature=0.4)
        candidates.append(extract_code(text))
    scored = []
    for code in candidates:
        rep = execute_code(code, mode)
        scored.append((_signature(rep), rep.get("ok", False), code))
    sigs = [s[0] for s in scored]
    best, best_score = None, (-1, False)
    for i, (sig, ok, code) in enumerate(scored):
        score = (sum(1 for j, s2 in enumerate(sigs) if j != i and s2 == sig), ok)
        if score > best_score:
            best, best_score = code, score
    if best is None:
        best = candidates[0]
    return best, llm.last_cost - c0, f"{MODEL} x{N}"
