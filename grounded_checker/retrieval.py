"""Passage segmentation and candidate evidence retrieval."""

import re
from dataclasses import dataclass

from .extraction import _split_independent_clauses


@dataclass(frozen=True)
class Passage:
    text: str
    location: int


@dataclass(frozen=True)
class Proposition:
    text: str
    source: Passage


_TOKEN_RE = re.compile(r"[a-z]+(?:'[a-z]+)?|\d+(?:\.\d+)?%?", re.IGNORECASE)
STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "has", "have",
    "in", "is", "it", "or", "that", "the", "this", "was", "were",
    "you", "your", "do", "does", "did", "not", "no", "need", "every",
    "except", "excluding", "unless", "other", "than",
}


def tokenize(text: str) -> list[str]:
    return [token.lower() for token in _TOKEN_RE.findall(text)]


def content_tokens(text: str) -> set[str]:
    return set(content_token_sequence(text))


def content_token_sequence(text: str) -> list[str]:
    """Keep content-token order for conservative relationship checks."""
    return [token for token in tokenize(text) if token not in STOP_WORDS]


def split_passages(reference_text: str) -> list[Passage]:
    chunks = [chunk.strip() for chunk in re.split(r"\n\s*\n+|(?<=[.!?])\s+", reference_text) if chunk.strip()]
    return [Passage(text=chunk, location=index + 1) for index, chunk in enumerate(chunks)]


def split_propositions(passages: list[Passage]) -> list[Proposition]:
    """Make clause-sized comparison units while retaining their source passage."""
    propositions = []
    for passage in passages:
        clauses = re.split(r"\s*;\s*", passage.text)
        for clause in clauses:
            for text in _split_independent_clauses(clause):
                propositions.append(Proposition(text=text, source=passage))
    return propositions


def retrieve_passages(claim: str, passages: list[Proposition]) -> list[tuple[Proposition, float]]:
    """Rank possible evidence; overlap is a retrieval signal, never a verdict."""
    claim_tokens = content_tokens(claim)
    if not claim_tokens:
        return []
    ranked = []
    for passage in passages:
        passage_tokens = content_tokens(passage.text)
        overlap = len(claim_tokens & passage_tokens) / len(claim_tokens)
        if overlap > 0:
            ranked.append((passage, overlap))
    return sorted(ranked, key=lambda item: item[1], reverse=True)
