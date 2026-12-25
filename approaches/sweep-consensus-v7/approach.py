"""connector-consensus-v3: sample 3 connector+opgraph artifacts, compile each
deterministically, execute all, pick the geometric consensus. See PLAN.md."""
from __future__ import annotations

MODEL = "mistral-large-4"
PLANNER_MODEL = "mistral-large-4"
FALLBACK_MODEL = "zai-glm-5-3-flash"
N = 3

SYSTEM = ("You are an expert CAD relationships+geometry planner. Decide the mate/connectors "
          "graph FIRST, then the part geometry as primitive ops. Output ONLY one JSON object.")

FALLBACK_SYSTEM = ("You are an expert build123d programmer (algebra mode, `from build123d import *`). "
                   "Python stdlib only, no I/O, < 60 s. Output exactly one fenced python block.")

PART_CONTRACT = "Assign the final solid to a module-level variable named `part`."
ASM_CONTRACT = (
    "Build each part in its rest pose; assign `bodies = {\"name\": shape, ...}` with exactly the given "
    "part names; create the joints with `to_part=<part>` and assign `mates = [[parent_label, child_label], ...]`."
)

GRAPH_PROMPT = """Task: {prompt}

Output ONLY one JSON object. For an ASSEMBLY (part names: {part_names}):
{{
 "connectors": [{{"id": "c1", "part_a": <parent>, "part_b": <child>,
   "joint_type": "RevoluteJoint"|"LinearJoint"|"RigidJoint",
   "axis_point": [x,y,z], "axis_dir": [x,y,z], "range": [a,b], "mate_point": [x,y,z], "clearance_mm": c}}],
 "parts": {{"<name>": [op, ...]}}
}}
For a SINGLE part: {{"part": [op, ...]}}.

Op vocabulary (mm; pos = min corner for box/poly, axis-base centre for cyl/cone; "cut": true subtracts):
 {{"op": "box", "dims": [x,y,z], "pos": [x,y,z]}}
 {{"op": "cyl", "r": r, "h": h, "pos": [x,y,z]}}
 {{"op": "cone", "r1": r, "r2": r, "h": h, "pos": [x,y,z]}}
 {{"op": "poly", "pts": [[x,y],...], "h": h, "pos": [x,y,z]}}
 {{"op": "rpoly", "radius": r, "sides": n, "h": h, "pos": [x,y,z]}}
Base op first, cuts after. Joints in "joints"-equivalent form are derived from "connectors"
(parent=part_a, child=part_b, label=id). Make geometry realize the connectors (clearances!)."""


def _signature(report: dict) -> tuple:
    if not report.get("ok"):
        return ("fail",)
    if "max_interference_mm3" in report:
        jts = tuple(sorted((j["owner"], j["type"]) for j in report.get("joints", [])))
        dims = tuple(round(d, 1) for b in report["bodies"].values() for d in b["dims"])
        sw = report.get("sweep_max_interference_mm3") or {}
        swv = max((v for v in sw.values() if isinstance(v, (int, float))), default=0.0)
        return ("asm", round(report["max_interference_mm3"], 1), round(swv, 1), jts, dims)
    return ("part", tuple(round(d, 1) for d in report.get("dims", [])),
            round(report.get("volume_mm3", 0) / 100) * 100, report.get("solids"))


def run_task(task: dict, llm) -> tuple[str, float, str]:
    from common.llm import extract_code
    from common.opgraph import compile_graph, _extract_json
    from common.runner import execute_code

    is_asm = "parts" in task
    mode = "assembly" if is_asm else "part"
    contract = ASM_CONTRACT if is_asm else PART_CONTRACT
    part_names = ", ".join(p["name"] for p in task["parts"]) if is_asm else ""
    c0 = llm.last_cost
    candidates = []
    for _ in range(N):
        text, _ = llm.chat(PLANNER_MODEL, [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": GRAPH_PROMPT.format(prompt=task["prompt"], part_names=part_names)},
        ], temperature=0.5)
        try:
            graph = _extract_json(text)
            if "parts" not in graph and "part" not in graph:
                continue
            candidates.append(compile_graph(graph))
        except Exception:
            continue
    if not candidates:
        text, _ = llm.chat(FALLBACK_MODEL, [
            {"role": "system", "content": FALLBACK_SYSTEM},
            {"role": "user", "content": f"{task['prompt']}\n\nCode contract: {contract}"},
        ], temperature=0.0)
        return extract_code(text), llm.last_cost - c0, f"{FALLBACK_MODEL}(fallback)"
    scored = []
    for code in candidates:
        rep = execute_code(code, mode)
        scored.append((_signature(rep), rep.get("ok", False), code))
    sigs = [s[0] for s in scored]
    best, best_score = candidates[0], (-1, False)
    for i, (sig, ok, code) in enumerate(scored):
        score = (sum(1 for j, s2 in enumerate(sigs) if j != i and s2 == sig), ok)
        if score > best_score:
            best, best_score = code, score
    return best, llm.last_cost - c0, f"{PLANNER_MODEL}+compiler x{N}"
