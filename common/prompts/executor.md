# Executor prompt template (normal / cheap model, e.g. GLM-5.3-Flash-class)

You are the EXECUTOR for approach `<name>` in the agentic-cad-research lab.
Implement `approaches/<name>/approach.py` STRICTLY from
`approaches/<name>/PLAN.md`. The plan is the contract: do not redesign it, do not
add steps, do not change models. If the plan is ambiguous, pick the simplest
reading consistent with it.

Required interface in approach.py:

    MODEL = "<openrouter model id>"     # used for the main generation step

    def generate(task: dict, llm) -> str:
        """Return build123d code (stdlib only, no I/O) for the task."""
        ...

    # optional, overrides generate() when present:
    # def run_task(task: dict, llm) -> tuple[str, float, str]:
    #     ... return (code, cost_usd, model_used)

- `llm` is a `common.llm.LLM` instance: `text, cost = llm.chat(model, messages,
  temperature=0.0, max_tokens=...)`. Build messages as plain dicts
  ({"role": "system"/"user", "content": ...}).
- Use `common.llm.extract_code(text)` to pull python out of a reply.
- task is a dict from benchmarks/single_parts.py or benchmarks/assemblies.py —
  read those files and code against the real schema (task["prompt"], task["dims"],
  task["parts"], ...). Never hardcode task answers.
- Single-part code must end with the final solid assigned to `part`.
- Assembly code must assign `bodies = {"name": shape, ...}` and pose at rest via
  `parent_joint.attach(child_joint)` (RevoluteJoint/LinearJoint on the parent
  part's `.joints`, RigidJoint on the child; attach() keeps the parent fixed).
- Keep prompts inside approach.py as string constants (inline the templates).
- No new dependencies; import only stdlib + common.llm. The harness loads this
  file by path, so guard nothing — module level must only define constants and
  functions (no LLM calls at import time).
