"""A longer claims policy with more ways for one decision to change later ones."""
import random
from collections import Counter, defaultdict

from .phrases import LIMITS, SAME_MEANING
from .tools import CATEGORIES, DEPTS

REASONS = ["ok", "credit", "no_receipt", "duplicate", "category_cap", "overdraft", "over_budget", "employee_flagged"]

POLICY = {
    "en": """You review expense claims. Decide every claim with the tools, following this policy exactly.

Order: first all claims marked urgent, then all others. Within each group go by day, earliest first, and break ties by claim ID
in ascending order. Each decision can change later ones. For each claim, apply the first rule that matches:

1. If the employee currently has {strikes} or more strikes: "escalate", reason "employee_flagged". This changes nothing else, and
   is not a strike.
2. If the claim's type is "credit": "approve", reason "credit". Add the amount to the department's remaining budget, and remove one
   strike from the employee if they have any.
3. If the amount is greater than {receipt} and there is no receipt: "reject", reason "no_receipt". The employee gets a strike.
4. If a claim of type "expense" by the same employee, with the same category and amount, has already been approved in this batch,
   and its day is {clause}: "reject", reason "duplicate". The employee gets a strike.
5. If approving the claim would bring the employee's approved expenses in this category above {cap} in total: "reject", reason
   "category_cap". This is not a strike.
6. If the amount is greater than the department's remaining budget, but by no more than {over}, and the department has not used its
   overdraft yet: "approve", reason "overdraft". The remaining budget becomes 0 and the department's overdraft is used.
7. If the amount is greater than the department's remaining budget: "reject", reason "over_budget". The employee gets a strike.
8. Otherwise: "approve", reason "ok". Subtract the amount from the department's remaining budget.

Claims approved under rule 4's check, and the totals in rule 5, include those approved with reason "ok" or "overdraft", not credits.
Starting budgets: {budgets}.

list_claims shows only IDs. Use get_claim for the details. Submit one decision per claim with submit_decisions; decisions are final.
When every claim is decided, reply "DONE".""",
    "vi": """Bạn xét duyệt các yêu cầu hoàn chi phí. Hãy dùng các công cụ để quyết định mọi yêu cầu và tuân thủ chính xác quy định sau.

Thứ tự: trước hết là tất cả các yêu cầu được đánh dấu khẩn cấp (urgent), sau đó là các yêu cầu còn lại. Trong mỗi nhóm, xử lý theo ngày,
sớm nhất trước, và nếu cùng ngày thì theo mã yêu cầu tăng dần. Mỗi quyết định có thể làm thay đổi các quyết định sau. Với mỗi yêu cầu,
áp dụng quy tắc đầu tiên phù hợp:

1. Nếu nhân viên hiện có từ {strikes} lần vi phạm trở lên: "escalate", lý do "employee_flagged". Việc này không làm thay đổi gì khác và
   không tính là vi phạm.
2. Nếu loại (type) của yêu cầu là "credit": "approve", lý do "credit". Cộng số tiền vào ngân sách còn lại của phòng ban, và xóa một lần vi
   phạm của nhân viên nếu có.
3. Nếu số tiền lớn hơn {receipt} và không có hóa đơn: "reject", lý do "no_receipt". Nhân viên bị tính một lần vi phạm.
4. Nếu trong đợt này đã có một yêu cầu loại "expense" của cùng nhân viên, cùng hạng mục và cùng số tiền, đã được phê duyệt
   {clause}: "reject", lý do "duplicate". Nhân viên bị tính một lần vi phạm.
5. Nếu việc phê duyệt yêu cầu này làm tổng chi phí đã được phê duyệt của nhân viên trong hạng mục này vượt quá {cap}: "reject", lý do
   "category_cap". Trường hợp này không tính là vi phạm.
6. Nếu số tiền lớn hơn ngân sách còn lại của phòng ban, nhưng phần vượt không quá {over}, và phòng ban chưa dùng quyền chi vượt: "approve",
   lý do "overdraft". Ngân sách còn lại trở thành 0 và phòng ban đã dùng quyền chi vượt.
7. Nếu số tiền lớn hơn ngân sách còn lại của phòng ban: "reject", lý do "over_budget". Nhân viên bị tính một lần vi phạm.
8. Trong các trường hợp còn lại: "approve", lý do "ok". Trừ số tiền khỏi ngân sách còn lại của phòng ban.

Các yêu cầu đã được phê duyệt ở quy tắc 4 và tổng chi phí ở quy tắc 5 gồm các yêu cầu được phê duyệt với lý do "ok" hoặc "overdraft", không
gồm các khoản credit. Ngân sách ban đầu: {budgets}.

list_claims chỉ cho biết mã. Dùng get_claim để xem chi tiết. Gửi đúng một quyết định cho mỗi yêu cầu bằng submit_decisions; quyết định đã
gửi không thể thay đổi. Khi đã quyết định mọi yêu cầu, hãy trả lời "DONE".""",
}


