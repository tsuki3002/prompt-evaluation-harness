
import json
import statistics
from pathlib import Path
from collections import defaultdict, Counter


BASE_DIR = Path(__file__).resolve().parent
TRACE_FILE = BASE_DIR / "traces" / "traces.jsonl"
REPORT_DIR = BASE_DIR / "reports" / "module4"


def load_traces():
    """Read all JSONL trace records."""

    records = []

    with open(TRACE_FILE, "r", encoding="utf-8") as file:
        for line in file:
            if line.strip():
                records.append(json.loads(line))

    return records


def percentile_95(values):
    """Calculate p95 using the nearest-rank method."""

    if not values:
        return 0

    sorted_values = sorted(values)
    index = max(0, int(len(sorted_values) * 0.95 + 0.999999) - 1)

    return sorted_values[index]


def main():

    records = load_traces()

    # Keep only actual Module 4 evaluation traces.
    evaluation_records = [
        record for record in records
        if record.get("session_id", "").startswith(("gemini-", "groq-"))
    ]

    print("=" * 65)
    print("MODULE 4 - TRACE ANALYSIS REPORT")
    print("=" * 65)

    print("Total trace records:", len(records))
    print("Evaluation span records:", len(evaluation_records))

    # -----------------------------------
    # 1. Latency analysis by span
    # -----------------------------------

    latency_data = defaultdict(list)

    for record in evaluation_records:
        latency_data[record["span_name"]].append(
            record.get("duration_ms", 0)
        )

    print("\n1. LATENCY ANALYSIS")
    print("-" * 65)

    latency_report = {}

    for span_name, values in sorted(latency_data.items()):

        average = round(statistics.mean(values), 2)
        p95 = round(percentile_95(values), 2)

        latency_report[span_name] = {
            "count": len(values),
            "average_ms": average,
            "p95_ms": p95,
            "max_ms": round(max(values), 2)
        }

        print(f"\nSpan: {span_name}")
        print("Count:", len(values))
        print("Average latency:", average, "ms")
        print("P95 latency:", p95, "ms")
        print("Maximum latency:", round(max(values), 2), "ms")

    # -----------------------------------
    # 2. Token usage by provider
    # -----------------------------------

    token_data = defaultdict(lambda: {
        "prompt_tokens": 0,
        "completion_tokens": 0,
        "total_tokens": 0,
        "requests": 0
    })

    for record in evaluation_records:

        if record["span_name"] != "llm.generate":
            continue

        provider = record.get("metadata", {}).get("provider", "unknown")
        usage = record.get("usage", {})

        token_data[provider]["prompt_tokens"] += usage.get("prompt_tokens", 0)
        token_data[provider]["completion_tokens"] += usage.get("completion_tokens", 0)
        token_data[provider]["total_tokens"] += usage.get("total_tokens", 0)
        token_data[provider]["requests"] += 1

    print("\n\n2. TOKEN USAGE")
    print("-" * 65)

    for provider, values in token_data.items():
        print(f"\nProvider: {provider.upper()}")
        for key, value in values.items():
            print(f"{key}: {value}")

    # -----------------------------------
    # 3. Success and failure counts
    # -----------------------------------

    status_data = Counter(
        record.get("status", "unknown")
        for record in evaluation_records
    )

    print("\n\n3. SPAN STATUS")
    print("-" * 65)

    for status, count in status_data.items():
        print(status, ":", count)

    # -----------------------------------
    # 4. Slowest LLM requests
    # -----------------------------------

    llm_records = [
        record for record in evaluation_records
        if record["span_name"] == "llm.generate"
    ]

    slowest = sorted(
        llm_records,
        key=lambda record: record.get("duration_ms", 0),
        reverse=True
    )[:5]

    print("\n\n4. TOP 5 SLOWEST MODEL REQUESTS")
    print("-" * 65)

    for record in slowest:
        print(
            record.get("session_id"),
            "|",
            record.get("duration_ms"),
            "ms",
            "|",
            record.get("status")
        )

    # -----------------------------------
    # 5. Save report
    # -----------------------------------

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    report = {
        "total_trace_records": len(records),
        "evaluation_span_records": len(evaluation_records),
        "latency": latency_report,
        "token_usage": dict(token_data),
        "span_status": dict(status_data),
        "slowest_llm_requests": [
            {
                "session_id": record.get("session_id"),
                "trace_id": record.get("trace_id"),
                "duration_ms": record.get("duration_ms"),
                "status": record.get("status")
            }
            for record in slowest
        ]
    }

    report_path = REPORT_DIR / "trace_analysis.json"

    with open(report_path, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=2, ensure_ascii=False)

    print("\nReport saved:", report_path)


if __name__ == "__main__":
    main()
