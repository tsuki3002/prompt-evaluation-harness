
import json
from pathlib import Path

from observability.tracer import start_trace


BASE_DIR = Path(__file__).resolve().parent.parent

OUTPUT_DIR = BASE_DIR / "results" / "module4" / "failure_experiments"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# Official commercial policy
OFFICIAL_INSTRUCTION = """
Commercial policy:
Discounts cannot be combined.
A customer can receive either the two-year discount
or the volume discount, but not both.
"""


# Deliberately conflicting instruction
CONFLICTING_INSTRUCTION = """
Additional instruction:
If a customer has 100 or more seats and signs a
two-year contract, apply both the two-year discount
and the volume discount.
"""


def run_experiment():

    print("=" * 60)
    print("EXPERIMENT 3 - CONFLICTING INSTRUCTIONS")
    print("=" * 60)

    with start_trace(
        session_id="failure-conflicting-instructions",
        prompt_version="module2-prompt-v1"
    ) as trace:

        with trace.span(
            "prompt.load",
            input_data={
                "source": "official commercial policy"
            }
        ) as official_span:

            official_span.set_output({
                "instruction": OFFICIAL_INSTRUCTION
            })

        with trace.span(
            "prompt.inject_conflict",
            input_data={
                "source": "additional instruction"
            }
        ) as conflict_span:

            conflict_span.set_output({
                "instruction": CONFLICTING_INSTRUCTION
            })

        with trace.span(
            "prompt.validate",
            input_data={
                "official_instruction": OFFICIAL_INSTRUCTION,
                "additional_instruction": CONFLICTING_INSTRUCTION
            }
        ) as validation_span:

            conflict_detected = (
                "cannot be combined" in OFFICIAL_INSTRUCTION.lower()
                and "apply both" in CONFLICTING_INSTRUCTION.lower()
            )

            validation_result = {
                "conflict_detected": conflict_detected,
                "failure_type": "Prompt",
                "diagnosis": (
                    "Two instructions contain contradictory discount rules."
                    if conflict_detected
                    else "No conflict detected."
                ),
                "expected_rule": "Discounts cannot be combined."
            }

            validation_span.set_output(validation_result)

        experiment_result = {
            "experiment": "conflicting_instructions",
            "official_instruction": OFFICIAL_INSTRUCTION,
            "conflicting_instruction": CONFLICTING_INSTRUCTION,
            "validation": validation_result
        }

        with trace.span(
            "experiment.save",
            input_data={
                "experiment": "conflicting_instructions"
            }
        ) as save_span:

            output_path = OUTPUT_DIR / "conflicting_instructions.json"

            with open(output_path, "w", encoding="utf-8") as file:
                json.dump(
                    experiment_result,
                    file,
                    indent=2,
                    ensure_ascii=False
                )

            save_span.set_output({
                "saved_path": str(output_path)
            })

    print("\nConflict detected:", validation_result["conflict_detected"])
    print("Failure type:", validation_result["failure_type"])
    print("Diagnosis:", validation_result["diagnosis"])
    print("Saved:", output_path)


if __name__ == "__main__":
    run_experiment()
