"""Minimal client for any OpenAI-compatible chat server (vLLM, llama.cpp, SGLang)."""
import json
import time
import urllib.error
import urllib.request


class Client:
    def __init__(self, base_url: str, model: str, sampling: dict, timeout: float = 1800):
        self.url = base_url.rstrip("/") + "/chat/completions"
        self.model, self.sampling, self.timeout = model, sampling, timeout

    def chat(self, messages: list, tools: list, max_tokens: int, seed: int | None = None) -> dict:
        body = {"model": self.model, "messages": messages, "max_tokens": max_tokens, **self.sampling}
        if tools:
            body["tools"] = tools
        if seed is not None:
            body["seed"] = seed
        req = urllib.request.Request(
            self.url, json.dumps(body).encode(),
            {"Content-Type": "application/json", "Authorization": "Bearer none"},
        )
        for attempt in range(4):
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    return json.load(r)
            except urllib.error.HTTPError as e:
                detail = e.read().decode(errors="replace")[:500]
                if e.code < 500 and e.code != 429:
                    raise RuntimeError(f"server rejected request ({e.code}): {detail}") from e
                err = RuntimeError(f"server error {e.code}: {detail}")
            except (urllib.error.URLError, ConnectionError) as e:
                err = RuntimeError(f"cannot reach {self.url}: {e}")
            if attempt < 3:
                time.sleep(2 ** attempt)
        raise err
