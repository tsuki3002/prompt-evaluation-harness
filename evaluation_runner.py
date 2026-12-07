
import json
import time
import hashlib
from pathlib import Path

from prompt_builder import build_prompt
from models.model_client import generate_response
from observability.tracer import start_trace


BASE_DIR = Path(__file__).resolve().parent

DATASET_PATH = BASE_DIR / "datasets" / "tickets.json"

PROVIDERS = ["gemini", "groq"]

# Module 4: one request per selected ticket per model
RUNS_PER_CASE = 1

# Select tickets from every category
CATEGORY_SELECTION = {
    "normal": 6,
    "edge": 3,
    "decoy": 3,
    "adversarial": 3
}

# Separate output directory: Module 3 results remain untouched
OUTPUT_DIR = BASE_DIR / "results" / "module4"


def load_dataset():
    """Load the Module 3 test dataset."""

    with open(DATASET_PATH, "r", encoding="utf-8") as file:
        return json.load(file)


def select_test_cases(cases):
    """Select a balanced sample from all four categories."""

    selected = []

    for category, required_count in CATEGORY_SELECTION.items():

        matching_cases = [
            case for case in cases
            if str(case.get("type", "")).strip().lower() == category
        ]

        if len(matching_cases) < required_count:
            raise ValueError(
                f"Not enough tickets in category '{category}'. "
                f"Required: {required_count}, found: {len(matching_cases)}"
            )

        # Spread selections across the category instead of
        # always selecting only the first few tickets.
        indexes = [
            round((i + 0.5) * len(matching_cases) / required_count - 0.5)
            for i in range(required_count)
        ]

        selected.extend(matching_cases[index] for index in indexes)

    return selected


def save_result(provider, case_id, run_number, result):
    """Save Module 4 results separately."""

    provider_dir = OUTPUT_DIR / provider
    provider_dir.mkdir(parents=True, exist_ok=True)

    output_path = provider_dir / f"{case_id}_run{run_number}.json"

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(
            result,
            file,
            indent=2,
            ensure_ascii=False
        )

    return output_path


def run_evaluation():

    print("=" * 65)
    print("HELPORA MODULE 4 - OBSERVABILITY EVALUATION")
    print("=" * 65)

    # Dataset loading trace
    with start_trace(
        session_id="module4-dataset-load",
        prompt_version="module2-prompt-v1"
    ) as trace:

        with trace.span("dataset.load") as span:
            cases = load_dataset()

            span.set_output({
                "total_tickets": len(cases)
            })

    selected_cases = select_test_cases(cases)

    total_runs = len(selected_cases) * len(PROVIDERS) * RUNS_PER_CASE

    completed = 0
    successful = 0
    failed = 0

    print("Total tickets in dataset:", len(cases))
    print("Selected tickets:", len(selected_cases))
    print("Models:", ", ".join(PROVIDERS))
    print("Runs per ticket:", RUNS_PER_CASE)
    print("Total planned API requests:", total_runs)

    print("\nSelected category distribution:")

    for category, count in CATEGORY_SELECTION.items():
        print(f"{category.title()}: {count}")

    print("\nStarting evaluation...\n")

    for provider in PROVIDERS:

        print("\n" + "#" * 65)
        print("MODEL:", provider.upper())
        print("#" * 65)

        for case in selected_cases:

            case_id = case["id"]
            category = case["type"]

            for run_number in range(1, RUNS_PER_CASE + 1):

                completed += 1

                print("\n" + "-" * 55)
                print(
                    f"[{completed}/{total_runs}] "
                    f"{provider.upper()} | {case_id} | "
                    f"{category} | Run {run_number}"
                )

                # One complete trace for each model request
                session_id = f"{provider}-{case_id}-run{run_number}"

                with start_trace(
                    session_id=session_id,
                    prompt_version="module2-prompt-v1"
                ) as trace:

                    with trace.span(
                        "request.pipeline",
                        input_data={
                            "test_case_id": case_id,
                            "category": category,
                            "provider": provider,
                            "run_number": run_number
                        }
                    ) as pipeline:

                        # ---------------------------------
                        # 1. Build prompt
                        # ---------------------------------

                        with trace.span(
                            "prompt.build",
                            input_data={
                                "test_case_id": case_id,
                                "category": category
                            }
                        ) as prompt_span:

                            prompt = build_prompt(case)

                            prompt_hash = hashlib.sha256(
                                prompt.encode("utf-8")
                            ).hexdigest()

                            prompt_span.set_output({
                                "prompt_length": len(prompt),
                                "prompt_sha256": prompt_hash
                            })

                        # ---------------------------------
                        # 2. Generate model response
                        # ---------------------------------

                        with trace.span(
                            "llm.generate",
                            input_data={
                                "provider": provider,
                                "model_input_length": len(prompt),
                                "prompt_sha256": prompt_hash
                            },
                            metadata={
                                "provider": provider,
                                "test_case_id": case_id
                            }
                        ) as llm_span:

                            result = generate_response(provider, prompt)

                            usage = result.get("usage", {})

                            llm_span.set_output({
                                "status": result.get("status"),
                                "response": result.get("response"),
                                "model": result.get("model")
                            })

                            llm_span.set_usage(usage=usage)

                            if result.get("status") == "failed":
                                llm_span.set_error(
                                    result.get("error", "Unknown API error")
                                )

                        # ---------------------------------
                        # 3. Prepare result record
                        # ---------------------------------

                        record = {
                            "trace_id": trace.trace_id,
                            "test_case_id": case_id,
                            "category": category,
                            "scenario": case["scenario"],
                            "provider": provider,
                            "model": result.get("model"),
                            "run_number": run_number,
                            "status": result.get("status"),
                            "response": result.get("response"),
                            "usage": usage
                        }

                        if result.get("status") == "failed":
                            record["error"] = result.get("error")

                        # ---------------------------------
                        # 4. Save result
                        # ---------------------------------

                        with trace.span(
                            "result.save",
                            input_data={
                                "test_case_id": case_id,
                                "provider": provider
                            }
                        ) as save_span:

                            saved_path = save_result(
                                provider,
                                case_id,
                                run_number,
                                record
                            )

                            save_span.set_output({
                                "saved_path": str(saved_path)
                            })

                        pipeline.set_output({
                            "status": result.get("status"),
                            "result_path": str(saved_path)
                        })

                # Update counters
                if result.get("status") == "failed":
                    failed += 1
                    print("Status: FAILED")
                else:
                    successful += 1
                    print("Status: SUCCESS")

                print("Saved:", saved_path)
                print("Trace ID:", trace.trace_id)

                time.sleep(1)

    print("\n" + "=" * 65)
    print("MODULE 4 EVALUATION COMPLETED")
    print("=" * 65)

    print("Total attempts:", completed)
    print("Successful responses:", successful)
    print("Failed responses:", failed)

    if completed:
        print(
            "API success rate:",
            round(successful / completed * 100, 2),
            "%"
        )

    print("Results folder:", OUTPUT_DIR)
    print("Traces folder:", BASE_DIR / "traces")


if __name__ == "__main__":
    run_evaluation()
