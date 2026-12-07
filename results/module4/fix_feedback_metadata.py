
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]

dataset_path = BASE_DIR / "datasets" / "trace_feedback.json"

with open(dataset_path, encoding="utf-8") as f:
    data = json.load(f)

for item in data:

    # Do not claim independent human verification
    # until the expected answer has been reviewed.
    item["human_verified"] = False

    # These are normal evaluation examples, not diagnosed failures.
    if item["id"] in {
        "TF001", "TF002", "TF003", "TF004",
        "TF005", "TF006", "TF007"
    }:
        item["failure_type"] = "Not applicable"

with open(dataset_path, "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2, ensure_ascii=False)

print("Feedback dataset metadata updated.")

for item in data:
    print(
        item["id"],
        "|", item["failure_type"],
        "| human_verified:", item["human_verified"]
    )
