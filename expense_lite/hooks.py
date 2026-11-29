app_name = "expense_lite"
app_title = "Expense Lite"
app_publisher = "Ankit Chaubey"
app_description = "Expense Claim management app built on Frappe Framework"
app_email = "ankit@example.com"
app_license = "mit"

# Includes in <head>
# ------------------

# Installation & Migration
# ------------------------
after_install = "expense_lite.expense_lite.setup.setup_roles_and_permissions"
after_migrate = "expense_lite.expense_lite.setup.setup_roles_and_permissions"

# Document Events / Permissions
# ------------------------------
permission_query_conditions = {
    "Expense Claim": "expense_lite.expense_lite.permissions.get_expense_claim_permission_query_conditions",
}

has_permission = {
    "Expense Claim": "expense_lite.expense_lite.permissions.has_expense_claim_permission",
}

# Scheduled Tasks
# ---------------
scheduler_events = {
    "daily": [
        "expense_lite.expense_lite.tasks.send_pending_claims_reminder",
    ],
}
