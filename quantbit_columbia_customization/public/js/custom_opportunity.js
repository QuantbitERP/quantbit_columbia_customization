frappe.ui.form.on('Lead', {
    refresh: function (frm) {
        // Remove the default Opportunity button added by core (if present)
        frm.remove_custom_button('Opportunity', 'Create');
        // Add our own button that opens Opportunity directly
        frm.add_custom_button(__('Opportunity'), function () {
            frappe.model.open_mapped_doc({
                method: 'erpnext.crm.doctype.lead.lead.make_opportunity',
                frm: frm
            });
        }, __('Create'));
    }
});

// Opportunity custom script – hide unwanted Create buttons and auto‑fetch item rates
frappe.ui.form.on('Opportunity', {
    refresh: function (frm) {
        // Ensure default buttons are rendered before removing
        setTimeout(() => {
            frm.remove_custom_button('Supplier Quotation', 'Create');
            frm.remove_custom_button('Request For Quotation', 'Create');
        }, 100);
    },
});

// Auto-fetch item rate from Item Price when item_code is set in the items table
frappe.ui.form.on('Opportunity Item', {
    item_code: function (frm, cdt, cdn) {
        let row = frappe.get_doc(cdt, cdn);
        if (!row.item_code) return;

        let price_list = frm.doc.custom_price_list;
        if (!price_list) {
            frappe.msgprint(__('Please set a Price List on the Opportunity first.'));
            return;
        }

        frappe.call({
            method: 'frappe.client.get_list',
            args: {
                doctype: 'Item Price',
                filters: {
                    item_code: row.item_code,
                    price_list: price_list
                },
                fields: ['price_list_rate'],
                order_by: 'valid_from desc',
                limit_page_length: 1
            },
            callback: function (r) {
                if (r && r.message && r.message.length > 0) {
                    frappe.model.set_value(cdt, cdn, 'rate', r.message[0].price_list_rate);
                }
            }
        });
    }
});


