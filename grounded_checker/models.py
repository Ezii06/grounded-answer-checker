"""Structured result types used by the checker."""

from dataclasses import dataclass
from enum import Enum


class Verdict(str, Enum):
    SUPPORTED = "SUPPORTED"
    NOT_SUPPORTED = "NOT_SUPPORTED"
    UNCERTAIN = "UNCERTAIN"


class EvidenceRelation(str, Enum):
    SUPPORTS = "SUPPORTS"
    CONTRADICTS = "CONTRADICTS"
    CONTEXT = "CONTEXT"


@dataclass(frozen=True)
class Evidence:
    passage: str
    relation: EvidenceRelation
    location: int | None


@dataclass(frozen=True)
class ClaimResult:
    claim: str
    verdict: Verdict
    evidence: tuple[Evidence, ...]
    explanation: str


@dataclass(frozen=True)
class CheckResult:
    results: tuple[ClaimResult, ...]
