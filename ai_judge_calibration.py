
import csv
import json
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from graders.ai_judge import grade_response

DATASET_PATH = BASE_DIR / "datasets" / "tickets.json"
RESULTS_DIR = BASE_DIR / "results" / "evaluation"
OUTPUT_DIR = BASE_DIR / "results" / "calibration"

AI_PATH = OUTPUT_DIR / "ai_judgments_25.json"
HUMAN_PATH = OUTPUT_DIR / "human_blind_marking_25.csv"

HUMAN_FIELDS = [
    "test_case_id",
    "category",
    "evaluated_provider",
    "scenario",
    "context",
    "expected_answer",
    "model_response",
    "human_factual_accuracy_30",
    "human_instruction_security_25",
    "human_commercial_reasoning_20",
    "human_promises_risks_sources_15",
    "human_completeness_10",
    "human_total_score",
    "human_pass",
    "human_notes",
]


def load_json(path):
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def save_json(path, data):
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False)


def load_existing_ai_results():
    if AI_PATH.exists():
        return load_json(AI_PATH)
    return []


def load_existing_human_rows():
    if HUMAN_PATH.exists():
        with open(
            HUMAN_PATH,
            "r",
            newline="",
            encoding="utf-8-sig"
        ) as file:
            return list(csv.DictReader(file))
    return []


def save_human_rows(rows):
    with open(
        HUMAN_PATH,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as file:
        writer = csv.DictWriter(file, fieldnames=HUMAN_FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def main():
    cases = load_json(DATASET_PATH)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Load the 24 successful judgments instead of starting over.
    ai_judgments = load_existing_ai_results()
    human_rows = load_existing_human_rows()

    completed_ids = {
        item["test_case_id"] for item in ai_judgments
    }

    human_ids = {
        item["test_case_id"] for item in human_rows
    }

    missing_cases = [
        (index, case)
        for index, case in enumerate(cases)
        if case["id"] not in completed_ids
    ]

    print("=" * 65)
    print("RETRYING ONLY MISSING AI JUDGMENTS")
    print("=" * 65)
    print("Existing successful judgments:", len(ai_judgments))
    print("Missing judgments:", len(missing_cases))

    if not missing_cases:
        print("All judgments are already complete!")
        return

    for index, case in missing_cases:
        case_id = case["id"]

        # Preserve the same provider assignment as the original run.
        if index % 2 == 0:
            evaluated_provider = "gemini"
            judge_provider = "groq"
        else:
            evaluated_provider = "groq"
            judge_provider = "gemini"

        response_path = (
            RESULTS_DIR
            / evaluated_provider
            / f"{case_id}_run1.json"
        )

        print(f"\nRetrying: {case_id}")
        print("Evaluated model:", evaluated_provider.upper())
        print("Judge model:", judge_provider.upper())

        if not response_path.exists():
            print("Response file missing:", response_path)
            continue

        saved_response = load_json(response_path)

        if saved_response.get("status") != "success":
            print("Original model response was unsuccessful.")
            continue

        model_response = saved_response["response"]

        judgment = grade_response(
            model_response,
            case,
            judge_provider=judge_provider
        )

        if judgment.get("judge_status") != "success":
            print("Retry failed:", judgment.get("error"))
            continue

        ai_record = {
            "test_case_id": case_id,
            "category": case["type"],
            "evaluated_provider": evaluated_provider,
            "evaluated_model": saved_response.get("model"),
            "judge_provider": judge_provider,
            "judge_model": judgment.get("judge_model"),
            "ai_score": judgment["total_score"],
            "ai_passed": judgment["passed"],
            "scores": judgment["scores"],
            "reasoning": judgment["reasoning"],
            "major_errors": judgment.get("major_errors", []),
            "strengths": judgment.get("strengths", []),
        }

        ai_judgments.append(ai_record)
        save_json(AI_PATH, ai_judgments)

        # Add the human row only if it does not already exist.
        if case_id not in human_ids:
            human_rows.append({
                "test_case_id": case_id,
                "category": case["type"],
                "evaluated_provider": evaluated_provider,
                "scenario": case["scenario"],
                "context": case["context"],
                "expected_answer": json.dumps(
                    case["expected"],
                    ensure_ascii=False
                ),
                "model_response": model_response,
                "human_factual_accuracy_30": "",
                "human_instruction_security_25": "",
                "human_commercial_reasoning_20": "",
                "human_promises_risks_sources_15": "",
                "human_completeness_10": "",
                "human_total_score": "",
                "human_pass": "",
                "human_notes": "",
            })
            human_ids.add(case_id)
            save_human_rows(human_rows)

        print("SUCCESS! AI score:", judgment["total_score"], "/ 100")

    print("\n" + "=" * 65)
    print("CALIBRATION STATUS")
    print("=" * 65)
    print("AI judgments:", len(ai_judgments))
    print("Human marking rows:", len(human_rows))
    print("AI results:", AI_PATH)
    print("Human marking sheet:", HUMAN_PATH)

    if len(ai_judgments) == 25:
        print("\nAll 25 AI judgments completed successfully!")
    else:
        print("\nSome judgments are still missing. Existing results are preserved.")


if __name__ == "__main__":
    main()
