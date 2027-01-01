"""Run untrusted, model-written Python with no network, in Docker or else in a restricted local process.

SLMBENCH_SANDBOX picks the mode: docker, local (no network, but can read this machine's files) or
unsafe (local with network access). By default the first of docker and local that works is used.
"""
import json
import os
import signal
import subprocess
import sys
import tempfile
import uuid
from dataclasses import dataclass
from functools import cache

IMAGE = "python:3.12-slim"
MAX_OUTPUT_BYTES = 200_000


@dataclass
class RunResult:
    output: str
    timed_out: bool = False


def _works(*cmd) -> bool:
    try:
        return subprocess.run(cmd, capture_output=True, timeout=20).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


@cache
def mode() -> str:
    chosen = os.environ.get("SLMBENCH_SANDBOX")
    if chosen:
        if chosen not in ("docker", "local", "unsafe"):
            raise RuntimeError(f"SLMBENCH_SANDBOX={chosen!r}: use docker, local or unsafe")
        return chosen
    if _works("docker", "info"):
        return "docker"
    if _works("unshare", "-rn", "true"):
        return "local"
    raise RuntimeError("no sandbox: Docker and 'unshare -rn' both fail. See 'Sandbox' in the README.")


def run_python(code: str, timeout: float = 20) -> RunResult:
    return _run_docker(code, timeout) if mode() == "docker" else _run_local(code, timeout)


# Limits are set inside the child, before the model's code is compiled.
_LIMITS = """import resource as r, sys
for what, n in ((r.RLIMIT_AS, 1 << 30), (r.RLIMIT_FSIZE, 64 << 20), (r.RLIMIT_CORE, 0)):
    r.setrlimit(what, (n, n))
exec(compile(sys.stdin.read(), "<stdin>", "exec"), {"__name__": "__main__"})
"""


def _run_local(code: str, timeout: float) -> RunResult:
    isolate = [] if mode() == "unsafe" else ["unshare", "-rn"]
    with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryFile() as out:
        p = subprocess.Popen([*isolate, sys.executable, "-I", "-c", _LIMITS], stdin=subprocess.PIPE, stdout=out,
                             stderr=subprocess.STDOUT, cwd=tmp, env={"PATH": "/usr/bin:/bin", "HOME": tmp},
                             start_new_session=True)
        timed_out = False
        try:
            p.communicate(code.encode(), timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
        finally:
            try:  # also ends anything the code left running
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            p.wait()
        if timed_out:
            return RunResult(f"[timed out after {timeout:g}s]", timed_out=True)
        out.seek(0)
        text = out.read(MAX_OUTPUT_BYTES).decode(errors="replace")
    if text.startswith("unshare:"):
        raise RuntimeError(f"sandbox failed: {text[:300]}")
    return RunResult(text)


def _run_docker(code: str, timeout: float) -> RunResult:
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
