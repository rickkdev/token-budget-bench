import os
import re
import json
import httpx
from .config import Config
from .models import Request, Response


def estimate_tokens(text: str) -> int:
    return max(1, (len(text.encode()) + 3) // 4)


class MockProvider:
    """Answers from request context only; synthetic time and estimated usage."""

    def complete(self, request: Request) -> Response:
        text = request.context
        answer = "insufficient context"
        if "docstring" in request.query:
            match = re.search(r'"""(.*?)"""', text, re.S)
            if match:
                answer = match[1]
        elif "divides by zero" in request.query:
            match = re.search(r"def (\w+)\([^\n]*\):\s*return [^\n]* / 0", text)
            if match:
                answer = match[1]
        elif "JSON" in request.query:
            customer = re.search(r"Customer: (\w+)", text)
            plan = re.search(r"Plan: (\w+)", text)
            if customer and plan:
                answer = json.dumps({"customer": customer[1], "plan": plan[1]})
        elif "priority" in request.query:
            match = re.search(r"Policy: [^\n]* => (\w+)", text)
            if match:
                answer = match[1]
        input_tokens = estimate_tokens(request.query + "\n" + text)
        output_tokens = estimate_tokens(answer)
        return Response(
            answer,
            input_tokens,
            output_tokens,
            "estimated:utf8-bytes/4",
            10 + input_tokens * 0.08 + output_tokens * 0.4,
        )


def token_count(value: object) -> int | None:
    if value is None:
        return None
    if type(value) is not int or value < 0:
        raise ValueError("provider token counts must be nonnegative integers")
    return value


class HTTPProvider:
    def __init__(self, config: Config):
        self.config = config

    def complete(self, request: Request) -> Response:
        config = self.config
        messages = [{"role": "user", "content": request.query + "\n\n" + request.context}]
        payload: dict[str, object] = {"model": request.model, "messages": messages, "stream": False}
        headers = {}
        key = os.environ.get(config.api_key_env)
        if key:
            headers["Authorization"] = f"Bearer {key}"
        if config.provider == "ollama":
            endpoint = "/api/chat"
            payload["options"] = {"temperature": 0, "num_predict": request.max_tokens}
        else:
            endpoint = "/chat/completions"
            payload.update(temperature=0, max_tokens=request.max_tokens)
        with httpx.Client(timeout=config.timeout) as client:
            result = client.post(
                config.base_url.rstrip("/") + endpoint, json=payload, headers=headers
            )
            result.raise_for_status()
            data = result.json()
        if config.provider == "ollama":
            text = data["message"]["content"]
            inp, out = data.get("prompt_eval_count"), data.get("eval_count")
        else:
            text = data["choices"][0]["message"]["content"]
            usage = data.get("usage") or {}
            inp, out = usage.get("prompt_tokens"), usage.get("completion_tokens")
        if not isinstance(text, str):
            raise ValueError("provider content must be text")
        inp, out = token_count(inp), token_count(out)
        return Response(
            text,
            inp,
            out,
            "provider-reported" if inp is not None and out is not None else "missing",
        )
