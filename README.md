# agentic-cad-research

Local research lab for LLM-driven parametric CAD and multi-part assemblies.
Benchmarks run locally; an LLM session designs wild approaches and tests them.

## Layout (filled in by the research session)

- `approaches/<name>/` — one folder per approach. A smart model writes the plan into
  `PLAN.md` there; a normal model (e.g. GLM-5.3-Flash-class) implements the execution
  according to that plan.
- `common/` — resources every approach needs (harness, prompts, runners).
- (benchmarks, results, REPORT.md — created by the session as needed)

## License

MIT + NO CLAUDE License (MITNC-1.0) — see [LICENSE](LICENSE). MIT-style terms for
everyone except Anthropic, PBC and its affiliates, crawlers and training pipelines
(all rights, including text-and-data-mining, reserved against them).
Source: https://github.com/the-shop/mitnc (frozen MITNC-1.0 text).
Note: source-available, not OSI-approved (OSD bans discrimination against persons).
