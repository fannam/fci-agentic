"""Public benchmarks with the same questions in English and Vietnamese. Downloaded, never committed."""
import json
import re
import unicodedata
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

from ..sandbox import run_python
from . import Case
from .coding import extract_code
from .math import extract_int

DATA = Path("data")
LANGS = {"en": "english", "vi": "vietnamese"}


def _rows(dataset, config, split):
    path = DATA / f"{dataset.replace('/', '--')}-{config}-{split}.json"
    if not path.exists():
        rows, total = [], 1
        while len(rows) < total:
            q = urllib.parse.urlencode({"dataset": dataset, "config": config, "split": split,
                                        "offset": len(rows), "length": 100})
            with urllib.request.urlopen(f"https://datasets-server.huggingface.co/rows?{q}", timeout=60) as r:
                page = json.load(r)
            total = page["num_rows_total"]
            if not page["rows"]:
                raise RuntimeError(f"{dataset} {config}/{split}: got {len(rows)} of {total} rows")
            rows += [x["row"] for x in page["rows"]]
        DATA.mkdir(exist_ok=True)
        path.write_text(json.dumps(rows, ensure_ascii=False))
    return json.loads(path.read_text())


def polymath(lang):
    """Contest questions from the two hardest levels, limited to integer answers."""
    end = {"en": "Finish with one line: ANSWER: <integer>", "vi": "Kết thúc bằng đúng một dòng: ANSWER: <số nguyên>"}[lang]
    out = []
    for level in ("high", "top"):
        for row in _rows("Qwen/PolyMath", lang, level):
            want = row["answer"].strip().strip("$").strip()
            if not want.removeprefix("-").isdecimal():
                continue

            def grade(answer, want=int(want)):
                got = extract_int(answer)
                return {"ok": got == want, "got": str(got), "want": str(want)}

            out.append(Case(f"polymath/{level}/{row['id'].rsplit('-', 1)[1]}", "math",
                            unicodedata.normalize("NFC", row["question"]) + "\n\n" + end,
                            lambda g=grade: ([], {}, g), lang))
    return out


def humaneval(lang):
    """Short functions. Easy, so this tests reading the language more than coding skill."""
    ask = {"en": "Complete this Python function. Finish with the complete code in one ```python block.",
           "vi": "Hãy hoàn thành hàm Python sau. Kết thúc bằng mã hoàn chỉnh trong một khối ```python."}[lang]
    out = []
    for row in _rows("iNeil77/HumanEval-XL", "python", LANGS[lang]):
        def grade(answer, row=row):
            code = extract_code(answer)
            if not code:
                return {"ok": False, "error": "no code block"}
            nonce = uuid.uuid4().hex
            # The original stub comes first because some tasks define helper functions in it.
            r = run_python("\n".join([row["prompt"].rstrip(), "    pass", code, row["test"],
                                      f"check({row['entry_point']})", f"print({nonce!r})"]))
            ok = nonce in r.output
            return {"ok": ok, "error": None if ok else r.output[-300:]}

        prompt = unicodedata.normalize("NFC", row["prompt"])
        out.append(Case(f"humaneval/{re.findall(r'\d+', row['task_id'])[-1]}", "coding", f"{ask}\n\n```python\n{prompt}\n```",
                        lambda g=grade: ([], {}, g), lang))
    return out
