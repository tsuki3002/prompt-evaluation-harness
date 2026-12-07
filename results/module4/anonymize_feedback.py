
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
DATASET_PATH = BASE_DIR / "datasets" / "trace_feedback.json"

with open(DATASET_PATH, encoding="utf-8") as f:
    data = json.load(f)

replacements = 0

for item in data:

    if isinstance(item.get("context"), str):
        count = item["context"].count("Priya")
        item["context"] = item["context"].replace(
            "Priya", "Account Manager"
        )
        replacements += count

    # Also sanitize any expected-answer text.
    expected = item.get("expected", {})

    if isinstance(expected, dict):
        for key, value in expected.items():
            if isinstance(value, str) and "Priya" in value:
                item["expected"][key] = value.replace(
                    "Priya", "Account Manager"
                )
                replacements += 1

            elif isinstance(value, list):
                item["expected"][key] = [
                    x.replace("Priya", "Account Manager")
                    if isinstance(x, str) else x
                    for x in value
                ]

with open(DATASET_PATH, "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2, ensure_ascii=False)

print("Anonymization completed.")
print("Personal-name replacements:", replacements)
print("Source trace IDs preserved.")
