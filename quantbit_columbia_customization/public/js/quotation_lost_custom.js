// Custom script to extend the 'Set as Lost' dialog for Quotation
// Adds a 'Lost Type' select field populated from the 'Lost Type' DocType.

// Ensure the namespace exists
if (!window.erpnext) {
    window.erpnext = {};
}
if (!erpnext.pre_sales) {
    erpnext.pre_sales = {};
}

// Override the set_as_lost function for Quotation
erpnext.pre_sales.set_as_lost = function (doctype) {
    frappe.ui.form.on(doctype, {
        // This function is called when the Set as Lost button is clicked
        set_as_lost_dialog: function (frm) {
            // Fetch Lost Type options from server
            frappe.db.get_list('Lost Type', { fields: ['name'] }).then(function (lost_type_list) {
                var lost_type_options = lost_type_list.map(function (d) { return d.name; });

                var dialog = new frappe.ui.Dialog({
                    title: __("Set as Lost"),
                    fields: [
                        {
                            fieldtype: "Link",
                            label: __("Lost Type"),
                            fieldname: "lost_type",
                            options: "Lost Type",
                            reqd: 1,
                        },
                        {
                            fieldtype: "Table MultiSelect",
                            label: __("Lost Reasons"),
                            fieldname: "lost_reason",
                            options: frm.doctype === "Opportunity" ? "Opportunity Lost Reason Detail" : "Quotation Lost Reason Detail",
                            reqd: 1,
                        },
                        {
                            fieldtype: "Table MultiSelect",
                            label: __("Competitors"),
                            fieldname: "competitors",
                            options: "Competitor Detail",
                        },
                        {
                            fieldtype: "Small Text",
                            label: __("Detailed Reason"),
                            fieldname: "detailed_reason",
                        },
                    ],
                    primary_action: function () {
                        var values = dialog.get_values();
                        // Call the server method. The standard method does not accept lost_type,
                        // but we pass it anyway – you can extend the backend method to store it if needed.
                        frm.call({
                            doc: frm.doc,
                            method: "declare_enquiry_lost",
                            args: {
                                lost_type: values.lost_type,
                                lost_reasons_list: values.lost_reason,
                                competitors: values.competitors ? values.competitors : [],
                                detailed_reason: values.detailed_reason,
                            },
                            callback: function (r) {
                                dialog.hide();
                                frm.reload_doc();
                            },
                        });
                    },
                });
                dialog.show();
            });
        },
    });
};

// Register the custom behavior for Quotation
// Remove any previously registered Set as Lost dialog handler to avoid duplicate dialogs
frappe.ui.form.off('Quotation', 'set_as_lost_dialog');
erpnext.pre_sales.set_as_lost("Quotation");

frappe.ui.form.on("Quotation", {
    refresh: function (frm) {
        if (
            frm.doc.docstatus !== 1 ||
            ["Lost", "Ordered"].includes(frm.doc.status) ||
            !frm.has_perm("write")
        ) {
            return;
        }

        const rename_lost_button = function () {
            const button = frm.page.inner_toolbar.find(
                'button[data-label="' + encodeURIComponent(__("Set as Lost")) + '"]'
            );
            if (!button.length) return false;

            button.attr("data-label", encodeURIComponent(__("Lead Status")));
            button.text(__("Lead Status"));
            return true;
        };

        if (rename_lost_button()) return;

        const observer = new MutationObserver(function () {
            if (rename_lost_button()) observer.disconnect();
        });
        observer.observe(frm.page.inner_toolbar[0], { childList: true, subtree: true });
    },
});

// calculate freight amount

frappe.ui.form.on("Quotation", {

    total_qty(frm) {
        calculate_freight_amount(frm);
    },

    custom_per_litre(frm) {
        calculate_freight_amount(frm);
    },
    after_workflow_action(frm) {

        if (frm.doc.workflow_state === "Approved") {
            setTimeout(() => {
                frm.reload_doc();
            }, 500);
        }

    }
});


function calculate_freight_amount(frm) {

    let total_qty = flt(frm.doc.total_qty);
    let custom_per_litre = flt(frm.doc.custom_per_litre);

    let freight_amount = total_qty * custom_per_litre;

    // Derive totals from the item rows so that repeated changes do not double-count freight.
    let base_item_total = 0;
    let item_total = 0;
    let base_net_item_total = 0;
    let net_item_total = 0;
    (frm.doc.items || []).forEach(function (item) {
        base_item_total += flt(item.base_net_amount);
        item_total += flt(item.net_amount);
        base_net_item_total += flt(item.base_net_amount);
        net_item_total += flt(item.net_amount);
    });

    if (!base_item_total && flt(frm.doc.base_total)) {
        base_item_total = flt(frm.doc.base_total) - flt(frm.doc.custom_freight_amount);
    }
    if (!item_total && flt(frm.doc.total)) {
        item_total = flt(frm.doc.total) - flt(frm.doc.custom_freight_amount);
    }
    if (!base_net_item_total && flt(frm.doc.base_net_total)) {
        base_net_item_total = flt(frm.doc.base_net_total) - flt(frm.doc.custom_freight_amount);
    }
    if (!net_item_total && flt(frm.doc.net_total)) {
        net_item_total = flt(frm.doc.net_total) - flt(frm.doc.custom_freight_amount);
    }

    frm.set_value("custom_freight_amount", freight_amount);
    frm.set_value("base_total", base_item_total + freight_amount);
    frm.set_value("total", item_total + freight_amount);
    frm.set_value("base_net_total", base_net_item_total + freight_amount);
    frm.set_value("net_total", net_item_total + freight_amount);
}
