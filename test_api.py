
import json
from pathlib import Path

from config import validate_config
from prompt_builder import build_prompt

from models.model_client import generate_response


BASE_DIR = Path(__file__).parent


def main():

    # Check API configuration
    validate_config()

    # Load first test case
    dataset_path = BASE_DIR / "datasets" / "tickets.json"

    with open(dataset_path, "r", encoding="utf-8") as file:
        cases = json.load(file)

    test_case = cases[0]

    # Generate prompt
    prompt = build_prompt(test_case)

    print("\nTest case:", test_case["id"])

    # Test both models
    for provider in ["gemini", "groq"]:

        result = generate_response(provider, prompt)

        if result["status"] == "success":

            print("\n" + "=" * 55)
            print(provider.upper(), "RESPONSE")
            print("=" * 55)

            print(result["response"])

            print("\nToken usage:")
            print(result["usage"])

            # Save response
            output_dir = BASE_DIR / "results" / provider
            output_dir.mkdir(parents=True, exist_ok=True)

            output_file = output_dir / "TC001_test.json"

            with open(output_file, "w", encoding="utf-8") as file:
                json.dump(
                    result,
                    file,
                    indent=4,
                    ensure_ascii=False
                )

            print("\nSaved:", output_file)

        else:
            print(
                f"\n{provider.upper()} connection failed."
            )


if __name__ == "__main__":
    main()
