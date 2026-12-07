
import json
from pathlib import Path

dataset_path = Path("datasets/trace_feedback.json")
trace_path = Path("traces/traces.jsonl")

with open(dataset_path, encoding="utf-8") as f:
    dataset = json.load(f)

trace_ids = set()

with open(trace_path, encoding="utf-8") as f:
    for line in f:
        if line.strip():
            trace_ids.add(json.loads(line)["trace_id"])

required_fields = [
    "id",
    "type",
    "scenario",
    "context",
    "expected",
    "failure_type",
    "source_trace_id",
]

errors = []

for item in dataset:
    for field in required_fields:
        if field not in item or item[field] is None:
            errors.append(f"{item.get('id')}: missing {field}")

    if item.get("source_trace_id") not in trace_ids:
        errors.append(f"{item.get('id')}: source trace not found")

ids = [item["id"] for item in dataset]

if len(ids) != len(set(ids)):
    errors.append("Duplicate example IDs found")

print("Total examples:", len(dataset))
print("Unique trace IDs:", len({x["source_trace_id"] for x in dataset}))
print("Validation errors:", len(errors))

for error in errors:
    print("ERROR:", error)

if not errors and len(dataset) == 10:
    print("\nDATASET VALIDATION PASSED")
else:
    print("\nDATASET VALIDATION FAILED")
