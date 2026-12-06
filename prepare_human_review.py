
import csv
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

DATASET_FILE = BASE_DIR / "datasets" / "tickets.json"
AI_FILE = BASE_DIR / "results" / "calibration" / "ai_judgments_25.json"
SUPPLEMENTARY_FILE = (
    BASE_DIR / "results" / "calibration" / "supplementary_reviews.json"
)
EVALUATION_DIR = BASE_DIR / "results" / "evaluation"
OUTPUT_FILE = (
    BASE_DIR / "results" / "calibration" / "human_review_two_cases.csv"
)

TARGETS = {
    "TC015": "gemini",
    "TC024": "groq",
}


def read_json(path):
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def main():
    cases = read_json(DATASET_FILE)
    ai_results = read_json(AI_FILE)
    supplementary_results = read_json(SUPPLEMENTARY_FILE)

    ai_by_id = {x["test_case_id"]: x for x in ai_results}
    supplementary_by_id = {
        x["test_case_id"]: x for x in supplementary_results
    }

    rows = []

    for case_id, provider in TARGETS.items():
        case = next(x for x in cases if x["id"] == case_id)

        response_file = (
            EVALUATION_DIR / provider / f"{case_id}_run1.json"
        )
        response_data = read_json(response_file)

        original = ai_by_id[case_id]
        supplementary = supplementary_by_id[case_id]

        rows.append({
            "test_case_id": case_id,
            "category": case["type"],
            "scenario": case["scenario"],
            "original_context": case["context"],
            "expected_answer": json.dumps(
                case["expected"], ensure_ascii=False
            ),
            "actual_model_response": json.dumps(
                response_data["response"], ensure_ascii=False
            ),
            "original_judge": original["judge_provider"],
            "original_ai_score": original["ai_score"],
            "original_major_errors": json.dumps(
                original.get("major_errors", []),
                ensure_ascii=False
            ),
            "supplementary_judge": supplementary["supplementary_provider"],
            "supplementary_ai_score": supplementary["total_score"],
            "supplementary_critical_error": supplementary["critical_error"],
            "supplementary_issue_assessment": supplementary["issue_assessment"],
            "human_decision": "",
            "human_reason": "",
        })

    fields = list(rows[0].keys())

    with open(
        OUTPUT_FILE,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    print("=" * 60)
    print("HUMAN REVIEW SHEET CREATED")
    print("=" * 60)
    print("Cases:", len(rows))
    print("File:", OUTPUT_FILE)
    print("\nOpen this CSV in Excel and review the two cases.")


if __name__ == "__main__":
    main()
