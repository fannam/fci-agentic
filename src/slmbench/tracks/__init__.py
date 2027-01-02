"""Each track module exposes cases(lang) -> list[Case]."""
from dataclasses import dataclass, field
from typing import Callable

WEIGHTS = {"coding": 0.35, "math": 0.30, "tools": 0.35}
SUITES = {"ours": list(WEIGHTS), "polymath": ["math"], "humaneval": ["coding"],
          "phrasing": ["tools"], "wording": ["tools"], "hard": list(WEIGHTS),
          "popular": list(WEIGHTS), "aime24": ["math"],
          "tune": list(WEIGHTS), "confirm": list(WEIGHTS)}


@dataclass
class Case:
    id: str
    track: str
    prompt: str
    # Returns (schemas, handlers, grade) with fresh state, so repeats never share any.
    # grade(answer) -> dict that holds at least {"ok": bool}.
    start: Callable[[], tuple[list, dict, Callable[[str], dict]]] = field(repr=False)
    lang: str = "en"  # the ID is the same in both languages, so results can be paired


def load(track: str, lang: str = "en", suite: str = "ours") -> list[Case]:
    from . import coding, hard, math, phrases, popular, public, tools, tune
    if suite in ("polymath", "humaneval"):
        return getattr(public, suite)(lang)
    if suite in ("tune", "confirm"):
        return tune.cases(track, lang, suite)
    if suite in ("popular", "aime24"):
        return getattr(popular, suite)(track, lang)
    if suite != "ours":
        return getattr(hard if suite == "hard" else phrases, suite)(track, lang)
    return {"coding": coding, "math": math, "tools": tools}[track].cases(lang)
