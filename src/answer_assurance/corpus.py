"""Download the regulation and split it into passages that can be cited."""
from __future__ import annotations

import re
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from bs4 import BeautifulSoup

# The EU Publications Office service for automated access, and the same text for a browser.
URL = "https://publications.europa.eu/resource/celex/32023R1542"
HEADERS = {"Accept": "application/xhtml+xml", "Accept-Language": "eng"}
WEB_PAGE = "https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32023R1542"
MAX_WORDS = 220


@dataclass(frozen=True)
class Passage:
    source: str  # "Article 77" or "Annex XIII"; this is what an answer cites
    title: str
    text: str


def download(path: Path) -> Path:
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(urllib.request.Request(URL, headers=HEADERS), timeout=90) as response:
            body = response.read()
        if b'id="art_77"' not in body:
            raise RuntimeError("The download did not contain the regulation. "
                               f"Open {WEB_PAGE} and save the page as {path}.")
        path.write_bytes(body)
    return path


def parse(html: str) -> list[Passage]:
    """One passage per numbered paragraph, with long paragraphs split further."""
    soup = BeautifulSoup(html, "html.parser")
    passages = []
    for node in soup.find_all(id=re.compile(r"^(art_\d+|anx_[IVX]+)$")):
        kind, number = node["id"].split("_")
        source = f"{'Article' if kind == 'art' else 'Annex'} {number}"
        lines = [re.sub(r"\s+", " ", s).strip() for s in node.stripped_strings]
        lines = [s for s in lines if s and s.casefold() != source.casefold()]
        title, body = (lines[0], lines[1:]) if lines else ("", [])
        paragraphs, current = [], []
        for line in body:
            if current and re.match(r"^(\d+\.\s|Part [A-Z]\b)", line):
                paragraphs.append(" ".join(current))
                current = []
            current.append(line)
        paragraphs.append(" ".join(current))
        for paragraph in paragraphs:
            words = paragraph.split()
            for start in range(0, len(words), MAX_WORDS):
                passages.append(Passage(source, title, " ".join(words[start:start + MAX_WORDS])))
    return passages


def load(path: Path) -> list[Passage]:
    return parse(download(path).read_text(encoding="utf-8"))
