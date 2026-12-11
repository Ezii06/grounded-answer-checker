"""Clause-level rule checks. These rules compare text; they do not infer meaning."""

import re
from calendar import month_abbr, month_name
from dataclasses import dataclass
from datetime import date
from datetime import datetime

from .models import Evidence, EvidenceRelation, Verdict
from .retrieval import Proposition, content_token_sequence, content_tokens, retrieve_passages, tokenize

NEGATION_WORDS = {"not", "never", "no", "neither", "nor", "without", "cannot", "can't", "doesn't", "isn't", "won't"}
EXCEPTION_WORDS = {"except", "excluding", "unless"}
VALUE_RE = re.compile(
    r"(?P<iso>\b\d{4}-\d{2}-\d{2}\b)"
    r"|(?P<ambiguous>\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b)"
    r"|(?P<month>\b(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\s+\d{1,2}(?:st|nd|rd|th)?[,]?\s+\d{4}\b)"
    r"|(?P<value>\b\d+(?:,\d{3})*(?:\.\d+)?(?:\s*(?:%|percent(?:age)?|days?|hours?|hrs?|minutes?|mins?|weeks?|months?|years?))?(?![a-z]))",
    re.IGNORECASE,
)
MONTH_FORMATS = ("%B %d %Y", "%b %d %Y")
UNIT_ALIASES = {
    "day": "day", "days": "day", "hour": "hour", "hours": "hour", "hr": "hour", "hrs": "hour",
    "minute": "minute", "minutes": "minute", "min": "minute", "mins": "minute",
    "week": "week", "weeks": "week", "month": "month", "months": "month",
    "year": "year", "years": "year",
}


@dataclass(frozen=True)
class Value:
    kind: str
    normalized: str


def _values(text: str) -> tuple[list[Value], bool]:
    """Extract comparable values; return an ambiguity flag for slash dates."""
    values: list[Value] = []
    ambiguous_date = False
    for match in VALUE_RE.finditer(text):
        if match.group("ambiguous"):
            ambiguous_date = True
            continue
        if match.group("iso"):
            raw = match.group("iso")
            try:
                values.append(Value("date", date.fromisoformat(raw).isoformat()))
            except ValueError:
                ambiguous_date = True
            continue
        if match.group("month"):
            raw = re.sub(r"(\d)(st|nd|rd|th)\b", r"\1", match.group("month"), flags=re.IGNORECASE).replace(",", "")
            parsed = None
            for fmt in MONTH_FORMATS:
                try:
                    parsed = datetime.strptime(raw, fmt).date()
                    break
                except ValueError:
                    pass
            if parsed:
                values.append(Value("date", parsed.isoformat()))
            else:
                ambiguous_date = True
            continue

        raw = re.sub(r"\s+", " ", match.group("value")).strip().lower().replace(",", "")
        if not raw:
            continue
        if raw.endswith("%") or re.search(r"\s+percent(?:age)?$", raw):
            number = re.sub(r"(?:%|\s+percent(?:age)?)$", "", raw).strip()
            values.append(Value("percent", number))
            continue
        parts = raw.split()
        number = parts[0]
        unit = UNIT_ALIASES.get(parts[1], parts[1]) if len(parts) > 1 else ""
        values.append(Value(f"quantity:{unit}" if unit else "number", number))
    return values, ambiguous_date


def _negated(text: str) -> bool:
    return bool(set(tokenize(text)) & NEGATION_WORDS)


def _has_exception_marker(text: str) -> bool:
    tokens = tokenize(text)
    return bool(set(tokens) & EXCEPTION_WORDS) or any(
        tokens[index:index + 2] == ["other", "than"] for index in range(len(tokens) - 1)
    )


def _value_tokens(values: list[Value]) -> set[str]:
    tokens = set()
    for value in values:
        tokens.update(re.findall(r"[a-z]+|\d+(?:\.\d+)?", value.normalized))
        tokens.update(re.findall(r"[a-z]+", value.kind))
        if value.kind == "percent":
            tokens.add(f"{value.normalized}%")
        if value.kind == "date":
            parsed = date.fromisoformat(value.normalized)
            tokens.update({
                month_name[parsed.month].lower(), month_abbr[parsed.month].lower(),
                str(parsed.day), f"{parsed.day:02d}", str(parsed.year),
            })
        if value.kind.startswith("quantity:"):
            unit = value.kind.split(":", 1)[1]
            tokens.update({
                "day": {"day", "days"}, "hour": {"hour", "hours", "hr", "hrs"},
                "minute": {"minute", "minutes", "min", "mins"}, "week": {"week", "weeks"},
                "month": {"month", "months"}, "year": {"year", "years"},
            }.get(unit, {unit}))
    return tokens


def _context_overlap(claim: str, proposition: str, claim_values: list[Value], proposition_values: list[Value]) -> float:
    claim_context = content_tokens(claim) - _value_tokens(claim_values)
    proposition_context = content_tokens(proposition) - _value_tokens(proposition_values)
    if not claim_context:
        return 0.0
    return len(claim_context & proposition_context) / len(claim_context)


