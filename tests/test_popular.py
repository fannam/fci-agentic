import json

import pytest

from slmbench.agent import _call_tool
from slmbench.tracks import load, popular

needs_data = pytest.mark.skipif(not (popular.TAU / ".ready").exists(), reason="run scripts/get_popular.sh first")
SQUARE = {"metadata": "{}", "public_test_cases": json.dumps([{"input": "1 2\n", "output": "9"}, {"input": "0 1", "output": "1\n"}])}
PLACE = {"metadata": '{"func_name": "add"}', "public_test_cases": json.dumps([{"input": "[1, 2]\n3", "output": "[4, 5]"}])}


def grade(row, code):
    import base64, pickle, zlib
    private = base64.b64encode(zlib.compress(pickle.dumps("[]"))).decode()
    return popular.grade_livecode(row | {"private_test_cases": private}, f"```python\n{code}\n```")


@pytest.mark.parametrize("row,code,error", [
    (SQUARE, "a, b = map(int, input().split())\nprint((a + b) ** 2)", None),
    (SQUARE, "a, b = map(int, open(0).read().split())\nprint((a + b) ** 2, '\\n')", None),
    (SQUARE, "def main():\n    print(sum(map(int, sys.stdin.readline().split())) ** 2)\nif __name__ == '__main__':\n    main()", None),
    (SQUARE, "a, b = map(int, input().split())\nprint(9)", "test 1: wrong answer"),
    (SQUARE, "while True: pass", "test 0: too slow"),
    (SQUARE, "print(1 / 0)", "ZeroDivisionError"),
    (PLACE, "class Solution:\n    def add(self, xs: List[int], k: int) -> List[int]:\n        print('debug')\n        return [x + k for x in xs]", None),
    (PLACE, "class Solution:\n    def add(self, xs, k):\n        return xs", "wrong answer"),
])
def test_livecode_grader(row, code, error):
    got = grade(row, code)
    assert got["ok"] == (error is None) and (error or "") in (got["error"] or ""), got


def test_livecode_needs_code():
    assert not popular.grade_livecode(SQUARE, "no code here")["ok"]


@needs_data
def test_tau_reference_actions_pass_and_nothing_else():
    golden = {"tau2/" + t["id"]: t["golden"] for t in popular._tau()("listing")["tasks"]}
    cases = popular.tau()
    assert len(cases) == 40
    for c in cases:
        for play, want in ((golden[c.id], True), ([], False)):
            _, handlers, grader = c.start()
            for name, args in play:
                _call_tool({"function": {"name": name, "arguments": json.dumps(args)}}, handlers)
            handlers["done"]()
            assert grader("")["ok"] is want, c.id


@needs_data
def test_aime_answers_and_pairs():
    en, vn = load("math", "en", "aime24"), load("math", "vi", "aime24")
    assert [c.id for c in en] == [c.id for c in vn] and len(en) == 30 and en[0].prompt != vn[0].prompt
    assert en[0].start()[2]("ANSWER: 204")["ok"] and not en[0].start()[2]("ANSWER: 205")["ok"]
    assert len(load("math", "en", "popular")) == 30 and load("math", "vi", "popular") == []
    assert len(load("coding", "en", "popular")) == 40
