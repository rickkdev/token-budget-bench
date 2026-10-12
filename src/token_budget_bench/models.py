from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class Task:
    id: str
    kind: str
    query: str
    context: str
    expected: str


@dataclass(frozen=True)
class Request:
    model: str
    query: str
    context: str
    max_tokens: int = 128


@dataclass(frozen=True)
class Response:
    text: str
    input_tokens: int | None
    output_tokens: int | None
    token_provenance: str
    synthetic_latency_ms: float | None = None


@dataclass
class Attempt:
    task: str
    strategy: str
    repeat: int
    model: str
    passed: bool
    latency_ms: float
    input_tokens: int | None
    output_tokens: int | None
    estimated_usd: float | None
    token_provenance: str
    error: str | None = None


class Provider(Protocol):
    def complete(self, request: Request) -> Response: ...
