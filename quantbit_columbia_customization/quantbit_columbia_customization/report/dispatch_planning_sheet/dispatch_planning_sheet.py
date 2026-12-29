# Copyright (c) 2026, Quantbit Technologies Pvt.Ltd. and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import strip_html


def execute(filters: dict | None = None):
	filters = frappe._dict(filters or {})
	return get_columns(), get_data(filters)


def execute_snapshot_report(filters: dict | None = None):
	return execute(filters)


def _field_expression(alias: str, meta, candidates: tuple[str, ...]) -> str:
	for fieldname in candidates:
		if meta.has_field(fieldname):
			return f"{alias}.`{fieldname}`"
	return "NULL"


def get_columns() -> list[dict]:
	return [
		{"label": _("Date"), "fieldname": "date", "fieldtype": "Date", "width": 120},
		{"label": _("P.O. Number"), "fieldname": "po_no", "fieldtype": "Data", "width": 140},
		{"label": _("P.O. Date"), "fieldname": "po_date", "fieldtype": "Date", "width": 120},
		{"label": _("Party Name"), "fieldname": "customer_name", "fieldtype": "Data", "width": 200},
		{"label": _("Location"), "fieldname": "location", "fieldtype": "Data", "width": 180},
		{"label": _("Sales Zone"), "fieldname": "sales_zone", "fieldtype": "Data", "width": 150},
		{"label": _("Quantity"), "fieldname": "qty", "fieldtype": "Float", "width": 120},
		{"label": _("Unit"), "fieldname": "uom", "fieldtype": "Data", "width": 100},
		{"label": _("Product"), "fieldname": "product", "fieldtype": "Data", "width": 180},
		{"label": _("Rate"), "fieldname": "rate", "fieldtype": "Currency", "width": 120},
		{"label": _("Freight"), "fieldname": "freight", "fieldtype": "Float", "width": 120},
		{"label": _("Credit Note"), "fieldname": "credit_note", "fieldtype": "Data", "width": 130},
		{"label": _("Basic Freight"), "fieldname": "basic_freight", "fieldtype": "Data", "width": 140},
		{"label": _("Freight Transport"), "fieldname": "freight_transport", "fieldtype": "Data", "width": 160},
		{"label": _("Payment Terms"), "fieldname": "payment_terms", "fieldtype": "Data", "width": 200},
		{"label": _("Branch Manager"), "fieldname": "branch_manager", "fieldtype": "Data", "width": 160},
		{"label": _("Supply From"), "fieldname": "supply_from", "fieldtype": "Link", "options": "Warehouse", "width": 160},
		{"label": _("Dispatch Quantity"), "fieldname": "dispatch_qty", "fieldtype": "Float", "width": 160},
		{"label": _("Supply Validity"), "fieldname": "supply_validity", "fieldtype": "Date", "width": 140},
		{"label": _("Dispatch Schedule"), "fieldname": "dispatch_schedule", "fieldtype": "Data", "width": 180},
	]


