# Copyright (c) 2026, Quantbit Technologies Pvt.Ltd. and contributors
# For license information, please see license.txt

import frappe
from frappe import _


def execute(filters: dict | None = None):
	"""Return columns and data for the report."""
	columns = get_columns()
	data = get_data(filters)

	return columns, data


def get_columns() -> list[dict]:
	"""Return columns for the report.

	Columns: Customer, Territory, Zone, Manager
	"""
	return [
		{
			"label": _("Customer"),
			"fieldname": "customer",
			"fieldtype": "Link",
			"options": "Customer",
			"width": 220,
		},
		{
			"label": _("Territory"),
			"fieldname": "territory",
			"fieldtype": "Link",
			"options": "Territory",
			"width": 180,
		},
		{
			"label": _("Zone"),
			"fieldname": "zone",
			"fieldtype": "Link",
			"options": "Sales Zone",
			"width": 160,
		},
		{
			"label": _("Manager"),
			"fieldname": "manager",
			"fieldtype": "Link",
			"options": "Sales Person",
			"width": 200,
		},
	]


def get_data(filters: dict | None = None) -> list[dict]:
	"""Return data for the report.

	Fetch the customer from Customer doctype.
	From that go to territory:
	- If territory has (Is Group) checked -> take that territory manager
	- If NOT (Is Group) checked -> go to its parent territory through the territory and take that territory manager
	"""
	filters = filters or {}

	territories = {
		t.name: t
		for t in frappe.get_all(
			"Territory",
			fields=["name", "parent_territory", "is_group", "territory_manager"],
		)
	}

	sales_zones = {z.name for z in frappe.get_all("Sales Zone", fields=["name"])}

	customer_filters = {}
	if filters.get("customer"):
		customer_filters["name"] = filters.get("customer")

	if filters.get("territory"):
		selected_territory = filters.get("territory")
		selected_terr = territories.get(selected_territory)
		if selected_terr and selected_terr.is_group:
			matching_territories = [
				t_name
				for t_name, t_val in territories.items()
				if t_name == selected_territory or t_val.parent_territory == selected_territory
			]
			customer_filters["territory"] = ["in", matching_territories]
		else:
			customer_filters["territory"] = selected_territory

	customers = frappe.get_all(
		"Customer",
		filters=customer_filters,
		fields=["name", "customer_name", "territory", "custom_sales_zone"],
		order_by="name asc",
	)

	data = []
	for cust in customers:
		territory_name = cust.territory
		zone = cust.custom_sales_zone
		manager = None

		if territory_name and territory_name in territories:
			terr = territories[territory_name]

			# Resolve Zone if not already present on Customer
			if not zone:
				if terr.is_group:
					if terr.name in sales_zones:
						zone = terr.name
				else:
					parent_name = terr.parent_territory
					if parent_name and parent_name in sales_zones:
						zone = parent_name
					elif parent_name and parent_name != "All Territories":
						zone = parent_name

			# Manager Resolution Logic:
			# If territory has (Is Group) checked -> take that territory manager
			# If NOT (Is Group) checked -> go to its parent territory through the territory and take that territory manager
			if terr.is_group:
				manager = terr.territory_manager
			else:
				parent_name = terr.parent_territory
				if parent_name and parent_name in territories:
					manager = territories[parent_name].territory_manager
				if not manager:
					manager = terr.territory_manager

		# Apply filters for zone and manager if provided
		if filters.get("zone") and zone != filters.get("zone"):
			continue
		if filters.get("manager") and manager != filters.get("manager"):
			continue

		data.append(
			{
				"customer": cust.name,
				"territory": territory_name,
				"zone": zone,
				"manager": manager,
			}
		)

	return data
