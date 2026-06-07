"""
API routes using Flask (no external install needed).
  POST /agent/run
  GET  /agent/traces/<trace_id>
  GET  /agent/health
"""
from flask import Blueprint, request, jsonify

from agent.runner import AgentRunner
from agent.trace import TraceStore
from tools.registry import ToolRegistry
from tools.invoice_lookup import InvoiceLookupTool
from tools.po_lookup import POLookupTool
from tools.policy_lookup import PolicyLookupTool
from tools.draft_email import DraftEmailTool

bp = Blueprint("agent", __name__)

# Singletons
_trace_store = TraceStore()
_registry = ToolRegistry()
_registry.register(InvoiceLookupTool())
_registry.register(POLookupTool())
_registry.register(PolicyLookupTool())
_registry.register(DraftEmailTool())
_runner = AgentRunner(registry=_registry, trace_store=_trace_store)


@bp.post("/agent/run")
def run_agent():
    body = request.get_json(force=True, silent=True) or {}
    user_request = body.get("userRequest", "")
    result = _runner.run(user_request)
    resp = {
        "status": result.status,
        "finalAnswer": result.final_answer,
        "actions": result.actions,
        "traceId": result.trace_id,
    }
    if result.error:
        resp["error"] = result.error
    return jsonify(resp)


@bp.get("/agent/traces/<trace_id>")
def get_trace(trace_id: str):
    trace = _trace_store.get(trace_id)
    if trace is None:
        return jsonify({"error": f"Trace '{trace_id}' not found."}), 404
    return jsonify(trace.to_dict())


@bp.get("/agent/health")
def health():
    return jsonify({"status": "ok", "tools": _registry.list_tools()})
