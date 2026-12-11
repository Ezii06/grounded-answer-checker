"""Three small, self-written examples with expected outcomes."""

from grounded_checker import Verdict, check_answer

CASES = {
    "supported": {
        "reference": "Employees may work remotely up to 3 days per week.",
        "answer": "Employees may work remotely up to 3 days per week.",
        "expected": [Verdict.SUPPORTED],
    },
    "unsupported": {
        "reference": "Employees must submit receipts for every travel expense.",
        "answer": "Employees do not need to submit receipts for travel expenses.",
        "expected": [Verdict.NOT_SUPPORTED],
    },
    "mixed": {
        "reference": "Annual leave is 20 days per year. Employees must give 30 days notice before resignation.",
        "answer": "Annual leave is 20 days per year. Employees must give 14 days notice before resignation.",
        "expected": [Verdict.SUPPORTED, Verdict.NOT_SUPPORTED],
    },
}


def run_example(name: str):
    case = CASES[name]
    return check_answer(case["reference"], case["answer"])
