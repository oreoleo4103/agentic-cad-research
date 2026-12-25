"""opgraph-compile: LLM emits an operation graph, a deterministic compiler emits the
build123d code. See PLAN.md."""
from __future__ import annotations

import json
import re

MODEL = "mistral-large-4"
PLANNER_MODEL = "mistral-large-4"
FALLBACK_MODEL = "zai-glm-5-3-flash"

SYSTEM = ("You are an expert CAD planner. You output ONLY a JSON operation graph "
          "(ordered primitive ops with explicit mm dims). No code, no prose.")

FALLBACK_SYSTEM = ("You are an expert build123d programmer (algebra mode, `from build123d import *`). "
                   "Python stdlib only, no I/O, < 60 s. Output exactly one fenced python block.")

PART_CONTRACT = "Assign the final solid to a module-level variable named `part`."
ASM_CONTRACT = (
    "Build each part in its rest pose; assign `bodies = {\"name\": shape, ...}` with exactly "
    "the given part names; create the joints with `to_part=<part>`; do not move parts after building."
)

GRAPH_PROMPT = """Task: {prompt}

Decide the RELATIONSHIPS FIRST, then the geometry. Output ONLY one JSON object with:
1. "connectors" (for assemblies; for a single part use []): the mate graph, decided before geometry:
   [{{"id": "c1", "part_a": <parent name>, "part_b": <child name>,
     "joint_type": "RevoluteJoint"|"LinearJoint"|"RigidJoint",
     "axis_point": [x,y,z], "axis_dir": [x,y,z], "range": [a,b],
     "mate_point": [x,y,z], "clearance_mm": c}}]
   part_a is the parent (its joint stays fixed), part_b attaches to it. Mate points and
   clearances must be consistent with the rest pose in the task.
2. "parts": {{"<name>": [op, ...]}} (single part: use "part": [op, ...] instead of "parts").
   Op vocabulary (all dims mm; pos = min corner for box/poly, axis-base centre for cyl/cone;
   add "cut": true to subtract):
   {{"op": "box", "dims": [x,y,z], "pos": [x,y,z]}}
   {{"op": "cyl", "r": r, "h": h, "pos": [x,y,z]}}
   {{"op": "cone", "r1": r, "r2": r, "h": h, "pos": [x,y,z]}}
   {{"op": "poly", "pts": [[x,y],...], "h": h, "pos": [x,y,z]}}
   Order ops base-first, cuts after. Part geometry must realize the connectors
   (e.g. holes/slots where mate points are, with the stated clearance)."""


def _extract_json(text: str):
    m = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    cand = m.group(1) if m else text
    start, end = cand.find("{"), cand.rfind("}")
    if start == -1 or end <= start:
        raise ValueError("no JSON object")
    return json.loads(cand[start:end + 1])


def _op_lines(op: dict) -> str:
    pos = op.get("pos", [0, 0, 0])
    kind = op["op"]
    if kind == "box":
        d = op["dims"]
        expr = f"Pos({pos[0]}, {pos[1]}, {pos[2]}) * Solid.make_box({d[0]}, {d[1]}, {d[2]})"
    elif kind == "cyl":
        expr = f"Pos({pos[0]}, {pos[1]}, {pos[2]}) * Solid.make_cylinder({op['r']}, {op['h']})"
    elif kind == "cone":
        expr = f"Pos({pos[0]}, {pos[1]}, {pos[2]}) * Solid.make_cone({op['r1']}, {op['r2']}, {op['h']})"
    elif kind == "poly":
        pts = ", ".join(f"({p[0]}, {p[1]})" for p in op["pts"])
        expr = f"Pos({pos[0]}, {pos[1]}, {pos[2]}) * extrude(Polygon({pts}), {op['h']})"
    else:
        raise ValueError(f"unknown op {kind!r}")
    return expr


