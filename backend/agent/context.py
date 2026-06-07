"""
AgentContext holds all runtime state for a single agent run:
  - the original user request
  - extracted invoice ID
  - current FSM state
  - accumulated observations from tool calls
  - non-fatal warnings collected during the run
"""
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class AgentState(Enum):
    INIT             = "init"
    INVOICE_FETCHED  = "invoice_fetched"
    PO_FETCHED       = "po_fetched"
    POLICY_FETCHED   = "policy_fetched"
    DONE             = "done"
    PAID             = "paid"    # terminal — invoice already paid
    ERROR            = "error"   # terminal — unrecoverable failure


TERMINAL_STATES = {AgentState.DONE, AgentState.PAID, AgentState.ERROR}


@dataclass
class AgentContext:
    user_request: str
    invoice_id: str | None = None
    state: AgentState = AgentState.INIT
    # Keyed by tool name, e.g. observations["invoice"], observations["po"]
    observations: dict[str, Any] = field(default_factory=dict)
    # Non-fatal issues collected during the run (e.g. policy not found)
    warnings: list[str] = field(default_factory=list)
