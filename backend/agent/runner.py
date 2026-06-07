"""
AgentRunner — orchestrates the full agent execution loop.

Flow:
  1. Extract & validate invoice ID from user request
  2. Create AgentContext + Trace
  3. Loop: ask Planner for next action → execute via ToolRegistry → observe
  4. Handle errors: unrecoverable → stop; recoverable → warn and continue
  5. Build final answer from accumulated observations
  6. Persist trace and return result
"""
import re
from dataclasses import dataclass

from .context import AgentContext, AgentState, TERMINAL_STATES
from .errors import (
    AgentError,
    InvoiceNotFoundError,
    InvalidInvoiceFormatError,
    MissingInvoiceIdError,
    PolicyNotFoundError,
    ToolExecutionError,
)
from .planner import Planner
from .trace import Trace, TraceStore
from tools.registry import ToolRegistry

# Matches INV- followed by one or more digits (case-insensitive in extraction)
_INVOICE_RE = re.compile(r"\bINV-\d+\b", re.IGNORECASE)
_VALID_FORMAT_RE = re.compile(r"^INV-\d+$", re.IGNORECASE)


@dataclass
class AgentResult:
    status: str
    final_answer: str
    actions: list[dict]
    trace_id: str
    error: dict | None = None


class AgentRunner:
    def __init__(self, registry: ToolRegistry, trace_store: TraceStore):
        self._registry = registry
        self._store = trace_store
        self._planner = Planner()

    # ------------------------------------------------------------------
    # Public entry point
    # ------------------------------------------------------------------
    def run(self, user_request: str) -> AgentResult:
        trace = self._store.create(user_request)

        # Step 1 — extract and validate invoice ID
        try:
            invoice_id = self._extract_invoice_id(user_request)
        except AgentError as exc:
            return self._error_result(trace, exc)

        ctx = AgentContext(user_request=user_request, invoice_id=invoice_id)

        # Step 2 — execution loop
        while ctx.state not in TERMINAL_STATES:
            action = self._planner.next_action(ctx)
            if action is None:
                break

            step = trace.begin_step(action.tool_name, action.input)
            try:
                result = self._registry.execute(action.tool_name, action.input)
                # Store observation under a short key derived from tool name
                obs_key = action.tool_name.replace("_lookup", "").replace("draft_", "")
                ctx.observations[obs_key] = result
                step.complete(result)

            except InvoiceNotFoundError as exc:
                step.fail(exc.message)
                return self._error_result(trace, exc)

            except PolicyNotFoundError as exc:
                # Recoverable: record warning and move on without policy data
                step.fail(exc.message)
                ctx.warnings.append(exc.message)
                ctx.state = AgentState.POLICY_FETCHED   # advance past policy step

            except ToolExecutionError as exc:
                step.fail(exc.message)
                ctx.warnings.append(exc.message)
                # If invoice hasn't been fetched yet, this is unrecoverable
                if "invoice" not in ctx.observations:
                    return self._error_result(trace, exc)
                ctx.state = AgentState.DONE

            except AgentError as exc:
                step.fail(exc.message)
                return self._error_result(trace, exc)

        # Step 3 — build final answer
        final_answer = self._build_answer(ctx)
        trace.final_answer = final_answer
        trace.status = "completed"

        actions = [
            {"type": s.tool_name, "status": s.status}
            for s in trace.steps
        ]

        return AgentResult(
            status="completed",
            final_answer=final_answer,
            actions=actions,
            trace_id=trace.trace_id,
        )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _extract_invoice_id(self, text: str) -> str:
        """Extract invoice ID from free text; raise structured errors on failure."""
        text = text.strip()
        if not text:
            raise MissingInvoiceIdError()

        matches = _INVOICE_RE.findall(text)
        if not matches:
            # Check whether something resembling INV-xxx was typed but malformed
            rough = re.search(r"\bINV-\S+", text, re.IGNORECASE)
            if rough:
                raise InvalidInvoiceFormatError(rough.group())
            raise MissingInvoiceIdError()

        candidate = matches[0].strip().upper()
        if not _VALID_FORMAT_RE.match(candidate):
            raise InvalidInvoiceFormatError(candidate)

        return candidate

    def _build_answer(self, ctx: AgentContext) -> str:
        """Generate a business-readable final answer from observations."""
        inv = ctx.observations.get("invoice")

        if inv is None:
            return "Unable to retrieve invoice information."

        invoice_id = inv["invoiceId"]
        vendor = inv["vendor"]
        amount = inv["amount"]
        currency = inv["currency"]
        status = inv["status"]

        if ctx.state == AgentState.PAID or status == "paid":
            return (
                f"Invoice {invoice_id} from {vendor} ({amount} {currency}) "
                f"has already been paid. No further action is required."
            )

        po = ctx.observations.get("po")
        policy = ctx.observations.get("policy")
        email = ctx.observations.get("email")

        lines: list[str] = [
            f"Invoice {invoice_id} from {vendor} ({amount} {currency}) "
            f"is currently {status.replace('_', ' ')}."
        ]

        block_reason = inv.get("blockReason")
        if block_reason:
            lines.append(f"Block reason: {block_reason.replace('_', ' ')}.")

        if po:
            lines.append(
                f"Linked PO {po['poId']} has an approved amount of "
                f"{po['amount']} {po['currency']} (owner: {po['owner']})."
            )
            if inv["amount"] > po["amount"]:
                diff = inv["amount"] - po["amount"]
                lines.append(
                    f"The invoice exceeds the PO amount by {diff} {currency}."
                )

        if policy:
            lines.append(f"Policy: {policy['policy']}")
            lines.append(f"Recommended action: {policy['recommendedAction']}")
        elif ctx.warnings:
            lines.append(
                "Note: Policy information could not be retrieved. "
                "Please consult your finance policy manual."
            )

        if email:
            lines.append(
                f"A draft email has been prepared for {email['to']} "
                f"with subject: \"{email['subject']}\"."
            )

        if ctx.warnings:
            lines.append(f"Warnings: {'; '.join(ctx.warnings)}")

        return " ".join(lines)

    def _error_result(self, trace: Trace, exc: AgentError) -> AgentResult:
        trace.status = "error"
        trace.error = exc.to_dict()
        return AgentResult(
            status="error",
            final_answer=exc.message,
            actions=[{"type": s.tool_name, "status": s.status} for s in trace.steps],
            trace_id=trace.trace_id,
            error=exc.to_dict(),
        )
