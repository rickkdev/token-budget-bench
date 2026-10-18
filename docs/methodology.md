# Methodology

Run the same task/context pairs across all strategies. Fix the seed and repeats, pin the environment with `uv.lock`, retain JSON and package revision, and record server hardware, model revision, tokenizer, load, cache settings, and API version separately for live experiments. This release's JSON schema is version 1. Config fingerprints identify settings, not the contents of a remote model.

Offline reproduction:

```sh
uv run tbb run configs/offline.yaml -o docs/sample.json
uv run tbb report docs/sample.json -o docs/sample.md --chart docs/sample.svg
```

The sample uses five repeats of four tasks for each of six strategies. Repetition of deterministic fixtures does not create independent evidence. The generated totals and synthetic latency are an integration example. The fixtures intentionally place relevant facts before irrelevant comments so a short trailing window loses information. This placement favors some strategies; evaluate varied contexts before drawing conclusions.

Live experiments should include warm-up, sufficient independent tasks, human validation of scoring, paired uncertainty estimates, and deliberate cache controls. This small harness does not implement those statistical controls, confidence intervals, streaming latency, reasoning-token accounting beyond provider totals, or a semantic quality judge. Network/server variability and failed requests can dominate small samples. Routing may change model quality and price as well as tokens.

Sample prices are hypothetical explicit inputs. Dollar amounts are estimates based on those inputs, not invoices. Missing usage can hide billable requests; unknown totals must not be interpreted as free execution. Compression overhead is measured for live runs. The synthetic timing formula intentionally does not benchmark Python strategy speed.

Historical disclosure: recreated in December 2026 and published as a new repository, with requested October 2026 commit dates. Those dates do not establish original authorship timing. No live model improvement was measured for this sample.
