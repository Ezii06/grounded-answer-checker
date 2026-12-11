import pytest

from examples.cases import CASES
from grounded_checker import check_answer


@pytest.mark.parametrize("case", CASES.values())
def test_example_cases(case):
    result = check_answer(case["reference"], case["answer"])
    assert [item.verdict for item in result.results] == case["expected"]
    assert all(item.evidence and item.explanation for item in result.results)
