
from observability.tracer import start_trace

with start_trace(
    session_id="test-session-001",
    prompt_version="v1"
) as trace:

    # Parent span: represents the complete pipeline
    with trace.span("request.pipeline") as pipeline:

        with trace.span(
            "prompt.build",
            input_data={"customer_context": "Test customer"}
        ) as span:
            prompt = "You are a customer support assistant."
            span.set_output({"prompt_length": len(prompt)})

        with trace.span(
            "llm.generate",
            input_data={"prompt": prompt}
        ) as span:
            response = "Your refund is being processed."
            span.set_output({"response": response})
            span.set_usage({
                "prompt_tokens": 25,
                "completion_tokens": 12,
                "total_tokens": 37
            })

        pipeline.set_output({"status": "pipeline completed"})

print("Tracing hierarchy test completed!")
