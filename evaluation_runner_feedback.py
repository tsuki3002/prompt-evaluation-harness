
import json
import time
import hashlib
from pathlib import Path

from prompt_builder import build_prompt
from models.model_client import generate_response
from observability.tracer import start_trace


BASE_DIR = Path(__file__).resolve().parent

DATASET_PATH = BASE_DIR / "datasets" / "trace_feedback.json"
OUTPUT_DIR = BASE_DIR / "results" / "module4_feedback_anonymized"

PROVIDERS = ["gemini", "groq"]
RUNS_PER_CASE = 1

ALLOWED_TYPES = {"normal", "edge", "decoy", "adversarial"}


def load_dataset():
    with open(DATASET_PATH, encoding="utf-8") as f:
        return json.load(f)


def save_result(provider, case_id, run_number, record):
    provider_dir = OUTPUT_DIR / provider
    provider_dir.mkdir(parents=True, exist_ok=True)

    output_path = provider_dir / f"{case_id}_run{run_number}.json"

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(record, f, indent=2, ensure_ascii=False)

    return output_path


def run_evaluation():

    cases = load_dataset()

    # Select only compatible renewal tickets.
    selected_cases = [
        case for case in cases
        if case.get("type") in ALLOWED_TYPES
    ]

    if len(selected_cases) != 7:
        raise ValueError(
            f"Expected 7 evaluation examples, found {len(selected_cases)}"
        )

    for case in selected_cases:
        if not case.get("source_trace_id"):
            raise ValueError(
                f"Missing source trace ID for {case['id']}"
            )

    total_runs = len(selected_cases) * len(PROVIDERS) * RUNS_PER_CASE

    completed = 0
    successful = 0
    failed = 0

    print("=" * 65)
    print("MODULE 4 - TRACE FEEDBACK EVALUATION")
    print("=" * 65)

    print("Feedback examples:", len(selected_cases))
    print("Models:", ", ".join(PROVIDERS))
    print("Runs per example:", RUNS_PER_CASE)
    print("Total planned API requests:", total_runs)
    print("Output directory:", OUTPUT_DIR)

    for provider in PROVIDERS:

        print("\n" + "#" * 60)
        print("MODEL:", provider.upper())
        print("#" * 60)

        for case in selected_cases:

            completed += 1

            case_id = case["id"]
            source_trace_id = case["source_trace_id"]
            session_id = f"feedback-{provider}-{case_id}-run1"

            print(
                f"\n[{completed}/{total_runs}] "
                f"{provider.upper()} | {case_id} | {case['type']}"
            )

            with start_trace(
                session_id=session_id,
                prompt_version="module2-prompt-v1-feedback"
            ) as trace:

                with trace.span(
                    "request.pipeline",
                    input_data={
                        "test_case_id": case_id,
                        "source_trace_id": source_trace_id,
                        "provider": provider
                    }
                ) as pipeline:

                    # 1. Build prompt
                    with trace.span(
                        "prompt.build",
                        input_data={
                            "test_case_id": case_id,
                            "source_trace_id": source_trace_id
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

                    # 2. Generate model response
                    with trace.span(
                        "llm.generate",
                        input_data={
                            "provider": provider,
                            "source_trace_id": source_trace_id,
                            "prompt_sha256": prompt_hash
                        },
                        metadata={
                            "provider": provider,
                            "test_case_id": case_id,
                            "source_trace_id": source_trace_id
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

                    # 3. Save result with original trace reference
                    record = {
                        "new_trace_id": trace.trace_id,
                        "source_trace_id": source_trace_id,
                        "source_session_id": case["source_session_id"],
                        "source_ticket_id": case.get("source_ticket_id"),
                        "test_case_id": case_id,
                        "category": case["type"],
                        "failure_type": case["failure_type"],
                        "scenario": case["scenario"],
                        "provider": provider,
                        "model": result.get("model"),
                        "run_number": 1,
                        "status": result.get("status"),
                        "response": result.get("response"),
                        "expected": case["expected"],
                        "human_verified": case.get("human_verified", False),
                        "usage": usage
                    }

                    if result.get("status") == "failed":
                        record["error"] = result.get("error")

                    with trace.span(
                        "result.save",
                        input_data={
                            "test_case_id": case_id,
                            "source_trace_id": source_trace_id
                        }
                    ) as save_span:

                        saved_path = save_result(
                            provider,
                            case_id,
                            1,
                            record
                        )

                        save_span.set_output({
                            "saved_path": str(saved_path)
                        })

                    pipeline.set_output({
                        "status": result.get("status"),
                        "source_trace_id": source_trace_id,
                        "result_path": str(saved_path)
                    })

            if result.get("status") == "failed":
                failed += 1
                print("Status: FAILED")
            else:
                successful += 1
                print("Status: SUCCESS")

            time.sleep(1)

    print("\n" + "=" * 65)
    print("FEEDBACK EVALUATION COMPLETED")
    print("=" * 65)
    print("Total requests:", total_runs)
    print("Successful:", successful)
    print("Failed:", failed)
    print("Results saved in:", OUTPUT_DIR)


if __name__ == "__main__":
    run_evaluation()
