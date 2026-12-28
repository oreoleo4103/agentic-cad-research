"""CADTestBench detailed split (HF dimitrismallis/CADTestBench) with CD vs CADPrompt GT.

Run: python common/harness/bench.py <approach> cadtestbench_detailed [--n N] [--offline]
Subset: CTB_N tasks (default 50, seed CTB_SEED). Metric: CD x10^3 (Text2CAD-Bench
protocol); see common/bench_cadtestbench.py.
"""
from common.bench_cadtestbench import MODE, build, verify, extra_metrics, summarize, aggregate_extra

tasks = lambda: build("detailed")  # noqa: E731
