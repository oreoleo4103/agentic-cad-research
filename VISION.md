# Vision (side note)

The main goal of this repo is simple: **achieve SOTA performance on the local CAD
benchmarks** (single-part text-to-CAD + multi-part assemblies). Everything else here
is context, not a goal.

## Motivation

We run a self-hosted agentic CAD pipeline (`agentic-cad-pipeline`): LLM writes a
parametric build123d script, a deterministic runner executes it, measures it, renders
it, and a separate reviewer passes/fails against the spec. It works well for single
brackets and mounts. Where it hurts is exactly what the literature says hurts
everywhere: relationships.

## Challenges we actually hit

- **One-shot part generation is weak on fit.** Without a sketch, the model gets prose
  ("a lid that snaps onto the base") and has to invent the mate. Tolerances, clearances
  and load paths come out wrong, and the reviewer catches it only after a render.
- **Prose specs don't force commitment.** The spec is the only hand-over between
  ideation and coding; nothing makes the model commit to "face X of A mates pin Y of B,
  revolute about Z, 0-90 deg, 0.2 mm clearance" before cutting geometry.
- **Multi-part mechanisms are the gap.** SOTA (AssemCAD, ArtiCAD, LMBuild) converges on
  the same fix we reached independently: an explicit relationship artifact produced
  *before* geometry (ports/mates/connector graph), then deterministic execution and
  verification of that artifact (our assembly runner sweeps joints for interference).
- **Verification beats generation.** Executable code + measurements + interference
  sweeps + FEA-style checks (PhysCAD/PhyCAD) are what separate working parts from
  plausible-looking ones. Consensus sampling and plan-then-construct also help.

## What this lab is for

Test new generation approaches against those benchmarks locally: graph-first vs.
code-first, consensus selection, world-model-style next-state prediction, assembly
connectors — and keep only what moves the metrics. Negative results go in REPORT.md
too.
