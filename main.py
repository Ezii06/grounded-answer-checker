"""Run the mixed example: .venv\Scripts\python.exe main.py"""

from examples.cases import run_example


def main() -> None:
    result = run_example("mixed")
    for item in result.results:
        print(f"[{item.verdict.value}] {item.claim}")
        print(f"  Explanation: {item.explanation}")
        for evidence in item.evidence:
            print(f"  Evidence ({evidence.relation.value}, passage {evidence.location}): {evidence.passage}")


if __name__ == "__main__":
    main()
