from agent.errors import ToolExecutionError
from db import get_connection
from .base import BaseTool


class POLookupTool(BaseTool):
    name = "po_lookup"
    description = "Look up a Purchase Order by ID. Returns PO amount, currency, owner, and status."

    def execute(self, input_data: dict) -> dict:
        po_id = input_data.get("poId", "").strip().upper()
        with get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM purchase_orders WHERE po_id = ?", (po_id,)
            ).fetchone()
        if row is None:
            raise ToolExecutionError("po_lookup", f"PO '{po_id}' not found.")
        return {
            "poId":     row["po_id"],
            "amount":   row["amount"],
            "currency": row["currency"],
            "owner":    row["owner"],
            "status":   row["status"],
        }