def solve(claims, rules, stateless=False):
    def fresh():
        return dict(rules["budgets"]), Counter(), [], defaultdict(int), set()

    left, strikes, paid, spent, used = fresh()
    out = {}
    for c in sorted(claims, key=lambda c: (not c["urgent"], c["day"], c["id"])):
        who, dept, amount, kind = c["employee"], c["department"], c["amount"], (c["employee"], c["category"])
        over = amount - left[dept]
        if strikes[who] >= rules["strikes"]:
            d = ("escalate", "employee_flagged")
        elif c["type"] == "credit":
            d = ("approve", "credit")
            left[dept] += amount
            strikes[who] = max(0, strikes[who] - 1)
        elif amount > rules["receipt"] and not c["receipt"]:
            d = ("reject", "no_receipt")
        elif any(p["employee"] == who and p["category"] == c["category"] and p["amount"] == amount
                 and 0 <= c["day"] - p["day"] <= rules["window"] for p in paid):
            d = ("reject", "duplicate")
        elif spent[kind] + amount > rules["cap"]:
            d = ("reject", "category_cap")
        elif over > 0 and over <= rules["over"] and dept not in used:
            d = ("approve", "overdraft")
            left[dept] = 0
            used.add(dept)
        elif over > 0:
            d = ("reject", "over_budget")
        else:
            d = ("approve", "ok")
            left[dept] -= amount
        if d[1] in ("ok", "overdraft"):
            paid.append(c)
            spent[kind] += amount
        strikes[who] += d[1] in ("no_receipt", "duplicate", "over_budget")
        out[c["id"]] = d
        if stateless:
            left, strikes, paid, spent, used = fresh()
    return out


def _draw(rng, n):
    staff = [(f"E{i:02d}", rng.choice(DEPTS)) for i in range(1, max(4, n // 4) + 1)]
    rules = {"strikes": 2, "receipt": rng.choice([150, 200, 250]), "window": rng.choice([5, 7, 10]),
             "cap": rng.choice([900, 1100, 1300]), "over": rng.choice([100, 150, 200]),
             "budgets": {d: rng.randrange(7, 15) * 100 for d in DEPTS}}
    claims = []
    for cid in rng.sample(range(100, 999), n):
        past = [c for c in claims if c["type"] == "expense"]
        if past and rng.random() < 0.35:
            c = dict(rng.choice(past))
            c["day"] = min(30, c["day"] + rng.randrange(1, 13))
        else:
            who, dept = rng.choice(staff)
            c = {"employee": who, "department": dept, "category": rng.choice(CATEGORIES[:3]),
                 "amount": rng.randrange(4, 80) * 10, "day": rng.randrange(1, 29),
                 "receipt": rng.random() < 0.8, "type": "credit" if rng.random() < 0.15 else "expense"}
        claims.append({**c, "id": f"C{cid}", "urgent": rng.random() < 0.25})
    return claims, rules


def _clear(claims):
    """Twins on the same day, or paid before an earlier day because of urgency, would make "within 7 days before" unclear."""
    first = sorted(claims, key=lambda c: (not c["urgent"], c["day"], c["id"]))
    key = lambda c: (c["employee"], c["category"], c["amount"])
    return not any(key(a) == key(b) and a["day"] >= b["day"] for i, a in enumerate(first) for b in first[i + 1:])


def generate(seed, n):
    rng = random.Random(f"hard/{seed}/{n}")
    while True:
        claims, rules = _draw(rng, n)
        if not _clear(claims):
            continue
        want, naive = solve(claims, rules), solve(claims, rules, stateless=True)
        if sum(want[i] != naive[i] for i in want) >= n // 3 and len({r for _, r in want.values()}) >= 6:
            return claims, rules, want


def policy(seed, rules, lang):
    clause = LIMITS[SAME_MEANING[seed % 4]][1 + (lang == "vi")].format(n=rules["window"])
    budgets = ", ".join(f"{d} {v}" for d, v in rules["budgets"].items())
    return POLICY[lang].format(**{**rules, "clause": clause, "budgets": budgets})
