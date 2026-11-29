import frappe
from frappe import _


def execute(filters=None):
    if not filters:
        filters = {}

    columns = get_columns()
    data = get_data(filters)
    chart = get_chart(data)
    report_summary = get_report_summary(data)

    return columns, data, None, chart, report_summary


def get_columns():
    return [
        {
            "label": _("Employee"),
            "fieldname": "employee",
            "fieldtype": "Link",
            "options": "User",
            "width": 220,
        },
        {
            "label": _("Category"),
            "fieldname": "category",
            "fieldtype": "Link",
            "options": "Expense Category",
            "width": 180,
        },
        {
            "label": _("Number of Claims"),
            "fieldname": "claim_count",
            "fieldtype": "Int",
            "width": 140,
        },
        {
            "label": _("Total Amount"),
            "fieldname": "total_amount",
            "fieldtype": "Currency",
            "width": 160,
        },
    ]


def get_data(filters):
    conditions = ["ec.docstatus = 1", "ec.status = 'Approved'"]
    values = {}

    if filters.get("year") and filters.get("month"):
        month_str = f"{filters.get('year')}-{filters.get('month')}"
        conditions.append("DATE_FORMAT(ec.claim_date, '%%Y-%%m') = %(month_str)s")
        values["month_str"] = month_str

    if filters.get("employee"):
        conditions.append("ec.employee = %(employee)s")
        values["employee"] = filters.get("employee")

    where_clause = " AND ".join(conditions)

    query = f"""
        SELECT
            ec.employee,
            eci.category,
            COUNT(DISTINCT ec.name) AS claim_count,
            SUM(eci.amount) AS total_amount
        FROM
            `tabExpense Claim` ec
        INNER JOIN
            `tabExpense Claim Item` eci ON eci.parent = ec.name
        WHERE
            {where_clause}
        GROUP BY
            ec.employee, eci.category
        ORDER BY
            ec.employee ASC, total_amount DESC
    """

    return frappe.db.sql(query, values, as_dict=1)


def get_chart(data):
    if not data:
        return None

    # Aggregate by Category for visualization
    category_totals = {}
    for row in data:
        cat = row.get("category")
        category_totals[cat] = category_totals.get(cat, 0.0) + float(row.get("total_amount") or 0.0)

    return {
        "data": {
            "labels": list(category_totals.keys()),
            "datasets": [
                {
                    "name": _("Approved Expense Amount"),
                    "values": [round(val, 2) for val in category_totals.values()],
                }
            ],
        },
        "type": "bar",
        "colors": ["#5e64ff"],
    }


def get_report_summary(data):
    if not data:
        return None

    total_amount = sum(float(row.get("total_amount") or 0.0) for row in data)
    total_claims = sum(int(row.get("claim_count") or 0) for row in data)

    return [
        {
            "value": total_amount,
            "label": _("Total Approved Amount"),
            "datatype": "Currency",
            "indicator": "Green",
        },
        {
            "value": total_claims,
            "label": _("Total Claims Processed"),
            "datatype": "Int",
            "indicator": "Blue",
        },
    ]