def get_data(filters: dict) -> list[dict]:
	order_meta = frappe.get_meta("Sales Order")
	item_meta = frappe.get_meta("Sales Order Item")
	quotation_meta = frappe.get_meta("Quotation")

	city_field = _field_expression("so", order_meta, ("custom_city_name",))
	state_field = _field_expression("so", order_meta, ("custom_state",))
	warehouse_field = _field_expression("soi", item_meta, ("source_warehouse", "warehouse"))

	zone_fields = [
		_field_expression("so", order_meta, ("sales_zone", "custom_sales_zone")),
		_field_expression("customer", frappe.get_meta("Customer"), ("custom_sales_zone",)),
		_field_expression("quotation", quotation_meta, ("custom_sales_zone",)),
	]
	zone_expression = "COALESCE(" + ", ".join(
		f"NULLIF({expression}, '')"
		for expression in zone_fields
		if expression != "NULL"
	) + ")" if any(expression != "NULL" for expression in zone_fields) else "NULL"

	freight_expression = _field_expression(
		"quotation", quotation_meta, ("custom_freight_amount",)
	)
	validity_expression = _field_expression(
		"quotation", quotation_meta, ("custom_quotation_validity", "custom_supplier__lead_validity")
	)
	payment_terms_expression = _field_expression(
		"so", order_meta, ("payment_terms_template",)
	)
	payment_schedule_expression = """
		(
			SELECT GROUP_CONCAT(
				DISTINCT COALESCE(NULLIF(ps.description, ''), ps.payment_term)
				SEPARATOR ' | '
			)
			FROM `tabPayment Schedule` ps
			WHERE ps.parent = so.name
				AND ps.parenttype = 'Sales Order'
		)
	"""
	payment_terms_expression = (
		f"COALESCE(NULLIF({payment_schedule_expression}, ''), NULLIF({payment_terms_expression}, ''))"
		if payment_terms_expression != "NULL"
		else payment_schedule_expression
	)

	optional_fields = {
		"credit_note": _field_expression("so", order_meta, ("credit_note", "custom_credit_note")),
		"basic_freight": _field_expression(
			"soi", item_meta, ("basic_freight", "custom_basic_freight")
		),
		"freight_transport": _field_expression(
			"so", order_meta, ("freight_transport", "custom_freight_transport")
		),
		"branch_manager": _field_expression(
			"so", order_meta, ("branch_manager", "custom_branch_manager")
		),
		"dispatch_qty": _field_expression(
			"soi", item_meta, ("dispatch_qty", "custom_dispatch_qty")
		),
		"dispatch_schedule": _field_expression(
			"so", order_meta, ("dispatch_schedule", "custom_dispatch_schedule")
		),
	}

	conditions = ["so.docstatus < 2"]
	query_filters = {}
	if filters.get("from_date"):
		conditions.append("so.transaction_date >= %(from_date)s")
		query_filters["from_date"] = filters.from_date
	if filters.get("to_date"):
		conditions.append("so.transaction_date <= %(to_date)s")
		query_filters["to_date"] = filters.to_date
	if filters.get("party"):
		conditions.append("so.customer = %(party)s")
		query_filters["party"] = filters.party
	if filters.get("location") and city_field != "NULL":
		conditions.append(f"{city_field} = %(location)s")
		query_filters["location"] = filters.location
	if filters.get("sales_zone") and zone_expression != "NULL":
		conditions.append(f"{zone_expression} = %(sales_zone)s")
		query_filters["sales_zone"] = filters.sales_zone
	if filters.get("supply_from") and warehouse_field != "NULL":
		conditions.append(f"{warehouse_field} = %(supply_from)s")
		query_filters["supply_from"] = filters.supply_from

	sql = f"""
		SELECT
			so.transaction_date AS date,
			so.po_no,
			so.po_date,
			so.customer_name,
			{city_field} AS city,
			{state_field} AS state,
			{zone_expression} AS sales_zone,
			soi.qty,
			soi.uom,
			soi.item_name AS product,
			soi.rate,
			{freight_expression} AS freight,
			{optional_fields["credit_note"]} AS credit_note,
			{optional_fields["basic_freight"]} AS basic_freight,
			{optional_fields["freight_transport"]} AS freight_transport,
			{payment_terms_expression} AS payment_terms,
			{optional_fields["branch_manager"]} AS branch_manager,
			{warehouse_field} AS supply_from,
			wh.city AS plant_village,
			{optional_fields["dispatch_qty"]} AS dispatch_qty,
			{validity_expression} AS supply_validity,
			{optional_fields["dispatch_schedule"]} AS dispatch_schedule
		FROM `tabSales Order` so
		INNER JOIN `tabSales Order Item` soi ON soi.parent = so.name
		LEFT JOIN `tabCustomer` customer ON customer.name = so.customer
		LEFT JOIN `tabQuotation Item` quotation_item
			ON quotation_item.name = soi.quotation_item
		LEFT JOIN `tabQuotation` quotation
			ON quotation.name = quotation_item.parent AND quotation.docstatus < 2
		LEFT JOIN `tabWarehouse` wh ON wh.name = {warehouse_field}
		WHERE {" AND ".join(conditions)}
		ORDER BY so.transaction_date, so.name, soi.idx
	"""
	rows = frappe.db.sql(sql, query_filters, as_dict=True)

	for row in rows:
		row.location = ", ".join(value for value in (row.city, row.state) if value)
		row.payment_terms = strip_html(row.payment_terms or "").strip()
		row.freight = row.freight or 0

	return rows
