"""
Structured error types for the agent.
Every error carries errorCode, message, and recoverable flag
so the API can return consistent error shapes.
"""
from dataclasses import dataclass


@dataclass
class AgentError(Exception):
    error_code: str
    message: str
    recoverable: bool = False

    def to_dict(self) -> dict:
        return {
            "errorCode": self.error_code,
            "message": self.message,
            "recoverable": self.recoverable,
        }


class MissingInvoiceIdError(AgentError):
    def __init__(self):
        super().__init__(
            error_code="MISSING_INVOICE_ID",
            message="No invoice ID found in the request. Please include an invoice ID such as INV-1001.",
            recoverable=True,
        )


class InvalidInvoiceFormatError(AgentError):
    def __init__(self, raw: str):
        super().__init__(
            error_code="INVALID_INVOICE_FORMAT",
            message=f"'{raw}' is not a valid invoice ID. Expected format: INV-XXXX (e.g. INV-1001).",
            recoverable=True,
        )


class InvoiceNotFoundError(AgentError):
    def __init__(self, invoice_id: str):
        super().__init__(
            error_code="INVOICE_NOT_FOUND",
            message=f"Invoice {invoice_id} was not found in the system.",
            recoverable=False,
        )


class ToolExecutionError(AgentError):
    def __init__(self, tool_name: str, detail: str):
        super().__init__(
            error_code="TOOL_EXECUTION_ERROR",
            message=f"Tool '{tool_name}' encountered an error: {detail}",
            recoverable=True,
        )


class PolicyNotFoundError(AgentError):
    def __init__(self, block_reason: str):
        super().__init__(
            error_code="POLICY_NOT_FOUND",
            message=f"No policy found for block reason '{block_reason}'. Partial answer returned.",
            recoverable=True,
        )
