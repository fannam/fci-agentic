"""Expense claims under a policy where each decision changes the state the next one depends on."""
import random
from collections import Counter

from . import Case, vi

DEPTS = ["Sales", "Platform", "Support"]
CATEGORIES = ["travel", "software", "meals", "equipment"]
REASONS = ["ok", "credit", "no_receipt", "duplicate", "over_budget", "employee_flagged"]

POLICY = """You review expense claims. Decide every claim with the tools, following this policy exactly.

Process claims in order of day, earliest first; break ties by claim ID in ascending order. Each
decision can change later ones. For each claim, apply the first rule that matches:

1. If the employee already has {strikes} or more rejected claims in this batch: "escalate", reason
   "employee_flagged". An escalation is not a rejection and does not change any budget.
2. If the claim's type is "credit": "approve", reason "credit". Add the amount back to the department's
   remaining budget.
3. If the amount is greater than {receipt} and there is no receipt: "reject", reason "no_receipt".
4. If an earlier claim of type "expense" by the same employee, with the same category and amount, was
   approved at most {window} days before this claim's day: "reject", reason "duplicate".
5. If the amount is greater than the department's remaining budget: "reject", reason "over_budget".
6. Otherwise: "approve", reason "ok". Subtract the amount from the department's remaining budget.

Starting budgets: {budgets}.

list_claims shows only IDs and days. Use get_claim for the details. Submit one decision per claim with
submit_decisions; decisions are final. When every claim is decided, reply "DONE"."""


def solve(claims, rules, stateless=False):
    """Reference answer. stateless=True ignores earlier decisions, as a careless solver would."""
    left, rejected, approved, out = dict(rules["budgets"]), Counter(), [], {}
    for c in sorted(claims, key=lambda c: (c["day"], c["id"])):
        who = c["employee"]
        if rejected[who] >= rules["strikes"]:
            d = ("escalate", "employee_flagged")
        elif c["type"] == "credit":
            d = ("approve", "credit")
            left[c["department"]] += c["amount"]
        elif c["amount"] > rules["receipt"] and not c["receipt"]:
            d = ("reject", "no_receipt")
        elif any(a["employee"] == who and a["category"] == c["category"] and a["amount"] == c["amount"]
                 and c["day"] - a["day"] <= rules["window"] for a in approved):
            d = ("reject", "duplicate")
        elif c["amount"] > left[c["department"]]:
            d = ("reject", "over_budget")
        else:
            d = ("approve", "ok")
            left[c["department"]] -= c["amount"]
            approved.append(c)
        rejected[who] += d[0] == "reject"
        out[c["id"]] = d
        if stateless:
            left, rejected, approved = dict(rules["budgets"]), Counter(), []
    return out


def _draw(rng, n):
    staff = [(f"E{i:02d}", rng.choice(DEPTS)) for i in range(1, max(4, n // 3) + 1)]
    rules = {"strikes": 2, "receipt": rng.choice([100, 150, 200]), "window": rng.choice([5, 7, 10]),
             "budgets": {d: rng.randrange(6, 13) * 100 for d in DEPTS}}
    claims = []
    for cid in rng.sample(range(100, 999), n):
        past = [c for c in claims if c["type"] == "expense"]
        if past and rng.random() < 0.3:
            c = dict(rng.choice(past))
            c["day"] = min(30, c["day"] + rng.randrange(1, 13))
        else:
            who, dept = rng.choice(staff)
            c = {"employee": who, "department": dept, "category": rng.choice(CATEGORIES),
                 "amount": rng.randrange(4, 90) * 10, "day": rng.randrange(1, 29),
                 "receipt": rng.random() < 0.75, "type": "credit" if rng.random() < 0.12 else "expense"}
        claims.append({**c, "id": f"C{cid}"})
    return claims, rules


def generate(seed, n):
    """Redraw until earlier decisions matter for 3+ claims and at least 4 different rules are used."""
    rng = random.Random(seed)
    while True:
        claims, rules = _draw(rng, n)
        want, naive = solve(claims, rules), solve(claims, rules, stateless=True)
        if sum(want[i] != naive[i] for i in want) >= 3 and len({r for _, r in want.values()}) >= 4:
            return claims, rules, want


def _schema(name, description, properties):
    return {"type": "function", "function": {
        "name": name, "description": description,
        "parameters": {"type": "object", "properties": properties, "required": list(properties)}}}


def _schemas(reasons, show_day):
    return [
        _schema("list_claims", f"List the ID{' and day' if show_day else ''} of every claim, in no particular order.", {}),
        _schema("get_claim", "Get all details of one claim.", {"claim_id": {"type": "string"}}),
        _schema("submit_decisions", "Record final decisions for one or more claims.", {
            "decisions": {"type": "array", "items": {
                "type": "object",
                "properties": {"claim_id": {"type": "string"},
                               "decision": {"type": "string", "enum": ["approve", "reject", "escalate"]},
                               "reason": {"type": "string", "enum": reasons}},
                "required": ["claim_id", "decision", "reason"]}}}),
    ]


def _case(seed, n, lang, policy=None):
    claims, rules, want = generate(seed, n)
    budgets = ", ".join(f"{d} {v}" for d, v in rules["budgets"].items())
    text = (policy or (vi.POLICY if lang == "vi" else POLICY)).format(**{**rules, "budgets": budgets})
    return make_case(f"tools/claims{n}/{seed}", text, claims, want, REASONS, lang)


def make_case(cid, prompt, claims, want, reasons, lang, show_day=True):
    by_id = {c["id"]: c for c in claims}
    schemas = _schemas(reasons, show_day)

    def start():
        made = {}

        def get_claim(claim_id):
            if claim_id not in by_id:
                raise ValueError(f"no claim {claim_id}")
            return by_id[claim_id]

        def submit_decisions(decisions):
            result = {}
            for d in decisions:
                cid = d["claim_id"]
                if cid not in by_id:
                    result[cid] = "error: no such claim"
                elif cid in made:
                    result[cid] = "error: already decided"
                else:
                    made[cid] = (d["decision"], d["reason"])
                    result[cid] = "recorded"
            return {"results": result, "undecided": len(by_id) - len(made)}

        def grade(_answer):
            right = sum(made.get(i) == d for i, d in want.items())
            return {"ok": right == len(want), "right": right, "total": len(want), "undecided": len(want) - len(made)}

        handlers = {"list_claims": lambda: [{"id": c["id"], **({"day": c["day"]} if show_day else {})} for c in claims],
                    "get_claim": get_claim, "submit_decisions": submit_decisions}
        return schemas, handlers, grade

    return Case(cid, "tools", prompt, start, lang)


def cases(lang="en"):
    return [_case(seed, n, lang) for n in (8, 12, 16, 20) for seed in range(5)]
