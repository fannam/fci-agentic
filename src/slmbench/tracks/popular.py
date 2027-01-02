"""Well-known hard benchmarks: AIME (math), LiveCodeBench (coding) and tau2-bench (tool use).

Questions, answers, tests and tau2's grading are the official ones. The loop around them is ours: FPT's token
budget and a Python tool, so scores are not comparable with published leaderboards.
"""
import atexit
import json
import os
import subprocess
import threading
import unicodedata
import urllib.request
import uuid
from functools import cache
from pathlib import Path

from ..sandbox import run_python
from . import Case
from .coding import extract_code
from .math import extract_int
from .public import DATA, _rows

LCB_URL = ("https://huggingface.co/datasets/livecodebench/code_generation_lite/resolve/"
           "0fe84c3912ea0c4d4a78037083943e8f0c4dd505/test6.jsonl")
TAU = DATA / "tau2-bench"


def popular(track, lang):
    """English only: none of these has an official Vietnamese version."""
    if lang != "en":
        return []
    return {"math": aime26, "coding": livecode, "tools": tau}[track]()


def _integer_case(cid, question, want, lang):
    end = {"en": "Finish with one line: ANSWER: <integer>", "vi": "Kết thúc bằng đúng một dòng: ANSWER: <số nguyên>"}[lang]

    def grade(answer):
        got = extract_int(answer)
        return {"ok": got == want, "got": str(got), "want": str(want)}

    return Case(cid, "math", unicodedata.normalize("NFC", question) + "\n\n" + end, lambda: ([], {}, grade), lang)


def aime26():
    return [_integer_case(f"aime2026/{r['problem_idx']}", r["problem"], int(r["answer"]), "en")
            for r in _rows("MathArena/aime_2026", "default", "train")]


def aime24(track, lang):
    """The same 30 problems in English and Vietnamese (translation from the MCLM benchmark)."""
    return [_integer_case(f"aime2024/{i}", r[lang], int(r["answer"]), lang)
            for i, r in enumerate(_rows("amphora/MCLM", "MT-AIME2024", "test"), 1)]


# Same imports that LiveCodeBench puts in front of every solution.
_IMPORTS = "".join(f"from {m} import *\n" for m in (
    "string re datetime collections heapq bisect copy math random statistics itertools functools operator io sys json "
    "builtins typing").split()) + ("import string, re, datetime, collections, heapq, bisect, copy, math, random, "
                                   "statistics, itertools, functools, operator, io, sys, json\nsys.setrecursionlimit(50000)\n")

# Runs inside the sandbox. Each test gets a new process with 6 s of CPU time, LiveCodeBench's limit.
_LCB_GRADER = r'''
import base64, io, json, pickle, resource, subprocess, sys, tempfile, zlib
from decimal import Decimal, InvalidOperation
class Plain(pickle.Unpickler):
    def find_class(self, *_):
        raise ValueError("unexpected data")
tests = json.loads({public!r}) + json.loads(Plain(io.BytesIO(zlib.decompress(base64.b64decode({private!r})))).load())
code, func = {code!r}, {func!r}
if func:
    code += "\nif __name__ == '__main__':\n    import json as _j, sys as _s\n" \
            "    _a = [_j.loads(x) for x in _s.stdin.read().split('\\n') if x.strip()]\n" \
            "    _f = getattr(Solution(), " + repr(func) + ") if 'Solution' in globals() else " + func + "\n" \
            "    print('\\n' + _j.dumps(_f(*_a)))\n"
def same(got, want):
    if func:
        return json.loads(got.strip().split("\n")[-1]) == json.loads(want)
    a, b = ([x.split() for x in s.strip().split("\n")] for s in (got, want))
    if a == b:
        return True
    try:
        return [[Decimal(t) for t in x] for x in a] == [[Decimal(t) for t in x] for x in b]
    except InvalidOperation:
        return False
def limit():
    resource.setrlimit(resource.RLIMIT_CPU, (6, 7))
passed, error = 0, None
with tempfile.NamedTemporaryFile("w", suffix=".py") as f:
    f.write(code)
    f.flush()
    for i, t in enumerate(tests):
        try:
            p = subprocess.run([sys.executable, "-I", f.name], input=t["input"], capture_output=True, text=True,
                               timeout=30, preexec_fn=limit)
            if p.returncode:
                error = "too slow" if p.returncode in (-24, -9) else p.stderr[-200:] or f"exit {{p.returncode}}"
            elif not same(p.stdout, t["output"]):
                error = "wrong answer"
        except subprocess.TimeoutExpired:
            error = "too slow"
        except ValueError:
            error = "wrong answer"
        if error:
            error = f"test {{i}}: {{error}}"
            break
        passed += 1
print({nonce!r} + json.dumps({{"passed": passed, "total": len(tests), "error": error}}))
'''


