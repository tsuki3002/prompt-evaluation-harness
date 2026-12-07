import json
from pathlib import Path

ids = ["TC001", "TC003", "TC011", "TC013", "TC018", "TC021", "TC023"]

with open("datasets/tickets.json", encoding="utf-8") as f:
    tickets = json.load(f)

lookup = {ticket["id"]: ticket for ticket in tickets}
root = Path("results/module4")

for case_id in ids:
    ticket = lookup[case_id]

    print("\n" + "=" * 70)
    print(case_id, "|", ticket["type"], "|", ticket["scenario"])

    print("\nEXPECTED ANSWER:")
    print(json.dumps(ticket["expected"], indent=2, ensure_ascii=False))

    for provider in ["gemini", "groq"]:
        path = root / provider / f"{case_id}_run1.json"

        if path.exists():
            with open(path, encoding="utf-8") as f:
                result = json.load(f)

            print(f"\n{provider.upper()} RESULT:")
            print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            print(f"\n{provider.upper()}: Result file not found")
