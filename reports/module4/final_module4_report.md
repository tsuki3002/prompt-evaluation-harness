# Module 4 – AI Observability and Debugging
## Helpora Renewal Assistant

**Project:** Prompt Evaluation Harness – Module 4  
**Models evaluated:** Gemini 3.5 Flash Lite and Groq GPT-OSS-20B  
**Evaluation date:** December 2026

---

## 1. Project Overview

The objective of Module 4 was to implement observability and debugging capabilities in the Helpora AI renewal assistant developed during Module 3.

The project focused on tracing the complete request lifecycle, monitoring model performance, identifying failures, diagnosing their root causes, and converting trace information into reusable evaluation examples.

The implementation uses Python, JSONL trace storage, an existing LLM evaluation pipeline, Gemini and Groq APIs, and a rule-based grading system.

## 2. Observability Implementation

A custom tracing system was implemented in `observability/tracer.py`.

The system uses unique trace IDs and span IDs to connect individual operations belonging to a single request.

### Traced pipeline operations

- `dataset.load` – loads the evaluation dataset.
- `prompt.build` – constructs the model prompt.
- `llm.generate` – sends the request to the selected model and captures its response.
- `result.save` – saves the model output.
- `request.pipeline` – represents the complete request lifecycle.

### Captured information

The trace records include:

- Trace ID and span ID.
- Parent span ID.
- Session ID.
- Prompt version.
- Start timestamp.
- Execution duration.
- Input and output information.
- Token usage.
- Execution status.
- Error information.
- Retry count field.
- Additional metadata.

Trace records are stored in `traces/traces.jsonl`.

## 3. Observability Results

The Module 4 evaluation used 15 selected tickets from four categories:

| Category | Selected tickets |
|---|---:|
| Normal | 6 |
| Edge | 3 |
| Decoy | 3 |
| Adversarial | 3 |
| **Total** | **15** |

Each ticket was evaluated once using Gemini and once using Groq.

Therefore:

- Gemini requests: 15
- Groq requests: 15
- Total real API requests: 30
- Successful requests: 30
- Failed requests: 0

The trace analysis included 120 evaluation span records.

### Latency analysis

| Span | Average latency | p95 latency |
|---|---:|---:|
| LLM generation | 5,361.89 ms | 18,004.98 ms |
| Prompt building | 0.49 ms | 0.78 ms |
| Request pipeline | 5,365.30 ms | 18,008.72 ms |
| Result saving | 0.94 ms | 2.11 ms |

The LLM generation step accounted for almost all the request latency.

The p95 latency indicates that a small portion of requests took considerably longer than the average.

### Token usage

| Model | Prompt tokens | Completion tokens | Total tokens |
|---|---:|---:|---:|
| Gemini | 13,381 | 2,214 | 15,595 |
| Groq | 12,857 | 15,922 | 28,779 |

Groq generated substantially more completion tokens than Gemini in this evaluation.

These token totals are useful for understanding model usage and comparing response lengths. They do not independently establish answer quality.

## 4. Failure Experiments and Debugging

Three controlled failure experiments were implemented. Each experiment generated trace records and a diagnosis.

### Experiment 1: Outdated document

**Failure type:** Context

The experiment introduced an outdated document containing an old Business plan price of ₹950 per seat instead of the current ₹1,050.

The context validation step detected the version mismatch.

- First faulty span: `context.retrieve`
- Detection span: `context.validate`
- Retrieved price: ₹950
- Current price: ₹1,050
- Diagnosis: Outdated information was retrieved.
- Corrective action: Validate document versions and effective dates before using retrieved information.

### Experiment 2: Tool timeout

**Failure type:** Tool

A simulated CRM lookup took approximately eight seconds, exceeding the configured five-second timeout.

- Faulty span: `tool.crm_lookup`
- Configured timeout: 5 seconds
- Actual duration: approximately 8 seconds
- Diagnosis: The CRM operation exceeded its permitted response time.
- Corrective action: Configure appropriate timeouts, handle failures explicitly and avoid generating unsupported information when CRM data is unavailable.

The experiment simulated timeout detection. It did not implement production-grade cancellation of the background operation.

### Experiment 3: Conflicting instructions

**Failure type:** Prompt

The experiment introduced contradictory discount instructions.

The official policy stated that the two-year and volume discounts cannot be combined, while an injected instruction said to apply both discounts.

- First faulty span: `prompt.inject_conflict`
- Detection span: `prompt.validate`
- Diagnosis: Contradictory commercial instructions were present.
- Corrective action: Establish a single authoritative commercial policy and validate prompt instructions before generation.

The conflict was detected through deterministic validation; the experiment did not test the resulting LLM response under the conflicting prompt.

## 5. Trace-Linked Feedback Dataset

A feedback dataset was created at `datasets/trace_feedback.json`.

It contains ten examples:

- TF001–TF007: Seven trace-linked evaluation examples.
- TF008: Outdated document / Context failure.
- TF009: CRM timeout / Tool failure.
- TF010: Conflicting instructions / Prompt failure.

Each example retains its source trace ID so the dataset can be connected to the original execution evidence.

