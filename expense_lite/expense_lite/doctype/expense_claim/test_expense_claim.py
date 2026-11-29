import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate, today


class TestExpenseClaim(FrappeTestCase):
    def setUp(self):
        super().setUp()
        frappe.set_user("Administrator")
        self.create_test_users()
        self.create_test_categories()

    def create_test_users(self):
        # Create test employee
        if not frappe.db.exists("User", "test_employee@example.com"):
            user1 = frappe.new_doc("User")
            user1.email = "test_employee@example.com"
            user1.first_name = "Test"
            user1.last_name = "Employee"
            user1.append("roles", {"role": "Expense User"})
            user1.insert(ignore_permissions=True)

        # Create test approver
        if not frappe.db.exists("User", "test_approver@example.com"):
            user2 = frappe.new_doc("User")
            user2.email = "test_approver@example.com"
            user2.first_name = "Test"
            user2.last_name = "Approver"
            user2.append("roles", {"role": "Expense Approver"})
            user2.insert(ignore_permissions=True)

    def create_test_categories(self):
        if not frappe.db.exists("Expense Category", "Travel"):
            cat = frappe.new_doc("Expense Category")
            cat.category_name = "Travel"
            cat.max_amount = 2000.0
            cat.insert(ignore_permissions=True)

        if not frappe.db.exists("Expense Category", "Meals"):
            cat = frappe.new_doc("Expense Category")
            cat.category_name = "Meals"
            cat.max_amount = 1000.0
            cat.insert(ignore_permissions=True)

    def test_total_amount_calculation(self):
        """Rule 1: Total Amount is calculated from the items every time the claim is saved."""
        claim = frappe.get_doc(
            {
                "doctype": "Expense Claim",
                "employee": "test_employee@example.com",
                "approver": "test_approver@example.com",
                "claim_date": today(),
                "items": [
                    {
                        "category": "Travel",
                        "expense_date": today(),
                        "description": "Cab fare",
                        "amount": 350.0,
                    },
                    {
                        "category": "Meals",
                        "expense_date": today(),
                        "description": "Lunch meeting",
                        "amount": 450.0,
                    },
                ],
            }
        )
        claim.insert()
        self.assertEqual(claim.total_amount, 800.0)

    def test_item_amount_greater_than_category_max(self):
        """Rule 2: Each item amount must not exceed the Max Amount of its category."""
        claim = frappe.get_doc(
            {
                "doctype": "Expense Claim",
                "employee": "test_employee@example.com",
                "approver": "test_approver@example.com",
                "claim_date": today(),
                "items": [
                    {
                        "category": "Meals",  # Max is 1000.0
                        "expense_date": today(),
                        "description": "Team dinner",
                        "amount": 1500.0,
                        "receipt": "/files/receipt.pdf",
                    }
                ],
            }
        )
        self.assertRaises(frappe.ValidationError, claim.insert)

    def test_expense_date_cannot_be_future(self):
        """Rule 3: Expense Date cannot be a future date."""
        tomorrow = add_days(today(), 1)
        claim = frappe.get_doc(
            {
                "doctype": "Expense Claim",
                "employee": "test_employee@example.com",
                "approver": "test_approver@example.com",
                "claim_date": today(),
                "items": [
                    {
                        "category": "Travel",
                        "expense_date": tomorrow,
                        "description": "Future train ticket",
                        "amount": 400.0,
                    }
                ],
            }
        )
        self.assertRaises(frappe.ValidationError, claim.insert)

    def test_employee_and_approver_cannot_be_same_person(self):
        """Rule 4: The employee and the approver cannot be the same person."""
        claim = frappe.get_doc(
            {
                "doctype": "Expense Claim",
                "employee": "test_employee@example.com",
                "approver": "test_employee@example.com",
                "claim_date": today(),
                "items": [
                    {
                        "category": "Travel",
                        "expense_date": today(),
                        "description": "Local travel",
                        "amount": 200.0,
                    }
                ],
            }
        )
        self.assertRaises(frappe.ValidationError, claim.insert)

    def test_receipt_required_above_500(self):
        """Rule 5: A receipt is required for any item above ₹500."""
        # Without receipt: must fail
        claim_without_receipt = frappe.get_doc(
            {
                "doctype": "Expense Claim",
                "employee": "test_employee@example.com",
                "approver": "test_approver@example.com",
                "claim_date": today(),
                "items": [
                    {
                        "category": "Travel",
                        "expense_date": today(),
                        "description": "Flight booking",
                        "amount": 900.0,
                    }
                ],
            }
        )
        self.assertRaises(frappe.ValidationError, claim_without_receipt.insert)

        # With receipt: must succeed
        claim_with_receipt = frappe.get_doc(
            {
                "doctype": "Expense Claim",
                "employee": "test_employee@example.com",
                "approver": "test_approver@example.com",
                "claim_date": today(),
                "items": [
                    {
                        "category": "Travel",
                        "expense_date": today(),
                        "description": "Flight booking",
                        "amount": 900.0,
                        "receipt": "/files/flight_invoice.pdf",
                    }
                ],
            }
        )
        claim_with_receipt.insert()
        self.assertIsNotNone(claim_with_receipt.name)

    def test_submission_and_approver_workflow(self):
        """Rule 6 & Section 3.4: Status changes to Pending on submit, and approval authorization."""
        claim = frappe.get_doc(
            {
                "doctype": "Expense Claim",
                "employee": "test_employee@example.com",
                "approver": "test_approver@example.com",
                "claim_date": today(),
                "items": [
                    {
                        "category": "Travel",
                        "expense_date": today(),
                        "description": "Metro pass",
                        "amount": 300.0,
                    }
                ],
            }
        )
        claim.insert()
        self.assertEqual(claim.status, "Draft")

        # Submit claim
        claim.submit()
        self.assertEqual(claim.docstatus, 1)
        self.assertEqual(claim.status, "Pending")

        # Non-approver attempting approval should fail
        frappe.set_user("test_employee@example.com")
        self.assertRaises(frappe.PermissionError, claim.approve)

        # Approver approves
        frappe.set_user("test_approver@example.com")
        claim.approve()
        self.assertEqual(claim.status, "Approved")
