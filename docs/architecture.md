# Architecture

`Task` holds the evaluator's expected answer. `prepare` returns a `Request` containing only model, query, retained context, and output limit. A structural `Provider` protocol returns `Response` with optional usage and provenance. The runner scores text and creates an `Attempt`; JSON serializes these records without provider output or sensitive error details.

The architecture uses standard typed dataclasses instead of a plugin framework. Strategies are pure transformations. Providers own HTTP transport and response boundaries. Config validation runs before requests. Report aggregation is separate from execution and can regenerate Markdown and SVG from retained JSON.

Add a strategy in `strategies.py` and the config allowlist, or implement the provider protocol for a new transport. The built-in task list is a small Python module; custom suites can use the Python `run(..., tasks=...)` API. There is no custom task YAML interface.

The mock's formula and extraction logic are transparent fixtures, not a model simulator. Do not rank real models using its scores. Unknown provider usage propagates through totals. Exceptions are recorded per attempt without exposing response bodies or credentials.
