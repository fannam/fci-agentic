"""Run the whole pipeline against a scripted fake server, with the real Docker sandbox."""
import inspect
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from slmbench import agent, sandbox
from slmbench.client import Client
from slmbench.report import summarize
from slmbench.tracks import coding as C


@pytest.fixture
def server():
    script, seen = [], []

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            seen.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            msg, tokens, finish = script.pop(0)
            body = json.dumps({"choices": [{"message": msg, "finish_reason": finish}],
                               "usage": {"completion_tokens": tokens}}).encode()
            self.send_response(200)
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

    s = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield Client(f"http://127.0.0.1:{s.server_port}/v1", "fake", {"temperature": 1.0}), script, seen
    s.shutdown()


def call(name, args, cid="c1"):
    return {"content": None, "reasoning": "hmm",
            "tool_calls": [{"id": cid, "type": "function", "function": {"name": name, "arguments": args}}]}


def test_python_tool_and_shared_budget(server):
    client, script, seen = server
    script += [(call("python", json.dumps({"code": "print(6*7)"})), 1000, "tool_calls"),
               ({"content": "ANSWER: 42"}, 50, "stop")]
    ep = agent.run_episode(client, "q")
    assert (ep.answer, ep.stop, ep.tokens, ep.turns) == ("ANSWER: 42", "done", 1050, 2)
    assert seen[1]["messages"][-1]["content"].strip() == "42"
    assert seen[1]["messages"][-2]["reasoning"] == "hmm"
    assert [s["max_tokens"] for s in seen] == [12288, 11288]


def test_bad_calls_are_reported_to_the_model(server):
    client, script, seen = server
    script += [(call("python", "{oops"), 1, "tool_calls"), (call("nope", "{}"), 1, "tool_calls"),
               ({"content": "x"}, 1, "stop")]
    agent.run_episode(client, "q")
    assert "could not parse" in seen[1]["messages"][-1]["content"]
    assert "unknown tool" in seen[2]["messages"][-1]["content"]


def test_cut_off_reply_runs_no_tools(server):
    client, script, _ = server
    script += [(call("python", '{"code": "print(1)"}'), 12288, "length")]
    ep = agent.run_episode(client, "q")
    assert ep.stop == "budget" and ep.messages[-1]["role"] == "assistant"


def test_sandbox_isolation():
    code = ("import socket\ntry:\n socket.create_connection(('1.1.1.1', 53), 2); print('ONLINE')\n"
            "except OSError: print('offline')\n"
            "try:\n open('/x', 'w'); print('WRITABLE')\nexcept OSError: print('read-only')")
    assert sandbox.run_python(code).output.split() == ["offline", "read-only"]
    assert sandbox.run_python("while True: pass", timeout=1).timed_out


def _source(fn):
    header = ("import heapq, re\nfrom bisect import bisect_right, insort\nfrom collections import OrderedDict\n")
    return header + inspect.getsource(fn)


@pytest.mark.parametrize("fn,gen", [p[:2] for p in C.PROBLEMS])
def test_reference_solutions_pass_in_time(fn, gen):
    r = sandbox.grade_function(_source(fn), fn.__name__, C.build_tests(fn, gen))
    assert r["ok"], r


def test_grader_rejects_bad_solutions():
    tests = [[[1], 2], [[2], 3]]
    assert sandbox.grade_function("def f(x):\n print('hi')\n return x+1", "f", tests)["ok"]
    for bad in ("def f(x): return 2", "def g(x): return x+1", "def f(x): exit()", "syntax error",
                "def f(x):\n while 1: pass"):
        assert not sandbox.grade_function(bad, "f", tests, timeout=2)["ok"], bad


def test_report_weights():
    row = lambda t, i, ok: {"track": t, "id": i, "grade": {"ok": ok}, "tokens": 10, "stop": "done"}
    s = summarize([row("coding", "a", True), row("coding", "b", False), row("math", "a", True), row("tools", "a", False)])
    assert s["weighted"]["score"] == pytest.approx(0.35 * 0.5 + 0.30)
