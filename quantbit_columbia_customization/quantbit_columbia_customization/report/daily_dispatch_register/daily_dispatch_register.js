// Copyright (c) 2026, Quantbit Technologies Pvt.Ltd. and contributors
// For license information, please see license.txt

frappe.query_reports["Daily Dispatch Register"] = {
	filters: [
		{
			fieldname: "from_date",
			label: __("From Date"),
			fieldtype: "Date",
			default: frappe.datetime.get_today(),
		},
		{
			fieldname: "to_date",
			label: __("To Date"),
			fieldtype: "Date",
			default: frappe.datetime.get_today(),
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
		{
			fieldname: "plant",
			label: __("Plant"),
			fieldtype: "Link",
			options: "Warehouse",
		},
	],
	formatter: function (value, row, column, data, default_formatter) {
		const statusColors = {
			Reported: "color: #1677d2;",
			"Under Loading": "color: #c77700;",
			Dispatched: "color: #188038;",
		};

		if (column.fieldname === "current_status" && statusColors[value]) {
			const label = default_formatter(value, row, column, data);
			return `<span style="${statusColors[value]} font-weight: bold;">${label}</span>`;
		}

		return default_formatter(value, row, column, data);
	},
};
