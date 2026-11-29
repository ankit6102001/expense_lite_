// Copyright (c) 2026, Ankit Chaubey and contributors
// For license information, please see license.txt

frappe.query_reports["Monthly Expense Summary"] = {
    filters: [
        {
            fieldname: "year",
            label: __("Year"),
            fieldtype: "Select",
            options: [
                new Date().getFullYear() - 1,
                new Date().getFullYear(),
                new Date().getFullYear() + 1
            ].join("\n"),
            default: new Date().getFullYear(),
            reqd: 1
        },
        {
            fieldname: "month",
            label: __("Month"),
            fieldtype: "Select",
            options: [
                { value: "01", label: __("January") },
                { value: "02", label: __("February") },
                { value: "03", label: __("March") },
                { value: "04", label: __("April") },
                { value: "05", label: __("May") },
                { value: "06", label: __("June") },
                { value: "07", label: __("July") },
                { value: "08", label: __("August") },
                { value: "09", label: __("September") },
                { value: "10", label: __("October") },
                { value: "11", label: __("November") },
                { value: "12", label: __("December") }
            ],
            default: String(new Date().getMonth() + 1).padStart(2, "0"),
            reqd: 1
        },
        {
            fieldname: "employee",
            label: __("Employee"),
            fieldtype: "Link",
            options: "User"
        }
    ]
};
