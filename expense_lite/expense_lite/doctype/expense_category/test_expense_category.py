import frappe
from frappe.tests.utils import FrappeTestCase


class TestExpenseCategory(FrappeTestCase):
    def test_category_validation(self):
        cat = frappe.get_doc(
            {
                "doctype": "Expense Category",
                "category_name": "Zero Category",
                "max_amount": 0,
            }
        )
        self.assertRaises(frappe.ValidationError, cat.insert)
