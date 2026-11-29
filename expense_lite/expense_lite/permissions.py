import frappe


def get_expense_claim_permission_query_conditions(user=None):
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
    if is_approver:
        return f"`tabExpense Claim`.`approver` = {escaped_user}"
    if is_user:
        return f"`tabExpense Claim`.`employee` = {escaped_user}"

    return "1=0"


def has_expense_claim_permission(doc, ptype="read", user=None):
    if not user:
        user = frappe.session.user

    if user == "Administrator" or "System Manager" in frappe.get_roles(user):
        return True

    if doc.employee == user:
        if ptype in ("read", "print", "email"):
            return True
        if ptype in ("write", "submit") and doc.docstatus == 0:
            return True
        return False

    if doc.approver == user:
        if ptype in ("read", "print", "email"):
            return True
        if ptype == "write" and doc.docstatus == 1 and doc.status == "Pending":
            return True

    return False

