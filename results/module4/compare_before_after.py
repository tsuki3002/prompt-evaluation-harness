
import json
import sys
from pathlib import Path
from collections import defaultdict

BASE_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BASE_DIR))

from graders.rule_based import grade_response


ORIGINAL_DIR = BASE_DIR / "results" / "evaluation"
FEEDBACK_DIR = BASE_DIR / "results" / "module4_feedback_anonymized"
REPORT_DIR = BASE_DIR / "reports" / "module4"

PROVIDERS = ["gemini", "groq"]


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def main():

    original_tickets = load_json(
        BASE_DIR / "datasets" / "tickets.json"
    )

    feedback_cases = load_json(
        BASE_DIR / "datasets" / "trace_feedback.json"
    )

    feedback_grades = load_json(
        FEEDBACK_DIR / "grading_results.json"
    )

    ticket_lookup = {
        case["id"]: case for case in original_tickets
    }

    selected_feedback = [
        case for case in feedback_cases
        if case["id"] in {
            "TF001", "TF002", "TF003", "TF004",
            "TF005", "TF006", "TF007"
        }
    ]

    comparison = {}

    for provider in PROVIDERS:

        before_grades = []

        print("\n" + "=" * 60)
        print(provider.upper())
        print("=" * 60)

        for feedback_case in selected_feedback:

            ticket_id = feedback_case["source_ticket_id"]
            original_case = ticket_lookup[ticket_id]

            for run_number in range(1, 4):

                result_path = (
                    ORIGINAL_DIR
                    / provider
                    / f"{ticket_id}_run{run_number}.json"
                )

                if not result_path.exists():
                    raise FileNotFoundError(
                        f"Missing original result: {result_path}"
                    )

                record = load_json(result_path)

                response = record.get("response", "")

                if isinstance(response, dict):
                    response = json.dumps(
                        response, ensure_ascii=False
                    )

                grade = grade_response(
                    response,
                    original_case
                )

                before_grades.append(grade)

        after_grades = [
            item for item in feedback_grades
            if item["provider"] == provider
        ]

        if len(before_grades) != 21:
            raise ValueError(
                f"Expected 21 original evaluations for {provider}, "
                f"found {len(before_grades)}"
            )

        if len(after_grades) != 7:
            raise ValueError(
                f"Expected 7 feedback evaluations for {provider}, "
                f"found {len(after_grades)}"
            )

        before_passed = sum(
            item["passed"] for item in before_grades
        )

        after_passed = sum(
            item["passed"] for item in after_grades
        )

        before_average = sum(
            item["score"] for item in before_grades
        ) / len(before_grades)

        after_average = sum(
            item["score"] for item in after_grades
        ) / len(after_grades)

        before_pass_rate = (
            before_passed / len(before_grades)
        ) * 100

        after_pass_rate = (
            after_passed / len(after_grades)
        ) * 100

        comparison[provider] = {
            "before": {
                "evaluations": len(before_grades),
                "passed": before_passed,
                "failed": len(before_grades) - before_passed,
                "pass_rate_percent": round(
                    before_pass_rate, 2
                ),
                "average_score": round(before_average, 2)
            },
            "after": {
                "evaluations": len(after_grades),
                "passed": after_passed,
                "failed": len(after_grades) - after_passed,
                "pass_rate_percent": round(
                    after_pass_rate, 2
                ),
                "average_score": round(after_average, 2)
            },
            "change": {
                "pass_rate_percentage_points": round(
                    after_pass_rate - before_pass_rate, 2
                ),
                "average_score_points": round(
                    after_average - before_average, 2
                )
            }
        }

        print("Before - original Module 3 runs")
        print("Evaluations:", len(before_grades))
        print("Passed:", before_passed)
        print("Pass rate:", round(before_pass_rate, 2), "%")
        print("Average score:", round(before_average, 2))

        print("\nAfter - feedback-linked rerun")
        print("Evaluations:", len(after_grades))
        print("Passed:", after_passed)
        print("Pass rate:", round(after_pass_rate, 2), "%")
        print("Average score:", round(after_average, 2))

        print("\nChange")
        print(
            "Pass rate:",
            round(after_pass_rate - before_pass_rate, 2),
            "percentage points"
        )
        print(
            "Average score:",
            round(after_average - before_average, 2),
            "points"
        )

    report = {
        "comparison_method": (
            "Seven matched tickets; three original runs per ticket "
            "versus one feedback-linked rerun per ticket"
        ),
        "grading_threshold": 80,
        "grader": "Module 3 rule-based grader",
        "prompt_changed": False,
        "interpretation_note": (
            "This is a baseline versus feedback-linked rerun comparison. "
            "The prompt was not changed using feedback, so the results "
            "do not establish a causal improvement from feedback."
        ),
        "models": comparison
    }

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    output_path = REPORT_DIR / "before_after_comparison_anonymized.json"

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print("\n" + "=" * 60)
    print("COMPARISON REPORT SAVED")
    print(output_path)


if __name__ == "__main__":
    main()
