# AI Agent Task Runner

A full-stack prototype of an AI Agent that investigates invoice payment status for finance operations users.

---

## Project Structure

```
agent-task-runner/
├── backend/
│   ├── api/
│   │   └── routes.py          # Flask Blueprint — POST /agent/run, GET /agent/traces/<id>
│   ├── agent/
│   │   ├── runner.py          # AgentRunner — main orchestration loop
│   │   ├── planner.py         # FSM Planner — transition table, no if-chain
│   │   ├── context.py         # AgentContext + AgentState enum
│   │   ├── trace.py           # TraceStep, Trace, TraceStore
│   │   └── errors.py          # Structured error classes
│   ├── tools/
│   │   ├── base.py            # BaseTool ABC
│   │   ├── registry.py        # ToolRegistry
│   │   ├── invoice_lookup.py
│   │   ├── po_lookup.py
│   │   ├── policy_lookup.py
│   │   └── draft_email.py
│   ├── data/
│   │   ├── invoices.json
│   │   ├── purchase_orders.json
│   │   └── policies.json
│   ├── tests/
│   │   └── test_agent.py      # 11 test cases
│   ├── main.py                # Flask app entry point
│   └── requirements.txt
├── frontend/
│   ├── public/index.html
│   └── src/
│       ├── api/agent.ts       # API client
│       ├── hooks/useAgent.ts  # State management hook
│       ├── types/index.ts     # TypeScript types
│       ├── components/
│       │   ├── RequestForm.tsx
│       │   ├── AnswerPanel.tsx
│       │   └── TracePanel.tsx
│       ├── App.tsx
│       └── index.tsx
├── README.md
└── ARCHITECTURE.md
```

---

## Prerequisites

| Tool | Version |
|------|---------|
| Python | 3.12+ |
| Node.js | 18+ |
| npm | 9+ |

---

## Setup & Run

### 1. Backend

```bash
cd backend

# (Optional) Create a virtual environment
python -m venv venv
venv\Scripts\activate       # Windows
# source venv/bin/activate  # Mac/Linux

# Install dependencies
pip install -r requirements.txt

# Start the server
python main.py
```

Backend runs at **http://localhost:8000**

Verify:
```
GET http://localhost:8000/agent/health
```

---

### 2. Frontend

```bash
cd frontend
npm install
npm start
```

Frontend runs at **http://localhost:3000**

---

## API Reference

### POST /agent/run

```json
// Request
{ "userRequest": "Please check invoice INV-1001. Why is it not paid yet?" }

// Response
{
  "status": "completed",
  "finalAnswer": "Invoice INV-1001 from ABC Logistics ...",
  "actions": [
    { "type": "invoice_lookup", "status": "success" },
    { "type": "po_lookup",      "status": "success" },
    { "type": "policy_lookup",  "status": "success" },
    { "type": "draft_email",    "status": "success" }
  ],
  "traceId": "trace-a1b2c3d4"
}
```

### GET /agent/traces/{traceId}

Returns the full structured execution trace including all tool inputs, outputs, timestamps, and durations.

---

## Running Tests

```bash
cd backend
python -m pytest tests/test_agent.py -v
```

Expected: **11 tests pass**

Test cases covered:

| # | Case |
|---|------|
| 1 | INV-1001 blocked — PO amount mismatch |
| 2 | INV-1002 pending approval |
| 3 | INV-1003 paid — no further action |
| 4 | INV-9999 not found |
| 5 | Missing invoice ID |
| 6 | Simulated policy lookup failure (partial answer) |
| 7 | Invalid invoice format (INV-ABC) |
| 8 | Lowercase invoice ID normalisation |
| 9 | Extra whitespace in request |
| 10 | Empty request |
| 11 | Trace saved and retrievable with all steps |

---

## Example Queries to Try

```
Please check invoice INV-1001. Why is it not paid yet?
Check invoice INV-1002
What is the status of invoice INV-1003?
Check invoice INV-9999
Why is my invoice not paid?
```
