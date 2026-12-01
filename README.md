# Expense Lite (`expense_lite`)

Frappe Framework v15 app for managing employee expense claims, category limits, and approver review workflows.

Submitted as part of the Frappe Developer Assignment by **Ankit Chaubey**.

---

## How It Works

1. **Categories (`Expense Category`)**:
   Administrators define expense categories (e.g., `Travel`, `Meals`) along with a per-item `max_amount` cap.
2. **Claim Creation & Validation (`Expense Claim` + `Expense Claim Item`)**:
   - An **Expense User** creates a claim (`EXP-.YYYY.-.#####`), selects an **Approver**, and adds itemized expense rows.
   - On every save (via Desk UI or REST API), the Python controller validates:
     - `total_amount` is recalculated from line items.
     - Each line item amount is `> 0` and does not exceed its category's `max_amount`.
     - Expense dates cannot be in the future.
     - `employee` and `approver` cannot be the same user.
     - Any item above ₹500 requires a `receipt` attachment.
3. **Submission & Notifications**:
   - Submitting the claim sets `docstatus = 1` and transitions `status` from `Draft` to `Pending`.
   - A realtime event (`expense_claim_submitted`) notifies the assigned approver, and a daily scheduled job reminds approvers about claims pending for more than 3 days.
4. **Row-Level Permissions**:
   - **Expense User** can only view and edit their own claims.
   - **Expense Approver** can only view claims where they are the assigned `approver`.
   - Enforced across Desk List Views, Forms, Reports, and the REST API via `permission_query_conditions` and `has_permission` hooks.
5. **Approval / Rejection**:
   - On a submitted `Pending` claim, **Approve** and **Reject** buttons appear only for the assigned approver.
   - Both actions call whitelisted server methods (`approve` / `reject`) that verify `frappe.session.user == doc.approver`.
   - Rejecting opens a dialog requiring a `rejection_reason`.
6. **Reporting & REST API**:
   - **Monthly Expense Summary** (Script Report): Filters by Year, Month, and optional Employee; groups approved claims by employee and category with claim counts, totals, summary cards, and a bar chart.
   - **`get_my_claims(status=None)`**: Whitelisted endpoint returning the logged-in user's claims (`name`, `claim_date`, `total_amount`, `status`).

---

## How to Run

### Option 1: Run with Docker Compose (Quickest)

Requires **Docker Desktop** (or Docker Engine + Docker Compose).

```bash
git clone https://github.com/ankit6102001/expense_lite_.git
cd expense_lite_
docker compose up -d
```

On first startup, the `frappe` container automatically initializes a Frappe `version-15` bench, installs `expense_lite`, creates the `expense.localhost` site, and starts the server. *(First boot takes ~3–4 minutes while dependencies and assets build; subsequent restarts take seconds.)*

Monitor startup logs if needed:
```bash
docker logs -f expense_lite-frappe-1
```

Once started:
- **URL:** `http://localhost:8080`
- **Username:** `Administrator`
- **Password:** `admin`

Run unit tests inside the running container:
```bash
docker exec -u frappe expense_lite-frappe-1 bash -lc "cd /home/frappe/bench-workspace/frappe-bench && bench --site expense.localhost run-tests --app expense_lite"
```

Stop / start containers:
```bash
docker compose stop
docker compose up -d
```

---

### Option 2: Install on an Existing Frappe v15 Bench

```bash
cd /path/to/frappe-bench

# Fetch the app
bench get-app https://github.com/ankit6102001/expense_lite_.git

# Install on your site
bench --site <site-name> install-app expense_lite

# Run migrations
bench --site <site-name> migrate
```

Run unit tests:
```bash
bench --site <site-name> run-tests --app expense_lite
```

*(App installation automatically creates the `Expense User` and `Expense Approver` roles via `after_install` / `after_migrate` hooks.)*

---

## Using the Desk UI (Quick Walkthrough)

1. Log in at `http://localhost:8080/login` as `Administrator` (`admin`).
2. Open **Expense Category List** via the search bar and add categories (e.g., `Travel` with Max Amount `2000`, `Meals` with Max Amount `1000`).
3. Open **User List** and create two users:
   - An employee user with the **`Expense User`** role.
   - An approver user with the **`Expense Approver`** role.
4. Log in as the **Expense User** (e.g., in an Incognito window), open **Expense Claim List**, create a claim, test validations, and **Submit** it.
5. Log in as the **Expense Approver** to see the pending claim, test **Approve** or **Reject** (with reason dialog), and check **Monthly Expense Summary**.

---

## REST API

Endpoint: `/api/method/expense_lite.expense_lite.api.get_my_claims`

```bash
curl -X GET "http://localhost:8080/api/method/expense_lite.expense_lite.api.get_my_claims?status=Pending" \
  -H "Authorization: token <api_key>:<api_secret>"
```

---

## Assumptions & Notes

- **Receipt Threshold**: The ₹500 rule is evaluated per line item rather than on the total claim amount. Any individual line above ₹500 requires a receipt attachment.
- **Amendments**: Once rejected, an employee can use Frappe's standard **Amend** action to submit a revised claim referencing the rejected document.
- **Category Caps**: Category `max_amount` is validated at save/submit time; changing a category limit later does not retroactively invalidate previously submitted claims.

---

## Pending / Remaining Items

- **Demo Screen Recording (Pending)**: 3–5 minute walkthrough video (Loom / Google Drive) — `[Link will be added here]`.
- **Optional React Page (Not Implemented)**: Focused on completing the core Frappe Desk UI, server-side rules, row-level permissions, Script Report, unit tests, realtime events, daily reminder job, GitHub Actions CI, and Docker setup.

---

## What I Would Improve With More Time

1. **Email Templates & System Notifications**: Add customizable Frappe Notification / Email Templates for submission, approval, rejection, and reminder alerts.
2. **Multi-Currency Support**: Support foreign currency expense lines with automatic conversion to company base currency.
3. **Receipt Preview in Grid**: Add an inline image/PDF preview modal inside the child table so approvers can inspect receipts without downloading files.
4. **React Self-Service Portal**: Build the optional Vite + `frappe-react-sdk` portal for employees to view and filter their claims.
