import ast
import math
import re
from collections import Counter
from .config import Config
from .models import Request, Task


def semantic_filter(query: str, context: str, budget: int) -> str:
    """Rank lines using local TF-IDF cosine similarity; no embedding service."""
    lines = context.splitlines()
    tokens = [Counter(re.findall(r"\w+", text.lower())) for text in [query, *lines]]
    idf = {
        word: math.log((1 + len(tokens)) / (1 + sum(word in t for t in tokens))) + 1
        for t in tokens
        for word in t
    }
    vectors = [{w: n * idf[w] for w, n in t.items()} for t in tokens]
    q = vectors[0]

    def similarity(v: dict[str, float]) -> float:
        denominator = math.sqrt(sum(x * x for x in q.values()) * sum(x * x for x in v.values()))
        return sum(x * q.get(w, 0) for w, x in v.items()) / denominator if denominator else 0

    selected: list[int] = []
    size = 0
    for i in sorted(range(len(lines)), key=lambda i: (-similarity(vectors[i + 1]), i)):
        if size + len(lines[i]) + 1 <= budget:
            selected.append(i)
            size += len(lines[i]) + 1
    return "\n".join(lines[i] for i in sorted(selected))


def prepare(task: Task, strategy: str, config: Config) -> Request:
    context = task.context
    model = config.model
    if strategy == "sliding":
        context = context[-config.budget_chars :]
    elif strategy == "semantic":
        context = semantic_filter(task.query, context, config.budget_chars)
    elif strategy == "ast":
        try:
            tree = ast.parse(context)
            names = re.findall(r"\w+", task.query)
            nodes = [n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))]
            relevant = [n for n in nodes if n.name in names] or nodes
            context = (
                "\n".join(ast.get_source_segment(context, n) or "" for n in relevant)
                if nodes
                else context
            )
        except SyntaxError:
            pass
        context = context[: config.budget_chars]
    elif strategy == "compression":
        # Lossy lexical compression removes comments and blank lines, normalizes whitespace.
        context = "\n".join(
            " ".join(line.split())
            for line in context.splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        )
        context = context[: config.budget_chars]
    elif strategy == "routing":
        complexity = len(context) + 100 * len(re.findall(r"\b(if|for|while|class|def)\b", context))
        model = config.frontier_model if complexity > config.budget_chars else config.model
    elif strategy != "full":
        raise ValueError(f"unknown strategy: {strategy}")
    return Request(model, task.query, context, config.max_tokens)
