"""Run untrusted, model-written Python in a throwaway container with no network."""
import json
import subprocess
import uuid
from dataclasses import dataclass

IMAGE = "python:3.12-slim"
MAX_OUTPUT_BYTES = 200_000


@dataclass
class RunResult:
    output: str
    timed_out: bool = False


def run_python(code: str, timeout: float = 20) -> RunResult:
    name = f"slmbench-{uuid.uuid4().hex[:12]}"
    cmd = [
        "docker", "run", "--rm", "-i", "--name", name,
        "--network", "none", "--memory", "1g", "--memory-swap", "1g", "--cpus", "1",
        "--pids-limit", "64", "--read-only", "--tmpfs", "/tmp:size=64m",
        "--user", "65534:65534", "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges", "--workdir", "/tmp",
        IMAGE, "sh", "-c", f"python -I - 2>&1 | head -c {MAX_OUTPUT_BYTES}",
    ]
    try:
        # The extra seconds cover container start-up, which is not the model's fault.
        p = subprocess.run(cmd, input=code.encode(), capture_output=True, timeout=timeout + 5)
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "kill", name], capture_output=True)
        return RunResult(f"[timed out after {timeout:g}s]", timed_out=True)
    if p.returncode >= 125:  # docker itself failed, so this must not count against the model
        raise RuntimeError(f"sandbox failed: {p.stderr.decode(errors='replace')[:500]}")
    return RunResult(p.stdout.decode(errors="replace"))


_GRADER = """
import contextlib, io, json
payload = json.loads({payload!r})
passed, error = 0, None
try:
    ns = {{"__name__": "solution"}}
    with contextlib.redirect_stdout(io.StringIO()):
        exec(compile(payload["code"], "solution.py", "exec"), ns)
        fn = ns[payload["entry"]]
        for i, (args, want) in enumerate(payload["tests"]):
            got = json.loads(json.dumps(fn(*args)))
            if got != want:
                error = f"test {{i}}: wrong answer"
                break
            passed += 1
except BaseException as e:
    error = f"test {{passed}}: {{type(e).__name__}}: {{e}}"[:300]
print({nonce!r} + json.dumps({{"passed": passed, "error": error}}))
"""


def grade_function(code: str, entry: str, tests: list, timeout: float = 20) -> dict:
    """Run `entry` on every [args, expected] pair, stopping at the first failure."""
    nonce = uuid.uuid4().hex
    payload = json.dumps({"code": code, "entry": entry, "tests": tests})
    r = run_python(_GRADER.format(payload=payload, nonce=nonce), timeout)
    for line in reversed(r.output.splitlines()):
        if line.startswith(nonce):
            out = json.loads(line[len(nonce):])
            break
    else:
        out = {"passed": 0, "error": "timeout" if r.timed_out else f"crashed: {r.output[-300:]}"}
    out["total"] = len(tests)
    out["ok"] = out["passed"] == len(tests)
    return out
