from dataclasses import asdict
import hashlib
import json
import random
import time
from . import __version__
from .config import Config
from .models import Attempt, Provider, Task
from .providers import HTTPProvider, MockProvider
from .strategies import prepare
from .tasks import builtin_tasks, score


def run(config: Config, provider: Provider | None = None, tasks: list[Task] | None = None) -> dict:
    provider = provider or (MockProvider() if config.provider == "mock" else HTTPProvider(config))
    tasks = builtin_tasks() if tasks is None else tasks
    rng = random.Random(config.seed)
    attempts = []
    for repeat in range(config.repeats):
        jobs = [(task, strategy) for task in tasks for strategy in config.strategies]
        rng.shuffle(jobs)
        for task, strategy in jobs:
            start = time.perf_counter()
            request = prepare(task, strategy, config)
            try:
                response = provider.complete(request)
                elapsed = (time.perf_counter() - start) * 1000
                latency = response.synthetic_latency_ms if config.provider == "mock" else elapsed
                cost = None
                if (
                    config.prices
                    and request.model in config.prices
                    and response.input_tokens is not None
                    and response.output_tokens is not None
                ):
                    inp, out = config.prices[request.model]
                    cost = (response.input_tokens * inp + response.output_tokens * out) / 1_000_000
                attempt = Attempt(
                    task.id,
                    strategy,
                    repeat,
                    request.model,
                    score(task, response.text),
                    latency if latency is not None else elapsed,
                    response.input_tokens,
                    response.output_tokens,
                    cost,
                    response.token_provenance,
                )
            except Exception as exc:
                attempt = Attempt(
                    task.id,
                    strategy,
                    repeat,
                    request.model,
                    False,
                    (time.perf_counter() - start) * 1000,
                    None,
                    None,
                    None,
                    "missing",
                    f"{type(exc).__name__}: request failed",
                )
            attempts.append(asdict(attempt))
    settings = asdict(config)
    return {
        "schema_version": 1,
        "package_version": __version__,
        "config": settings,
        "config_sha256": hashlib.sha256(json.dumps(settings, sort_keys=True).encode()).hexdigest(),
        "latency_kind": "deterministic synthetic (excludes strategy overhead)"
        if config.provider == "mock"
        else "wall clock including strategy overhead",
        "attempts": attempts,
    }
