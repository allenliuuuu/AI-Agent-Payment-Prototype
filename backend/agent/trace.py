"""
Structured execution trace.

Every tool call produces a TraceStep.
All steps for one agent run are collected in a Trace.
TraceStore holds all traces in memory (keyed by traceId).
"""
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class TraceStep:
    step_id: str
    step_name: str
    tool_name: str
    input: dict
    output: Any = None
    status: str = "running"
    error: str | None = None
    started_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    duration_ms: int = 0
    _t0: float = field(default_factory=time.monotonic, repr=False)

    def complete(self, output: Any) -> None:
        self.output = output
        self.status = "success"
        self.duration_ms = int((time.monotonic() - self._t0) * 1000)

    def fail(self, error: str) -> None:
        self.status = "error"
        self.error = error
        self.duration_ms = int((time.monotonic() - self._t0) * 1000)

    def to_dict(self) -> dict:
        return {
            "stepId": self.step_id,
            "stepName": self.step_name,
            "toolName": self.tool_name,
            "input": self.input,
            "output": self.output,
            "status": self.status,
            "error": self.error,
            "startedAt": self.started_at,
            "durationMs": self.duration_ms,
        }


@dataclass
class Trace:
    trace_id: str
    user_request: str
    steps: list[TraceStep] = field(default_factory=list)
    final_answer: str | None = None
    status: str = "running"
    error: dict | None = None
    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    _step_counter: int = field(default=0, repr=False)

    def begin_step(self, tool_name: str, input_data: dict) -> TraceStep:
        self._step_counter += 1
        step = TraceStep(
            step_id=f"step-{self._step_counter:03d}",
            step_name=tool_name,
            tool_name=tool_name,
            input=input_data,
        )
        self.steps.append(step)
        return step

    def to_dict(self) -> dict:
        return {
            "traceId": self.trace_id,
            "userRequest": self.user_request,
            "createdAt": self.created_at,
            "status": self.status,
            "finalAnswer": self.final_answer,
            "error": self.error,
            "steps": [s.to_dict() for s in self.steps],
        }


class TraceStore:
    """Simple in-memory store — replace with DB in production."""

    def __init__(self) -> None:
        self._store: dict[str, Trace] = {}

    def create(self, user_request: str) -> Trace:
        trace = Trace(
            trace_id=f"trace-{uuid.uuid4().hex[:8]}",
            user_request=user_request,
        )
        self._store[trace.trace_id] = trace
        return trace

    def get(self, trace_id: str) -> Trace | None:
        return self._store.get(trace_id)

    def all(self) -> list[Trace]:
        return list(self._store.values())