def compile_graph(graph: dict) -> str:
    if "joints" not in graph and "connectors" in graph:
        graph = dict(graph)
        graph["joints"] = [{"parent": c["part_a"], "child": c["part_b"], "label": c.get("id", "c"),
                             "type": c["joint_type"], "axis_point": c.get("axis_point", [0, 0, 0]),
                             "axis_dir": c.get("axis_dir", [0, 0, 1]), "range": c.get("range", [0, 360]),
                             "mate_point": c.get("mate_point", [0, 0, 0])} for c in graph["connectors"]]
    lines = ["from build123d import *"]
    if "parts" in graph:  # assembly
        for name, ops in graph["parts"].items():
            if not ops:
                raise ValueError(f"no ops for part {name}")
            lines.append(f"{name} = {_op_lines(ops[0])}")
            for op in ops[1:]:
                sym = "-=" if op.get("cut") else "+="
                lines.append(f"{name} {sym} {_op_lines(op)}")
        lines.append("bodies = {" + ", ".join(f'"{n}": {n}' for n in graph["parts"]) + "}")
        mates = []
        for j in graph.get("joints", []):
            if j["type"] != "RigidJoint":
                mates.append((j["label"], j["label"] + "_c"))
            else:
                mates.append((j["label"], j["label"] + "_c"))
        lines.append("mates = [" + ", ".join(f'("{a}", "{b}")' for a, b in mates) + "]")
        for j in graph.get("joints", []):
            label, jtype = j["label"], j["type"]
            ap, ad = j.get("axis_point", [0, 0, 0]), j.get("axis_dir", [0, 0, 1])
            rng = j.get("range", [0, 360])
            mp = j.get("mate_point", [0, 0, 0])
            if jtype == "RigidJoint":
                # v2 fix: a rigid mate needs a RigidJoint on BOTH parts (verifier
                # expects the joint on the parent as well as the child)
                lines.append(f'RigidJoint(label="{label}", to_part={j["parent"]}, '
                             f'joint_location=Location(({mp[0]}, {mp[1]}, {mp[2]})))')
                lines.append(f'RigidJoint(label="{label}_c", to_part={j["child"]}, '
                             f'joint_location=Location(({mp[0]}, {mp[1]}, {mp[2]})))')
            elif jtype == "RevoluteJoint":
                lines.append(f'RevoluteJoint(label="{label}", to_part={j["parent"]}, '
                             f'axis=Axis(({ap[0]}, {ap[1]}, {ap[2]}), ({ad[0]}, {ad[1]}, {ad[2]})), '
                             f'angular_range=({rng[0]}, {rng[1]}))')
                lines.append(f'RigidJoint(label="{label}_c", to_part={j["child"]}, '
                             f'joint_location=Location(({mp[0]}, {mp[1]}, {mp[2]})))')
            elif jtype == "LinearJoint":
                lines.append(f'LinearJoint(label="{label}", to_part={j["parent"]}, '
                             f'axis=Axis(({ap[0]}, {ap[1]}, {ap[2]}), ({ad[0]}, {ad[1]}, {ad[2]})), '
                             f'linear_range=({rng[0]}, {rng[1]}))')
                lines.append(f'RigidJoint(label="{label}_c", to_part={j["child"]}, '
                             f'joint_location=Location(({mp[0]}, {mp[1]}, {mp[2]})))')
            else:
                raise ValueError(f"unknown joint {jtype!r}")
    else:  # single part
        ops = graph["part"]
        if not ops:
            raise ValueError("no ops for part")
        lines.append(f"part = {_op_lines(ops[0])}")
        for op in ops[1:]:
            sym = "-=" if op.get("cut") else "+="
            lines.append(f"part {sym} {_op_lines(op)}")
    return "\n".join(lines) + "\n"


def run_task(task: dict, llm) -> tuple[str, float, str]:
    from common.llm import extract_code

    is_asm = "parts" in task
    contract = ASM_CONTRACT if is_asm else PART_CONTRACT
    part_names = ", ".join(p["name"] for p in task["parts"]) if is_asm else ""
    c0 = llm.last_cost
    text, _ = llm.chat(PLANNER_MODEL, [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": GRAPH_PROMPT.format(prompt=task["prompt"], part_names=part_names)},
    ], temperature=0.0)
    try:
        code = compile_graph(_extract_json(text))
        model = f"{PLANNER_MODEL}+compiler"
    except Exception:
        text, _ = llm.chat(FALLBACK_MODEL, [
            {"role": "system", "content": FALLBACK_SYSTEM},
            {"role": "user", "content": f"{task['prompt']}\n\nCode contract: {contract}"},
        ], temperature=0.0)
        code = extract_code(text)
        model = f"{FALLBACK_MODEL}(fallback)"
    return code, llm.last_cost - c0, model
