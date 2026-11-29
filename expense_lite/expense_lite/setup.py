import frappe


def setup_roles_and_permissions():
    """
    Ensures standard roles 'Expense User' and 'Expense Approver' exist upon app installation.
    """
    roles = [
        {"role_name": "Expense User", "desk_access": 1},
        {"role_name": "Expense Approver", "desk_access": 1},
    ]

    for role_data in roles:
        if not frappe.db.exists("Role", role_data["role_name"]):
            role = frappe.new_doc("Role")
            role.role_name = role_data["role_name"]
            role.desk_access = role_data["desk_access"]
            role.insert(ignore_permissions=True)
