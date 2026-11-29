# Expense Lite (`expense_lite`)

A clean, production-grade Expense Claim management application built for **Frappe Framework (version 15)**.

Employees can create and submit itemized expense claims with receipt attachments, and designated approvers can review and approve or reject them with real-time feedback.

---

## 🌟 Key Features

1. **Itemized Expense Claims**:
   - Submittable DocType with customizable Naming Series: `EXP-.YYYY.-.#####`.
   - Child table for item lines (Category, Expense Date, Description, Amount, Receipt).
   - Dynamic total recalculation on client and server.
2. **Server-Enforced Business Rules**:
   - Automatically computes `total_amount` upon save.
   - Prevents negative or zero line amounts.
   - Enforces category-specific maximum amount limits (`Max Amount`).
   - Disallows future expense dates.
   - Enforces separation of duties: `employee` and `approver` cannot be the same person.
   - Mandatory receipt attachment for any expense line item exceeding **₹500**.
   - Claim status transitions to `Pending` upon document submission.
3. **Role-Based Row-Level Security**:
   - **`Expense User`**: Can only view and create their own claims (`employee == session.user`).
   - **`Expense Approver`**: Can view claims where they are the assigned approver (`approver == session.user`), and approve or reject them.
   - Enforced across Desk List Views, Forms, Report views, and the REST API using Frappe's `permission_query_conditions` and `has_permission` hooks.
4. **Approval Workflow & UI Action**:
   - Dynamic **Approve** and **Reject** buttons rendered only on submitted (`Pending`) claims and only to the designated approver.
   - Server-whitelisted methods check authorization (`session.user == doc.approver`).
   - Rejection requires entering an explanation via an interactive modal dialog.
   - Real-time desk notifications via `frappe.publish_realtime`.
5. **Monthly Expense Summary (Script Report)**:
   - Filter by Year, Month, and optional Employee.
   - Groups approved claims by Employee and Category, showing claim count, total sum, dynamic summary cards, and visual charts.
6. **Whitelisted REST API**:
   - Custom endpoint `expense_lite.expense_lite.api.get_my_claims(status=None)`.
   - Returns the authenticated user's claims respecting strict permissions.
7. **Automated Reminders & CI**:
   - Daily scheduled background task to alert approvers of claims pending $> 3$ days.
   - Automated GitHub Actions CI workflow running unit tests on fresh bench site installations.

---

## 📂 Architecture & Data Models

### 1. `Expense Category`
- Standard master DocType.
- Fields:
  - `category_name` (Data, Unique, Mandatory)
  - `max_amount` (Currency, Mandatory)

### 2. `Expense Claim Item`
- Child Table (`istable: 1`).
- Fields:
  - `category` (Link to `Expense Category`, Mandatory)
  - `expense_date` (Date, Mandatory)
  - `description` (Small Text, Mandatory)
  - `amount` (Currency, Mandatory)
  - `receipt` (Attach)

### 3. `Expense Claim`
- Submittable DocType (`is_submittable: 1`).
- Fields:
  - `naming_series`: `EXP-.YYYY.-.#####`
  - `employee`: Link to `User` (Mandatory)
  - `approver`: Link to `User` (Mandatory)
  - `claim_date`: Date (Mandatory, default `Today`)
  - `total_amount`: Currency (Read Only)
  - `status`: Select (`Draft`, `Pending`, `Approved`, `Rejected`, default `Draft`, Read Only)
  - `rejection_reason`: Small Text (visible when rejected)
  - `items`: Table of `Expense Claim Item` (Mandatory)
  - `amended_from`: Link to `Expense Claim` (for amendments)

---

## 🚀 Installation & Setup

### Prerequisites
- Python >= 3.10
- MariaDB 10.6+
- Redis
- Frappe Framework v15

### 1. Get the App into your Bench
```bash
cd /path/to/frappe-bench

# Fetch the repository
bench get-app https://github.com/ankitchaubey/expense_lite.git
```

### 2. Install on your Site
```bash
bench --site <your-site-name> install-app expense_lite
```

### 3. Run Migrations
```bash
bench --site <your-site-name> migrate
```

---

## 🧪 Running Unit Tests

The test suite validates all business rules and permission constraints using `FrappeTestCase`:

```bash
bench --site <your-site-name> run-tests --app expense_lite
```

### Tested Scenarios:
- Accurate `total_amount` calculation from items.
- Validation rejection when an item exceeds category `max_amount`.
- Future date validation error on line items.
- Validation preventing employee and approver from being identical.
- Mandatory receipt check for line items above ₹500.
- Proper status transition to `Pending` on submit (`docstatus == 1`).
- Authorization check: non-approvers are blocked from approving.

---

## 🔌 REST API Documentation

### `get_my_claims`
Returns a list of claims belonging to the authenticated user.

- **Endpoint**: `/api/method/expense_lite.expense_lite.api.get_my_claims`
- **Method**: `GET` or `POST`
- **Headers**:
  ```http
  Authorization: token <api_key>:<api_secret>
  ```
- **Query Parameters**:
  - `status` *(optional)*: Filter by `Draft`, `Pending`, `Approved`, or `Rejected`.

#### Sample Request:
```bash
curl -X GET "https://<your-site>/api/method/expense_lite.expense_lite.api.get_my_claims?status=Pending" \
     -H "Authorization: token api_key:api_secret"
```

#### Sample Response:
```json
{
  "message": [
    {
      "name": "EXP-2026-00001",
      "claim_date": "2026-11-29",
      "total_amount": 1250.0,
      "status": "Pending"
    }
  ]
}
```

---

## 📊 Monthly Expense Summary Report

- Accessible from Desk: **Expense Lite > Reports > Monthly Expense Summary**
- **Filters**:
  - `Year`: Select box (defaults to current year)
  - `Month`: Select box (`01` to `12`, defaults to current month)
  - `Employee`: Optional Link filter to `User`
- **Output**:
  - Grouped by `Employee` and `Category` with total claim count and aggregate amount.
  - Includes summary cards for total amounts and a visual breakdown bar chart.

---

## 💡 Assumptions & Edge-Case Handling

1. **Receipt Requirement Threshold**: The threshold check (`> ₹500`) evaluates the individual line item's amount, not the total claim.
2. **Amendment Flow**: If an approver rejects a claim, the employee can use Frappe's standard **Amend** capability on the canceled/rejected document to submit a revised claim with updated receipts or corrected amounts.
3. **Approver Hierarchy**: System Managers have administrative override capability, but normal Expense Users are strictly sandboxed to their own submitted claims.
4. **Dates**: Claims can be submitted for past dates or today, but future item dates are blocked to maintain accounting integrity.

---

## 🎥 Demo Video & Submission

- **Video Walkthrough (3-5 mins)**: `[Insert Loom / Google Drive link]`
- **Repository**: `https://github.com/ankitchaubey/expense_lite`
