# Expense Lite (`expense_lite`)

Frappe v15 app for managing employee expense claims, category limits, and approver review workflows.

Submitted as part of the Frappe Developer Assignment by **Ankit Chaubey**.

---

## Overview

The application implements an itemized expense claim submission and review flow:
- Employees submit claims with multiple line items (date, category, description, amount, receipt).
- Line items are validated against category-specific caps and dated constraints.
- Claims transition to `Pending` on submission.
- Designated approvers review, approve, or reject claims (with mandatory feedback on rejection).
- Row-level access is enforced at the database level so employees only see their own claims and approvers only see claims awaiting their decision.

---

## DocTypes

- **Expense Category**: Stores expense types and their maximum allowable per-item claim cap (`max_amount`).
- **Expense Claim Item**: Child table attached to claims containing line details, receipts, and item amounts.
- **Expense Claim**: Submittable document (`EXP-.YYYY.-.#####`) tracking employee, approver, claim date, status (`Draft`, `Pending`, `Approved`, `Rejected`), and rejection reasons.

---

## Setup & Installation

Clone and install into a Frappe bench site:

```bash
cd /path/to/frappe-bench

# Get the app
bench get-app https://github.com/ankit6102001/expense_lite_.git

# Install app on your site
bench --site <site-name> install-app expense_lite

# Run database migrations
bench --site <site-name> migrate
```

App setup automatically creates the two required roles if they do not exist:
- `Expense User`
- `Expense Approver`

---

## Running Unit Tests

Unit tests use Frappe's test runner and cover validations, date limits, receipt requirements, and permission checks:

```bash
bench --site <site-name> run-tests --app expense_lite
```

Test suite covers:
- Dynamic calculation of `total_amount` on save.
- Rejecting items that exceed the category's `max_amount`.
- Rejecting future expense dates.
- Preventing employees from approving their own claims.
- Enforcing receipt attachments for lines > ₹500.
- Status transition to `Pending` upon submission.
- Verifying that non-approvers cannot approve or reject.

---

## Technical Details & Architecture Decisions

### 1. Business Logic in Python Controller
All validation rules are placed in `validate()` within `expense_claim.py` so they are strictly enforced regardless of whether a record is saved through the Desk UI or the REST API. Client-side JavaScript (`expense_claim.js`) provides immediate feedback (calculating running totals and warning if a line exceeds the category limit), but the server controller remains the single source of truth.

### 2. Row-Level Security
To satisfy the requirement that employees only see their claims and approvers only see claims they need to review across Desk, Report views, and the REST API:
- `permission_query_conditions` hook dynamically appends SQL conditions (`employee = session.user` or `approver = session.user`).
- `has_permission` hook validates individual document access on form load and API detail calls.
- System Managers retain standard oversight access.

### 3. Approval Actions & Server Validation
Approve and Reject buttons only appear when `docstatus == 1`, `status == 'Pending'`, and `session.user == doc.approver`. Both actions call whitelisted server methods (`approve` and `reject`), verifying that the current session user matches the assigned approver before writing to the database.

### 4. Custom REST API
An endpoint is exposed at `/api/method/expense_lite.expense_lite.api.get_my_claims`:
- Supports optional status filter (`?status=Pending`).
- Queries only the logged-in user's claims using `frappe.get_all` with active session filters.

### 5. Script Report: Monthly Expense Summary
Located at **Expense Lite > Monthly Expense Summary**:
- Filters by Year, Month, and optional Employee.
- Groups approved claims by employee and category, displaying claim counts, total amounts, and a summary breakdown.

---

## Assumptions & Notes

- **Receipt Threshold**: The ₹500 rule was interpreted per line item rather than on the claim total. If an individual line exceeds ₹500, a receipt attachment is strictly required.
- **Workflow Edits**: Once a claim is rejected, the employee can use Frappe's standard **Amend** button to create a revision referencing the rejected document.
- **Category Caps**: Category maximum amounts are checked when a line item is validated. Updating a category's cap in the future does not retroactively invalidate already submitted claims.

---

## What I Would Improve With More Time

1. **Email Templates & System Notifications**: Currently, approvers are notified via Frappe Realtime events and a daily reminder cron job. With more time, I would set up customizable Frappe Notification templates for email alerts.
2. **Multi-Currency Support**: Currently assumes base currency (INR). Adding currency conversion per expense line would be valuable for travel expenses.
3. **Receipt Preview in Grid**: Add a small thumbnail/preview popup directly inside the child table for faster approver review without having to download attachments.
4. **React Self-Service Portal**: Build out a lightweight Vite/React portal using `frappe-react-sdk` as suggested in the bonus section.

---

## Demo Recording

- Video walkthrough link: `[Link to Loom / Drive video will be inserted here]`
