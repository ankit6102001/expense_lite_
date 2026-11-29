frappe.ui.form.on("Expense Claim", {
    setup(frm) {
        frm.set_query("employee", () => ({
            filters: { enabled: 1, user_type: "System User" }
        }));

        frm.set_query("approver", () => ({
            filters: { enabled: 1, user_type: "System User" }
        }));
    },

    onload(frm) {
        if (frm.is_new() && !frm.doc.employee) {
            frm.set_value("employee", frappe.session.user);
        }
    },

    refresh(frm) {
        frm.trigger("setup_approval_actions");
        frm.trigger("calculate_totals");
    },

    setup_approval_actions(frm) {
        const canApprove =
            frm.doc.docstatus === 1 &&
            frm.doc.status === "Pending" &&
            (frm.doc.approver === frappe.session.user || frappe.user_roles.includes("System Manager"));

        if (!canApprove) return;

        frm.add_custom_button(__("Approve"), () => {
            frappe.confirm(
                __("Approve expense claim {0} for {1}?", [frm.doc.name, format_currency(frm.doc.total_amount)]),
                () => {
                    frm.call({
                        method: "approve",
                        doc: frm.doc,
                        freeze: true,
                        callback: (r) => {
                            if (!r.exc) {
                                frappe.show_alert({
                                    message: __("Claim approved"),
                                    indicator: "green"
                                });
                                frm.reload_doc();
                            }
                        }
                    });
                }
            );
        }).addClass("btn-primary");

        frm.add_custom_button(__("Reject"), () => {
            frappe.prompt(
                [
                    {
                        fieldname: "reason",
                        fieldtype: "Small Text",
                        label: __("Rejection Reason"),
                        reqd: 1
                    }
                ],
                (values) => {
                    frm.call({
                        method: "reject",
                        doc: frm.doc,
                        args: { reason: values.reason },
                        freeze: true,
                        callback: (r) => {
                            if (!r.exc) {
                                frappe.show_alert({
                                    message: __("Claim rejected"),
                                    indicator: "red"
                                });
                                frm.reload_doc();
                            }
                        }
                    });
                },
                __("Reject Expense Claim"),
                __("Reject")
            );
        }).addClass("btn-danger");
    },

    calculate_totals(frm) {
        let total = 0;
        (frm.doc.items || []).forEach(row => {
            total += flt(row.amount);
        });
        frm.set_value("total_amount", total);
    }
});

frappe.ui.form.on("Expense Claim Item", {
    amount(frm) {
        frm.trigger("calculate_totals");
    },
    items_remove(frm) {
        frm.trigger("calculate_totals");
    },
    category(frm, cdt, cdn) {
        let row = locals[cdt][cdn];
        if (!row.category) return;

        frappe.db.get_value("Expense Category", row.category, "max_amount")
            .then(res => {
                let max = flt(res?.message?.max_amount);
                if (max && flt(row.amount) > max) {
                    frappe.msgprint(__("Note: Category max limit is {0}", [format_currency(max)]));
                }
            });
    }
});

