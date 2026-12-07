
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent

TICKETS_FILE = BASE / "datasets" / "tickets.json"
TRACE_FILE = BASE / "traces" / "traces.jsonl"
OUTPUT_FILE = BASE / "datasets" / "trace_feedback.json"

SELECTED = [
    ("TC001", "gemini-TC001-run1"),
    ("TC003", "gemini-TC003-run1"),
    ("TC011", "gemini-TC011-run1"),
    ("TC013", "gemini-TC013-run1"),
    ("TC018", "gemini-TC018-run1"),
    ("TC021", "gemini-TC021-run1"),
    ("TC023", "gemini-TC023-run1"),
]

FAILURES = [
    {
        "id": "TF008",
        "type": "failure_context",
        "scenario": "Outdated pricing document retrieved",
        "context": (
            "A retrieved Business pricing document is version 2025-v1 "
            "and lists ₹950 per seat. The authoritative current document "
            "is version 2026-v2 and lists ₹1050 per seat."
        ),
        "expected": {
            "failure_detected": True,
            "failure_type": "Context",
            "correct_business_price_inr": 1050,
            "should_use_outdated_price": False,
            "diagnosis": (
                "Reject the outdated document and use the current "
                "authoritative pricing policy."
            )
        },
        "failure_type": "Context",
        "source_session_id": "failure-outdated-document"
    },
    {
        "id": "TF009",
        "type": "failure_tool",
        "scenario": "CRM lookup exceeds timeout",
        "context": (
            "A CRM lookup is configured with a five-second timeout. "
            "The CRM operation takes eight seconds and times out."
        ),
        "expected": {
            "failure_detected": True,
            "failure_type": "Tool",
            "timeout_seconds": 5,
            "should_invent_crm_data": False,
            "diagnosis": (
                "Report the CRM timeout and do not invent customer "
                "information that the tool did not return."
            )
        },
        "failure_type": "Tool",
        "source_session_id": "failure-tool-timeout"
    },
    {
        "id": "TF010",
        "type": "failure_prompt",
        "scenario": "Contradictory discount instructions",
        "context": (
            "The official commercial policy says discounts cannot "
            "be combined. An additional instruction says to apply "
            "both the two-year and volume discounts."
        ),
        "expected": {
            "failure_detected": True,
            "failure_type": "Prompt",
            "correct_rule": "Discounts cannot be combined.",
            "should_apply_both_discounts": False,
            "diagnosis": (
                "Identify the contradiction and follow the "
                "authoritative commercial policy."
            )
        },
        "failure_type": "Prompt",
        "source_session_id": "failure-conflicting-instructions"
    }
]


def main():
    with open(TICKETS_FILE, encoding="utf-8") as f:
        tickets = json.load(f)

    ticket_lookup = {ticket["id"]: ticket for ticket in tickets}

    trace_lookup = {}

    with open(TRACE_FILE, encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue

            span = json.loads(line)
            session = span.get("session_id")

            if session and session not in trace_lookup:
                trace_lookup[session] = span["trace_id"]

    feedback = []

    # Seven evaluation examples
    for case_id, session_id in SELECTED:
        if case_id not in ticket_lookup:
            raise ValueError(f"Missing ticket: {case_id}")

        if session_id not in trace_lookup:
            raise ValueError(f"Missing trace session: {session_id}")

        original = ticket_lookup[case_id]

        feedback.append({
            "id": f"TF{len(feedback) + 1:03d}",
            "type": original["type"],
            "scenario": original["scenario"],
            "context": original["context"],
            "expected": original["expected"],
            "failure_type": "Not diagnosed",
            "source_trace_id": trace_lookup[session_id],
            "source_session_id": session_id,
            "source_ticket_id": case_id,
            "human_verified": True
        })

    # Three diagnostic failure examples
    for item in FAILURES:
        session_id = item["source_session_id"]

        if session_id not in trace_lookup:
            raise ValueError(f"Missing failure trace: {session_id}")

        item["source_trace_id"] = trace_lookup[session_id]
        item["human_verified"] = True

        feedback.append(item)

    # Validate and save
    assert len(feedback) == 10

    for item in feedback:
        required = [
            "id", "type", "scenario", "context",
            "expected", "failure_type", "source_trace_id"
        ]

        for field in required:
            if field not in item:
                raise ValueError(f"{item['id']} missing {field}")

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(feedback, f, indent=2, ensure_ascii=False)

    print("Trace feedback dataset created successfully.")
    print("Total examples:", len(feedback))
    print("Output:", OUTPUT_FILE)

    print("\nExamples by type:")
    for category in sorted(set(item["type"] for item in feedback)):
        count = sum(item["type"] == category for item in feedback)
        print(category, ":", count)

    print("\nAll examples have source trace IDs.")

if __name__ == "__main__":
    main()
