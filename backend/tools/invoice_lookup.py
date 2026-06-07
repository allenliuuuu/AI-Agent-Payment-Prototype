from agent.errors import InvoiceNotFoundError
from db import get_connection
from .base import BaseTool


class InvoiceLookupTool(BaseTool):
    name = "invoice_lookup"
    description = "Look up an invoice by ID. Returns invoice details including status, amount, and block reason."

    def execute(self, input_data: dict) -> dict:
        invoice_id = input_data.get("invoiceId", "").strip().upper()
        with get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM invoices WHERE invoice_id = ?", (invoice_id,)
            ).fetchone()
        if row is None:
            raise InvoiceNotFoundError(invoice_id)
        return {
            "invoiceId":   row["invoice_id"],
            "vendor":      row["vendor"],
            "amount":      row["amount"],
            "currency":    row["currency"],
            "status":      row["status"],
            "poId":        row["po_id"],
            "blockReason": row["block_reason"],
        }
