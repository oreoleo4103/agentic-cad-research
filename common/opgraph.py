"""Shared operation-graph compiler: JSON op graph -> deterministic build123d code.

Used by the opgraph/relationships approaches. Emits `bodies` + joints + `mates`
(movable joint pairs) so the harness can sweep motion.
"""
from __future__ import annotations

import json
import re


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
    elif kind == "rpoly":
        expr = (f"Pos({pos[0]}, {pos[1]}, {pos[2]}) * "
                f"extrude(RegularPolygon({op['radius']}, {op['sides']}), {op['h']})")
    elif kind in ("cyl_x", "cyl_y"):
        if kind == "cyl_x":
            rot, shift = "Rot(0, 90, 0)", [pos[0] + op["h"], pos[1], pos[2]]
        else:
            rot, shift = "Rot(-90, 0, 0)", [pos[0], pos[1], pos[2]]
        expr = f"Pos({shift[0]}, {shift[1]}, {shift[2]}) * {rot} * Solid.make_cylinder({op['r']}, {op['h']})"
    elif kind in ("prism_x", "prism_y", "prism_z"):
        # pts are (u, v) in the plane NORMAL to the axis, in world (axis1, axis2):
        # prism_x: (u,v) -> (Y, Z); prism_y: (X, Z); prism_z: (X, Y). Extruded `len` along the axis from pos.
        ax = kind[-1]
        if ax == "x":
            rot, tpts = "Rot(0, 90, 0)", [(-v, u) for u, v in op["pts"]]
            pos = [pos[0] + op["len"], pos[1], pos[2]]  # Rot(0,90,0) extrudes toward -X
        elif ax == "y":
            rot, tpts = "Rot(-90, 0, 0)", [(u, -v) for u, v in op["pts"]]
        else:
            rot, tpts = "Rot(0, 0, 0)", list(op["pts"])
        pts = ", ".join(f"({q[0]}, {q[1]})" for q in tpts)
        expr = (f"Pos({pos[0]}, {pos[1]}, {pos[2]}) * {rot} * "
                f"extrude(Polygon({pts}), {op['len']})")
        return ("__INTERSECT__", expr)
    elif kind in ("fillet", "chamfer"):
        # post-op on the accumulated solid; edge selectors: "vertical", "top", "bottom",
        # "z:<mm>" (horizontal edges at that height), "all"
        sel = op.get("edges", "all")
        r = op["radius"]
        if sel == "vertical":
            cond = "abs(e.tangent_at(0).Z) > 0.999"
        elif sel == "top":
            cond = "abs(e.center().Z - _bb.max.Z) < 1e-6"
        elif sel == "bottom":
            cond = "abs(e.center().Z - _bb.min.Z) < 1e-6"
        elif sel.startswith("z:"):
            z = sel[2:]
            cond = f"abs(e.center().Z - {z}) < 1e-6 and abs(e.tangent_at(0).Z) < 1e-6"
        else:
            cond = "True"
        fn = "fillet" if kind == "fillet" else "chamfer"
        expr = (f"__import__('build123d').{fn}([e for e in part.edges() if {cond}], {r})"
                if "part" else None)
        # handled specially in compile_graph (needs the solid var name)
        return ("__POST__", kind, cond, r)
    else:
        raise ValueError(f"unknown op {kind!r}")
    return expr


def compile_graph(graph: dict, allow_post_ops: bool = True) -> str:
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
                r = _op_lines(op)
                if isinstance(r, tuple) and r[0] == "__INTERSECT__":
                    lines.append(f"part &= {r[1]}")
                    continue
                if isinstance(r, tuple) and r[0] == "__POST__" and not allow_post_ops:
                    raise ValueError(f"post-op {r[1]!r} not allowed in minimal vocabulary")
                if isinstance(r, tuple) and r[0] == "__POST__":
                    _, kind, cond, rad = r
                    lines.append(f"_bb = {name}.bounding_box()")
                    lines.append(f"{name} = {kind}([e for e in {name}.edges() if {cond}], {rad})")
                else:
                    sym = "-=" if op.get("cut") else "+="
                    lines.append(f"{name} {sym} {r}")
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
            r = _op_lines(op)
            if isinstance(r, tuple) and r[0] == "__INTERSECT__":
                lines.append(f"part {'-=' if op.get('cut') else '&='} {r[1]}")
                continue
            if isinstance(r, tuple) and r[0] == "__POST__":
                _, kind, cond, rad = r
                lines.append(f"_bb = part.bounding_box()")
                lines.append(f"part = {kind}([e for e in part.edges() if {cond}], {rad})")
            else:
                sym = "-=" if op.get("cut") else "+="
                lines.append(f"part {sym} {r}")
    return "\n".join(lines) + "\n"


