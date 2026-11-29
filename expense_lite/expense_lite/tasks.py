import frappe
from frappe.utils import add_days, nowdate


def send_pending_claims_reminder():
    three_days_ago = add_days(nowdate(), -3)

    pending_claims = frappe.get_all(
        "Expense Claim",
        filters={
            "status": "Pending",
            "docstatus": 1,
            "modified": ["<", three_days_ago],
        },
        fields=["name", "employee", "approver", "total_amount"],
    )

    if not pending_claims:
        return

    # Group pending claims per approver
    by_approver = {}
    for row in pending_claims:
        if row.approver:
            by_approver.setdefault(row.approver, []).append(row)

    for approver, claims in by_approver.items():
        summary_lines = [
            f"- {c.name} ({c.employee}): {c.total_amount}"
            for c in claims
        ]
        body = (
            "Hi,<br><br>"
            "You have expense claims awaiting your review for more than 3 days:<br><br>"
            + "<br>".join(summary_lines)
            + "<br><br>Please check your pending approvals on desk."
        )

        frappe.sendmail(
            recipients=[approver],
            subject=f"Reminder: {len(claims)} expense claims pending approval",
            message=body,
            now=True,
        )

