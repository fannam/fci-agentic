"""Each track module exposes cases() -> list[Case]."""
from dataclasses import dataclass, field
from typing import Callable

WEIGHTS = {"coding": 0.35, "math": 0.30, "tools": 0.35}


@dataclass
class Case:
    id: str
    track: str
    prompt: str
    # Returns (schemas, handlers, grade) with fresh state, so repeats never share any.
    # grade(answer) -> dict that holds at least {"ok": bool}.
    start: Callable[[], tuple[list, dict, Callable[[str], dict]]] = field(repr=False)


def load(track: str) -> list[Case]:
    from . import coding, math, tools
    return {"coding": coding, "math": math, "tools": tools}[track].cases()
