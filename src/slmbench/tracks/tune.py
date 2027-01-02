"""Cases for choosing settings ("tune") and different ones to check the choice ("confirm")."""
import re
import unicodedata

from . import Case, hard, popular, public


def cases(track, lang, suite):
    first = suite == "tune"
    if track == "coding":
        return popular.livecode(newest=first) if lang == "en" else []
    if track == "math":
        level = [c for c in public.polymath(lang) if c.id.startswith("polymath/top/" if first else "polymath/high/")]
        return level if first else level[:35]
    return hard.hard("tools", lang, range(4) if first else range(4, 8)) + (rules("validation" if first else "test") if lang == "vi" else [])


END = {"integer_vnd": "Kết thúc bằng đúng một dòng: ANSWER: <số nguyên>",
       "verdict": "Kết thúc bằng đúng một dòng: ANSWER: HOP_LE, hoặc ANSWER: KHONG_HOP_LE kèm mọi mã quy tắc bị vi phạm "
                  "(ví dụ: ANSWER: KHONG_HOP_LE LD-98, LD-99)"}


def rules(split):
    """Long Vietnamese rulebooks with exact answers: the first 10 hard cases of each of vi-rulearena's 3 domains."""
    books = {r["rulebook_id"]: r["content"] for r in public._rows("IchikaHoshino/vi-rulearena", "rulebooks", "rulebooks")}
    out, seen = [], {}
    for row in public._rows("IchikaHoshino/vi-rulearena", "default", split):
        if row["difficulty"] != "hard" or seen.setdefault(row["domain"], 0) == 10:
            continue
        seen[row["domain"]] += 1
        prompt = f"{books[row['rulebook_id']]}\n\n---\n\n{row['case_text']}\n\n{row['question']}\n\n{END[row['answer_type']]}"
        out.append(Case(f"rules/{split}/{row['id']}", "tools", unicodedata.normalize("NFC", prompt),
                        lambda row=row: ([], {}, lambda answer: grade_rules(row, answer)), "vi"))
    return out


def grade_rules(row, answer):
    last = (re.findall(r"ANSWER:(.*)", answer) or [""])[-1]
    want = [row["answer"], sorted(row["violated_rule_ids"])]
    if row["answer_type"] == "verdict":
        got = [(re.findall(r"\b(?:KHONG_)?HOP_LE\b", last) or [""])[0], sorted(set(re.findall(r"\bLD-\d+\b", last)))]
    else:
        number = re.search(r"\d[\d.,]*", last)  # accepts 7895000, 7.895.000 and 7,895,000
        got, want = [re.sub(r"\D", "", number[0]) if number else ""], [str(int(row["answer"]))]
    return {"ok": got == want, "got": str(got), "want": str(want)}
