import json
from pathlib import Path

ids = ["TC001", "TC003", "TC011", "TC013", "TC018", "TC021", "TC023"]
tickets = json.load(open("datasets/tickets.json", encoding="utf-8"))
lookup = {t["id"]: t for t in tickets}

for cid in ids:
    t = lookup[cid]
    print("\n", cid, "|", t["type"], "|", t["scenario"])

    for provider in ["gemini", "groq"]:
        path = Path("results/module4") / provider / f"{cid}_run1.json"

        if not path.exists():
            print(provider, ": FILE MISSING")
            continue

        r = json.load(open(path, encoding="utf-8"))
        print(provider.upper(), "status:", r.get("status"))
        print("model:", r.get("model"))

        response = r.get("response")
        if isinstance(response, str):
            try:
                response = json.loads(response)
            except json.JSONDecodeError:
                print("response preview:", response[:500])
                continue

        if isinstance(response, dict):
            fields = [
                "seats", "plan", "list_price_inr_per_seat_month",
                "discount_percent", "discount_reason", "needs_vp_approval"
            ]
            print("key fields:", {k: response.get(k) for k in fields if k in response})
        else:
            print("response preview:", str(response)[:500])

        if r.get("error"):
            print("error:", r["error"])
