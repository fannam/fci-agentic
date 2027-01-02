"""How well are limits such as "at most 7 days" understood? Dory2.0 read "nhiều nhất" as "more than"."""
import re

from . import Case, vi
from .tools import POLICY, _case, generate

# name: (is the rule met for this gap and limit, English clause, Vietnamese clause)
LIMITS = {
    "at_most": (lambda d, n: d <= n, "at most {n} days before this claim's day", "và có ngày cách ngày của yêu cầu này nhiều nhất {n} ngày"),
    "no_more_than": (lambda d, n: d <= n, "no more than {n} days before this claim's day", "và có ngày cách ngày của yêu cầu này không quá {n} ngày"),
    "up_to": (lambda d, n: d <= n, "up to {n} days before this claim's day", "và có ngày cách ngày của yêu cầu này tối đa {n} ngày"),
    "within": (lambda d, n: d <= n, "within the {n} days before this claim's day", "trong vòng {n} ngày trước ngày của yêu cầu này"),
    "at_least": (lambda d, n: d >= n, "at least {n} days before this claim's day", "và có ngày cách ngày của yêu cầu này ít nhất {n} ngày"),
    "or_more": (lambda d, n: d >= n, "{n} or more days before this claim's day", "và có ngày cách ngày của yêu cầu này từ {n} ngày trở lên"),
    "more_than": (lambda d, n: d > n, "more than {n} days before this claim's day", "và có ngày cách ngày của yêu cầu này hơn {n} ngày"),
    "fewer_than": (lambda d, n: d < n, "fewer than {n} days before this claim's day", "và có ngày cách ngày của yêu cầu này dưới {n} ngày"),
}
SAME_MEANING = ["at_most", "no_more_than", "up_to", "within"]

TEXT = {
    "en": "An expense policy has this rule:\n\n\"If an earlier claim by the same employee, with the same category and amount, was approved "
          "{clause}, reject this claim as a duplicate.\"\n\nA claim was approved on day {a}. The same employee now has a claim on day {b} with "
          "the same category and amount. Does this rule reject the new claim?\n\nFinish with one line: ANSWER: YES or ANSWER: NO",
    "vi": "Quy định về chi phí có quy tắc sau:\n\n\"Nếu trước đó có một yêu cầu của cùng nhân viên, cùng hạng mục và cùng số tiền, đã được phê duyệt "
          "{clause}, hãy từ chối yêu cầu này vì trùng lặp.\"\n\nMột yêu cầu có ngày là ngày {a} đã được phê duyệt. Cùng nhân viên đó nay có một yêu cầu "
          "với ngày là ngày {b}, cùng hạng mục và cùng số tiền. Quy tắc này có từ chối yêu cầu mới không?\n\n"
          "Kết thúc bằng đúng một dòng: ANSWER: YES (có) hoặc ANSWER: NO (không)",
}


def phrasing(track, lang):
    out = []
    for name, (met, *clauses) in LIMITS.items():
        clause = clauses[lang == "vi"]
        for n in (5, 7, 10):
            for gap in (n - 3, n, n + 3):
                want = "YES" if met(gap, n) else "NO"

                def grade(answer, want=want):
                    found = re.findall(r"ANSWER:\s*\**\s*(YES|NO)\b", answer.upper())
                    return {"ok": bool(found) and found[-1] == want, "got": found[-1] if found else None, "want": want}

                out.append(Case(f"phrasing/{name}/{n}-{gap}", "tools",
                                TEXT[lang].format(clause=clause.format(n=n), a=12, b=12 + gap),
                                lambda g=grade: ([], {}, g), lang))
    return out


def reword(policy, lang, name):
    """Our claims policy with the duplicate limit said another way. The meaning stays the same."""
    i = 1 + (lang == "vi")
    old, new = (LIMITS[k][i].replace("{n}", "{window}") for k in ("at_most", name))
    if policy.count(old) != 1:
        raise ValueError("the duplicate rule was not found in the policy")
    return policy.replace(old, new)


def _clear_seeds(n, count):
    """Cases without identical claims on one day, where "within 7 days before" would be unclear."""
    def clear(seed):
        keys = [(c["employee"], c["category"], c["amount"], c["day"]) for c in generate(seed, n)[0]]
        return len(set(keys)) == len(keys)
    return [s for s in range(100) if clear(s)][:count]


def wording(track, lang):
    out = []
    for name in SAME_MEANING:
        policy = reword(vi.POLICY if lang == "vi" else POLICY, lang, name)
        for n in (8, 12):
            for seed in _clear_seeds(n, 3):
                c = _case(seed, n, lang, policy)
                c.id = f"wording/{name}/claims{n}-{seed}"
                out.append(c)
    return out
