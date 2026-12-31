"""Test an assistant and write a release report.

python scripts/evaluate.py                                  # no AI model needed
python scripts/evaluate.py --assistant ollama --model NAME  # local model
python scripts/evaluate.py --assistant claude               # paid API
"""
import argparse
import json
from pathlib import Path

from answer_assurance.assistants import ClaudeAssistant, OllamaAssistant, QuoteAssistant
from answer_assurance.checks import Question, gate, score
from answer_assurance.corpus import load
from answer_assurance.retrieval import Retriever

ROOT = Path(__file__).resolve().parents[1]


def tune_threshold(retriever, questions) -> float:
    """Pick the refusal threshold on the dev questions only."""
    probe = QuoteAssistant(retriever, 0)
    points = [(probe.confidence(q.text, retriever.search(q.text)), q.kind != "unanswerable")
              for q in questions if q.split == "dev"]
    values = sorted(c for c, _ in points)
    options = [0.0, *((a + b) / 2 for a, b in zip(values, values[1:]))]
    return max(options, key=lambda t: sum((c >= t) == should for c, should in points))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--assistant", choices=["quote", "ollama", "claude"], default="quote")
    parser.add_argument("--model")
    args = parser.parse_args()

    questions = [Question(**json.loads(line)) for line in (ROOT / "data/questions.jsonl").open()]
    retriever = Retriever(load(ROOT / "data/regulation.html"))
    if args.assistant == "quote":
        assistant = QuoteAssistant(retriever, tune_threshold(retriever, questions))
    elif args.assistant == "ollama":
        if not args.model:
            parser.error("--assistant ollama needs --model")
        assistant = OllamaAssistant(args.model)
    else:
        assistant = ClaudeAssistant(args.model) if args.model else ClaudeAssistant()

    scores, details = [], []
    for q in (q for q in questions if q.split == "test"):
        passages = retriever.search(q.text)
        answer = assistant.answer(q.text, passages)
        scores.append(score(q, answer, passages))
        details.append({"id": q.id, "kind": q.kind, "question": q.text, "answer": answer.text,
                        "citations": answer.citations, "refused": answer.refused,
                        "checks": scores[-1]})
        print(q.id, "ok" if all(scores[-1].values()) else "FAILED", flush=True)
    result = gate(scores)

    lines = [f"# Release report: {assistant.name}", "",
             f"**Decision: {'RELEASE' if result['release'] else 'DO NOT RELEASE'}**", "",
             "| Check | Passed | Needed | Could be as low as | Result |", "|---|---|---|---|---|"]
    for name, m in result["measures"].items():
        lines.append(f"| {name.capitalize()} | {m['passed']} of {m['total']} | {m['minimum']:.0%} "
                     f"| {m['lower_bound']:.0%} | {'Pass' if m['ok'] else '**Fail**'} |")
    lines += ["", "\"Could be as low as\" is the lower end of a 95% interval, given the number of questions.",
              "", "## Failed questions", ""]
    for d in details:
        failed = [k for k, ok in d["checks"].items() if not ok]
        if failed:
            lines += [f"- **{d['question']}** ({d['kind']})", f"  - Failed: {', '.join(failed)}",
                      f"  - Answer: {d['answer'][:300]}", f"  - Cited: {', '.join(d['citations']) or 'nothing'}"]
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    (out / f"{assistant.name}.md").write_text("\n".join(lines) + "\n")
    (out / f"{assistant.name}.json").write_text(
        json.dumps({"assistant": assistant.name, **result, "answers": details}, indent=2, ensure_ascii=False) + "\n")
    print("\n".join(lines[:12]))


if __name__ == "__main__":
    main()
