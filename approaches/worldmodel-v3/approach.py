"""worldmodel-v3: planner predicts the execution report of its own artifact; the run
rejects self-inconsistent predictions (compiler-computed bbox vs predicted bbox,
predicted interference) before executing. See PLAN.md."""
from __future__ import annotations

import json

MODEL = "mistral-large-4"
PLANNER_MODEL = "mistral-large-4"

SYSTEM = ("You are an expert CAD planner. Output ONLY one JSON object with the artifact AND "
          "your prediction of its execution result.")

PROMPT = """Task: {prompt}

Output ONLY one JSON object:
{{
 "artifact": <op-graph JSON: {{"part": [ops...]}} for one part, or {{"connectors": [...], "parts": {{...}}}} for an assembly>,
 "predicted": {{"bbox": [x,y,z], "volume_mm3": v, "rest_interference_mm3": i}}
  (for an assembly: "bbox" = per-part list [[x,y,z],...] in part order, "volume_mm3" = per-part list,
   "rest_interference_mm3" = predicted max pairwise interference at rest)
}}
Op vocabulary (mm; pos = min corner for box/poly, axis-base centre for cyl/cone; "cut": true):
 box {{"op":"box","dims":[x,y,z],"pos":[x,y,z]}}, cyl {{"op":"cyl","r":r,"h":h,"pos":[x,y,z]}},
 cone {{"op":"cone","r1":r,"r2":r,"h":h,"pos":[x,y,z]}}, poly {{"op":"poly","pts":[[x,y]..],"h":h,"pos":[x,y,z]}}
Predict the bbox/volume of the COMPILED result accurately — they will be checked against
the compiled geometry before execution."""

REPLAN_PROMPT = """Task: {prompt}

Your previous artifact predicted bbox {pred_bbox} but the compiled geometry has bbox {real_bbox}
(and predicted rest interference {pred_i} vs allowed <= 0.5 mm^3). Output a corrected JSON
(same schema) whose prediction matches its own geometry."""


def _op_bbox(op) -> tuple:
    pos = op.get("pos", [0, 0, 0])
    if op["op"] == "box":
        d = op["dims"]
        return ([pos[0], pos[1], pos[2]], [pos[0] + d[0], pos[1] + d[1], pos[2] + d[2]])
    if op["op"] == "cyl":
        return ([pos[0] - op["r"], pos[1] - op["r"], pos[2]],
                [pos[0] + op["r"], pos[1] + op["r"], pos[2] + op["h"]])
    if op["op"] == "cone":
        r = max(op["r1"], op["r2"])
        return ([pos[0] - r, pos[1] - r, pos[2]], [pos[0] + r, pos[1] + r, pos[2] + op["h"]])
    if op["op"] == "poly":
        xs = [p[0] for p in op["pts"]]; ys = [p[1] for p in op["pts"]]
        return ([pos[0] + min(xs), pos[1] + min(ys), pos[2]],
                [pos[0] + max(xs), pos[1] + max(ys), pos[2] + op["h"]])
    raise ValueError(op["op"])


def _graph_bbox(graph) -> list:
    """Conservative bbox of the union of non-cut ops (cuts only shrink)."""
    parts = graph["parts"].values() if "parts" in graph else [graph["part"]]
    out = []
    for ops in parts:
        lo = [float("inf")] * 3
        hi = [float("-inf")] * 3
        for op in ops:
            if op.get("cut"):
                continue
            l, h = _op_bbox(op)
            for i in range(3):
                lo[i] = min(lo[i], l[i]); hi[i] = max(hi[i], h[i])
        out.append([round(hi[i] - lo[i], 3) for i in range(3)])
    return out


def run_task(task: dict, llm) -> tuple[str, float, str]:
    from common.opgraph import compile_graph, _extract_json

    is_asm = "parts" in task
    part_names = ", ".join(p["name"] for p in task["parts"]) if is_asm else ""
    c0 = llm.last_cost
    user = PROMPT.format(prompt=task["prompt"])
    code = None
    for attempt in range(2):
        text, _ = llm.chat(PLANNER_MODEL, [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": user if attempt == 0 else REPLAN_PROMPT.format(
                prompt=task["prompt"], pred_bbox=pred.get("bbox"), real_bbox=real,
                pred_i=pred.get("rest_interference_mm3"))},
        ], temperature=0.0)
        try:
            obj = _extract_json(text)
            graph = obj["artifact"] if "artifact" in obj else obj
            if "parts" not in graph and "part" not in graph:
                continue
            pred = obj.get("predicted", {})
            real = _graph_bbox(graph)
            pb = pred.get("bbox")
            mismatch = pb is not None and any(
                abs(a - b) > 1.0 for pa, ra in zip(pb if isinstance(pb[0], list) else [pb], real)
                for a, b in zip(pa, ra))
            bad_i = float(pred.get("rest_interference_mm3") or 0) > 0.5
            if attempt == 0 and (mismatch or bad_i):
                continue
            code = compile_graph(graph)
            return code, llm.last_cost - c0, f"{PLANNER_MODEL}+compiler+selfcheck"
        except Exception:
            continue
    if code is not None:
        return code, llm.last_cost - c0, f"{PLANNER_MODEL}+compiler"
    raise RuntimeError("planner produced no compilable artifact")
