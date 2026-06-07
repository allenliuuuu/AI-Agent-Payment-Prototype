from .base import BaseTool


class DraftEmailTool(BaseTool):
    name = "draft_email"
    description = "Generate a draft email to the PO owner requesting action. Does NOT send the email."

    def execute(self, input_data: dict) -> dict:
        invoice_id      = input_data.get("invoiceId", "")
        vendor          = input_data.get("vendor", "")
        amount          = input_data.get("amount", "")
        currency        = input_data.get("currency", "")
        block_reason    = input_data.get("blockReason", "")
        po_owner        = input_data.get("poOwner", "")
        recommended     = input_data.get("recommendedAction", "Please review and take action.")

        # Derive a friendly first name from the email address
        first_name = po_owner.split("@")[0].split(".")[0].capitalize() if po_owner else "Team"

        subject = f"Action needed: {block_reason.replace('_', ' ').title()} for {invoice_id}"

        body = (
            f"Hi {first_name},\n\n"
            f"Invoice {invoice_id} from vendor {vendor} "
            f"({amount} {currency}) is currently blocked.\n\n"
            f"Block reason: {block_reason.replace('_', ' ')}.\n\n"
            f"Required action: {recommended}\n\n"
            f"Please review and let us know how you would like to proceed.\n\n"
            f"Best regards,\n"
            f"Finance Operations Team"
        )

        return {
            "to": po_owner,
            "subject": subject,
            "body": body,
        }
