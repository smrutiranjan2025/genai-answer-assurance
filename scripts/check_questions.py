"""Confirm that every expected fact really appears in the source named for it."""
import json
import re
from pathlib import Path

from answer_assurance.corpus import load

ROOT = Path(__file__).resolve().parents[1]
passages = load(ROOT / "data/regulation.html")
problems = 0
for line in (ROOT / "data/questions.jsonl").open():
    q = json.loads(line)
    text = " ".join(p.text for p in passages if p.source in q["sources"])
    for fact in q["facts"]:
        if not re.search(fact, text, re.I):
            problems += 1
            print(f"{q['id']}: {fact!r} not found in {q['sources']}")
print(f"{len(passages)} passages, {problems} problems")
raise SystemExit(problems > 0)
