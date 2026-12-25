# REPORT — agentic-cad-research lab

Local benchmarks, all verified by executing generated build123d code in a sandbox
(subprocess, 60 s timeout, network blocked):

- **single_parts** — 20 text-to-part tasks with ground-truth bbox (±0.5 mm),
  solids count, volume (±3%). Ground truth measured from reference build123d impls.
- **assemblies** — 6 two-part mechanisms (hinge, slider, snap lid, clevis, bottle
  cap, rocker link). Pass = rest interference < 1 mm³ + expected joints present with
  correct type/owner + per-part bbox (±2 mm) + 1 solid each.

Run: `python common/harness/bench.py <approach> <benchmark> [--n N] [--offline]`.
Models: Mistral API (`MISTRAL_API_KEY`, provider `CAD_LLM_PROVIDER=mistral`);
OpenRouter reserved for planning only (astra) to keep cost down.

## Leaderboard (wave 1, full runs)

| approach | single_parts pass | exec_ok | cost | assemblies pass | exec_ok | cost | models |
|---|---|---|---|---|---|---|---|
| baseline-direct | 18/20 | 19/20 | $0.25 | 0/6 | 0/6 | $0.37 | mistral-large-4 one-shot |
| consensus-n3 | **19/20** | 20/20 | $0.02 | 0/6 | 0/6 | ~$0 | zai-glm-5-3-flash ×3 + vote |
| relationships-first | **19/20** | 20/20 | $0.86 | 1/6 | 1/6 | $0.06 | large-4 artifact + flash code |
| repair-2 | 18/20 | 20/20 | $0.006 | 2/6 | 2/6 | $0.14 | flash + large-4 repair ×2 |
| opgraph-compile | 18/20 | 20/20 | $0.47 | 4/6 | 6/6 | $0.20 | large-4 op graph + compiler |
| plan-then-construct | 17/20 | 18/20 | $0.32 | 1/6 | 1/6 | $0.24 | large-4 plan + flash code |
| opgraph-compile-v2 | 17/20* | 19/20 | $0.56 | **6/6** | 6/6 | $0.19 | v2: rigid joint on both parts |

\* v2 run finished after the benchmark ground-truth fix; see note below.

### Benchmark fixes found via wave 1 (honest reporting)
Three reference implementations had cuts that missed the solid (pocket_box,
enclosure_lid, bearing_block) — the models were RIGHT and the ground truth was wrong.
Fixed and all runs repeated on the corrected single_parts benchmark.

### Failure modes (from results/*.json + artifacts)
- **pulley fails for EVERY approach** (groove dims misread; volume off by 2×):
  systematic spec ambiguity, not a model issue.
- Assemblies: free-form joint code crashes (wrong kwargs like `angle_limits`,
  builder-mode `Part()`). Approaches with a deterministic joint compiler
  (opgraph-*) never crash: 6/6 exec_ok. This is the AssemCAD/ArtiCAD lesson —
  relationships as a compiled artifact, not prose code.
- consensus-n3 gets 19/20 parts at $0.02 total but 0/6 assemblies: the flash model
  can't write valid joint code even 3×, and voting can't fix exec failures.
- repair-2 fixes exec crashes (exec_ok 20/20 parts) but not dimensional slips.

## Where we stand vs public SOTA (different benchmarks — indicative, not 1:1)

| benchmark (public) | SOTA reference | SOTA number | ours (this lab) |
|---|---|---|---|
| Text2CAD-Bench L1 basic parts (arXiv 2605.18430) | Gemini3-Flash first-attempt validity | 72.3% (→87% w/ retries) | our parts pass (strict bbox+volume) 19/20 = 95% |
| Text2CAD-Bench L3 advanced features | frontier models | IR 4–35%, cond. IoU drops 25–56% | n/a (our tasks are L1/L2-class) |
| ArtiCAD single-part quality (arXiv 2604.10992) | ArtiCAD (Gemini-3-Pro) | 98.3–100% | 95% |
| AssemCAD text-to-assembly (arXiv 2607.05123) | AssemCAD | SR 89.2%, APR 87.5% (code-centric models: high exec, low APR) | assemblies 6/6 = 100% (opgraph-compile-v2, 6 tasks only) |

Gap: our assembly benchmark is only 6 tasks and easier than AssemCAD's; the 100% is
not comparable yet. Need more/harder assembly tasks + a motion-sweep check to claim
SOTA-parity. Single-part 95% strict-pass is in the same band as ArtiCAD's ~98-100%.

## Wave 2 (running)
- **relationships-first-v2**: connector/mate graph decided first (AssemCAD ports+mates
  / ArtiCAD Connector) + deterministic joint compiler + op-graph geometry.
- **consensus-plan-v2**: 3× (plan + code) samples, execute all, geometric consensus.

## What to merge into the main pipeline (agentic-cad-pipeline)
1. **Deterministic op-graph/joint compiler** as the final code emitter for assemblies
   (replaces free-form joint code) — biggest win: assemblies 0→6/6, exec_ok 100%.
2. **Consensus sampling with execution-based voting** for single parts — 19/20 at
   $0.02/20 tasks on the flash model; cheap and effective.
3. **Repair loop on execution tracebacks** (repair-2) — fixes API crashes; keep 2 rounds.
4. Keep the **verifier-in-the-loop** (execute + bbox/volume/interference) as the
   reviewer's ground truth instead of render-only review.
