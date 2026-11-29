import frappe


def get_expense_claim_permission_query_conditions(user=None):
    """
    Ensures that in List Views, Report Views, and standard REST API queries:
    - Expense User sees only their own claims (employee == session.user)
    - Expense Approver sees only claims where they are the approver (approver == session.user)
    - Users having both roles see claims where they are either employee or approver
    - System Managers see all claims
    """
    if not user:
        user = frappe.session.user

    if user == "Administrator" or "System Manager" in frappe.get_roles(user):
        return ""

    escaped_user = frappe.db.escape(user)
    roles = frappe.get_roles(user)
    is_user = "Expense User" in roles
    is_approver = "Expense Approver" in roles

    if is_user and is_approver:
        return f"(`tabExpense Claim`.`employee` = {escaped_user} OR `tabExpense Claim`.`approver` = {escaped_user})"
    elif is_approver:
        return f"`tabExpense Claim`.`approver` = {escaped_user}"
    elif is_user:
        return f"`tabExpense Claim`.`employee` = {escaped_user}"

    # Default fallback: cannot see any claims
    return "1=0"


def has_expense_claim_permission(doc, ptype="read", user=None):
    """
    Enforces document-level access permissions on forms and REST API detail endpoints.
    """
    if not user:
        user = frappe.session.user

    if user == "Administrator" or "System Manager" in frappe.get_roles(user):
        return True

    # User can view and edit their own claim (if docstatus == 0)
    if doc.employee == user:
        if ptype in ("read", "print", "email"):
            return True
        if ptype in ("write", "submit") and doc.docstatus == 0:
            return True
        if ptype in ("write", "submit") and doc.docstatus != 0:
            return False

    # Approver can view and write/approve/reject submitted claims
    if doc.approver == user:
        if ptype in ("read", "print", "email"):
            return True
        if ptype == "write" and doc.docstatus == 1 and doc.status == "Pending":
            return True

    return False
