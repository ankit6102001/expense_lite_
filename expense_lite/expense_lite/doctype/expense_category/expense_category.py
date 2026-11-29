from frappe.model.document import Document
import frappe

class ExpenseCategory(Document):
    def validate(self):
        if self.max_amount is None or self.max_amount <= 0:
            frappe.throw("Max Amount must be greater than zero.")
