"""
Test suite for AgentRunner.

Required cases (from assignment):
  1. INV-1001 blocked — PO amount mismatch
  2. INV-1002 pending approval
  3. INV-1003 paid — no further action
  4. INV-9999 not found
  5. Missing invoice ID
  6. Simulated policy lookup failure

Bonus cases:
  7. Invalid invoice ID format
  8. Lowercase invoice ID  (normalisation)
  9. Extra whitespace in request
  10. Empty user request
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from unittest.mock import patch

from agent.runner import AgentRunner
from agent.trace import TraceStore
from agent.errors import PolicyNotFoundError
from tools.registry import ToolRegistry
from tools.invoice_lookup import InvoiceLookupTool
from tools.po_lookup import POLookupTool
from tools.policy_lookup import PolicyLookupTool
from tools.draft_email import DraftEmailTool


# ---------------------------------------------------------------------------
# Fixture
# ---------------------------------------------------------------------------
@pytest.fixture
def runner():
    registry = ToolRegistry()
    registry.register(InvoiceLookupTool())
    registry.register(POLookupTool())
    registry.register(PolicyLookupTool())
    registry.register(DraftEmailTool())
    return AgentRunner(registry=registry, trace_store=TraceStore())


# ---------------------------------------------------------------------------
# Required test cases
# ---------------------------------------------------------------------------
def test_inv1001_blocked_po_mismatch(runner):
    """Case 1: INV-1001 is blocked due to PO amount mismatch."""
    result = runner.run("Please check invoice INV-1001. Why is it not paid yet?")

    assert result.status == "completed"
    assert "INV-1001" in result.final_answer
    assert "PO_AMOUNT_MISMATCH" in result.final_answer or "po amount" in result.final_answer.lower()

    tool_types = [a["type"] for a in result.actions]
    assert "invoice_lookup" in tool_types
    assert "po_lookup" in tool_types
    assert "policy_lookup" in tool_types
    assert "draft_email" in tool_types

    assert all(a["status"] == "success" for a in result.actions)


def test_inv1002_pending_approval(runner):
    """Case 2: INV-1002 is pending approval."""
    result = runner.run("Check invoice INV-1002")

    assert result.status == "completed"
    assert "INV-1002" in result.final_answer
    assert "pending" in result.final_answer.lower() or "approval" in result.final_answer.lower()

    tool_types = [a["type"] for a in result.actions]
    assert "invoice_lookup" in tool_types
    assert "policy_lookup" in tool_types


def test_inv1003_paid_no_further_action(runner):
    """Case 3: INV-1003 is already paid — agent should stop early."""
    result = runner.run("What is the status of invoice INV-1003?")

    assert result.status == "completed"
    assert "paid" in result.final_answer.lower()

    tool_types = [a["type"] for a in result.actions]
    assert "invoice_lookup" in tool_types
    # Must NOT call policy or email for a paid invoice
    assert "policy_lookup" not in tool_types
    assert "draft_email" not in tool_types


def test_inv9999_not_found(runner):
    """Case 4: INV-9999 does not exist."""
    result = runner.run("Check invoice INV-9999")

    assert result.status == "error"
    assert result.error is not None
    assert result.error["errorCode"] == "INVOICE_NOT_FOUND"
    assert "INV-9999" in result.error["message"]


def test_missing_invoice_id(runner):
    """Case 5: No invoice ID in request."""
    result = runner.run("Why is my invoice not paid?")

    assert result.status == "error"
    assert result.error["errorCode"] == "MISSING_INVOICE_ID"
    assert result.error["recoverable"] is True
    # No tool calls should have been made
    assert result.actions == []


def test_policy_lookup_failure(runner):
    """Case 6: Simulate policy lookup failure — expect partial answer with warning."""
    with patch.object(
        PolicyLookupTool,
        "execute",
        side_effect=PolicyNotFoundError("PO_AMOUNT_MISMATCH"),
    ):
        result = runner.run("Check invoice INV-1001")

    # Should still complete (partial answer)
    assert result.status == "completed"
    assert "policy" in result.final_answer.lower() or "warning" in result.final_answer.lower()

    tool_types = [a["type"] for a in result.actions]
    assert "invoice_lookup" in tool_types
    assert "policy_lookup" in tool_types
    # policy step should be marked error
    policy_step = next(a for a in result.actions if a["type"] == "policy_lookup")
    assert policy_step["status"] == "error"


# ---------------------------------------------------------------------------
# Bonus test cases
# ---------------------------------------------------------------------------
def test_invalid_invoice_format(runner):
    """Bonus: Malformed invoice ID like INV-ABC."""
    result = runner.run("Check invoice INV-ABC please")

    assert result.status == "error"
    assert result.error["errorCode"] == "INVALID_INVOICE_FORMAT"
    assert result.error["recoverable"] is True


def test_lowercase_invoice_id_normalised(runner):
    """Bonus: Lowercase 'inv-1001' should be normalised and work correctly."""
    result = runner.run("please check inv-1001")

    assert result.status == "completed"
    assert "INV-1001" in result.final_answer


def test_extra_whitespace_in_request(runner):
    """Bonus: Leading/trailing whitespace should not cause failures."""
    result = runner.run("   Check invoice INV-1002   ")

    assert result.status == "completed"
    assert "INV-1002" in result.final_answer


def test_empty_request(runner):
    """Bonus: Completely empty request."""
    result = runner.run("")

    assert result.status == "error"
    assert result.error["errorCode"] == "MISSING_INVOICE_ID"


# ---------------------------------------------------------------------------
# Trace integrity
# ---------------------------------------------------------------------------
def test_trace_is_saved_and_retrievable(runner):
    """Trace for a successful run should be stored and contain all steps."""
    result = runner.run("Check INV-1001")

    trace = runner._store.get(result.trace_id)
    assert trace is not None
    assert trace.trace_id == result.trace_id
    assert len(trace.steps) >= 3

    for step in trace.steps:
        d = step.to_dict()
        assert "stepId" in d
        assert "toolName" in d
        assert "input" in d
        assert "startedAt" in d
        assert d["durationMs"] >= 0
