"""Minimal LLM helper (OpenRouter-compatible). Used by every approach.

Key from OPENROUTER_API_KEY env (or OPENROUTER_API_KEY_FILE). With --offline the
bench harness swaps in a canned generator instead, so plumbing can be tested
without spend.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import httpx

BASE = os.environ.get("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")


def _key() -> str:
    k = os.environ.get("OPENROUTER_API_KEY")
    if k:
        return k
    f = os.environ.get("OPENROUTER_API_KEY_FILE")
    if f and Path(f).exists():
        return Path(f).read_text().strip()
    raise RuntimeError("set OPENROUTER_API_KEY or OPENROUTER_API_KEY_FILE")


class LLM:
    def __init__(self, key: str | None = None):
        self.key = key or _key()

    def chat(self, model: str, system: str, user: str, *, temperature: float = 0.0,
             json_mode: bool = False) -> tuple[str, float]:
        """Return (text, cost_usd)."""
        payload = {
            "model": model, "temperature": temperature,
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": user}],
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        r = httpx.post(f"{BASE}/chat/completions", headers={
            "Authorization": f"Bearer {self.key}",
            "Content-Type": "application/json",
        }, json=payload, timeout=180)
        r.raise_for_status()
        data = r.json()
        cost = float((data.get("usage") or {}).get("cost") or 0.0)
        return data["choices"][0]["message"]["content"], cost


def extract_code(text: str) -> str:
    import re
    m = re.search(r"```(?:python)?\s*\n(.*?)```", text, re.S)
    return (m.group(1) if m else text).strip()
