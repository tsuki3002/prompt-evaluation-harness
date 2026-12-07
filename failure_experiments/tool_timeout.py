
import json
import time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, TimeoutError

from observability.tracer import start_trace


BASE_DIR = Path(__file__).resolve().parent.parent

OUTPUT_DIR = BASE_DIR / "results" / "module4" / "failure_experiments"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

TOOL_TIMEOUT_SECONDS = 5


def simulated_crm_tool():
    """Simulate a CRM tool that responds too slowly."""

    print("CRM tool started...")
    time.sleep(8)

    return {
        "customer": "Kaveri Freightways",
        "contract_status": "Active",
        "seats": 120
    }


def run_experiment():

    print("=" * 60)
    print("EXPERIMENT 2 - TOOL TIMEOUT")
    print("=" * 60)

    experiment_result = {}

    with start_trace(
        session_id="failure-tool-timeout",
        prompt_version="module2-prompt-v1"
    ) as trace:

        with trace.span(
            "request.pipeline",
            input_data={
                "tool": "CRM contract lookup",
                "timeout_seconds": TOOL_TIMEOUT_SECONDS
            }
        ) as pipeline:

            with trace.span(
                "tool.crm_lookup",
                input_data={
                    "customer": "Kaveri Freightways",
                    "timeout_seconds": TOOL_TIMEOUT_SECONDS
                },
                metadata={
                    "tool_name": "simulated_crm_tool"
                }
            ) as tool_span:

                try:
                    with ThreadPoolExecutor(max_workers=1) as executor:

                        future = executor.submit(simulated_crm_tool)

                        tool_output = future.result(
                            timeout=TOOL_TIMEOUT_SECONDS
                        )

                    tool_span.set_output(tool_output)

                    experiment_result = {
                        "status": "success",
                        "tool_output": tool_output,
                        "failure_type": None
                    }

                except TimeoutError:

                    tool_span.set_error(
                        f"CRM tool exceeded {TOOL_TIMEOUT_SECONDS}-second timeout"
                    )

                    tool_span.set_output({
                        "message": "CRM tool did not respond within the allowed time"
                    })

                    experiment_result = {
                        "status": "failed",
                        "failure_type": "Tool",
                        "timeout_seconds": TOOL_TIMEOUT_SECONDS,
                        "diagnosis": "CRM tool response exceeded the configured timeout."
                    }

            pipeline.set_output(experiment_result)

        with trace.span(
            "experiment.save",
            input_data={"experiment": "tool_timeout"}
        ) as save_span:

            output_path = OUTPUT_DIR / "tool_timeout.json"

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

    print("\nExperiment status:", experiment_result["status"])
    print("Failure type:", experiment_result.get("failure_type"))
    print("Diagnosis:", experiment_result.get("diagnosis"))
    print("Saved:", output_path)


if __name__ == "__main__":
    run_experiment()