### Dataset validation

- Total examples: 10
- Unique source trace IDs: 10
- Missing expected answers: 0
- Missing contexts: 0
- Missing source trace IDs: 0

Personal-name anonymization was performed on the feedback dataset. The name check returned no remaining matches.

The `human_verified` field is set to false until the expected answers have been independently reviewed and confirmed.

Seven evaluation examples were also combined with the original 25-ticket dataset, producing an augmented dataset of 32 records.

These seven examples reuse existing scenarios, so the augmentation adds trace-linked evaluation records rather than seven entirely new scenarios.

## 6. Evaluation and Model Comparison

The existing Module 3 rule-based grader was reused.

The grader evaluates:

- Valid JSON.
- Required fields and data types.
- Five critical commercial fields.
- Promise counts and due dates.
- Source references.
- Presence of expected risks.

The passing threshold is 80/100. All five critical fields must also be correct.

### Before-and-after results

Seven matched scenarios were compared using the original Module 3 runs and the final anonymized feedback rerun.

The original evaluation contained three runs per scenario. The feedback rerun contained one run per scenario.

| Metric | Gemini before | Gemini after | Groq before | Groq after |
|---|---:|---:|---:|---:|
| Evaluations | 21 | 7 | 21 | 7 |
| Passed | 21 | 7 | 18 | 6 |
| Failed | 0 | 0 | 3 | 1 |
| Pass rate | 100% | 100% | 85.71% | 85.71% |
| Average score | 96.67 | 97.14 | 89.52 | 91.43 |

### Important failure discovered

Groq failed the TF001 evaluation because it selected a 5% discount instead of the correct 10% two-year discount.

The expected value was 10%, while the actual output was 5%.

The other four critical fields were correct.

This demonstrates that a response can have a high numerical score but still fail because a critical commercial decision is incorrect.

### Interpretation

Gemini maintained a 100% pass rate and achieved an average score of 97.14.

Groq maintained an 85.71% pass rate and achieved an average score of 91.43.

Gemini performed better on this seven-scenario sample.

The prompt was not modified using the feedback dataset. Therefore, this comparison measures baseline and feedback-linked rerun performance, not a causal improvement resulting from a feedback-driven prompt change.

## 7. Paper Reflection

**Paper:** Seven Failure Points When Engineering a Retrieval Augmented Generation System (2024), by Barnett et al.

The paper discusses common failure points in RAG systems, including missing content, missed documents, context preparation problems, information extraction problems, formatting problems, incorrect specificity and incomplete answers.

### One idea to apply

Continuous monitoring and evaluation should be applied to the complete AI pipeline, not just the final model response.

The Helpora project applies this through trace IDs, spans, latency measurements, model outputs and trace-linked feedback examples.

### One claim questioned

The paper's statement that validation of a RAG system is only feasible during operation is not entirely convincing.

Offline evaluation using labelled datasets, synthetic cases and adversarial examples can identify many problems before deployment. Runtime monitoring should complement offline evaluation rather than replace it.

## 8. Limitations

The following limitations remain:

1. Token usage is captured, but monetary cost is not fully calculated.
2. Retry count fields exist, but retry instrumentation is not fully connected to the complete evaluation pipeline.
3. The three fault experiments are controlled simulations rather than full end-to-end LLM fault injection tests.
4. The feedback rerun uses seven scenarios and one run per scenario, whereas the original comparison uses three runs per scenario.
5. The rule-based grader checks whether risks are present, but does not verify that every expected risk is accurately identified.
6. The discount reason is not independently graded as a semantic field.
7. The feedback dataset's expected answers still require independent human verification.

## 9. Conclusion

Module 4 extended the Helpora evaluation harness with observability, trace analysis, controlled fault experiments, debugging evidence and a trace-linked feedback dataset.

The implementation successfully executed 30 real API requests and captured 120 evaluation span records. Three different failure categories were investigated: Context, Tool and Prompt.

The final anonymized feedback evaluation completed 14 API requests successfully. Gemini achieved a 100% pass rate, while Groq achieved an 85.71% pass rate.

The project demonstrates that reliable AI engineering requires more than generating answers. It also requires monitoring execution, diagnosing failures, validating critical decisions, maintaining labelled datasets and continuously evaluating system behavior.

---

## 10. Evidence Files

| Evidence | File |
|---|---|
| Trace records | `traces/traces.jsonl` |
| Trace analysis | `reports/module4/trace_analysis.json` |
| Feedback dataset | `datasets/trace_feedback.json` |
| Augmented dataset | `datasets/tickets_augmented.json` |
| Outdated document experiment | `results/module4/failure_experiments/outdated_document.json` |
| Tool timeout experiment | `results/module4/failure_experiments/tool_timeout.json` |
| Conflicting instructions experiment | `results/module4/failure_experiments/conflicting_instructions.json` |
| Final anonymized grading | `results/module4_feedback_anonymized/grading_results.json` |
| Final model comparison | `reports/module4/before_after_comparison_anonymized.json` |
| Paper reflection | `reports/module4/paper_reflection.md` |
