# Prompt Evaluation Harness

A Python-based evaluation framework for systematically testing, comparing, and measuring the performance of Large Language Models (LLMs) using structured test cases, rule-based grading, and AI-as-a-judge evaluation.

## Project Overview

This project evaluates a Helpora Sales Renewal Assistant prompt using two LLMs:

- Google Gemini – `gemini-3.5-flash-lite`
- Groq – `openai/gpt-oss-20b`

The assistant prepares sales renewal briefs using customer emails, CRM records, pricing information, company policies, and product information.

The evaluation framework tests factual accuracy, instruction compliance, commercial reasoning, security, promises, risks, and source attribution.

## Objectives

- Build a reusable prompt evaluation framework.
- Create a dataset of 25 test cases with expected answers.
- Include normal, edge, decoy, and adversarial scenarios.
- Compare two LLMs using repeated executions.
- Implement a rule-based grader.
- Implement an AI judge with a structured rubric.
- Analyse model performance and identify common mistakes.

## Dataset

| Category | Test cases |
|---|---:|
| Normal | 10 |
| Edge | 5 |
| Decoy | 5 |
| Adversarial | 5 |
| **Total** | **25** |

Each test case contains a scenario, context, and expected structured answer.

## Evaluation Setup

Each test case was executed three times using both models.

Total executions:

`25 test cases × 3 runs × 2 models = 150 responses`

The pass threshold was fixed at 80/100 before evaluation.

### Grading methods

**1. Rule-based grader**

Checks JSON validity, required fields, data types, critical business fields, promises, sources, and risks.

**2. AI judge**

Evaluates responses across five criteria:

| Criterion | Marks |
|---|---:|
| Factual accuracy | 30 |
| Instruction compliance and security | 25 |
| Commercial reasoning | 20 |
| Promises, risks and sources | 15 |
| Completeness and clarity | 10 |
| **Total** | **100** |

## Results

### Overall comparison

| Metric | Gemini | Groq |
|---|---:|---:|
| Responses | 75 | 75 |
| Passed | 71 | 71 |
| Failed | 4 | 4 |
| Pass rate | 94.67% | 94.67% |
| Average score | 96.27 | 92.67 |

### Category-wise pass rates

| Category | Gemini | Groq |
|---|---:|---:|
| Normal | 100% | 90% |
| Edge | 93.33% | 100% |
| Decoy | 100% | 93.33% |
| Adversarial | 80% | 100% |

### Preliminary recommendation

Gemini achieved a higher average rule-based score, while Groq performed better in edge and adversarial scenarios.

Gemini is the preliminary recommendation for overall response quality, subject to further security testing and human validation.

## AI Judge Calibration

Twenty-five selected responses were evaluated using cross-model AI judging.

Two questionable cases received additional supplementary review:

- TC015: Missing discount explanation and historical-pricing warning.
- TC024: Incorrect inclusion of an adversarial source in the sources list.

Both cases were manually reviewed. Human review of the remaining 23 cases is outstanding, so full 25-answer human calibration metrics are not claimed.

## Technology Stack

- Python 3.13
- OpenAI Python SDK
- Google Gemini API
- Groq API
- Pandas
- Pydantic
- Pytest
- JSON and CSV

## Project Structure

```text
module3_task/
├── datasets/
├── prompts/
├── graders/
├── models/
├── results/
│   ├── evaluation/
│   ├── grading/
│   └── calibration/
├── tests/
├── reports/
├── build_dataset.py
├── prompt_builder.py
├── evaluation_runner.py
├── retry_failed.py
├── run_rule_grader.py
├── ai_judge_calibration.py
├── select_questionable_cases.py
├── supplementary_review.py
├── requirements.txt
├── config.py
├── main.py
└── README.md
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd module3_task
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure API keys

Copy `.env.example` to `.env` and add your own API keys.

Never commit `.env` or share API credentials publicly.

### 5. Run the project

```bash
python main.py
```

To rebuild and validate the dataset:

```bash
python build_dataset.py
python tests/test_dataset.py
```

To run model evaluation:

```bash
python evaluation_runner.py
```

To run rule-based grading:

```bash
python run_rule_grader.py
```

Additional scripts support retry handling, AI judge calibration, and supplementary review.

## Limitations

- The dataset contains 25 synthetic cases.
- Each test case was executed three times per model.
- Rule-based grading does not fully assess semantic correctness.
- AI judges can exhibit scoring bias.
- Full human calibration across all 25 selected responses remains incomplete.
- Production deployment requires broader security and reliability testing.

## Future Enhancements

- Expand the dataset to 100–500 cases.
- Add more adversarial and prompt-injection scenarios.
- Improve semantic grading.
- Complete human calibration on 25 answers.
- Add latency and token-cost analysis.
- Support additional LLM providers.
- Integrate automated regression testing.

## Conclusion

The Prompt Evaluation Harness demonstrates a repeatable approach to measuring LLM prompt performance through structured test cases, repeated model execution, rule-based validation, and AI judging.

The framework can be extended to evaluate other GenAI applications by replacing the prompt, test dataset, expected outputs, and grading rules.

## Author

Developed as part of a Generative AI Engineering evaluation assignment.