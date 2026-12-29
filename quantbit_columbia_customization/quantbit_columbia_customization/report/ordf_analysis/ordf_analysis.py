# Copyright (c) 2026, Quantbit Technologies Pvt.Ltd. and contributors
# For license information, please see license.txt

import frappe
from frappe import _

from erpnext.selling.report.sales_order_analysis import sales_order_analysis


def execute(filters=None):
	if not filters:
		return [], [], None, []

	filters = frappe._dict(filters)
	filters.company = filters.get("company") or sales_order_analysis.erpnext.get_default_company()
	sales_order_analysis.validate_filters(filters)

	data_filters = frappe._dict(filters)
	data_filters.pop("status", None)
	data = sales_order_analysis.get_data(data_filters)

	if not data:
		return [], [], None, []

	billed_orders = get_sales_orders_with_billed_invoices(data)
	completed_orders = get_sales_orders_with_completed_invoices(data)
	customer_names = get_customer_names(data)
	item_names = get_item_names(data)

	for row in data:
		order_key = (row.sales_order, row.customer)
		if order_key in completed_orders:
			row.status = "Completed"
		elif order_key in billed_orders:
			row.status = "Billed"
		else:
			row.status = "To Bill"

		row.customer_name = customer_names.get(row.customer)
		row.item_name = item_names.get(row.item_code)
		if order_key in completed_orders:
			row.delivered_qty = row.qty

	if filters.get("status"):
		selected_statuses = filters.status
		if isinstance(selected_statuses, str):
			selected_statuses = [selected_statuses]
		data = [row for row in data if row.status in selected_statuses]

	if not data:
		return [], [], None, []

	columns = get_columns(filters)
	so_elapsed_time = {} if filters.get("group_by_item") else sales_order_analysis.get_so_elapsed_time(data)
	data, chart_data = sales_order_analysis.prepare_data(data, so_elapsed_time, filters)

	return columns, data, None, chart_data


def get_submitted_sales_invoices(data):
	customers = {row.customer for row in data}
	if not customers:
		return [], {}

	invoices = frappe.get_all(
		"Sales Invoice",
		filters={"docstatus": 1, "customer": ["in", list(customers)]},
		fields=["name", "customer"],
	)
	invoice_customers = {row.name: row.customer for row in invoices}
	return [row.name for row in invoices], invoice_customers


def get_invoice_sales_order_pairs(data, invoice_names, invoice_customers):
	if not invoice_names:
		return set()

	sales_orders = {row.sales_order for row in data}
	invoice_items = frappe.get_all(
		"Sales Invoice Item",
		filters={
			"parent": ["in", invoice_names],
			"sales_order": ["in", list(sales_orders)],
		},
		fields=["parent", "sales_order"],
	)

	pairs = set()
	for item in invoice_items:
		customer = invoice_customers.get(item.parent)
		if customer:
			pairs.add((item.sales_order, customer))

	return pairs


def get_sales_orders_with_billed_invoices(data):
	invoice_names, invoice_customers = get_submitted_sales_invoices(data)
	return get_invoice_sales_order_pairs(data, invoice_names, invoice_customers)


def get_sales_orders_with_completed_invoices(data):
	invoice_names, invoice_customers = get_submitted_sales_invoices(data)
	if not invoice_names:
		return set()

	payment_entries = frappe.get_all(
		"Payment Entry",
		filters={"docstatus": 1},
		fields=["name"],
	)
	if not payment_entries:
		return set()

	payment_entry_names = [row.name for row in payment_entries]
	paid_references = frappe.get_all(
		"Payment Entry Reference",
		filters={
			"parent": ["in", payment_entry_names],
			"reference_doctype": "Sales Invoice",
			"reference_name": ["in", invoice_names],
		},
		fields=["reference_name"],
	)

	paid_invoice_names = {row.reference_name for row in paid_references}
	paid_invoice_customers = {
		invoice_name: invoice_customers[invoice_name]
		for invoice_name in paid_invoice_names
	}
	return get_invoice_sales_order_pairs(
		data,
		list(paid_invoice_names),
		paid_invoice_customers,
	)


def get_customer_names(data):
	customers = {row.customer for row in data}
	if not customers:
		return {}

	return {
		row.name: row.customer_name
		for row in frappe.get_all(
			"Customer",
			filters={"name": ["in", list(customers)]},
			fields=["name", "customer_name"],
		)
	}


def get_item_names(data):
	items = {row.item_code for row in data}
	if not items:
		return {}

	return {
		row.name: row.item_name
		for row in frappe.get_all(
			"Item",
			filters={"name": ["in", list(items)]},
			fields=["name", "item_name"],
		)
	}


def get_columns(filters):
	columns = sales_order_analysis.get_columns(filters)

	customer_column = next((i for i, column in enumerate(columns) if column["fieldname"] == "customer"), None)
	if customer_column is not None:
		columns.insert(
			customer_column + 1,
			{
				"label": _("Customer Name"),
				"fieldname": "customer_name",
				"fieldtype": "Data",
				"width": 160,
			},
		)

	item_column = next((i for i, column in enumerate(columns) if column["fieldname"] == "item_code"), None)
	if item_column is not None:
		columns.insert(
			item_column + 1,
			{
				"label": _("Item Name"),
				"fieldname": "item_name",
				"fieldtype": "Data",
				"width": 200,
			},
		)

	for column in columns:
		column["width"] = (column.get("width") or 100) + 40

	return columns
