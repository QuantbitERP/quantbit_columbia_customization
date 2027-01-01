# Copyright (c) 2026, Quantbit Technologies Pvt.Ltd. and contributors
# For license information, please see license.txt

from frappe import _
import frappe


def execute(filters: dict | None = None):
	filters = frappe._dict(filters or {})
	return get_columns(), get_data(filters)


def get_columns() -> list[dict]:
	return [
		{"label": _("Party Name"), "fieldname": "party_name", "fieldtype": "Data", "width": 200},
		{"label": _("Destination"), "fieldname": "destination", "fieldtype": "Data", "width": 130},
		{"label": _("Plant"), "fieldname": "plant", "fieldtype": "Data", "width": 130},
		{"label": _("Products"), "fieldname": "product", "fieldtype": "Data", "width": 120},
		{"label": _("Qty"), "fieldname": "qty", "fieldtype": "Data", "width": 110},
		{"label": _("Tanker No"), "fieldname": "tanker_no", "fieldtype": "Data", "width": 140},
		{"label": _("Transporter"), "fieldname": "transporter", "fieldtype": "Data", "width": 180},
		{
			"label": _("HO Clearance Time & Date"),
			"fieldname": "ho_clearance_date_time",
			"fieldtype": "Datetime",
			"width": 180,
		},
		{
			"label": _("Tanker Report Time & Date"),
			"fieldname": "tanker_report_date_time",
			"fieldtype": "Datetime",
			"width": 180,
		},
		{
			"label": _("Tanker Capacity"),
			"fieldname": "tanker_capacity",
			"fieldtype": "Data",
			"width": 120,
		},
		{
			"label": _("Current Status"),
			"fieldname": "current_status",
			"fieldtype": "Data",
			"width": 130,
		},
		{"label": _("Type"), "fieldname": "booking_type", "fieldtype": "Data", "width": 100},
	]


def get_data(filters: dict) -> list[dict]:
	parent_filters = [["docstatus", "<", 2]]
	if (
		filters.get("from_date")
		and filters.get("to_date")
		and frappe.utils.getdate(filters.from_date) > frappe.utils.getdate(filters.to_date)
	):
		frappe.throw(_("From Date cannot be after To Date."))

	if filters.get("from_date") and filters.get("to_date"):
		parent_filters.extend(
			[
				["posting_date", ">=", filters.from_date],
				["posting_date", "<=", filters.to_date],
			]
		)
	elif filters.get("from_date"):
		parent_filters.append(["posting_date", ">=", filters.from_date])
	elif filters.get("to_date"):
		parent_filters.append(["posting_date", "<=", filters.to_date])
	if filters.get("transporter"):
		parent_filters.append(["supplier", "=", filters.transporter])
	if filters.get("plant"):
		parent_filters.append(["plant", "=", filters.plant])

	registers = frappe.get_list(
		"Daily Dispatch Register",
		filters=parent_filters,
		fields=[
			"name",
			"vehicle",
			"plant",
			"transporter_name",
			"supplier",
			"ho_clearance_date_time",
			"tanker_report_date_time",
			"current_status",
			"booking_type",
		],
		order_by="departure_time asc, name asc",
	)
	if not registers:
		return []

	registers_by_name = {register.name: register for register in registers}
	plant_names = {register.plant for register in registers if register.plant}
	if filters.get("plant"):
		plant_names.add(filters.plant)
	plants_by_name = {
		plant.name: plant.warehouse_name
		for plant in frappe.get_all(
			"Warehouse",
			filters={"name": ["in", list(plant_names)]},
			fields=["name", "warehouse_name"],
		)
	} if plant_names else {}
	vehicle_names = list({register.vehicle for register in registers if register.vehicle})
	vehicle_numbers = {
		vehicle.name: vehicle.license_plate
		for vehicle in frappe.get_all(
			"Vehicle",
			filters={"name": ["in", vehicle_names]},
			fields=["name", "license_plate"],
		)
	} if vehicle_names else {}
	detail_filters = {
		"parent": ["in", list(registers_by_name)],
		"parenttype": "Daily Dispatch Register",
		"parentfield": "customer_details",
	}
	if filters.get("party"):
		detail_filters["party"] = filters.party
	if filters.get("product"):
		detail_filters["item_code"] = filters.product

	customer_details = frappe.get_all(
		"Customer Details",
		filters=detail_filters,
		fields=[
			"parent",
			"idx",
			"party",
			"party_name",
			"destination",
			"item_code",
			"item_name",
			"quantity",
			"uom",
		],
		order_by="parent asc, idx asc",
	)

	details_by_parent = {}
	for detail in customer_details:
		details_by_parent.setdefault(detail.parent, []).append(detail)

	rows = []
	for register in registers:
		details = details_by_parent.get(register.name, [])
		if not details and (filters.get("party") or filters.get("product")):
			continue

		for detail in details or [None]:
			quantity = frappe.utils.flt(detail.quantity) if detail else 0
			qty = (
				f"{frappe.format_value(quantity, {'fieldtype': 'Float'})} {detail.uom or ''}".strip()
				if detail
				else ""
			)
			rows.append(
				{
					"register_name": register.name,
					"party": detail.party if detail else "",
					"party_name": detail.party_name if detail else "",
					"destination": detail.destination if detail else "",
					"plant": register.plant,
					"plant_name": plants_by_name.get(register.plant, register.plant),
					"item_code": detail.item_code if detail else "",
					"product": detail.item_name if detail else "",
					"qty": qty,
					"quantity_value": quantity,
					"uom": detail.uom if detail else "",
					"tanker_no": vehicle_numbers.get(register.vehicle, register.vehicle),
					"transporter": register.transporter_name or register.supplier,
					"ho_clearance_date_time": register.ho_clearance_date_time,
					"tanker_report_date_time": register.tanker_report_date_time,
					"tanker_capacity": qty,
					"current_status": register.current_status,
					"booking_type": register.booking_type,
				}
			)

	return rows
