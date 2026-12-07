
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent

original_path = BASE / "datasets" / "tickets.json"
feedback_path = BASE / "datasets" / "trace_feedback.json"
output_path = BASE / "datasets" / "tickets_augmented.json"

with open(original_path, encoding="utf-8") as f:
    original = json.load(f)

with open(feedback_path, encoding="utf-8") as f:
    feedback = json.load(f)

# Only include the seven normal renewal examples.
compatible = [
    item for item in feedback
    if item["type"] in {"normal", "edge", "decoy", "adversarial"}
]

# Avoid duplicate ticket IDs.
existing_ids = {item["id"] for item in original}

for item in compatible:
    if item["id"] in existing_ids:
        raise ValueError(f"Duplicate ticket ID: {item['id']}")

# Preserve trace provenance while retaining the ticket schema.
augmented = original + compatible

with open(output_path, "w", encoding="utf-8") as f:
    json.dump(augmented, f, indent=2, ensure_ascii=False)

print("Augmented dataset created.")
print("Original tickets:", len(original))
print("Added feedback examples:", len(compatible))
print("Total tickets:", len(augmented))
print("Output:", output_path)
