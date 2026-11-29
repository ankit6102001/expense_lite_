// Copyright (c) 2026, Ankit Chaubey and contributors
// For license information, please see license.txt

frappe.ui.form.on("Expense Claim", {
    setup(frm) {
        // Set query filters for User fields
        frm.set_query("employee", function () {
            return {
                filters: {
                    enabled: 1,
                    user_type: "System User"
                }
            };
        });

        frm.set_query("approver", function () {
            return {
                filters: {
                    enabled: 1,
                    user_type: "System User"
                }
            };
        });
    },

    onload(frm) {
        if (frm.is_new() && !frm.doc.employee) {
            frm.set_value("employee", frappe.session.user);
        }

        // Listen for realtime events
        frappe.realtime.on("expense_claim_status_updated", function (data) {
            if (data.claim_name === frm.doc.name) {
                frm.reload_doc();
                frappe.show_alert({
                    message: data.text,
                    indicator: data.status === "Approved" ? "green" : "red"
                });
            }
        });
    },

    refresh(frm) {
        frm.trigger("render_approval_buttons");
        frm.trigger("calculate_totals");
    },

    render_approval_buttons(frm) {
        // Show Approve & Reject buttons only if:
        // 1. Doc is submitted (docstatus === 1)
        // 2. Status is "Pending"
        // 3. Current user is the designated approver (or System Manager)
        const isApprover =
            frm.doc.approver === frappe.session.user ||
            frappe.user_roles.includes("System Manager");

        if (frm.doc.docstatus === 1 && frm.doc.status === "Pending" && isApprover) {
            frm.add_custom_button(__("Approve"), function () {
                frappe.confirm(
                    __("Are you sure you want to approve this expense claim for {0}?", [
                        format_currency(frm.doc.total_amount)
                    ]),
                    function () {
                        frm.call({
                            method: "approve",
                            doc: frm.doc,
                            freeze: true,
                            freeze_message: __("Approving Expense Claim..."),
                            callback: function (r) {
                                if (!r.exc) {
                                    frappe.msgprint({
                                        title: __("Claim Approved"),
                                        message: __("Expense claim {0} has been approved.", [frm.doc.name]),
                                        indicator: "green"
                                    });
                                    frm.reload_doc();
                                }
                            }
                        });
                    }
                );
            }).addClass("btn-primary");

            frm.add_custom_button(__("Reject"), function () {
                frappe.prompt(
                    [
                        {
                            label: __("Rejection Reason"),
                            fieldname: "reason",
                            fieldtype: "Small Text",
                            reqd: 1,
                            description: __("Provide a reason explaining why this claim is being rejected.")
                        }
                    ],
                    function (values) {
                        frm.call({
                            method: "reject",
                            doc: frm.doc,
                            args: {
                                reason: values.reason
                            },
                            freeze: true,
                            freeze_message: __("Rejecting Expense Claim..."),
                            callback: function (r) {
                                if (!r.exc) {
                                    frappe.msgprint({
                                        title: __("Claim Rejected"),
                                        message: __("Expense claim {0} has been rejected.", [frm.doc.name]),
                                        indicator: "red"
                                    });
                                    frm.reload_doc();
                                }
                            }
                        });
                    },
                    __("Reject Expense Claim"),
                    __("Confirm Rejection")
                );
            }).addClass("btn-danger");
        }
    },

    calculate_totals(frm) {
        let total = 0;
        (frm.doc.items || []).forEach(item => {
            total += flt(item.amount);
        });
        frm.set_value("total_amount", total);
    }
});

frappe.ui.form.on("Expense Claim Item", {
    amount(frm, cdt, cdn) {
        frm.trigger("calculate_totals");
    },
    items_remove(frm) {
        frm.trigger("calculate_totals");
    },
    category(frm, cdt, cdn) {
        let row = locals[cdt][cdn];
        if (row.category) {
            frappe.db.get_value("Expense Category", row.category, "max_amount")
                .then(r => {
                    if (r && r.message && r.message.max_amount) {
                        const max = flt(r.message.max_amount);
                        if (row.amount && flt(row.amount) > max) {
                            frappe.msgprint(
                                __("Amount exceeds category maximum of {0}", [format_currency(max)])
                            );
                        }
                    }
                });
        }
    }
});
