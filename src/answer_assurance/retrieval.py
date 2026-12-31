"""BM25 keyword search. Small, repeatable, and needs no model or API key."""
from __future__ import annotations

import math
import re
from collections import Counter

from .corpus import Passage

STOP = set("a an and are as at be by can do does for from has have how i if in into is it its "
           "must of on or shall should so than that the their there these they this to under was "
           "we what when where which who why will with would you your many much".split())


def tokens(text: str) -> list[str]:
    words = re.findall(r"[a-z]+|\d+(?:[.,]\d+)?", text.casefold())
    # Crude plural folding: "batteries" and "battery" should match.
    words = [re.sub(r"ies$", "y", w) if len(w) > 4 else w for w in words if w not in STOP]
    return [w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w for w in words]


class Retriever:
    def __init__(self, passages: list[Passage], k1: float = 1.5, b: float = 0.75):
        self.passages, self.k1, self.b = passages, k1, b
        self.counts = [Counter(tokens(f"{p.title} {p.text}")) for p in passages]
        self.lengths = [sum(c.values()) for c in self.counts]
        self.mean_length = sum(self.lengths) / len(passages)
        found_in = Counter(term for c in self.counts for term in c)
        n = len(passages)
        self.idf = {t: math.log(1 + (n - d + 0.5) / (d + 0.5)) for t, d in found_in.items()}
        self.unknown_idf = math.log(1 + (n + 0.5) / 0.5)

    def search(self, question: str, k: int = 6) -> list[Passage]:
        def score(i: int) -> float:
            norm = self.k1 * (1 - self.b + self.b * self.lengths[i] / self.mean_length)
            return sum(self.idf.get(t, 0) * c[t] * (self.k1 + 1) / (c[t] + norm)
                       for c in [self.counts[i]] for t in set(tokens(question)))
        ranked = sorted(range(len(self.passages)), key=score, reverse=True)
        return [self.passages[i] for i in ranked[:k]]

    def coverage(self, question: str, text: str) -> float:
        """Share of the question's meaning-bearing words found in the text, weighted by rarity."""
        wanted, present = set(tokens(question)), set(tokens(text))
        weight = {t: self.idf.get(t, self.unknown_idf) for t in wanted}
        return sum(weight[t] for t in wanted & present) / (sum(weight.values()) or 1)
