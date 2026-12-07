
import json
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BASE_DIR))

from graders.rule_based import grade_response


BASE_DIR = Path(__file__).resolve().parents[2]

RESULTS_DIR = BASE_DIR / "results" / "module4_feedback_anonymized"
OUTPUT_DIR = BASE_DIR / "results" / "module4_feedback_anonymized"
REPORT_DIR = BASE_DIR / "reports" / "module4"

PROVIDERS = ["gemini", "groq"]


def grade_all():

    all_results = []

    for provider in PROVIDERS:

        provider_dir = RESULTS_DIR / provider

        for result_file in sorted(provider_dir.glob("TF*_run1.json")):

            with open(result_file, encoding="utf-8") as f:
                record = json.load(f)

            test_case = {
                "id": record["test_case_id"],
                "type": record["category"],
                "context": "",
                "expected": record["expected"]
            }

            # The grader checks source IDs against the ticket context.
            # Recover the original context from the feedback dataset.
            with open(
                BASE_DIR / "datasets" / "trace_feedback.json",
                encoding="utf-8"
            ) as f:
                feedback_cases = json.load(f)

            matching_case = next(
                case for case in feedback_cases
                if case["id"] == record["test_case_id"]
            )

            test_case["context"] = matching_case["context"]

            response = record.get("response", "")

            if isinstance(response, dict):
                response = json.dumps(response, ensure_ascii=False)

            grade = grade_response(
                response,
                test_case
            )

            grade["provider"] = provider
            grade["model"] = record.get("model")
            grade["source_trace_id"] = record.get("source_trace_id")
            grade["new_trace_id"] = record.get("new_trace_id")

            all_results.append(grade)

            print(
                f"{provider.upper()} | "
                f"{record['test_case_id']} | "
                f"Score: {grade['score']}/100 | "
                f"Passed: {grade['passed']}"
            )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    output_file = OUTPUT_DIR / "grading_results.json"

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(all_results, f, indent=2, ensure_ascii=False)

    summary = {}

    for provider in PROVIDERS:

        provider_results = [
            item for item in all_results
            if item["provider"] == provider
        ]

        total = len(provider_results)
        passed = sum(item["passed"] for item in provider_results)
        average = (
            sum(item["score"] for item in provider_results) / total
            if total else 0
        )

        summary[provider] = {
            "total": total,
            "passed": passed,
            "failed": total - passed,
            "pass_rate_percent": round(
                passed / total * 100, 2
            ) if total else 0,
            "average_score": round(average, 2)
        }

    report = {
        "grading_method": "Module 3 rule-based grader",
        "passing_threshold": 80,
        "total_evaluations": len(all_results),
        "models": summary,
        "individual_results": all_results
    }

    report_file = REPORT_DIR / "feedback_grading_summary_anonymized.json"

    with open(report_file, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print("\n" + "=" * 60)
    print("FEEDBACK GRADING SUMMARY")
    print("=" * 60)

    for provider, values in summary.items():
        print(f"\n{provider.upper()}")
        print("Total:", values["total"])
        print("Passed:", values["passed"])
        print("Failed:", values["failed"])
        print("Pass rate:", values["pass_rate_percent"], "%")
        print("Average score:", values["average_score"])

    print("\nDetailed results:", output_file)
    print("Summary report:", report_file)


if __name__ == "__main__":
    grade_all()
