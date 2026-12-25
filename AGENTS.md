# Agent workflow for this lab

Goal: reach SOTA on the local benchmarks (see `benchmarks/`). The vision in VISION.md
is context only.

## Layout

```
approaches/<name>/
    PLAN.md        # written by the SMART model (planner). The execution contract.
    approach.py    # implements generate(task, llm) -> str (CAD code), written by the
                   # EXECUTOR model following PLAN.md. Importable by the harness.
    README.md      # one-paragraph result summary (filled after benchmarking)
common/
    harness/       # bench.py, run_code.py, llm.py — shared by every approach
    prompts/       # planner.md, executor.md, baseline.md — shared prompt templates
    runner/        # thin wrappers around the main pipeline's runner (optional)
benchmarks/<name>.py   # tasks() + verify(task, report) per benchmark
results/               # one JSON per (approach, benchmark) run + summary.jsonl
REPORT.md              # leaderboard, updated after every benchmarked approach
```

## The loop (per approach)

1. **Planner (smart model, e.g. a frontier reasoning model)** creates
   `approaches/<name>/PLAN.md`: hypothesis in one sentence, the exact algorithm
   (prompts, intermediate artifacts, verifier feedback), which models it uses for
   which step, sample count, and expected failure modes. The plan is the contract —
   the executor follows it, it does not redesign it.
2. **Executor (cheap/normal model, e.g. GLM-5.3-Flash-class)** implements
   `approaches/<name>/approach.py` strictly according to PLAN.md, using
   `common/prompts/` templates and `common/harness/llm.py`.
3. **Benchmark**: `python common/harness/bench.py <approach-name> <benchmark> --n 20`
   from the repo root. Results land in `results/`; append the summary row to
   `REPORT.md`.
4. **Analyze failures** (read generated code + verifier output), then either iterate
   (`approaches/<name>-v2`, new PLAN.md) or drop with a one-line reason in REPORT.md.

## Rules

- Never modify `common/harness/` mid-benchmark; approaches import it read-only.
- Generated CAD code runs sandboxed in a subprocess (timeout, no network) — see
  `common/harness/run_code.py`.
- Track LLM spend per run in the results JSON (`cost_usd`).
- Deterministic where possible (temperature 0, fixed seeds); record the model used
  per step in the results.
- Offline smoke test without an API key: `python common/harness/bench.py
  baseline-direct single_parts --n 2 --offline` (uses a canned generator).
- Honest reporting, including negative results.
