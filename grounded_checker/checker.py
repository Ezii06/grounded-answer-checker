"""Public entry point for checking an answer against reference text."""

from .extraction import extract_claims
from .models import CheckResult, ClaimResult
from .retrieval import split_passages, split_propositions
from .verification import verify_claim


def check_answer(reference_text: str, answer_text: str) -> CheckResult:
    """Extract and independently evaluate candidate claims in an answer."""
    if not isinstance(reference_text, str):
        raise TypeError(f"reference_text must be str, got {type(reference_text).__name__}")
    if not isinstance(answer_text, str):
        raise TypeError(f"answer_text must be str, got {type(answer_text).__name__}")

    propositions = split_propositions(split_passages(reference_text))
    results = []
    for claim in extract_claims(answer_text):
        verdict, evidence, explanation = verify_claim(claim, propositions)
        results.append(ClaimResult(claim, verdict, evidence, explanation))
    return CheckResult(tuple(results))
