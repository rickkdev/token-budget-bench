import html
import math
from pathlib import Path


def quantile(values: list[float], q: float) -> float | None:
    if not values:
        return None
    if not 0 <= q <= 1:
        raise ValueError("quantile must be between zero and one")
    ordered = sorted(values)
    position = (len(ordered) - 1) * q
    lo, hi = math.floor(position), math.ceil(position)
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (position - lo)


def aggregate(result: dict) -> list[dict]:
    rows = []
    for strategy in result["config"]["strategies"]:
        attempts = [a for a in result["attempts"] if a["strategy"] == strategy]
        if not attempts:
            continue
        known_tokens = [
            a["input_tokens"] + a["output_tokens"]
            for a in attempts
            if a["input_tokens"] is not None and a["output_tokens"] is not None
        ]
        costs = [a["estimated_usd"] for a in attempts if a["estimated_usd"] is not None]
        rows.append(
            {
                "strategy": strategy,
                "attempts": len(attempts),
                "passed": sum(a["passed"] for a in attempts),
                "errors": sum(a["error"] is not None for a in attempts),
                "pass_rate": sum(a["passed"] for a in attempts) / len(attempts),
                "total_tokens": sum(known_tokens) if len(known_tokens) == len(attempts) else None,
                "usage_known": len(known_tokens),
                "estimated_usd": sum(costs) if len(costs) == len(attempts) else None,
                "cost_known": len(costs),
                "p50_ms": quantile([a["latency_ms"] for a in attempts], 0.5),
                "p95_ms": quantile([a["latency_ms"] for a in attempts], 0.95),
            }
        )
    return rows


def markdown(result: dict) -> str:
    lines = [
        "# Token budget benchmark",
        "",
        f"Latency: {result['latency_kind']}.",
        "",
        "| Strategy | Pass / attempts | Errors | Total tokens | p50 ms | p95 ms | Estimated USD | Usage known | Cost known |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in aggregate(result):
        cost = "unknown" if r["estimated_usd"] is None else f"{r['estimated_usd']:.6f}"
        tokens = "unknown" if r["total_tokens"] is None else str(r["total_tokens"])
        lines.append(
            f"| {r['strategy']} | {r['passed']}/{r['attempts']} | {r['errors']} | {tokens} | {r['p50_ms']:.2f} | {r['p95_ms']:.2f} | {cost} | {r['usage_known']}/{r['attempts']} | {r['cost_known']}/{r['attempts']} |"
        )
    return "\n".join(lines) + "\n"


def chart(result: dict, path: Path) -> None:
    rows = aggregate(result)
    maximum = max((r["total_tokens"] or 0 for r in rows), default=1) or 1
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="800" height="360" role="img" aria-label="Total tokens by strategy">',
        '<rect width="800" height="360" fill="white"/>',
        f'<text x="20" y="25" font-family="sans-serif">Total tokens • {html.escape(result["config"]["provider"])}</text>',
    ]
    for i, row in enumerate(rows):
        y = 50 + i * 45
        width = 480 * (row["total_tokens"] or 0) / maximum
        parts.extend(
            [
                f'<text x="20" y="{y + 18}" font-family="sans-serif">{html.escape(row["strategy"])}</text>',
                f'<rect x="160" y="{y}" width="{width}" height="25" fill="#2563eb"/>',
                f'<text x="{170 + width}" y="{y + 18}" font-family="sans-serif">{row["total_tokens"] if row["total_tokens"] is not None else "unknown"}</text>',
            ]
        )
    path.write_text("\n".join(parts + ["</svg>"]))


def compare(left: dict, right: dict) -> str:
    a = {r["strategy"]: r for r in aggregate(left)}
    b = {r["strategy"]: r for r in aggregate(right)}
    lines = [
        "# Comparison",
        "",
        "Positive deltas mean the second run is higher.",
        "",
        "| Strategy | Pass rate delta | p50 ms delta | Total token delta |",
        "|---|---:|---:|---:|",
    ]
    for name in sorted(a.keys() & b.keys()):
        x, y = a[name], b[name]
        delta = (
            y["total_tokens"] - x["total_tokens"]
            if x["total_tokens"] is not None and y["total_tokens"] is not None
            else "unknown"
        )
        lines.append(
            f"| {name} | {y['pass_rate'] - x['pass_rate']:+.3f} | {y['p50_ms'] - x['p50_ms']:+.2f} | {delta} |"
        )
    return "\n".join(lines) + "\n"
