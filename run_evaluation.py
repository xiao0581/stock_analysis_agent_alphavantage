from __future__ import annotations

import json
from pathlib import Path

from src.agent import StockAnalysisAgent


def main():
    test_file = Path("evaluation/test_cases.json")
    test_cases = json.loads(test_file.read_text(encoding="utf-8"))

    agent = StockAnalysisAgent()

    print("Running evaluation test cases...\n")

    results = []

    for test_case in test_cases:
        print(f"Test case {test_case['id']}: {test_case['input']}")

        try:
            output = agent.run(test_case["input"])
            status = "completed"
        except Exception as ex:
            output = str(ex)
            status = "failed"

        result = {
            "id": test_case["id"],
            "input": test_case["input"],
            "expected_behavior": test_case["expected_behavior"],
            "status": status,
            "output": output,
        }

        results.append(result)
        print(output)
        print("-" * 80)

    output_file = Path("evaluation/evaluation_results.json")
    output_file.write_text(json.dumps(results, indent=2), encoding="utf-8")

    print(f"\nEvaluation finished. Results saved to {output_file}")


if __name__ == "__main__":
    main()