def _ordered_context(text: str, values: list[Value]) -> list[str]:
    value_tokens = _value_tokens(values)
    return [token for token in content_token_sequence(text) if token not in value_tokens]


def _source_evidence(proposition: Proposition, relation: EvidenceRelation) -> Evidence:
    # Return the original sentence, not a normalized or synthetic clause.
    return Evidence(proposition.source.text, relation, proposition.source.location)


def _compare_values(claim_values: list[Value], source_values: list[Value]) -> str:
    """Return match, conflict, or uncertain for aligned values in one clause."""
    if len(claim_values) != len(source_values):
        return "uncertain"
    outcomes = []
    for claim_value, source_value in zip(claim_values, source_values):
        if claim_value == source_value:
            outcomes.append("match")
        elif claim_value.kind == source_value.kind:
            outcomes.append("conflict")
        elif claim_value.kind.startswith("quantity:") and source_value.kind.startswith("quantity:"):
            outcomes.append("conflict")
        else:
            # A bare number versus a percent, date, or unit-bearing quantity is
            # underspecified; the checker cannot safely call it a contradiction.
            outcomes.append("uncertain")
    if "uncertain" in outcomes:
        return "uncertain"
    if "conflict" in outcomes:
        return "conflict"
    return "match"


def verify_claim(claim: str, propositions: list[Proposition]) -> tuple[Verdict, tuple[Evidence, ...], str]:
    candidates = retrieve_passages(claim, propositions)
    claim_values, claim_ambiguous_date = _values(claim)
    if not candidates:
        return Verdict.UNCERTAIN, (), "No relevant reference passage was found."

    # An ambiguous date is never silently interpreted, even if its digits match.
    if claim_ambiguous_date:
        best = candidates[0][0]
        return Verdict.UNCERTAIN, (_source_evidence(best, EvidenceRelation.CONTEXT),), \
            "The claim contains a date format that cannot be compared reliably."

    supporting: list[Evidence] = []
    contradicting: list[Evidence] = []
    contextual: list[Evidence] = []
    claim_tokens = content_tokens(claim)

    for proposition, _score in candidates:
        text = proposition.text
        proposition_tokens = content_tokens(text)
        proposition_values, ambiguous_date = _values(text)
        shared = claim_tokens & proposition_tokens
        lexical_coverage = len(shared) / max(1, len(claim_tokens))
        context_coverage = _context_overlap(claim, text, claim_values, proposition_values)

        # Retrieval overlap is not a verdict. Require substantial matching context
        # before values or polarity can be compared as a contradiction.
        if context_coverage < 0.6 and lexical_coverage < 0.8:
            continue
        source_context = _source_evidence(proposition, EvidenceRelation.CONTEXT)
        if ambiguous_date:
            contextual.append(source_context)
            continue

        # The checker cannot reliably resolve exception scope, so exception
        # language blocks a support or contradiction decision for this clause.
        if _has_exception_marker(text) or _has_exception_marker(claim):
            contextual.append(source_context)
            continue

        if _negated(claim) != _negated(text):
            contradicting.append(_source_evidence(proposition, EvidenceRelation.CONTRADICTS))
            continue

        if claim_values or proposition_values:
            value_result = _compare_values(claim_values, proposition_values)
            if value_result == "match":
                if context_coverage == 1.0 and _ordered_context(claim, claim_values) == _ordered_context(text, proposition_values):
                    supporting.append(_source_evidence(proposition, EvidenceRelation.SUPPORTS))
                else:
                    contextual.append(source_context)
            elif value_result == "conflict":
                # Same proposition context and same count of values, but a differing
                # normalized value/unit is a direct contradiction.
                contradicting.append(_source_evidence(proposition, EvidenceRelation.CONTRADICTS))
            else:
                # An extra or missing value in the clause cannot safely be aligned.
                contextual.append(source_context)
            continue

        if lexical_coverage == 1.0 and _ordered_context(claim, claim_values) == _ordered_context(text, proposition_values):
            supporting.append(_source_evidence(proposition, EvidenceRelation.SUPPORTS))
        else:
            contextual.append(source_context)

    # Deduplicate evidence by original source location and relation.
    def unique(items: list[Evidence]) -> list[Evidence]:
        seen = set()
        result = []
        for item in items:
            key = (item.location, item.relation)
            if key not in seen:
                seen.add(key)
                result.append(item)
        return result

    supporting = unique(supporting)
    contradicting = unique(contradicting)
    contextual = unique(contextual)
    evidence = tuple(supporting + contradicting + contextual)

    if supporting and contradicting:
        return Verdict.UNCERTAIN, evidence, "Relevant reference passages both support and contradict the claim."
    if supporting and contextual:
        return Verdict.UNCERTAIN, evidence, "A matching passage exists, but other relevant text leaves the claim ambiguous."
    if supporting:
        return Verdict.SUPPORTED, evidence, "A reference proposition matches the claim's wording and comparable values."
    if contradicting:
        return Verdict.NOT_SUPPORTED, evidence, "A relevant reference proposition directly conflicts with the claim."
    return Verdict.UNCERTAIN, evidence, "Relevant text was found, but it does not establish the claim reliably."
