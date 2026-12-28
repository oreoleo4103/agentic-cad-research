"""CD metric child (run with the build123d venv python): computes Text2CAD-Bench-style
Chamfer Distance between a generated part and a reference mesh.

Usage: cd_child.py <gen.py> <ref.stl> <out_gen.stl>

Protocol (arXiv 2605.18430, sec 3.3 / appendix A):
- 8192 surface points per mesh, area-weighted triangle sampling, fixed seed 0
- aspect-preserving normalization to unit bbox via seeded P95 robust frame
  (per-axis [P5,P95] spans, center at span midpoint, scale = largest span)
- canonical alignment: search the 24 proper cube rotations, minimizing CD on 600
  probe points (axis relabeling forgiven; arbitrary rotation/mirroring is not)
- CD = (1/|Pg|) sum min ||p-q||^2 + (1/|P*|) sum min ||q-p||^2   (squared L2, both
  directions); reported raw and x10^3 like the paper's tables.
Prints __CD__{json}.
"""
from __future__ import annotations

import json
import runpy
import sys
import traceback
from pathlib import Path

import numpy as np

from exec_child import _block_network, _shape_of

N_POINTS = 8192
N_PROBES = 600
SEED = 0


def load_stl(path: str) -> tuple[np.ndarray, np.ndarray]:
    raw = Path(path).read_bytes()
    if raw[:5].lower() == b"solid" and b"facet" in raw[:512]:
        verts, tris = [], []
        for line in raw.decode("utf-8", "replace").splitlines():
            parts = line.split()
            if len(parts) == 4 and parts[0] == "vertex":
                verts.append([float(parts[1]), float(parts[2]), float(parts[3])])
        v = np.array(verts)
        t = np.arange(len(v)).reshape(-1, 3)
        return v, t
    n = int(np.frombuffer(raw[80:84], dtype="<u4")[0])
    data = np.frombuffer(raw[84:84 + 50 * n], dtype=np.uint8).reshape(n, 50)
    tris_f = data[:, 12:48].copy().view("<f4").reshape(n, 3, 3)
    v = tris_f.reshape(-1, 3)
    t = np.arange(n * 3).reshape(n, 3)
    return v.astype(np.float64), t


def sample_surface(verts: np.ndarray, tris: np.ndarray, n: int, rng) -> np.ndarray:
    a, b, c = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
    areas = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    total = areas.sum()
    if total <= 0:
        return verts[rng.choice(len(verts), n)]
    probs = areas / total
    idx = rng.choice(len(tris), size=n, p=probs)
    r1, r2 = rng.random(n), rng.random(n)
    s = np.sqrt(r1)
    p = (1 - s)[:, None] * a[idx] + (s * (1 - r2))[:, None] * b[idx] + (s * r2)[:, None] * c[idx]
    return p


def robust_frame(pts: np.ndarray) -> np.ndarray:
    lo = np.percentile(pts, 5, axis=0)
    hi = np.percentile(pts, 95, axis=0)
    center = (lo + hi) / 2.0
    scale = max((hi - lo).max(), 1e-12)
    return (pts - center) / scale


def cube_rotations() -> list[np.ndarray]:
    import itertools
    out = []
    for perm in itertools.permutations(range(3)):
        P = np.zeros((3, 3))
        for i, j in enumerate(perm):
            P[i, j] = 1.0
        for signs in itertools.product((1.0, -1.0), repeat=3):
            M = np.diag(signs) @ P
            if round(np.linalg.det(M)) > 0:
                out.append(M)
    return out


def directed_min_d2(A: np.ndarray, B: np.ndarray, chunk: int = 1024) -> np.ndarray:
    out = np.empty(len(A))
    for i in range(0, len(A), chunk):
        a = A[i:i + chunk]
        d = ((a[:, None, :] - B[None, :, :]) ** 2).sum(-1)
        out[i:i + chunk] = d.min(axis=1)
    return out


def cd(P: np.ndarray, Q: np.ndarray) -> float:
    return float(directed_min_d2(P, Q).mean() + directed_min_d2(Q, P).mean())


def main() -> int:
    gen_path, ref_path, out_stl = sys.argv[1], sys.argv[2], sys.argv[3]
    _block_network()
    try:
        ns = runpy.run_path(gen_path, run_name="__cd__")
        shape = _shape_of(ns.get("part", ns.get("result")))
        if shape is None:
            print("__CD__" + json.dumps({"ok": False, "error": "no `part` solid"}))
            return 0
        from build123d import export_stl
        export_stl(shape, out_stl)
        verts, tris = shape.tessellate(0.05)
        g = np.array([[v.X, v.Y, v.Z] for v in verts], dtype=np.float64)
        gt = np.array(tris)
        rv, rt = load_stl(ref_path)
        rng = np.random.default_rng(SEED)
        gp = sample_surface(g, gt, N_POINTS, rng)
        rp = sample_surface(rv, rt, N_POINTS, rng)
        gn = robust_frame(gp)
        rn = robust_frame(rp)
        best, best_rot = None, None
        probes_g, probes_r = gn[:N_PROBES], rn[:N_PROBES]
        for i, R in enumerate(cube_rotations()):
            c = cd(probes_g @ R.T, probes_r)
            if best is None or c < best:
                best, best_rot = c, i
        R = cube_rotations()[best_rot]
        value = cd(gn @ R.T, rn)
        print("__CD__" + json.dumps({
            "ok": True, "cd": value, "cd_x1e3": round(value * 1e3, 4),
            "rotation_index": best_rot, "n_points": N_POINTS,
        }))
    except Exception:
        print("__CD__" + json.dumps({"ok": False, "error": traceback.format_exc(limit=6)[-1500:]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
