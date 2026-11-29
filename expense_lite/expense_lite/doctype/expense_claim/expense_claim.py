import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, getdate, today


class ExpenseClaim(Document):
    def validate(self):
        self.validate_employee_and_approver()
        self.calculate_and_validate_items()

    def validate_employee_and_approver(self):
        """Rule 4: Employee and Approver cannot be the same person."""
        if self.employee and self.approver and self.employee == self.approver:
            frappe.throw(
                _("The employee and the approver cannot be the same person."),
                frappe.ValidationError,
            )

    def calculate_and_validate_items(self):
        """
        Rule 1: Total Amount calculated from items.
        Rule 2: Each item amount must be > 0 and not exceed category max amount.
        Rule 3: Expense Date cannot be in the future.
        Rule 5: Receipt required for items above ₹500.
        """
        if not self.items:
            frappe.throw(_("At least one expense item is required."), frappe.ValidationError)

        total = 0.0
        current_date = getdate(today())

        # Cache category limits to avoid multiple round-trips
        category_limits = {}

        for item in self.items:
            amount = flt(item.amount)

            # Rule 2: Amount > 0
            if amount <= 0:
                frappe.throw(
                    _("Row #{0}: Item amount must be greater than zero.").format(item.idx),
                    frappe.ValidationError,
                )

            # Rule 2: Max amount check
            if item.category not in category_limits:
                category_limits[item.category] = flt(
                    frappe.db.get_value("Expense Category", item.category, "max_amount")
                )
            max_limit = category_limits[item.category]

            if max_limit and amount > max_limit:
                frappe.throw(
                    _(
                        "Row #{0}: Amount ({1}) exceeds the maximum allowed limit ({2}) for category '{3}'."
                    ).format(item.idx, amount, max_limit, item.category),
                    frappe.ValidationError,
                )

            # Rule 3: Expense Date cannot be future date
            if item.expense_date and getdate(item.expense_date) > current_date:
                frappe.throw(
                    _("Row #{0}: Expense Date cannot be in the future.").format(item.idx),
                    frappe.ValidationError,
                )

            # Rule 5: Receipt required for amount > 500
            if amount > 500 and not item.receipt:
                frappe.throw(
                    _(
                        "Row #{0}: A receipt attachment is required for any expense item above ₹500."
                    ).format(item.idx),
                    frappe.ValidationError,
                )

            total += amount

        # Rule 1: Set calculated total
        self.total_amount = total

    def on_submit(self):
        """Rule 6: When submitted, status changes to Pending."""
        self.db_set("status", "Pending")
        self.status = "Pending"

        # Optional Bonus: Realtime notification to approver
        self.send_realtime_submission_notification()

    def send_realtime_submission_notification(self):
        if self.approver:
            try:
                frappe.publish_realtime(
                    event="expense_claim_submitted",
                    message={
                        "claim_name": self.name,
                        "employee": self.employee,
                        "total_amount": self.total_amount,
                        "claim_date": str(self.claim_date),
                        "text": _("New Expense Claim {0} from {1} awaiting your approval.").format(
                            self.name, self.employee
                        ),
                    },
                    user=self.approver,
                )
            except Exception:
                frappe.log_error(title="Failed to publish realtime notification")

    @frappe.whitelist()
    def approve(self):
        """Section 3.4: Approver action to approve the claim."""
        self.verify_approver_permission()
        if self.docstatus != 1 or self.status != "Pending":
            frappe.throw(_("Only submitted claims in Pending status can be approved."))

        self.db_set("status", "Approved")
        self.status = "Approved"

        # Notify employee
        try:
            frappe.publish_realtime(
                event="expense_claim_status_updated",
                message={
                    "claim_name": self.name,
                    "status": "Approved",
                    "text": _("Your Expense Claim {0} has been approved.").format(self.name),
                },
                user=self.employee,
            )
        except Exception:
            pass

        return {"status": "Approved"}

    @frappe.whitelist()
    def reject(self, reason=None):
        """Section 3.4: Approver action to reject the claim with a reason."""
        self.verify_approver_permission()
        if self.docstatus != 1 or self.status != "Pending":
            frappe.throw(_("Only submitted claims in Pending status can be rejected."))

        if not reason or not reason.strip():
            frappe.throw(_("A reason is required to reject an expense claim."))

        self.db_set("status", "Rejected")
        self.db_set("rejection_reason", reason.strip())
        self.status = "Rejected"
        self.rejection_reason = reason.strip()

        # Notify employee
        try:
            frappe.publish_realtime(
                event="expense_claim_status_updated",
                message={
                    "claim_name": self.name,
                    "status": "Rejected",
                    "reason": reason.strip(),
                    "text": _("Your Expense Claim {0} was rejected: {1}").format(
                        self.name, reason.strip()
                    ),
                },
                user=self.employee,
            )
        except Exception:
            pass

        return {"status": "Rejected"}

    def verify_approver_permission(self):
        current_user = frappe.session.user
        if current_user != self.approver and "System Manager" not in frappe.get_roles(current_user):
            frappe.throw(
                _("Only the assigned approver ({0}) can perform this action.").format(self.approver),
                frappe.PermissionError,
            )
