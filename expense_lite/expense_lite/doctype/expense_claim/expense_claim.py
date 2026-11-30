import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, getdate, today


class ExpenseClaim(Document):
    def validate(self):
        self.validate_users()
        self.validate_items()
        self.calculate_total()

    def validate_users(self):
        if self.employee and self.approver and self.employee == self.approver:
            frappe.throw(
                _("Employee and approver cannot be the same user."),
                frappe.ValidationError,
            )

    def validate_items(self):
        if not self.items:
            frappe.throw(_("Please add at least one expense item."))

        today_date = getdate(today())
        category_cache = {}

        for row in self.items:
            amount = flt(row.amount)

            if amount <= 0:
                frappe.throw(
                    _("Row #{0}: Amount must be greater than 0.").format(row.idx),
                    frappe.ValidationError,
                )

            # Check category limit
            if row.category not in category_cache:
                category_cache[row.category] = flt(
                    frappe.db.get_value("Expense Category", row.category, "max_amount")
                )
            max_limit = category_cache[row.category]

            if max_limit and amount > max_limit:
                frappe.throw(
                    _(
                        "Row #{0}: Amount ({1}) exceeds max limit of {2} allowed for category '{3}'."
                    ).format(row.idx, amount, max_limit, row.category),
                    frappe.ValidationError,
                )

            # Disallow future dates
            if row.expense_date and getdate(row.expense_date) > today_date:
                frappe.throw(
                    _("Row #{0}: Expense date cannot be in the future.").format(row.idx),
                    frappe.ValidationError,
                )

            # Receipt required for amounts above 500
            if amount > 500 and not row.get("receipt"):
                frappe.throw(
                    _("Row #{0}: Receipt attachment is required for expenses above ₹500.").format(
                        row.idx
                    ),
                    frappe.ValidationError,
                )

    def calculate_total(self):
        total = sum(flt(item.amount) for item in self.items or [])
        self.total_amount = total

    def on_submit(self):
        self.db_set("status", "Pending")
        self.status = "Pending"

        # notify approver via realtime
        if self.approver:
            frappe.publish_realtime(
                event="expense_claim_submitted",
                message={
                    "claim_name": self.name,
                    "employee": self.employee,
                    "total_amount": self.total_amount,
                },
                user=self.approver,
            )

    @frappe.whitelist()
    def approve(self):
        self.check_approver_access()
        if self.docstatus != 1 or self.status != "Pending":
            frappe.throw(_("Only submitted pending claims can be approved."))

        self.db_set("status", "Approved")
        self.status = "Approved"
        return {"status": "Approved"}

    @frappe.whitelist()
    def reject(self, reason=None):
        self.check_approver_access()
        if self.docstatus != 1 or self.status != "Pending":
            frappe.throw(_("Only submitted pending claims can be rejected."))

        if not reason or not reason.strip():
            frappe.throw(_("Please provide a reason for rejection."))

        reason = reason.strip()
        self.db_set("status", "Rejected")
        self.db_set("rejection_reason", reason)
        self.status = "Rejected"
        self.rejection_reason = reason
        return {"status": "Rejected"}

    def check_approver_access(self):
        user = frappe.session.user
        if user != self.approver and "System Manager" not in frappe.get_roles(user):
            frappe.throw(
                _("You are not authorized to approve or reject this claim."),
                frappe.PermissionError,
            )

