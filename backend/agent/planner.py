"""
Planner — implemented as a Finite State Machine.

The entire planning logic lives in TRANSITION_TABLE.
Each entry maps an AgentState to an ordered list of Transitions.
A Transition has:
  - guard      : predicate on AgentContext (defaults to always-true)
  - tool_name  : tool to call (empty = pure state jump, no tool)
  - next_state : state to move to when this transition fires
  - build_input: builds the dict passed to the tool

The planner evaluates guards top-to-bottom and fires the first match.
Adding a new tool = adding one Transition; the planner core never changes.
"""
from dataclasses import dataclass, field
from typing import Callable

from .context import AgentContext, AgentState, TERMINAL_STATES


@dataclass
class Action:
    tool_name: str
    input: dict


@dataclass
class Transition:
    next_state: AgentState
    tool_name: str = ""
    guard: Callable[[AgentContext], bool] = field(default=lambda _: True)
    build_input: Callable[[AgentContext], dict] = field(default=lambda _: {})


# ---------------------------------------------------------------------------
# Transition table
# ---------------------------------------------------------------------------
def _invoice(ctx: AgentContext) -> dict:
    return ctx.observations.get("invoice", {})


TRANSITION_TABLE: dict[AgentState, list[Transition]] = {

    AgentState.INIT: [
        Transition(
            tool_name="invoice_lookup",
            next_state=AgentState.INVOICE_FETCHED,
            build_input=lambda ctx: {"invoiceId": ctx.invoice_id},
        ),
    ],

    AgentState.INVOICE_FETCHED: [
        # Guard 1: invoice is already paid → no further action
        Transition(
            next_state=AgentState.PAID,
            guard=lambda ctx: _invoice(ctx).get("status") == "paid",
        ),
        # Guard 2: invoice has no PO reference → skip PO lookup
        Transition(
            tool_name="policy_lookup",
            next_state=AgentState.POLICY_FETCHED,
            guard=lambda ctx: not _invoice(ctx).get("poId"),
            build_input=lambda ctx: {
                "blockReason": _invoice(ctx).get("blockReason", "")
            },
        ),
        # Default: fetch the linked PO
        Transition(
            tool_name="po_lookup",
            next_state=AgentState.PO_FETCHED,
            build_input=lambda ctx: {"poId": _invoice(ctx)["poId"]},
        ),
    ],

    AgentState.PO_FETCHED: [
        Transition(
            tool_name="policy_lookup",
            next_state=AgentState.POLICY_FETCHED,
            build_input=lambda ctx: {
                "blockReason": _invoice(ctx).get("blockReason", "")
            },
        ),
    ],

    AgentState.POLICY_FETCHED: [
        Transition(
            tool_name="draft_email",
            next_state=AgentState.DONE,
            build_input=lambda ctx: {
                "invoiceId":        _invoice(ctx)["invoiceId"],
                "vendor":           _invoice(ctx)["vendor"],
                "amount":           _invoice(ctx)["amount"],
                "currency":         _invoice(ctx)["currency"],
                "blockReason":      _invoice(ctx).get("blockReason"),
                "poOwner":          ctx.observations.get("po", {}).get("owner"),
                "policy":           ctx.observations.get("policy", {}).get("policy"),
                "recommendedAction": ctx.observations.get("policy", {}).get("recommendedAction"),
            },
        ),
    ],
}


class Planner:
    def next_action(self, ctx: AgentContext) -> Action | None:
        """
        Return the next Action to execute, or None to stop.
        Mutates ctx.state as transitions fire.
        """
        if ctx.state in TERMINAL_STATES:
            return None

        for transition in TRANSITION_TABLE.get(ctx.state, []):
            if transition.guard(ctx):
                ctx.state = transition.next_state
                if not transition.tool_name:
                    # Pure state jump — recurse to resolve the next real action
                    return self.next_action(ctx)
                return Action(
                    tool_name=transition.tool_name,
                    input=transition.build_input(ctx),
                )

        # No transition matched → treat as completed
        ctx.state = AgentState.DONE
        return None
