# agentic-cad-research

Local research lab for LLM-driven parametric CAD generation.
An LLM session designs approaches and tests them against EXTERNAL benchmark datasets
only (no in-house benchmarks — those were removed; see REPORT.md).

## Layout (filled in by the research session)

- `approaches/<name>/` — one folder per approach. A smart model writes the plan into
  `PLAN.md` there; a normal model (e.g. GLM-5.3-Flash-class) implements the execution
  according to that plan.
- `benchmarks/` — loaders for external datasets only:
  - `cadtestbench_abstract.py` / `cadtestbench_detailed.py` — HF
    `dimitrismallis/CADTestBench` (200 prompts per split from CADPrompt), ground-truth
    STLs from the public CADPrompt repo. Metric: Chamfer Distance only (Text2CAD-Bench
    protocol, ×10³; IR/IoU not reported).
  - The official CADTestBench metric is their executable `cadtestbench evaluate`
    (CadQuery `final_result` + CADTests) — not wired up yet.
- `common/` — resources every approach needs (harness, CD metric, prompts, runners).
- `results/` — one JSON per approach × benchmark + `summary.jsonl`; live per-task
  progress in `results/status.jsonl`.
- `data/` — fetched dataset files; `eval/` — viewer exports for
  https://cadtestbench-viewer.vercel.app/.

Run: `python common/harness/bench.py <approach> cadtestbench_abstract [--n N]`.

## License

MIT + NO CLAUDE License (MITNC-1.0) — see [LICENSE](LICENSE). MIT-style terms for
everyone except Anthropic, PBC and its affiliates, crawlers and training pipelines
(all rights, including text-and-data-mining, reserved against them).
Source: https://github.com/the-shop/mitnc (frozen MITNC-1.0 text).
Note: source-available, not OSI-approved (OSD bans discrimination against persons).
