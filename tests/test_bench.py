import json
from dataclasses import replace
import httpx
import pytest
from token_budget_bench.config import Config, load_config
from token_budget_bench.models import Request, Response
from token_budget_bench.providers import HTTPProvider, MockProvider
from token_budget_bench.report import aggregate, compare, quantile
from token_budget_bench.runner import run
from token_budget_bench.strategies import prepare
from token_budget_bench.tasks import builtin_tasks, score
from token_budget_bench.cli import main


@pytest.mark.parametrize("q,expected", [(0, 1), (0.5, 2.5), (0.95, 3.85), (1, 4)])
def test_quantile(q, expected):
    assert quantile([4, 1, 3, 2], q) == pytest.approx(expected)
    assert quantile([], q) is None


@pytest.mark.parametrize(
    "content",
    [
        "[]",
        "repeats: true",
        "seed: -1",
        "budget_chars: 0",
        "provider: unknown",
        "strategies: [full, full]",
        "strategies: [bogus]",
        "prices: {x: [-1, 0]}",
        "timeout: .nan",
        "model: []",
        "unknown: 1",
        "prices: []",
    ],
)
def test_invalid_config(tmp_path, content):
    path = tmp_path / "config.yaml"
    path.write_text(content)
    with pytest.raises(ValueError):
        load_config(path)


def test_offline_behavior():
    config = Config(repeats=2)
    result = run(config)
    rows = {r["strategy"]: r for r in aggregate(result)}
    assert rows["full"]["pass_rate"] == 1
    assert rows["sliding"]["pass_rate"] == 0
    assert rows["compression"]["total_tokens"] < rows["full"]["total_tokens"]
    assert result == run(config)
    assert compare(result, result).count("+0.000") == 6


def test_no_expected_leak():
    task = builtin_tasks()[0]
    altered = replace(task, expected="SECRET_EXPECTED_SENTINEL")
    for strategy in Config().strategies:
        req = prepare(altered, strategy, Config())
        assert "SECRET_EXPECTED_SENTINEL" not in repr(req)
    assert MockProvider().complete(Request("m", task.query, "")).text == "insufficient context"


def test_scores_and_routing():
    task = builtin_tasks()[2]
    assert score(task, '{"plan":"pro","customer":"Ada"}')
    assert not score(task, "invalid")
    assert prepare(task, "routing", Config()).model == "mock-frontier"
    assert prepare(task, "semantic", Config()).context
    assert "def invoice_total" in prepare(builtin_tasks()[0], "ast", Config()).context


def test_errors_and_missing_usage():
    class Broken:
        def complete(self, request):
            raise RuntimeError("secret token")

    result = run(Config(repeats=1, strategies=("full",)), Broken())
    row = aggregate(result)[0]
    assert row["errors"] == row["attempts"] == 4
    assert row["pass_rate"] == 0
    assert row["estimated_usd"] is None and row["total_tokens"] is None
    assert "secret token" not in json.dumps(result)

    class Missing:
        def complete(self, request):
            return Response("no", None, None, "missing")

    assert aggregate(run(Config(repeats=1), Missing()))[0]["usage_known"] == 0


@pytest.mark.parametrize("provider", ["openai", "vllm", "ollama"])
def test_http(monkeypatch, provider):
    calls = []

    def post(self, url, **kwargs):
        calls.append((url, kwargs))
        data = (
            {"message": {"content": "answer"}, "prompt_eval_count": 10, "eval_count": 2}
            if provider == "ollama"
            else {
                "choices": [{"message": {"content": "answer"}}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 2},
            }
        )
        return httpx.Response(200, json=data, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx.Client, "post", post)
    result = HTTPProvider(Config(provider=provider)).complete(Request("m", "query", "context"))
    assert result.input_tokens == 10 and result.output_tokens == 2
    assert calls[0][0].endswith("/api/chat" if provider == "ollama" else "/chat/completions")
    assert calls[0][1]["json"]["messages"][0]["content"] == "query\n\ncontext"


@pytest.mark.parametrize(
    "data",
    [
        {},
        {"choices": []},
        {"choices": [{"message": {"content": 5}}]},
        {"choices": [{"message": {"content": "x"}}], "usage": {"prompt_tokens": -1}},
    ],
)
def test_malformed_http(monkeypatch, data):
    monkeypatch.setattr(
        httpx.Client,
        "post",
        lambda self, url, **kwargs: httpx.Response(
            200, json=data, request=httpx.Request("POST", url)
        ),
    )
    result = run(Config(provider="openai", repeats=1, strategies=("full",)))
    assert aggregate(result)[0]["errors"] == 4


def test_cli(tmp_path, monkeypatch):
    config = tmp_path / "config.yaml"
    config.write_text("provider: mock\nrepeats: 1")
    result = tmp_path / "result.json"
    md, svg = tmp_path / "report.md", tmp_path / "chart.svg"
    for args in [
        ["run", str(config), "-o", str(result)],
        ["report", str(result), "-o", str(md), "--chart", str(svg)],
        ["compare", str(result), str(result), "-o", str(md)],
    ]:
        monkeypatch.setattr("sys.argv", ["tbb", *args])
        main()
    assert "<svg" in svg.read_text()
    assert "+0.000" in md.read_text()


def test_costs_partial_usage_and_wall_time():
    import time

    class Metered:
        def complete(self, request):
            time.sleep(0.002)
            return Response("wrong", 10, 5, "provider-reported")

    cfg = Config(provider="openai", repeats=1, strategies=("full",), prices={"mock-small": (2, 4)})
    result = run(cfg, Metered())
    row = aggregate(result)[0]
    assert row["estimated_usd"] == pytest.approx(4 * (10 * 2 + 5 * 4) / 1e6)
    assert row["p50_ms"] >= 2
    result["attempts"][0]["output_tokens"] = None
    result["attempts"][0]["estimated_usd"] = None
    row = aggregate(result)[0]
    assert row["usage_known"] == 3 and row["total_tokens"] is None
    assert row["cost_known"] == 3 and row["estimated_usd"] is None


def test_http_failure(monkeypatch):
    def post(self, url, **kwargs):
        return httpx.Response(429, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx.Client, "post", post)
    result = run(Config(provider="openai", repeats=1, strategies=("full",)))
    assert aggregate(result)[0]["errors"] == 4


def test_json_summary(tmp_path, monkeypatch):
    result = tmp_path / "result.json"
    result.write_text(json.dumps(run(Config(repeats=1))))
    output = tmp_path / "summary.json"
    monkeypatch.setattr("sys.argv", ["tbb", "report", str(result), "--format", "json", "-o", str(output)])
    main()
    rows = json.loads(output.read_text())
    assert rows[0]["strategy"] == "full"
    assert rows[0]["pass_rate"] == 1
    assert rows[0]["total_tokens"] > 0
