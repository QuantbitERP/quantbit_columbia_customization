// Copyright (c) 2026, Quantbit Technologies Pvt.Ltd. and contributors
// For license information, please see license.txt

function update_total_quantity(frm) {
	const total = (frm.doc.customer_details || []).reduce(
		(sum, row) => sum + (flt(row.quantity) || 0),
		0
	);
	return frm.set_value("total", total);
}

frappe.ui.form.on("Daily Dispatch Register", {
	refresh(frm) {
		update_total_quantity(frm);
	},
	validate(frm) {
		update_total_quantity(frm);
	},
});

frappe.ui.form.on("Customer Details", {
	quantity(frm) {
		update_total_quantity(frm);
	},
	customer_details_remove(frm) {
		update_total_quantity(frm);
	},
});
