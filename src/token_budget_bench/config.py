from dataclasses import dataclass
from pathlib import Path
import math
import yaml

STRATEGIES = {"full", "sliding", "ast", "semantic", "routing", "compression"}


@dataclass(frozen=True)
class Config:
    provider: str = "mock"
    base_url: str = "http://localhost:11434"
    model: str = "mock-small"
    frontier_model: str = "mock-frontier"
    api_key_env: str = "OPENAI_API_KEY"
    strategies: tuple[str, ...] = ("full", "sliding", "ast", "semantic", "routing", "compression")
    repeats: int = 3
    seed: int = 42
    budget_chars: int = 600
    max_tokens: int = 128
    timeout: float = 30
    prices: dict[str, tuple[float, float]] | None = None


def load_config(path: str | Path) -> Config:
    try:
        raw = yaml.safe_load(Path(path).read_text())
    except yaml.YAMLError as exc:
        raise ValueError("invalid YAML configuration") from exc
    if not isinstance(raw, dict):
        raise ValueError("config must be a mapping")
    unknown = raw.keys() - Config.__dataclass_fields__.keys()
    if unknown:
        raise ValueError(f"unknown config keys: {sorted(unknown)}")
    for key in ("repeats", "seed", "budget_chars", "max_tokens"):
        if key in raw and (type(raw[key]) is not int or raw[key] < (0 if key == "seed" else 1)):
            raise ValueError(f"{key} must be a positive integer (seed may be zero)")
    for key in ("provider", "base_url", "model", "frontier_model", "api_key_env"):
        if key in raw and (not isinstance(raw[key], str) or not raw[key].strip()):
            raise ValueError(f"{key} must be a nonempty string")
    if raw.get("provider", "mock") not in {"mock", "openai", "ollama", "vllm"}:
        raise ValueError("unsupported provider")
    if "timeout" in raw and (
        type(raw["timeout"]) not in (int, float)
        or not math.isfinite(raw["timeout"])
        or raw["timeout"] <= 0
    ):
        raise ValueError("timeout must be positive and finite")
    if "strategies" in raw:
        values = raw["strategies"]
        if (
            not isinstance(values, list)
            or not values
            or any(not isinstance(s, str) or s not in STRATEGIES for s in values)
            or len(set(values)) != len(values)
        ):
            raise ValueError("strategies must be a nonempty unique list of known names")
        raw["strategies"] = tuple(values)
    if "prices" in raw:
        if not isinstance(raw["prices"], dict):
            raise ValueError("prices must map model names to [input, output] USD per million")
        for model, rates in raw["prices"].items():
            if (
                not isinstance(model, str)
                or not isinstance(rates, list)
                or len(rates) != 2
                or any(type(v) not in (int, float) or not math.isfinite(v) or v < 0 for v in rates)
            ):
                raise ValueError("invalid model prices")
        raw["prices"] = {k: tuple(v) for k, v in raw["prices"].items()}
    return Config(**raw)
