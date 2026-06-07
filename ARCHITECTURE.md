# Architecture Note

## 1. Overall Architecture

The system is a full-stack web application split into a Python backend and a React frontend.

```
┌─────────────────────────────────────────────────────────────┐
│  React Frontend  (port 3000)                                 │
│  RequestForm → useAgent hook → API client                    │
└───────────────────────┬─────────────────────────────────────┘
                        │ HTTP (POST /agent/run, GET /traces)
┌───────────────────────▼─────────────────────────────────────┐
│  Flask Backend  (port 8000)                                  │
│  ┌──────────┐   ┌──────────────────────────────────────┐    │
│  │ API Layer│   │ Agent Core                           │    │
│  │ routes.py│──▶│ AgentRunner → Planner → ToolRegistry │    │
│  └──────────┘   │ AgentContext   TraceStore             │    │
│                 └──────────────────────────────────────┘    │
│                              │                               │
│                 ┌────────────▼────────────┐                  │
│                 │ Tools                   │                  │
│                 │ invoice_lookup          │                  │
│                 │ po_lookup               │                  │
│                 │ policy_lookup           │                  │
│                 │ draft_email             │                  │
│                 └────────────┬────────────┘                  │
│                              │                               │
│                 ┌────────────▼────────────┐                  │
│                 │ Mock Data (JSON files)  │                  │
│                 └─────────────────────────┘                  │
└─────────────────────────────────────────────────────────────┘
```

The backend has no external dependencies beyond Flask. All data is served from local JSON files. The in-memory TraceStore holds traces for the lifetime of the server process.

---

## 2. Main Components

| Component | Location | Responsibility |
|-----------|----------|----------------|
| `AgentRunner` | `agent/runner.py` | Orchestrates the full execution loop; owns error handling and final-answer generation |
| `Planner` | `agent/planner.py` | Finite-state-machine; decides the next tool call based on current state |
| `AgentContext` | `agent/context.py` | Carries all mutable runtime state: FSM state, observations, warnings |
| `TraceStore` | `agent/trace.py` | In-memory store of all `Trace` objects, keyed by `traceId` |
| `ToolRegistry` | `tools/registry.py` | Holds all registered tools; the agent's only way to call a tool |
| `BaseTool` | `tools/base.py` | Abstract contract every tool must satisfy |
| `routes.py` | `api/routes.py` | Thin HTTP adapter; no business logic |

---

## 3. Agent Workflow

```
User request
    │
    ▼
AgentRunner._extract_invoice_id()
    │ ── MISSING / INVALID ──▶ return structured error immediately
    │
    ▼
AgentContext(state=INIT)  +  Trace created
    │
    ▼  ◀──────────────────────────────────────────────────┐
Planner.next_action(ctx)                                  │
    │ ── None (terminal state) ──▶ exit loop              │
    │                                                     │
    ▼                                                     │
ToolRegistry.execute(tool_name, input)                    │
    │                                                     │
    ├── success ──▶ ctx.observations[key] = result        │
    │              trace step marked "success"  ──────────┘
    │
    ├── PolicyNotFoundError (recoverable)
    │       ctx.warnings.append(msg)
    │       ctx.state = POLICY_FETCHED  (skip ahead)  ────┘
    │
    ├── InvoiceNotFoundError (unrecoverable)
    │       return error result immediately
    │
    └── ToolExecutionError
            if invoice not yet fetched → unrecoverable
            else → warn and set state = DONE
    │
    ▼
_build_answer(ctx)  →  final human-readable string
    │
    ▼
Trace saved, AgentResult returned
```

---

## 4. Tool Registration and Calling

Tools are registered at application startup in `api/routes.py`:

```python
registry = ToolRegistry()
registry.register(InvoiceLookupTool())
registry.register(POLookupTool())
registry.register(PolicyLookupTool())
registry.register(DraftEmailTool())
```

The agent **never imports a tool class directly**. All calls go through:

```python
result = registry.execute(tool_name, input_dict)
```

`ToolRegistry.execute()` looks up the tool by name, calls `tool.execute(input)`, and passes through any `AgentError` subclasses unchanged. Unexpected exceptions are wrapped into `ToolExecutionError`.

Every tool implements the `BaseTool` ABC with three members: `name`, `description`, and `execute(input_data) -> dict`.

---

## 5. How Observations Update Agent State

After each successful tool call, the runner stores the result in `ctx.observations` under a short key:

| Tool | Key |
|------|-----|
| `invoice_lookup` | `ctx.observations["invoice"]` |
| `po_lookup` | `ctx.observations["po"]` |
| `policy_lookup` | `ctx.observations["policy"]` |
| `draft_email` | `ctx.observations["email"]` |

The Planner's guard functions read from `ctx.observations` to decide which transition to fire next. For example, the guard that skips to `PAID` reads `ctx.observations["invoice"]["status"]`. This is how new observations organically drive the execution forward without any central dispatcher.

---

## 6. Planner: Finite State Machine

The Planner is a pure FSM. Its entire logic lives in `TRANSITION_TABLE`, a dict mapping each `AgentState` to an ordered list of `Transition` objects:

