// Copyright (c) 2026, Quantbit Technologies Pvt.Ltd. and contributors
// For license information, please see license.txt

frappe.query_reports["Daily Dispatch Register"] = {
	filters: [
		{
			fieldname: "from_date",
			label: __("From Date"),
			fieldtype: "Date",
		},
		{
			fieldname: "to_date",
			label: __("To Date"),
			fieldtype: "Date",
		},
		{
			fieldname: "product",
			label: __("Product"),
			fieldtype: "Link",
			options: "Item",
		},
		{
			fieldname: "party",
			label: __("Party Name"),
			fieldtype: "Link",
			options: "Customer",
		},
		{
			fieldname: "transporter",
			label: __("Transporter Name"),
			fieldtype: "Link",
			options: "Supplier",
		},
	],
};
