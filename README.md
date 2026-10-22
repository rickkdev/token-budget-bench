# token-budget-bench

Measure how context strategies trade token usage, latency, estimated cost, and task pass rate. Run the included deterministic fixtures without API keys, or point the same CLI at OpenAI-compatible HTTP, local vLLM, or Ollama.

This repository is a recreation of past code published as a new repository. The actual reconstruction happened in December 2026. Requested October 2026 Git dates are presentation metadata, not evidence of original development dates.

## Quickstart

Requires Python 3.10+ and [uv](https://docs.astral.sh/uv/).

```sh
uv sync --extra dev
uv run tbb run configs/offline.yaml -o result.json
uv run tbb report result.json -o report.md --chart chart.svg
uv run tbb report result.json --format json -o summary.json
uv run tbb compare docs/sample.json result.json
uv run pytest
```

The offline run makes no network requests and needs no credentials. It demonstrates the harness and context-loss failures. It does **not** measure live model improvements. [Sample report](docs/sample.md) and [chart](docs/sample.svg) are generated from [sample JSON](docs/sample.json).

![Offline token totals](docs/sample.svg)

## Providers and configurations

YAML rejects unknown fields, invalid numeric bounds, malformed prices, and duplicate strategies. See [offline](configs/offline.yaml), [vLLM](configs/openai-compatible.yaml), and [Ollama](configs/ollama.yaml) configurations. For OpenAI-compatible services set `provider: openai` and `base_url` to the API prefix ending in `/v1`. The adapter appends `/chat/completions`. Ollama appends `/api/chat` to its server root. Start local servers and install their models separately.

`api_key_env` names the environment variable used for a bearer credential (default `OPENAI_API_KEY`). Never put keys in YAML. Model names are passed verbatim. `frontier_model` is used by complexity routing. Real requests can incur charges. `timeout` is seconds per request; there are no automatic retries. JSON result files include endpoint/config metadata but never environment credentials, prompts, or raw provider errors.

`prices` maps each model name to `[input_USD_per_million, output_USD_per_million]`. All sample prices are hypothetical. Missing prices or usage produce unknown cost, not zero. Set `repeats`, `seed`, `budget_chars`, `max_tokens`, and the ordered `strategies` list explicitly for a reproducible experiment.

## Strategies

| Name | Behavior |
|---|---|
| full | Entire context, baseline model |
| sliding | Last `budget_chars` characters |
| ast | Retain named Python functions/classes matching query; otherwise all definitions, then truncate; non-Python falls back to prefix |
| semantic | Local line-level TF-IDF cosine ranking against query, retain original order within character budget |
| routing | Route to frontier when context characters plus 100 per control/definition keyword exceed budget |
| compression | Remove comment-only/blank lines and collapse whitespace, then truncate |

Compression transforms the actual provider prompt; it is a lossy lexical technique, not a learned compressor. It can damage whitespace-sensitive code. Semantic filtering is a retrieval proxy without hidden embedding requests. Character budgets are not token limits. Routing is a fixed heuristic, not a trained classifier. Different model tokenizers and serving implementations affect comparability.

## Interpreting results

Each attempt records model, repeat, strategy, pass/fail, error, latency, input/output token usage, provenance, and estimated USD. Results include seed, full effective configuration, SHA-256 config fingerprint, package version, and timing mode. Strategies and tasks are shuffled together within every repeat using the recorded seed. Runs are sequential with no concurrent request contention introduced by the harness.

The four tiny built-in tasks cover code summarization, bug localization, JSON extraction, and support triage. Exact normalized text and structural JSON scoring are intentionally strict. Expected answers stay in the scorer and never enter requests or mock inputs. The mock derives answers from retained source facts and returns insufficient context when those facts disappear.

Mock latency is a deterministic synthetic formula and excludes strategy overhead. Mock usage is explicitly an estimate of UTF-8 bytes divided by four, rounded up. Real latency uses wall time from before strategy preparation through completion, including overhead, connection setup, and decoding. HTTP counts are provider-reported; unavailable counts remain unknown. No real-provider performance measurements are claimed here.

Totals are shown only when every attempt has known usage/cost. Coverage columns show known denominators. Failed requests count against pass rate, with unknown usage/cost because a server may have billed before failure. Latency quantiles include errors; inspect error counts before interpreting latency. Quantiles use linear interpolation at `(n-1)*q`; p95 from tiny samples is unstable. Compare reports show arithmetic deltas, not significance or causal claims. Match task suite, repeats, models, prices, server settings, and timing modes before comparing.

See [methodology](docs/methodology.md) and [architecture](docs/architecture.md). Licensed under MIT.
