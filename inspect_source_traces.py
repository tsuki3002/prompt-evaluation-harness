import json
from pathlib import Path

sessions = [
    "gemini-TC001-run1",
    "gemini-TC003-run1",
    "gemini-TC011-run1",
    "gemini-TC013-run1",
    "gemini-TC018-run1",
    "gemini-TC021-run1",
    "gemini-TC023-run1",
    "failure-outdated-document",
    "failure-tool-timeout",
    "failure-conflicting-instructions",
]

found = {}

with open("traces/traces.jsonl", encoding="utf-8") as f:
    for line in f:
        if not line.strip():
            continue
        row = json.loads(line)
        session = row.get("session_id")
        if session in sessions:
            found.setdefault(session, row["trace_id"])

print("SOURCE TRACE MAPPING")
for session in sessions:
    print(session, "->", found.get(session, "NOT FOUND"))

print("\nFAILURE EXPERIMENT DETAILS")
folder = Path("results/module4/failure_experiments")

for filename in [
    "outdated_document.json",
    "tool_timeout.json",
    "conflicting_instructions.json",
]:
    path = folder / filename
    print("\n", filename)

    if path.exists():
        data = json.load(open(path, encoding="utf-8"))
        print(json.dumps(data, indent=2, ensure_ascii=False)[:1800])
    else:
        print("FILE NOT FOUND")
