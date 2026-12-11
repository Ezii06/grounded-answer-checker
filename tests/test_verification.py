from grounded_checker import EvidenceRelation, Verdict, check_answer


def test_missing_evidence_is_uncertain():
    result = check_answer("The office opens at 9 AM.", "The cafeteria serves lunch at noon.")
    assert result.results[0].verdict is Verdict.UNCERTAIN


def test_number_mismatch_is_not_supported():
    result = check_answer("The notice period is 30 days.", "The notice period is 90 days.")
    assert result.results[0].verdict is Verdict.NOT_SUPPORTED


def test_negation_mismatch_is_not_supported():
    result = check_answer("Employees may bring guests.", "Employees may not bring guests.")
    assert result.results[0].verdict is Verdict.NOT_SUPPORTED


def test_partial_overlap_does_not_prove_support():
    result = check_answer("Employees can request leave through the portal.", "Employees can request an advance through the portal.")
    assert result.results[0].verdict is Verdict.UNCERTAIN


def test_conflicting_reference_passages_are_uncertain():
    result = check_answer("The allowance is 20 days. The allowance is 30 days.", "The allowance is 20 days.")
    assert result.results[0].verdict is Verdict.UNCERTAIN


def test_every_claim_has_evidence_and_explanation():
    result = check_answer("A policy allows 5 days.", "A policy allows 5 days. The cafeteria serves lunch at noon.")
    assert len(result.results) == 2
    assert result.results[0].evidence
    assert result.results[0].evidence[0].passage == "A policy allows 5 days."
    assert result.results[1].evidence == ()
    assert all(item.explanation for item in result.results)


def test_exact_claim_is_supported():
    result = check_answer("Employees may work remotely up to 3 days per week.", "Employees may work remotely up to 3 days per week.")
    assert result.results[0].verdict is Verdict.SUPPORTED


def test_paraphrase_remains_uncertain():
    result = check_answer("Employees may work remotely up to 3 days per week.", "Staff can telecommute three days weekly.")
    assert result.results[0].verdict is Verdict.UNCERTAIN


def test_missing_claim_has_no_synthetic_evidence():
    result = check_answer("The office opens at 9 AM.", "The cafeteria serves lunch at noon.")
    assert result.results[0].verdict is Verdict.UNCERTAIN
    assert result.results[0].evidence == ()


def test_extra_unrelated_number_in_same_paragraph_does_not_refute():
    reference = "Annual leave is 30 days. The notice period is 5 days."
    result = check_answer(reference, "Annual leave is 30 days.")
    assert result.results[0].verdict is Verdict.SUPPORTED
    assert result.results[0].evidence[0].passage == "Annual leave is 30 days."


def test_different_units_are_not_equivalent():
    result = check_answer("The notice period is 30 days.", "The notice period is 30 hours.")
    assert result.results[0].verdict is Verdict.NOT_SUPPORTED


def test_bare_number_vs_unit_quantity_is_uncertain():
    result = check_answer("The notice period is 30 days.", "The notice period is 30.")
    assert result.results[0].verdict is Verdict.UNCERTAIN


def test_equivalent_percent_formats_are_supported():
    result = check_answer("The reimbursement rate is 50%.", "The reimbursement rate is 50 percent.")
    assert result.results[0].verdict is Verdict.SUPPORTED


def test_conflicting_reference_statements_are_uncertain_and_cited():
    reference = "The allowance is 20 days. The allowance is 30 days."
    result = check_answer(reference, "The allowance is 20 days.")
    item = result.results[0]
    assert item.verdict is Verdict.UNCERTAIN
    assert {e.relation for e in item.evidence} == {EvidenceRelation.SUPPORTS, EvidenceRelation.CONTRADICTS}
    assert all(e.passage in reference for e in item.evidence)


def test_independent_claims_joined_by_and_are_split_and_preserved():
    result = check_answer(
        "Alice is eligible. Bob is eligible.",
        "Alice is eligible and Bob is not eligible.",
    )
    assert [item.claim for item in result.results] == ["Alice is eligible", "Bob is not eligible."]
    assert [item.verdict for item in result.results] == [Verdict.SUPPORTED, Verdict.NOT_SUPPORTED]


def test_negation_in_another_clause_does_not_change_claim_polarity():
    result = check_answer("Alice is eligible but Bob is not eligible.", "Alice is eligible.")
    assert result.results[0].verdict is Verdict.SUPPORTED
    assert all(e.relation is EvidenceRelation.SUPPORTS for e in result.results[0].evidence)


def test_ambiguous_slash_date_is_uncertain():
    result = check_answer("Applications close on 05/06/2026.", "Applications close on 05/06/2026.")
    assert result.results[0].verdict is Verdict.UNCERTAIN


def test_iso_and_month_name_date_formats_normalize_to_same_date():
    result = check_answer("Applications close on 2026-05-01.", "Applications close on May 1, 2026.")
    assert result.results[0].verdict is Verdict.SUPPORTED


def test_different_iso_dates_are_a_contradiction():
    result = check_answer("Applications close on 2026-05-01.", "Applications close on 2026-06-01.")
    assert result.results[0].verdict is Verdict.NOT_SUPPORTED
