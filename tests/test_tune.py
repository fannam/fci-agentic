import json
from argparse import Namespace

import pytest

from slmbench import cli
from slmbench.compare import compare
from slmbench.tracks import load, popular, tune

needs_data = pytest.mark.skipif(not (popular.DATA / "livecodebench-hard.json").exists(), reason="run scripts/get_popular.sh first")
FEE = {"answer_type": "integer_vnd", "answer": "7895000", "violated_rule_ids": []}
BAD = {"answer_type": "verdict", "answer": "KHONG_HOP_LE", "violated_rule_ids": ["LD-33", "LD-02"]}
GOOD = {"answer_type": "verdict", "answer": "HOP_LE", "violated_rule_ids": []}


@pytest.mark.parametrize("row,answer,ok", [
    (FEE, "ANSWER: 7895000", True), (FEE, "**ANSWER:** 7.895.000 VND", True), (FEE, "ANSWER: 1\nANSWER: 7,895,000", True),
    (FEE, "ANSWER: 789500", False), (FEE, "7895000", False), (FEE, "", False),
    (BAD, "ANSWER: KHONG_HOP_LE LD-02, LD-33", True), (BAD, "ANSWER: KHONG_HOP_LE [LD-33, LD-02]", True),
    (BAD, "ANSWER: KHONG_HOP_LE LD-02", False), (BAD, "ANSWER: HOP_LE", False),
    (GOOD, "ANSWER: HOP_LE", True), (GOOD, "ANSWER: KHONG_HOP_LE", False), (GOOD, "HOP_LE", False),
])
def test_rules_grader(row, answer, ok):
    assert tune.grade_rules(row, answer)["ok"] is ok


@needs_data
def test_tune_and_confirm_share_no_case():
    ids = {s: {(c.track, c.id) for t in ("coding", "math", "tools") for lang in ("en", "vi") for c in load(t, lang, s)}
           for s in ("tune", "confirm")}
    assert not ids["tune"] & ids["confirm"]
    size = {(s, t, lang): len(load(t, lang, s)) for s in ids for t in ("coding", "math", "tools") for lang in ("en", "vi")}
    assert set(size.values()) == {0, 12, 35, 40, 42} and size["tune", "coding", "en"] == size["confirm", "coding", "en"] == 40
    prompts = [{c.prompt for c in load("coding", "en", s)} for s in ids]
    assert not prompts[0] & prompts[1]


def row(track, i, ok, lang="en", **k):
    return {"suite": "x", "track": track, "id": f"{track}/{i}", "lang": lang, "repeat": 0, "stop": "done", "tokens": 10, "seconds": 1, "grade": {"ok": ok}, **k}


def save(path, rows):
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))
    return str(path)


def test_compare_uses_shared_cases_and_finds_the_best(tmp_path):
    a = save(tmp_path / "a.jsonl", [row(t, i, i == 0) for t in ("coding", "math", "tools") for i in range(4)])
    b = save(tmp_path / "b.jsonl", [row(t, i, i < 2) for t in ("coding", "math", "tools") for i in range(4)] + [row("math", 9, True)])
    table, best = compare([a, b])
    assert best == b and "12 cases" in table and "+25.0%" in table.splitlines()[3] and "25.0%" in table.splitlines()[2]
    assert compare([b, a])[1] == b
    assert compare([a, a])[1] == a


def test_reuse_copies_only_matching_good_answers(tmp_path, monkeypatch):
    from slmbench.tracks import Case
    cases = [Case(f"math/{i}", "math", "q", lambda: ([], {}, lambda a: {"ok": False})) for i in range(3)]
    monkeypatch.setattr(cli, "SUITES", {"tune": ["math"]})
    monkeypatch.setattr(cli, "load", lambda *a: cases)
    monkeypatch.setattr(cli, "_one", lambda client, s, c, cfg, r: row("math", c.id.split("/")[1], False, suite=s))
    old = save(tmp_path / "old.jsonl", [row("math", 0, True), row("math", 7, True), row("math", 2, True, lang="vi"),
                                        {k: v for k, v in row("math", 1, True).items() if k != "grade"} | {"error": "x"}])
    out = tmp_path / "new.jsonl"
    cli.cmd_run(Namespace(config="configs/tune/base.toml", base_url=None, suite=["tune"], track=None, lang=None, limit=None, repeats=1,
                          concurrency=1, out=str(out), resume=True, reuse=[old, str(tmp_path / "missing.jsonl")]))
    rows = {r["id"]: r for r in map(json.loads, out.read_text().splitlines())}
    assert set(rows) == {"math/0", "math/1", "math/2"} and [rows[f"math/{i}"]["grade"]["ok"] for i in range(3)] == [True, False, False]
    assert {r["suite"] for r in rows.values()} == {"tune"}
