import inspect
import re
import unicodedata

import pytest

from slmbench import sandbox
from slmbench.tracks import hard_tools as T
from slmbench.tracks import hard_coding, load, phrases, vi
from slmbench.tracks.coding import build_tests


def second_opinion(claims, rules):
    """The long policy written again in another style: replay all earlier decisions for every claim."""
    line = sorted(claims, key=lambda c: (0 if c["urgent"] else 1, c["day"], c["id"]))
    done = []
    for c in line:
        mine = [(o, d) for o, d in done if o["employee"] == c["employee"]]
        strikes = 0
        for o, (_, why) in mine:
            strikes = strikes + 1 if why in ("no_receipt", "duplicate", "over_budget") else max(0, strikes - (why == "credit"))
        budget, overdraft = rules["budgets"][c["department"]], True
        for o, (_, why) in done:
            if o["department"] == c["department"]:
                budget = {"credit": budget + o["amount"], "ok": budget - o["amount"], "overdraft": 0}.get(why, budget)
                overdraft &= why != "overdraft"
        paid = [o for o, (_, why) in mine if why in ("ok", "overdraft") and o["category"] == c["category"]]
        if strikes >= rules["strikes"]:
            d = "escalate", "employee_flagged"
        elif c["type"] == "credit":
            d = "approve", "credit"
        elif not c["receipt"] and c["amount"] > rules["receipt"]:
            d = "reject", "no_receipt"
        elif [o for o in paid if o["amount"] == c["amount"] and o["day"] >= c["day"] - rules["window"]]:
            d = "reject", "duplicate"
        elif sum(o["amount"] for o in paid) + c["amount"] > rules["cap"]:
            d = "reject", "category_cap"
        elif c["amount"] <= budget:
            d = "approve", "ok"
        elif overdraft and c["amount"] <= budget + rules["over"]:
            d = "approve", "overdraft"
        else:
            d = "reject", "over_budget"
        done.append((c, d))
    return {c["id"]: d for c, d in done}


def test_long_policy_has_one_right_answer():
    seen = set()
    for n in (10, 14, 18):
        for seed in range(25):
            claims, rules, want = T.generate(seed, n)
            assert second_opinion(claims, rules) == want
            seen |= {r for _, r in want.values()}
    assert seen == set(T.REASONS)


@pytest.mark.parametrize("suite,track,count", [("phrasing", "tools", 72), ("wording", "tools", 24), ("hard", "coding", 7),
                                               ("hard", "math", 12), ("hard", "tools", 12)])
def test_both_languages_ask_the_same(suite, track, count):
    en, vi = load(track, "en", suite), load(track, "vi", suite)
    assert [c.id for c in en] == [c.id for c in vi] and len({c.id for c in en}) == count
    numbers = lambda s: set(re.findall(r"\d+", re.sub(r"(?<=\d)[.,](?=\d{3})", "", s)))
    for a, b in zip(en, vi):
        assert numbers(a.prompt) == numbers(b.prompt), a.id
        assert unicodedata.is_normalized("NFC", b.prompt)
        assert not re.search(r"\{[a-z_]*\}", a.prompt + b.prompt), "unfilled placeholder"


def test_phrases_have_both_answers_and_grade():
    for name, (met, *_) in phrases.LIMITS.items():
        assert {met(d, 7) for d in (4, 7, 10)} == {True, False}, name
    case = next(c for c in load("tools", "vi", "phrasing") if c.id == "phrasing/at_most/7-7")
    assert "nhiều nhất 7 ngày" in case.prompt and "ngày 19" in case.prompt
    grade = case.start()[2]
    assert grade("ANSWER: YES")["ok"] and grade("**ANSWER: YES (có)**")["ok"] and not grade("ANSWER: NO")["ok"] and not grade("")["ok"]


def test_wording_changes_only_the_limit():
    cases = {c.id: c for c in load("tools", "vi", "wording")}
    assert len(cases) == 24
    for name, words in (("at_most", "nhiều nhất"), ("no_more_than", "không quá"), ("up_to", "tối đa"), ("within", "trong vòng")):
        mine = [c.prompt for i, c in cases.items() if f"/{name}/" in i]
        assert len(mine) == 6 and all(words in p for p in mine)
    assert phrases.reword(vi.POLICY, "vi", "at_most") == vi.POLICY


@pytest.mark.parametrize("suite", ["wording", "hard"])
def test_tool_cases_accept_only_the_reference(suite):
    for case in load("tools", "vi", suite)[:6]:
        _, h, grade = case.start()
        ids = [c["id"] for c in h["list_claims"]()]
        if suite == "hard":
            n, seed = int(case.id.split("/")[2][5:]), int(case.id.split("/")[3])
            want = T.generate(seed, n)[2]
            h["submit_decisions"]([{"claim_id": i, "decision": want[i][0], "reason": want[i][1]} for i in ids])
            assert grade("")["ok"]
        assert not case.start()[2]("")["ok"]


@pytest.mark.parametrize("fn,gen", [p[:2] for p in hard_coding.PROBLEMS])
def test_hard_references_pass_in_the_sandbox(fn, gen):
    r = sandbox.grade_function(inspect.getsource(hard_coding), fn.__name__, build_tests(fn, gen))
    assert r["ok"] and r["total"] == 38, r
