"""Thin OpenRouter-compatible chat helper.

Reads OPENROUTER_API_KEY (and optional OPENROUTER_BASE_URL) from the environment.
Stdlib only, so it runs under any interpreter.

    from common.llm import LLM
    llm = LLM()                      # key from env
    text, cost_usd = llm.chat("z-ai/glm-5.3-flash", [{"role": "user", "content": "hi"}], temperature=0)
"""
from __future__ import annotations

import json
import os
import urllib.request

DEFAULT_BASE_URL = "https://openrouter.ai/api/v1"
MISTRAL_BASE_URL = "https://api.mistral.ai/v1"

# Approximate USD per 1M tokens (input, output) for cost reporting when the API
# does not return usage.cost (Mistral does not). Estimates, marked as such in reports.
PRICES = {
    "mistral-large-4": (2.0, 6.0), "mistral-large-4-0": (2.0, 6.0),
    "mistral-large-2512": (2.0, 6.0), "mistral-large-latest": (2.0, 6.0),
    "mistral-medium-latest": (0.4, 2.0), "mistral-small-latest": (0.15, 0.6),
    "zai-glm-5-3-flash": (0.075, 0.25),
}


class LLMError(Exception):
    pass


def default_llm() -> "LLM":
    """Provider from CAD_LLM_PROVIDER (mistral|openrouter, default: mistral if its key is set)."""
    provider = os.environ.get("CAD_LLM_PROVIDER", "").lower()
    if not provider:
        provider = "mistral" if os.environ.get("MISTRAL_API_KEY") else "openrouter"
    if provider == "mistral":
        return LLM(api_key=os.environ.get("MISTRAL_API_KEY"), base_url=MISTRAL_BASE_URL)
    return LLM()


class LLM:
    def __init__(self, api_key: str | None = None, base_url: str | None = None, timeout: float = 180.0):
        self.api_key = api_key if api_key is not None else os.environ.get("OPENROUTER_API_KEY", "")
        self.base_url = (base_url or os.environ.get("OPENROUTER_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
        self.timeout = timeout
        self.last_cost = 0.0
        if not self.api_key:
            raise LLMError("API key is not set (export OPENROUTER_API_KEY / MISTRAL_API_KEY or pass api_key=)")

    def chat(self, model: str, messages: list[dict], *, temperature: float = 0.0,
             max_tokens: int | None = None, reasoning_effort: str | None = None) -> tuple[str, float]:
        """One chat completion. Returns (text, cost_usd). Cost comes from usage.cost when present."""
        payload: dict = {"model": model, "messages": messages, "temperature": temperature}
        if max_tokens:
            payload["max_tokens"] = max_tokens
        if reasoning_effort:
            payload["reasoning_effort"] = reasoning_effort
        req = urllib.request.Request(
            self.base_url + "/chat/completions",
            data=json.dumps(payload).encode(),
            headers={"Authorization": "Bearer " + self.api_key,
                     "Content-Type": "application/json",
                     "HTTP-Referer": "https://github.com/oreoleo4103/agentic-cad-research",
                     "X-Title": "agentic-cad-research"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                data = json.loads(resp.read())
        except urllib.error.HTTPError as e:
            raise LLMError(f"HTTP {e.code}: {e.read()[:500]!r}") from e
        if data.get("error"):
            raise LLMError(str(data["error"]))
        choice = data["choices"][0]
        text = choice["message"].get("content") or ""
        if isinstance(text, list):  # some models return content parts
            text = "".join(p.get("text", "") for p in text if isinstance(p, dict))
        usage = data.get("usage") or {}
        cost = float(usage.get("cost") or 0.0)
        if not cost and usage.get("prompt_tokens"):
            pin, pout = PRICES.get(model, (0.0, 0.0))
            cost = (usage.get("prompt_tokens", 0) * pin + usage.get("completion_tokens", 0) * pout) / 1e6
        self.last_cost += cost  # cumulative, so callers can diff it
        return text, cost

    def chat_many(self, model: str, messages: list[dict], *, n: int = 1, temperature: float = 0.0,
                  max_tokens: int | None = None) -> list[tuple[str, float]]:
        """n independent samples in one call via the n parameter (or repeated calls)."""
        payload: dict = {"model": model, "messages": messages, "temperature": temperature, "n": n}
        if max_tokens:
            payload["max_tokens"] = max_tokens
        req = urllib.request.Request(
            self.base_url + "/chat/completions",
            data=json.dumps(payload).encode(),
            headers={"Authorization": "Bearer " + self.api_key, "Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            data = json.loads(resp.read())
        total_cost = float((data.get("usage") or {}).get("cost") or 0.0)
        out = []
        for choice in data["choices"]:
            text = choice["message"].get("content") or ""
            if isinstance(text, list):
                text = "".join(p.get("text", "") for p in text if isinstance(p, dict))
            out.append((text, total_cost / max(1, len(data["choices"]))))
        return out


def extract_code(text: str) -> str:
    """Pull the python code block out of a model reply (largest fenced block, else raw)."""
    import re
    blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)```", text, re.S)
    if blocks:
        return max(blocks, key=len).strip() + "\n"
    return text.strip() + "\n"
