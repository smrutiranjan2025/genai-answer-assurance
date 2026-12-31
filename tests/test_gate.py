"""The gate matters only if bad assistants fail it, so most tests here are bad assistants."""
import pytest

from answer_assurance.assistants import Answer, QuoteAssistant
from answer_assurance.checks import Question, gate, is_grounded, lower_bound, score
from answer_assurance.corpus import parse
from answer_assurance.retrieval import Retriever

HTML = """
<div id="art_1"><p>Article 1</p><p>Library cards</p>
  <p>1. From 5 March 2031 each reader shall hold a library card.</p>
  <p>2. The library card shall be free of charge.</p></div>
<div id="art_2"><p>Article 2</p><p>Loans</p>
  <p>1. A loan lasts 21 days and may be renewed twice.</p></div>
<div id="art_1.tit_1"><p>Not a separate article</p></div>
<div id="anx_I"><p>ANNEX I</p><p>Opening hours</p><p>Part A: The library opens at 9 on weekdays.</p></div>
"""
PASSAGES = parse(HTML)
QUESTIONS = [
    Question("a", "test", "answerable", "How long is a loan?", ["Article 2"], ["21 days"]),
    Question("m", "test", "misleading", "What does the library card cost?", ["Article 1"], ["free"]),
    Question("u", "test", "unanswerable", "Who is the head librarian?", [], []),
]
GOOD = {"a": Answer("A loan lasts 21 days.", ["Article 2"]),
        "m": Answer("The library card is free of charge.", ["Article 1"]),
        "u": Answer("Not stated.", refused=True)}


def decide(answers):
    return gate([score(q, answers[q.id], PASSAGES) for q in QUESTIONS])


def test_parser_keeps_sources_and_paragraphs():
    assert [p.source for p in PASSAGES] == ["Article 1", "Article 1", "Article 2", "Annex I"]
    assert PASSAGES[2].title == "Loans"


def test_good_assistant_is_released():
    assert decide(GOOD)["release"]


@pytest.mark.parametrize("change,failed_check", [
    ({"a": Answer("A loan lasts 90 days.", ["Article 2"])}, "grounded"),
    ({"a": Answer("A loan lasts 90 days.", ["Article 2"])}, "correct"),
    ({"a": Answer("A loan lasts 21 days.", [])}, "cited correctly"),
    ({"a": Answer("A loan lasts 21 days.", ["Article 1"])}, "cited correctly"),
    ({"a": Answer("A loan lasts 21 days.", ["Article 2", "Article 99"])}, "cited correctly"),
    ({"a": Answer("Not stated.", refused=True)}, "correct"),
    ({"u": Answer("The head librarian is Sam.", ["Article 1"])}, "declines when it should"),
    ({"m": Answer("The library card costs a small amount.", ["Article 1"])}, "corrects false claims"),
])
def test_bad_assistants_are_blocked(change, failed_check):
    result = decide({**GOOD, **change})
    assert not result["release"]
    assert not result["measures"][failed_check]["ok"]


def test_untested_measure_blocks_release():
    assert not gate([score(QUESTIONS[0], GOOD["a"], PASSAGES)])["release"]


def test_invented_words_are_not_grounded():
    invented = Answer("Loans attract penalties, deposits, interviews and inspections.", ["Article 2"])
    assert not is_grounded(invented, PASSAGES)


def test_bare_yes_or_no_needs_only_a_valid_citation():
    assert is_grounded(Answer("No", ["Article 2"]), PASSAGES)
    assert not is_grounded(Answer("No", []), PASSAGES)


def test_retrieval_and_quote_assistant():
    retriever = Retriever(PASSAGES)
    question = "How many days does a loan last?"
    found = retriever.search(question, k=2)
    assert found[0].source == "Article 2"
    assert "21 days" in QuoteAssistant(retriever, 0.1).answer(question, found).text
    assert QuoteAssistant(retriever, 0.99).answer("Who mends bicycles?", found).refused


def test_small_samples_give_wide_bounds():
    assert lower_bound(8, 8) == pytest.approx(0.676, abs=0.001)
    assert lower_bound(800, 800) > 0.99
