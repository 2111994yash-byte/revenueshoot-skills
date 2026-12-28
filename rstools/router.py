"""Optional model routing through OpenRouter for the writing steps.

The numbers in this kit never need a model. A model is only used to turn a
report into plain-language notes (`rs explain`). Pick a mode: best, balanced,
cheap or free. If the estimated cost of a run is above the cap, the router
steps down to the next cheaper mode, and free models are tried last.
"""
from __future__ import annotations

import json
import os
import re
import urllib.request
from importlib import resources

API = "https://openrouter.ai/api/v1/chat/completions"
ORDER = ("best", "balanced", "cheap", "free")


def load_models() -> dict:
    return json.loads(resources.files("rstools").joinpath("models.json").read_text(encoding="utf-8"))


def est_cost(price_per_m: dict, input_tokens: int, output_tokens: int) -> float:
    return (input_tokens * price_per_m["input"] + output_tokens * price_per_m["output"]) / 1_000_000


def chain(mode: str = "balanced", cap: float | None = None, input_tokens: int | None = None,
          output_tokens: int | None = None, cfg: dict | None = None) -> list[tuple[str, float]]:
    """Models to try, in order, with their estimated cost per run."""
    cfg = cfg or load_models()
    if mode not in ORDER:
        raise ValueError(f"mode must be one of {', '.join(ORDER)}")
    cap = cfg["default_cap_usd"] if cap is None else cap
    it = input_tokens or cfg["assumed_tokens"]["input"]
    ot = output_tokens or cfg["assumed_tokens"]["output"]
    out = []
    for m in ORDER[ORDER.index(mode):]:
        spec = cfg["modes"][m]
        c = est_cost(spec["price_per_m"], it, ot)
        if c <= cap:
            out.append((spec["model"], c))
    out += [(f, 0.0) for f in cfg.get("fallback_free", [])]
    seen, uniq = set(), []
    for m, c in out:
        if m not in seen:
            seen.add(m)
            uniq.append((m, c))
    return uniq


def table_rows(cfg: dict | None = None) -> list[list[str]]:
    cfg = cfg or load_models()
    it, ot = cfg["assumed_tokens"]["input"], cfg["assumed_tokens"]["output"]
    rows = []
    for m in ORDER:
        spec = cfg["modes"][m]
        rows.append([m, spec["model"], f"${spec['price_per_m']['input']:g} / ${spec['price_per_m']['output']:g}",
                     f"${est_cost(spec['price_per_m'], it, ot):.4f}", spec["why"]])
    return rows


def complete(prompt: str, mode: str = "balanced", cap: float | None = None, api_key: str | None = None,
             max_tokens: int = 1200, opener=urllib.request.urlopen, timeout: int = 90) -> dict:
    key = api_key or os.environ.get("OPENROUTER_API_KEY")
    if not key:
        raise RuntimeError("Set OPENROUTER_API_KEY to use a model. Every number in this kit works without one.")
    errors = []
    for model, est in chain(mode, cap, output_tokens=max_tokens):
        body = json.dumps({
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": max_tokens,
        }).encode()
        req = urllib.request.Request(API, data=body, headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "X-Title": "revenueshoot-skills",
        })
        try:
            with opener(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode())
            text = data["choices"][0]["message"]["content"]
            return {"model": data.get("model", model), "estimated_cost_usd": est, "text": text,
                    "usage": data.get("usage")}
        except Exception as exc:  # try the next model in the chain
            errors.append(f"{model}: {exc}")
    raise RuntimeError("all models failed: " + "; ".join(errors))


EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


def redact(text: str) -> str:
    """Remove email addresses before a report leaves the machine."""
    return EMAIL.sub("[email]", text)


EXPLAIN_PROMPT = """You are helping a B2B founder read a sales report.
Write five short bullet points in plain English: what the numbers say, the one
thing to fix first, and who should own it. Use only numbers that appear in the
report. Do not invent figures. No jargon.

REPORT (JSON):
{report}
"""
