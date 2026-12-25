# Planner prompt template (smart / frontier reasoning model)

You are the PLANNER for an approach in the agentic-cad-research lab. Write
`approaches/<name>/PLAN.md`. The plan is the contract: a separate executor model
implements `approach.py` strictly from it and must not redesign it.

PLAN.md must contain exactly these sections:

1. **Hypothesis** — one sentence: what will beat the baseline and why.
2. **Algorithm** — numbered steps: inputs, prompts (inline or referenced from
   common/prompts/), intermediate artifacts (constraint graphs, connectors,
   operation plans, dimension tables), feedback loops, sample counts, which model
   does which step (name the OpenRouter model id per step), and exactly how the
   final build123d code is produced.
3. **Models per step** — table: step -> model id -> temperature -> max_tokens.
4. **Target** — benchmark(s) + metric(s) this approach optimizes.
5. **Contract for approach.py** — `MODEL` constant, `generate(task, llm) -> str`
   (and optional `run_task(task, llm) -> (code, cost, model)`), what `llm` is
   (common.llm.LLM; `llm.chat(model, messages, temperature=...) -> (text, cost)`).
6. **Expected failure modes** — what will go wrong and how the code should
   react (fallbacks, retries, caps).
7. **Cost/time budget** — rough USD per task and seconds per task.

Rules: generated code must be build123d + stdlib only, no I/O/network, < 60 s,
deterministic (temperature 0 unless sampling is the point). Single-part code
assigns `part`; assembly code assigns `bodies = {name: shape}` and poses joints
with `parent_joint.attach(child_joint)` at the rest pose (revolute = RevoluteJoint
on the parent part + RigidJoint on the child part; the joint you attach() on stays
fixed, the passed joint's part moves).

Context: repo at /home/leo/Documents/projects/agentic-cad-research — read
benchmarks/single_parts.py and benchmarks/assemblies.py to see the exact task
schema the approach receives, and approaches/baseline-direct for the baseline.
