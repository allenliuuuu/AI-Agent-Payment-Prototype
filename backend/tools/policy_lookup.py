from agent.errors import PolicyNotFoundError
from db import get_connection
from .base import BaseTool


class PolicyLookupTool(BaseTool):
    name = "policy_lookup"
    description = "Look up the finance policy for a given block reason. Returns policy text and recommended action."

    def execute(self, input_data: dict) -> dict:
        block_reason = input_data.get("blockReason", "").strip().upper()
        with get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM policies WHERE block_reason = ?", (block_reason,)
            ).fetchone()
        if row is None:
            raise PolicyNotFoundError(block_reason)
        return {
            "blockReason":       row["block_reason"],
            "policy":            row["policy"],
            "recommendedAction": row["recommended_action"],
        }
