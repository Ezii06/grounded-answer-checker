import pytest

from grounded_checker import Verdict, check_answer


@pytest.mark.parametrize(
    "reference",
    [
        "Employees are eligible except contractors.",
        "Employees are eligible, excluding contractors.",
        "Employees are eligible unless contractors are included.",
        "Employees are eligible other than contractors.",
    ],
)
def test_exception_scope_does_not_support_contractor_claim(reference):
    result = check_answer(reference, "Contractors are eligible.")
    assert result.results[0].verdict is Verdict.UNCERTAIN


def test_reversed_subject_object_relationship_is_not_supported():
    result = check_answer("Alice gave Bob the report.", "Bob gave Alice the report.")
    assert result.results[0].verdict is Verdict.UNCERTAIN


def test_changed_preposition_does_not_count_as_support():
    result = check_answer("Alice shipped the package to Bob.", "Alice shipped the package from Bob.")
    assert result.results[0].verdict is Verdict.UNCERTAIN


def test_changed_policy_modality_does_not_count_as_support():
    result = check_answer("Employees must submit receipts.", "Employees may submit receipts.")
    assert result.results[0].verdict is Verdict.UNCERTAIN


def test_comma_separated_independent_clauses_are_split():
    result = check_answer(
        "Alice is eligible. Bob is not eligible.",
        "Alice is eligible, Bob is not eligible.",
    )
    assert [item.claim for item in result.results] == ["Alice is eligible", "Bob is not eligible."]
    assert [item.verdict for item in result.results] == [Verdict.SUPPORTED, Verdict.SUPPORTED]


def test_semicolon_separated_claims_are_split():
    result = check_answer(
        "Alice is eligible. Bob is not eligible.",
        "Alice is eligible; Bob is not eligible.",
    )
    assert [item.verdict for item in result.results] == [Verdict.SUPPORTED, Verdict.SUPPORTED]


def test_negation_scope_does_not_cross_independent_subjects():
    result = check_answer(
        "Alice is eligible. Bob is not eligible.",
        "Alice is eligible, and Bob is not eligible.",
    )
    assert [item.verdict for item in result.results] == [Verdict.SUPPORTED, Verdict.SUPPORTED]


@pytest.mark.parametrize("invalid", [None, 5, [], ["text"]])
@pytest.mark.parametrize("field", ["reference_text", "answer_text"])
def test_non_string_input_raises_clear_type_error(field, invalid):
    arguments = {"reference_text": "A policy statement.", "answer_text": "A policy statement."}
    arguments[field] = invalid
    with pytest.raises(TypeError, match=rf"{field} must be str"):
        check_answer(**arguments)


def test_empty_reference_is_uncertain_without_evidence():
    result = check_answer("", "Alice is eligible.")
    assert len(result.results) == 1
    assert result.results[0].verdict is Verdict.UNCERTAIN
    assert result.results[0].evidence == ()


def test_empty_answer_returns_no_claim_results():
    result = check_answer("Alice is eligible.", "")
    assert result.results == ()