```
INIT
 └─► invoice_lookup ─► INVOICE_FETCHED
                             │
                 ┌───────────┼───────────────────┐
           [paid]▼      [no poId]▼          [default]▼
              PAID    policy_lookup ─►   po_lookup ─► PO_FETCHED
                      POLICY_FETCHED          │
                             ▲         policy_lookup ─► POLICY_FETCHED
                             │                              │
                             └──────────────────── draft_email ─► DONE
```

Guards are evaluated top-to-bottom; the first matching `Transition` fires. This design means:
- Adding a new tool = one new `Transition` entry.
- The `Planner` class itself never changes.
- The full state space is inspectable as a directed graph.

Terminal states (`DONE`, `PAID`, `ERROR`) immediately halt the loop.

---

## 7. Execution Trace Storage

Each `Trace` contains an ordered list of `TraceStep` objects. Every step records:

```json
{
  "stepId": "step-001",
  "stepName": "invoice_lookup",
  "toolName": "invoice_lookup",
  "input":  { "invoiceId": "INV-1001" },
  "output": { "status": "blocked", "blockReason": "PO_AMOUNT_MISMATCH", "..." },
  "status": "success",
  "error":  null,
  "startedAt": "2026-05-18T10:00:00.123Z",
  "durationMs": 3
}
```

Traces are stored in `TraceStore`, an in-memory `dict[traceId → Trace]`. The `traceId` is returned in every `/agent/run` response so the client can fetch the full trace via `GET /agent/traces/{traceId}`.

---

## 8. Error Handling Strategy

All errors are structured and carry `errorCode`, `message`, and `recoverable`:

| Error | Code | Recoverable | Behaviour |
|-------|------|-------------|-----------|
| No invoice ID in text | `MISSING_INVOICE_ID` | true | Return immediately, no tool calls |
| ID fails `INV-\d+` pattern | `INVALID_INVOICE_FORMAT` | true | Return immediately, no tool calls |
| Invoice not in data | `INVOICE_NOT_FOUND` | false | Return immediately after first tool call |
| Policy not in data | `POLICY_NOT_FOUND` | true | Warn, skip to next state, return partial answer |
| Any other tool failure | `TOOL_EXECUTION_ERROR` | true | Warn if invoice already fetched; else unrecoverable |

The API always returns a consistent shape. On error, `status` is `"error"` and an `error` object is included alongside `finalAnswer` (which repeats the human-readable message).

---

## 9. Guardrails and Current Limitations

**Guardrails in place:**
- Invoice ID extraction uses a strict regex (`INV-\d+`) before any tool is called.
- The FSM prevents tool calls in the wrong order (e.g. PO lookup before invoice lookup).
- Recoverable errors produce partial answers instead of hard failures.
- The registry wraps all unexpected exceptions so raw stack traces never reach the API response.

**Known limitations of this prototype:**
- The planner is rule-based; it cannot handle ambiguous requests or multi-invoice queries.
- `TraceStore` is in-memory; all traces are lost on server restart.
- No authentication or authorisation on any endpoint.
- Invoice ID extraction relies on simple regex; natural-language variations may be missed.
- No rate limiting or request validation beyond Pydantic/Flask type coercion.

---

## 10. Extension Path to Production

### Real LLM Planner
Replace `Planner.next_action()` with a call to Claude or GPT-4. Pass the current `AgentContext` (serialised) plus the tool registry's schema list as the system prompt. Parse the model's `tool_use` response to get the next `Action`. The runner loop, tool registry, and trace system remain unchanged.

### Real ERP / SAP APIs
Each tool's `execute()` method becomes an HTTP call to the real system (SAP RFC, REST, or OData). Add retry logic with exponential back-off and a circuit breaker. Tool inputs/outputs stay the same shape, so no changes to the agent core are needed.

### Authentication and Authorisation
Add a JWT middleware layer in front of all API routes. Store `userId` and `roles` in `AgentContext`. In each tool's `execute()`, enforce row-level access (e.g. a user may only look up invoices assigned to their cost centre). The `TraceStore` records `userId` alongside every trace.

### Audit Log
Replace the in-memory `TraceStore` with an append-only store (PostgreSQL with insert-only policy, or S3 + Athena). Every `TraceStep` write is a new row; no updates or deletes are permitted. This gives a tamper-evident audit trail required by finance compliance.

### Production Deployment
- Containerise with Docker (one image for backend, one for frontend via nginx).
- Use `gunicorn` with multiple workers in front of Flask.
- Store secrets (API keys, DB credentials) in environment variables or a vault — never in code.
- Run behind a reverse proxy (nginx or a cloud load balancer) with TLS termination.

### Monitoring and Observability
- Instrument every `TraceStep` with an OpenTelemetry span (`traceId` maps to the OTel trace context).
- Export spans to Jaeger or Grafana Tempo.
- Emit a structured log line per agent run (invoice ID, state, duration, error code if any).
- Alert on `TOOL_EXECUTION_ERROR` rate > threshold and on p99 agent run latency.
