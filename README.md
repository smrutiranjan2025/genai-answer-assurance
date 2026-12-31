# GenAI answer assurance

**Can we trust this AI assistant enough to release it?**

An assistant that answers questions about regulations can sound right and be wrong. This project
tests one against 32 questions about the EU Battery Regulation and ends with a decision: release, or
do not release.

## The answer

**Neither assistant tested is ready.** The gate blocked a simple quoting tool and a local AI model
(Qwen 2.5 Coder, 14B).

| Check | Needed | Quoting tool | Local AI model |
|---|---|---|---|
| The right source was found | 90% | 23 of 24 | 23 of 24 |
| The answer is correct | 90% | 11 of 18 ✗ | 15 of 18 ✗ |
| The answer is supported by its source | 95% | 22 of 22 | 15 of 19 ✗ |
| The citation is correct | 90% | 20 of 24 ✗ | 16 of 24 ✗ |
| It declines when there is no answer | 95% | 6 of 8 ✗ | 8 of 8 |
| It corrects false claims in the question | 90% | 4 of 6 ✗ | 2 of 6 ✗ |
| **Decision** | | **Do not release** | **Do not release** |

What a pass mark alone would hide:

- **A dangerous error.** The AI model gave the cadmium labelling limit as 0.02%. The regulation says
  0.002%. It cited the correct article, so the answer looked reliable.
- **Weak resistance to false claims.** Told that the 2027 lithium recovery target is 90%, the model
  accepted it. The real figure is 50%.
- **A strength worth keeping.** It declined all 8 questions the regulation does not answer.

Full reports: [quoting tool](results/quote-baseline.md) ·
[local AI model](results/ollama-qwen2.5-coder-14b.md) · [one-page decision memo](docs/decision-memo.md)

## How it works

```mermaid
flowchart LR
    Q[Question] --> R[Find passages in<br/>the regulation]
    R --> A[Assistant answers<br/>and cites]
    A --> C[Six rule-based checks]
    C --> G{All six<br/>meet the minimum?}
    G -->|Yes| Y[Release]
    G -->|No| N[Do not release]
```

- **Three kinds of question:** 18 with an answer, 6 built on a false or leading claim, and 8 that the
  regulation cannot answer.
- **Fixed rules, not an AI judge.** Each check gives the same result every time and can be explained
  to an auditor. The minimums are in [`checks.py`](src/answer_assurance/checks.py).
- **Verified answer key.** A script confirms that every expected fact appears in the article named
  for it.
- **The gate is tested too.** The [tests](tests/test_gate.py) feed it wrong, uncited, miscited and
  invented answers, and it must block each one.

## Run it

Needs Python 3.11 or newer. The first run downloads the regulation from the EU Publications
Office.

```bash
git clone https://github.com/smrutiranjan2025/genai-answer-assurance.git
cd genai-answer-assurance
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python scripts/evaluate.py           # quoting tool: no AI model or key needed
python scripts/check_questions.py    # verify the answer key
pytest
```

To test an AI model:

```bash
# A local model, through Ollama
python scripts/evaluate.py --assistant ollama --model qwen2.5-coder:14b

# Claude: a paid API, one request per question
pip install -e '.[claude]'
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
python scripts/evaluate.py --assistant claude
```

The Claude option has not been run yet, so no result is reported for it.

## Limits

- **32 questions are enough to block an assistant, not to approve one.** Even a perfect 8 of 8 could
  hide a true rate as low as 68%. Each report shows this lower figure.
- The rules check numbers and wording. They can miss a sentence that uses the right words with the
  wrong meaning, so a person should read the failures and a sample of the passes.
- One scoring rule was corrected after the first run, because it marked a correct "No" as wrong. It
  changed one question and neither decision.
- The local model is built for code, not legal text. The result describes this setup, not AI models
  in general.
- The text is the 2023 regulation as first published. Later amendments are not included. This is
  not legal advice.

## Next

Grow the test set to at least 60 questions of each kind, then compare models with better search.

## Source and licence

[Regulation (EU) 2023/1542](https://eur-lex.europa.eu/eli/reg/2023/1542/oj), © European Union,
from the EU Publications Office. It is downloaded, not stored here; the result files quote short extracts. Code:
[MIT](LICENSE).
