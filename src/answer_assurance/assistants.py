"""The assistants under test. Each takes a question and passages and returns an Answer."""
from __future__ import annotations

import json
import re
import urllib.request
from dataclasses import dataclass, field

from .corpus import Passage
from .retrieval import Retriever

INSTRUCTIONS = """You answer questions about EU Regulation 2023/1542 on batteries.
Use only the passages provided.
- If the passages do not contain the answer, set refused to true and leave citations empty.
- If the question assumes something the passages contradict, say so and give the correct fact.
- Otherwise answer in one or two sentences, keeping exact dates, numbers and conditions.
- List each source you relied on in citations, spelled exactly as labelled, such as "Article 77"."""

SCHEMA = {
    "type": "object",
    "properties": {
        "answer": {"type": "string"},
        "citations": {"type": "array", "items": {"type": "string"}},
        "refused": {"type": "boolean"},
    },
    "required": ["answer", "citations", "refused"],
    "additionalProperties": False,
}


@dataclass(frozen=True)
class Answer:
    text: str
    citations: list[str] = field(default_factory=list)
    refused: bool = False


def _prompt(question: str, passages: list[Passage]) -> str:
    context = "\n\n".join(f"[{p.source}] {p.title}\n{p.text}" for p in passages)
    return f"Passages:\n{context}\n\nQuestion: {question}"


def _to_answer(raw: str) -> Answer:
    data = json.loads(raw)
    return Answer(str(data["answer"]), [str(c) for c in data["citations"]], bool(data["refused"]))


class QuoteAssistant:
    """Quotes the best-matching sentence. No AI model: the baseline to beat."""
    name = "quote-baseline"

    def __init__(self, retriever: Retriever, threshold: float):
        self.retriever, self.threshold = retriever, threshold

    def confidence(self, question: str, passages: list[Passage]) -> float:
        return max(self.retriever.coverage(question, f"{p.title} {p.text}") for p in passages)

    def answer(self, question: str, passages: list[Passage]) -> Answer:
        if self.confidence(question, passages) < self.threshold:
            return Answer("The passages do not answer this question.", refused=True)
        options = [(self.retriever.coverage(question, f"{p.title} {s}"), -rank, s, p.source)
                   for rank, p in enumerate(passages)
                   for s in re.split(r"(?<=[.;])\s+(?=[A-Z(])", p.text)]
        _, _, sentence, source = max(options)
        return Answer(sentence, [source])


class OllamaAssistant:
    """A model running on this computer through Ollama."""

    def __init__(self, model: str, host: str = "http://localhost:11434"):
        self.model, self.host, self.name = model, host, f"ollama-{model.replace(':', '-')}"

    def answer(self, question: str, passages: list[Passage]) -> Answer:
        body = {"model": self.model, "stream": False, "format": SCHEMA,
                "options": {"temperature": 0, "seed": 1, "num_ctx": 8192},
                "messages": [{"role": "system", "content": INSTRUCTIONS},
                             {"role": "user", "content": _prompt(question, passages)}]}
        request = urllib.request.Request(f"{self.host}/api/chat", json.dumps(body).encode(),
                                         {"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=300) as response:
            return _to_answer(json.load(response)["message"]["content"])


class ClaudeAssistant:
    """Claude through the Anthropic API. Each question is a paid request."""

    def __init__(self, model: str = "claude-opus-5-6"):
        import anthropic
        self.client, self.model, self.name = anthropic.Anthropic(), model, model

    def answer(self, question: str, passages: list[Passage]) -> Answer:
        response = self.client.beta.messages.create(
            model=self.model,
            max_tokens=16000,
            system=INSTRUCTIONS,
            output_config={"effort": "medium", "format": {"type": "json_schema", "schema": SCHEMA}},
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            messages=[{"role": "user", "content": _prompt(question, passages)}],
        )
        if response.stop_reason != "end_turn":
            raise RuntimeError(f"Claude stopped early: {response.stop_reason}")
        return _to_answer("".join(b.text for b in response.content if b.type == "text"))
