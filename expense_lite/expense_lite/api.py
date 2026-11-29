import frappe
from frappe import _


@frappe.whitelist()
def get_my_claims(status=None):
    user = frappe.session.user
    if not user or user == "Guest":
        frappe.throw(_("Authentication required"), frappe.AuthenticationError)

    filters = {"employee": user}

    if status:
        allowed = {"Draft", "Pending", "Approved", "Rejected"}
        if status not in allowed:
            frappe.throw(_("Invalid status filter"))
        filters["status"] = status

    return frappe.get_all(
        "Expense Claim",
        filters=filters,
        fields=["name", "claim_date", "total_amount", "status"],
        order_by="claim_date desc, creation desc",
    )

