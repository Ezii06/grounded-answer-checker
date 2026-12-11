"""Conservative sentence and independent-clause claim extraction."""

import re

_SUBJECT = r"(?:[A-Z][A-Za-z'-]*|I|we|they|he|she|it|you|employees?|applicants?|users?|customers?|the\s+(?:employee|applicant|user|customer|company|policy|plan|program|team)|all\s+employees)"
_PREDICATE = r"(?:is|are|was|were|has|have|had|may|might|must|can|could|will|would|shall|should|does|do|did)"
_INDEPENDENT_JOIN = re.compile(rf"(?:\s+(?:and|but)\s+|,\s+)(?={_SUBJECT}\s+{_PREDICATE}\b)", re.IGNORECASE)
_FINITE_LEFT = re.compile(rf"\b{_PREDICATE}\b", re.IGNORECASE)


def _split_independent_clauses(sentence: str) -> list[str]:
    """Split only when both sides resemble complete clauses with a subject and verb."""
    parts: list[str] = []
    start = 0
    for match in _INDEPENDENT_JOIN.finditer(sentence):
        left = sentence[start:match.start()].strip()
        # Requiring a finite auxiliary on the left avoids splitting phrases such
        # as "terms and conditions" or "Alice and Bob are eligible".
        if left and _FINITE_LEFT.search(left):
            parts.append(left)
            start = match.end()
    parts.append(sentence[start:].strip())
    return [part for part in parts if part]


def extract_claims(answer_text: str) -> list[str]:
    """Return sentence/clear independent-clause text without rewriting claims."""
    sentences = [part.strip() for part in re.split(r"(?<=[.!?])\s+|\n+|\s*;\s*", answer_text) if part.strip()]
    return [clause for sentence in sentences for clause in _split_independent_clauses(sentence)]
