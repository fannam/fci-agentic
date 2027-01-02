"""Tool-calling loop with one generated-token budget shared by every turn of a case."""
import json
from dataclasses import dataclass, field

from .sandbox import run_python

TOKEN_BUDGET = 12_288
MAX_TOOL_OUTPUT = 4_000

PYTHON_TOOL = {
    "type": "function",
    "function": {
        "name": "python",
        "description": "Run a Python 3.12 script (standard library only, no internet, 20 s limit) "
                       "and return what it prints. Nothing is kept between calls.",
        "parameters": {
            "type": "object",
            "properties": {"code": {"type": "string", "description": "Complete script. Use print()."}},
            "required": ["code"],
        },
    },
}


@dataclass
class Episode:
    answer: str = ""
    stop: str = ""  # done | budget | max_turns
    tokens: int = 0
    turns: int = 0
    messages: list = field(default_factory=list)


def _clip(s: str) -> str:
    if len(s) <= MAX_TOOL_OUTPUT:
        return s
    half = MAX_TOOL_OUTPUT // 2
    return f"{s[:half]}\n...[{len(s) - 2 * half} characters cut]...\n{s[-half:]}"


def _call_tool(call: dict, handlers: dict) -> str:
    name = call["function"]["name"]
    try:
        args = json.loads(call["function"].get("arguments") or "{}")
        if not isinstance(args, dict):
            raise ValueError("arguments must be a JSON object")
    except ValueError as e:
        return f"Error: could not parse arguments: {e}"
    if name == "python":
        if not isinstance(args.get("code"), str):
            return "Error: 'code' must be a string"
        return run_python(args["code"]).output or "[no output: use print()]"
    if name not in handlers:
        return f"Error: unknown tool {name!r}"
    try:
        return json.dumps(handlers[name](**args), ensure_ascii=False)
    except (TypeError, ValueError, KeyError) as e:
        return f"Error: {type(e).__name__}: {e}"


def run_episode(client, prompt: str, system: str = "", tools: list = (), handlers: dict | None = None,
                budget: int = TOKEN_BUDGET, max_turns: int = 200, seed: int | None = None) -> Episode:
    ep = Episode()
    if system:
        ep.messages.append({"role": "system", "content": system})
    ep.messages.append({"role": "user", "content": prompt})
    all_tools = [PYTHON_TOOL, *tools]
    for _ in range(max_turns):
        resp = client.chat(ep.messages, all_tools, budget - ep.tokens, seed)
        choice = resp["choices"][0]
        msg = choice["message"]
        ep.turns += 1
        ep.tokens += resp["usage"]["completion_tokens"]
        keep = {"role": "assistant", "content": msg.get("content") or ""}
        # Servers disagree on the field name; hand back whichever one they used.
        for k in ("reasoning", "reasoning_content", "tool_calls"):
            if msg.get(k):
                keep[k] = msg[k]
        ep.messages.append(keep)
        if choice["finish_reason"] == "length":  # cut off, so any tool call may be incomplete
            ep.answer, ep.stop = keep["content"], "budget"
            return ep
        if not msg.get("tool_calls"):
            ep.answer, ep.stop = keep["content"], "done"
            return ep
        for call in msg["tool_calls"]:
            ep.messages.append({"role": "tool", "tool_call_id": call["id"],
                                "content": _clip(_call_tool(call, handlers or {}))})
        if ep.tokens >= budget:
            ep.stop = "budget"
            return ep
    ep.stop = "max_turns"
    return ep