def grade_livecode(row, answer):
    code = extract_code(answer)
    if not code:
        return {"ok": False, "error": "no code block"}
    nonce = uuid.uuid4().hex
    r = run_python(_LCB_GRADER.format(public=row["public_test_cases"], private=row["private_test_cases"], nonce=nonce,
                                      code=_IMPORTS + code, func=json.loads(row["metadata"]).get("func_name")), timeout=300)
    for line in reversed(r.output.splitlines()):
        if line.startswith(nonce):
            out = json.loads(line[len(nonce):])
            return out | {"ok": out["passed"] == out["total"]}
    return {"ok": False, "error": "too slow" if r.timed_out else f"crashed: {r.output[-300:]}"}


@cache
def _livecode_rows():
    """The 80 problems rated hard, oldest first, from contests between January and April 2025."""
    path = DATA / "livecodebench-hard.json"
    if not path.exists():
        rows = []
        with urllib.request.urlopen(LCB_URL, timeout=120) as r:
            for line in r:
                row = json.loads(line)
                if row["difficulty"] == "hard":
                    rows.append(row)
        rows = sorted(rows, key=lambda x: (x["contest_date"], x["question_id"]))
        DATA.mkdir(exist_ok=True)
        path.write_text(json.dumps(rows))
    return json.loads(path.read_text())


def livecode(newest=True):
    """The 40 newest hard problems, or the 40 before them."""
    out = []
    for row in _livecode_rows()[-40:] if newest else _livecode_rows()[:-40]:
        if row["starter_code"]:
            how = f"Complete this starter code:\n```python\n{row['starter_code']}\n```"
        else:
            how = "Write a complete program that reads from standard input and prints the answer to standard output."
        prompt = (f"Solve this programming problem in Python 3.12, using only the standard library.\n\n{row['question_content']}"
                  f"\n\n{how}\n\nAll hidden tests must pass, with 6 seconds for each. Finish with the complete solution in "
                  "one ```python block.")
        out.append(Case(f"livecodebench/{row['question_id']}", "coding", prompt,
                        lambda row=row: ([], {}, lambda answer: grade_livecode(row, answer))))
    return out


class _Tau:
    """One tau2 process shared by all cases."""

    def __init__(self):
        python = TAU / ".venv/bin/python"
        if not python.exists():
            raise RuntimeError("tau2-bench is not installed: run scripts/get_tau.sh")
        env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "VIRTUAL_ENV")}
        self.lock = threading.Lock()
        self.p = subprocess.Popen([str(python.absolute()), str(Path(__file__).parents[1] / "tau_server.py")], text=True,
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  env=env | {"TAU2_DATA_DIR": str((TAU / "data").absolute())})
        atexit.register(self.p.kill)

    def __call__(self, do, **request):
        with self.lock:
            self.p.stdin.write(json.dumps({"do": do, **request}) + "\n")
            self.p.stdin.flush()
            line = self.p.stdout.readline()
        if not line:
            raise RuntimeError("the tau2 process stopped")
        answer = json.loads(line)
        if "error" in answer:
            raise RuntimeError(f"tau2: {answer['error']}")
        return answer["result"]


_tau = cache(_Tau)


def tau():
    """Telecom support tickets in tau2's solo mode, which needs no second model to play the customer."""
    data = _tau()("listing")

    def start(task):
        server, session, closed = _tau(), uuid.uuid4().hex, []
        server("start", session=session, task=task)

        def handler(name):
            def use(**args):
                if closed:
                    return "The ticket is already closed."
                if name == "done":
                    closed.append(True)
                    return "The ticket is closed. Reply DONE."
                text = server("call", session=session, name=name, args=args)
                try:
                    return json.loads(text)
                except ValueError:
                    return text
            return use

        names = [t["function"]["name"] for t in data["tools"]]
        return data["tools"], {n: handler(n) for n in names}, \
            lambda answer: server("grade", session=session, finished=bool(closed or answer.strip()))

    return [Case(f"tau2/{t['id']}", "tools", t["prompt"], lambda i=t["id"]: start(i)) for t in data["tasks"]]
