# Token budget benchmark

Latency: deterministic synthetic (excludes strategy overhead).

| Strategy | Pass / attempts | Errors | Total tokens | p50 ms | p95 ms | Estimated USD | Usage known | Cost known |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| full | 20/20 | 0 | 12200 | 60.44 | 61.20 | 0.001875 | 20/20 | 20/20 |
| sliding | 0/20 | 0 | 3370 | 25.12 | 25.20 | 0.000550 | 20/20 | 20/20 |
| ast | 20/20 | 0 | 2035 | 19.36 | 26.48 | 0.000350 | 20/20 | 20/20 |
| semantic | 20/20 | 0 | 3290 | 24.52 | 26.40 | 0.000539 | 20/20 | 20/20 |
| routing | 20/20 | 0 | 12200 | 60.44 | 61.20 | 0.025000 | 20/20 | 20/20 |
| compression | 20/20 | 0 | 640 | 14.16 | 14.96 | 0.000141 | 20/20 | 20/20 |
