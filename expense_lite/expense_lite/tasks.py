import frappe
from frappe import _
from frappe.utils import add_days, getdate, nowdate


def send_pending_claims_reminder():
    """
    Daily scheduled job:
    Notifies approvers about claims that have been pending for more than 3 days.
    """
    three_days_ago = add_days(nowdate(), -3)

    pending_claims = frappe.get_all(
        "Expense Claim",
        filters={
            "status": "Pending",
            "docstatus": 1,
            "modified": ["<", three_days_ago],
        },
        fields=["name", "employee", "approver", "total_amount", "claim_date", "modified"],
    )

    if not pending_claims:
        return

    # Group claims by approver
    approver_claims = {}
    for claim in pending_claims:
        approver = claim.get("approver")
        if approver:
            approver_claims.setdefault(approver, []).append(claim)

    for approver, claims in approver_claims.items():
        claim_list_text = "<br>".join(
            [
                f"• <b>{c.name}</b> by {c.employee} ({frappe.format_value(c.total_amount, {'fieldtype': 'Currency'})})"
                for c in claims
            ]
        )

        message = _(
            "Hello,<br><br>The following expense claims have been pending your approval for more than 3 days:<br><br>{0}<br><br>Please review and approve/reject them at your earliest convenience."
        ).format(claim_list_text)

        frappe.sendmail(
            recipients=[approver],
            subject=_("Reminder: {0} Pending Expense Claims Awaiting Approval").format(len(claims)),
            message=message,
            now=True,
        )
