import io
import json

import pytest

from rstools import router


def test_snapshot_prices_match_per_run_estimates():
    cfg = router.load_models()
    best = cfg["modes"]["best"]["price_per_m"]
    assert router.est_cost(best, 12000, 3000) == pytest.approx(0.108)


def test_chain_order_and_cap():
    full = [m for m, _ in router.chain("best")]
    assert full[0] == "anthropic/claude-opus-5.6"
    assert full[-1] == "openrouter/free"
    cheap_only = [m for m, _ in router.chain("best", cap=0.01)]
    assert "anthropic/claude-opus-5.6" not in cheap_only
    assert cheap_only[0] == "deepseek/deepseek-v4.1-flash-1214"
    with pytest.raises(ValueError):
        router.chain("fastest")


class FakeResp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_complete_falls_back_on_error():
    calls = []

    def opener(req, timeout):
        model = json.loads(req.data)["model"]
        calls.append(model)
        if len(calls) == 1:
            raise OSError("rate limited")
        return FakeResp(json.dumps({"model": model, "choices": [{"message": {"content": "ok"}}]}).encode())

    out = router.complete("hi", mode="cheap", api_key="k", opener=opener)
    assert out["text"] == "ok" and len(calls) == 2


def test_complete_needs_key(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="OPENROUTER_API_KEY"):
        router.complete("hi")
