"""Local, conservative checks of answer claims against reference text."""

from .checker import check_answer
from .models import CheckResult, ClaimResult, Evidence, EvidenceRelation, Verdict

__all__ = [
    "CheckResult",
    "ClaimResult",
    "Evidence",
    "EvidenceRelation",
    "Verdict",
    "check_answer",
]
