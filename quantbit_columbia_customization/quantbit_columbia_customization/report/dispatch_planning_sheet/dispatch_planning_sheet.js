// Copyright (c) 2026, Quantbit Technologies Pvt.Ltd. and contributors
// For license information, please see license.txt

frappe.query_reports["Dispatch Planning Sheet"] = {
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
			fieldname: "sales_zone",
			label: __("Sales Zone"),
			fieldtype: "Link",
			options: "Sales Zone",
		},
		{
			fieldname: "party",
			label: __("Party (Customer)"),
			fieldtype: "Link",
			options: "Customer",
		},
		{
			fieldname: "location",
			label: __("Location"),
			fieldtype: "Link",
			options: "City Master",
		},
		{
			fieldname: "supply_from",
			label: __("Plant"),
			fieldtype: "Link",
			options: "Warehouse",
		},
	],
};
