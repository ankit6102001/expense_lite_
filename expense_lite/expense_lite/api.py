import frappe
from frappe import _


@frappe.whitelist()
def get_my_claims(status=None):
    """
    Returns the logged-in user's claims with:
    - name
    - claim_date
    - total_amount
    - status

    Respects permissions: only returns claims where employee == logged-in user.
    Optionally filters by status ('Draft', 'Pending', 'Approved', 'Rejected').
    """
    user = frappe.session.user

    if not user or user == "Guest":
        frappe.throw(_("Authentication required to view claims."), frappe.AuthenticationError)

    filters = {"employee": user}

    if status:
        valid_statuses = ["Draft", "Pending", "Approved", "Rejected"]
        if status not in valid_statuses:
            frappe.throw(
                _("Invalid status '{0}'. Valid options are: {1}").format(
                    status, ", ".join(valid_statuses)
                ),
                frappe.ValidationError,
            )
        filters["status"] = status

    claims = frappe.get_all(
        "Expense Claim",
        filters=filters,
        fields=["name", "claim_date", "total_amount", "status"],
        order_by="claim_date desc, creation desc",
    )

    return claims
