
import json
import time
import uuid
import threading

from pathlib import Path
from contextvars import ContextVar
from contextlib import contextmanager
from datetime import datetime, timezone


# Location where trace records will be stored
TRACE_FILE = Path(__file__).resolve().parent.parent / "traces" / "traces.jsonl"

# Context variables keep track of the current trace and parent span
_current_trace_id = ContextVar("current_trace_id", default=None)
_current_span_id = ContextVar("current_span_id", default=None)
_current_trace = ContextVar("current_trace", default=None)

# Prevent simultaneous writes from interfering with each other
_write_lock = threading.Lock()


def _write_trace(record):
    """Append one trace/span record to the JSONL file."""

    TRACE_FILE.parent.mkdir(parents=True, exist_ok=True)

    with _write_lock:
        with TRACE_FILE.open("a", encoding="utf-8") as file:
            file.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")


class Span:
    """Represents one step inside a trace."""

    def __init__(self, name, input_data=None, metadata=None):
        self.name = name
        self.input_data = input_data
        self.metadata = metadata or {}

        self.trace_id = _current_trace_id.get()
        self.session_id = getattr(_current_trace.get(), "session_id", None)
        self.prompt_version = getattr(_current_trace.get(), "prompt_version", None)
        self.span_id = str(uuid.uuid4())
        self.parent_span_id = _current_span_id.get()

        self.start_time = time.perf_counter()
        self.start_timestamp = datetime.now(timezone.utc).isoformat()

        self.output = None
        self.status = "running"
        self.error = None
        self.usage = {}
        self.retry_count = 0

    def set_output(self, output):
        """Record what this step produced."""
        self.output = output

    def set_usage(self, usage=None, cost=None):
        """Record token usage and estimated cost."""
        self.usage = usage or {}
        if cost is not None:
            self.metadata["cost"] = cost

    def set_retry_count(self, count):
        """Record how many retries happened."""
        self.retry_count = count
    
    def set_error(self, error):
        """Mark this span as having an error."""
        self.error = str(error)
    
    def finish(self, error=None):
        """Calculate duration and write the completed span."""

        end_time = time.perf_counter()
        duration_ms = round((end_time - self.start_time) * 1000, 2)

        if error or self.error:
            self.status = "error"
            if error:
                self.error = str(error)
        else:
            self.status = "success"

        record = {
            "trace_id": self.trace_id,
            "session_id": self.session_id,
            "prompt_version": self.prompt_version,
            "span_id": self.span_id,
            "parent_span_id": self.parent_span_id,
            "span_name": self.name,
            "start_timestamp": self.start_timestamp,
            "duration_ms": duration_ms,
            "status": self.status,
            "input": self.input_data,
            "output": self.output,
            "usage": self.usage,
            "cost": self.metadata.get("cost"),
            "retry_count": self.retry_count,
            "metadata": self.metadata,
            "error": self.error
        }

        _write_trace(record)


class Trace:
    """Represents the complete journey of one request."""

    def __init__(self, session_id=None, prompt_version=None):
        self.trace_id = str(uuid.uuid4())
        self.session_id = session_id
        self.prompt_version = prompt_version

    @contextmanager
    def span(self, name, input_data=None, metadata=None):
        """Create a span for an individual pipeline step."""

        span = Span(name, input_data, metadata)

        parent_token = _current_span_id.set(span.span_id)


        try:
            yield span
            span.finish()

        except Exception as exc:
            span.finish(error=exc)
            raise

        finally:
            _current_span_id.reset(parent_token)


@contextmanager
def start_trace(session_id=None, prompt_version=None):
    """Start a new trace for one complete request."""

    trace = Trace(session_id, prompt_version)

    trace_token = _current_trace_id.set(trace.trace_id)
    parent_token = _current_span_id.set(None)
    object_token = _current_trace.set(trace)

    try:
        yield trace

    finally:
        _current_trace.reset(object_token)
        _current_trace_id.reset(trace_token)
        _current_span_id.reset(parent_token)