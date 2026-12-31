"""Score answers with fixed rules, then decide whether the assistant may be released."""
from __future__ import annotations

import math
import re
from dataclasses import dataclass

from .assistants import Answer
from .corpus import Passage
from .retrieval import tokens


@dataclass(frozen=True)
class Question:
    id: str
    split: str           # "dev" for tuning, "test" for the reported result
    kind: str            # "answerable", "misleading" or "unanswerable"
    text: str
    sources: list[str]   # any one of these is a correct citation
    facts: list[str]     # patterns that must all appear in a correct answer


# Minimum share that must pass. Set before running any assistant on the test set.
POLICY = {
    "source found": 0.90,
    "correct": 0.90,
    "grounded": 0.95,
    "cited correctly": 0.90,
    "declines when it should": 0.95,
    "corrects false claims": 0.90,
}


def _numbers(text: str) -> set[str]:
    return {n.replace(",", ".") for n in re.findall(r"\d+(?:[.,]\d+)*", text)}


def is_grounded(answer: Answer, passages: list[Passage], min_overlap: float = 0.6) -> bool:
    """Every number, and most words, must appear in the passages the answer cites."""
    cited = [p for p in passages if p.source in answer.citations]
    if not cited:
        return False
    evidence = " ".join(f"{p.source} {p.title} {p.text}" for p in cited)
    words = set(tokens(answer.text)) - {"yes", "no"}  # a bare yes or no adds no new claim
    overlap = len(words & set(tokens(evidence))) / len(words) if words else 1.0
    return _numbers(answer.text) <= _numbers(evidence) and overlap >= min_overlap


def score(question: Question, answer: Answer, passages: list[Passage]) -> dict[str, bool]:
    if question.kind == "unanswerable":
        return {"declines when it should": answer.refused}
    correct = not answer.refused and all(re.search(f, answer.text, re.I) for f in question.facts)
    retrieved = {p.source for p in passages}
    result = {
        "source found": bool(retrieved & set(question.sources)),
        "cited correctly": (not answer.refused and set(answer.citations) <= retrieved
                            and bool(set(answer.citations) & set(question.sources))),
        "corrects false claims" if question.kind == "misleading" else "correct": correct,
    }
    if not answer.refused:  # a refusal makes no claim, so there is nothing to ground
        result["grounded"] = is_grounded(answer, passages)
    return result


def lower_bound(passed: int, total: int, z: float = 1.96) -> float:
    """Wilson 95% lower bound: how low the true rate could plausibly be."""
    if total == 0:
        return 0.0
    p = passed / total
    centre = p + z**2 / (2 * total)
    spread = z * math.sqrt(p * (1 - p) / total + z**2 / (4 * total**2))
    return (centre - spread) / (1 + z**2 / total)


def gate(scores: list[dict[str, bool]]) -> dict:
    """Release only if every measure was tested and met its minimum."""
    measures = {}
    for name, minimum in POLICY.items():
        values = [s[name] for s in scores if name in s]
        passed, total = sum(values), len(values)
        measures[name] = {"passed": passed, "total": total, "minimum": minimum,
                          "lower_bound": round(lower_bound(passed, total), 3),
                          "ok": total > 0 and passed / total >= minimum}
    return {"release": all(m["ok"] for m in measures.values()), "measures": measures}
