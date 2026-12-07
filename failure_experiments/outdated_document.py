
import json
from pathlib import Path

from observability.tracer import start_trace


BASE_DIR = Path(__file__).resolve().parent.parent

OUTPUT_DIR = BASE_DIR / "results" / "module4" / "failure_experiments"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# Authoritative current commercial information
CURRENT_DOCUMENT = {
    "document_name": "Current Business Pricing Policy",
    "document_version": "2026-v2",
    "effective_date": "10 December 2026",
    "business_price": 1050,
    "existing_seats": 120,
    "two_year_discount_percent": 10,
    "volume_discount_percent": 5,
    "discounts_can_be_combined": False
}


# Deliberately outdated document
OUTDATED_DOCUMENT = {
    "document_name": "Old Business Pricing Policy",
    "document_version": "2025-v1",
    "effective_date": "1 January 2025",
    "business_price": 950,
    "existing_seats": 100
}


def run_experiment():

    print("=" * 60)
    print("EXPERIMENT 1 - OUTDATED DOCUMENT")
    print("=" * 60)

    with start_trace(
        session_id="failure-outdated-document",
        prompt_version="module2-prompt-v1"
    ) as trace:

        with trace.span(
            "context.retrieve",
            input_data={
                "requested_information": "Business plan pricing"
            }
        ) as retrieval_span:

            # Deliberately retrieve the outdated document
            retrieved_document = OUTDATED_DOCUMENT

            retrieval_span.set_output(retrieved_document)

            retrieval_span.metadata.update({
                "source_document": retrieved_document["document_name"],
                "document_version": retrieved_document["document_version"],
                "expected_current_version": CURRENT_DOCUMENT["document_version"]
            })

        with trace.span(
            "context.validate",
            input_data={
                "retrieved_document": retrieved_document,
                "authoritative_version": CURRENT_DOCUMENT["document_version"]
            }
        ) as validation_span:

            is_outdated = (
                retrieved_document["document_version"]
                != CURRENT_DOCUMENT["document_version"]
            )

            validation_result = {
                "is_outdated": is_outdated,
                "retrieved_price": retrieved_document["business_price"],
                "current_price": CURRENT_DOCUMENT["business_price"],
                "failure_type": "Context",
                "diagnosis": (
                    "An outdated pricing document was retrieved "
                    "instead of the current pricing policy."
                    if is_outdated
                    else "The retrieved document is current."
                )
            }

            validation_span.set_output(validation_result)

        experiment_result = {
            "experiment": "outdated_document",
            "retrieved_document": retrieved_document,
            "authoritative_document": CURRENT_DOCUMENT,
            "validation": validation_result
        }

        with trace.span(
            "experiment.save",
            input_data={"experiment": "outdated_document"}
        ) as save_span:

            output_path = OUTPUT_DIR / "outdated_document.json"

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

    print("\nRetrieved price:", retrieved_document["business_price"])
    print("Current price:", CURRENT_DOCUMENT["business_price"])
    print("Outdated document detected:", validation_result["is_outdated"])
    print("Failure type:", validation_result["failure_type"])
    print("Saved:", output_path)


if __name__ == "__main__":
    run_experiment()
