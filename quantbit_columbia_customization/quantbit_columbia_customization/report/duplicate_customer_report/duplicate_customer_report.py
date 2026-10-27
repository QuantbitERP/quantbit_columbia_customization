# Copyright (c) 2026, Quantbit Technologies Pvt.Ltd. and contributors
# For license information, please see license.txt

from frappe import _
import frappe


def get_columns() -> list[dict]:
	"""Return columns for the duplicate customer report.

	Columns: Customer, GST, PAN, Mobile No.,Territory,Manager
	"""
	return [
		{"label": _("Customer"), "fieldname": "customer", "fieldtype": "Link", "options": "Customer"},
		{"label": _("GST"), "fieldname": "gstin", "fieldtype": "Data"},
		{"label": _("PAN"), "fieldname": "pan", "fieldtype": "Data"},
		{"label": _("Mobile No."), "fieldname": "mobile_no", "fieldtype": "Data"},
		{
			"label": _("Territory"),
			"fieldname": "territory",
			"fieldtype": "Link",
			"options": "Territory",
			"width": 180,
		},
		{
			"label": _("Manager"),
			"fieldname": "manager",
			"fieldtype": "Link",
			"options": "Sales Person",
			"width": 200,
		},
	]



def execute(filters: dict | None = None):
	"""Return columns and data for the report.

	This is the main entry point for the report. It accepts the filters as a
	dictionary and should return columns and data. It is called by the framework
	every time the report is refreshed or a filter is updated.
	"""
	columns = get_columns()
	data = get_data()

	return columns, data

def execute_snapshot_report(filters: dict | None = None):
	"""Return columns and data for the report.

	This is the main entry point for snapshot report. When 'Synced
	Report' is enabled in report, framework will call this method
	every time the report is refreshed or a filter is updated. It
	accepts the same filters as normal execute. But a utility method -
	get_latest_sync, is also imported.

	"""
	from frappe.database.duckdb.database import get_latest_sync

	columns = get_columns()
	data = get_data()

	return columns, data

# Duplicate get_columns removed; using custom columns defined earlier.


def get_data() -> list[dict]:
	"""Return customer duplicate details with the assigned territory manager."""
	data = frappe.get_all('Customer', fields=['name', 'gstin', 'pan', 'mobile_no', 'territory'])

	# Pre-fetch all territories for fast manager lookup
	territories = {
		t.name: t
		for t in frappe.get_all(
			'Territory',
			fields=['name', 'parent_territory', 'is_group', 'territory_manager'],
		)
	}

	results = []
	for d in data:
		territory_name = d.get('territory')
		manager = _resolve_territory_manager(territory_name, territories)
		results.append({
			'customer': d.get('name'),
			'gstin': d.get('gstin') or '',
			'pan': d.get('pan') or '',
			'mobile_no': d.get('mobile_no') or '',
			'territory': territory_name or '',
			'manager': manager or '',
		})
	return results


def _resolve_territory_manager(territory_name, territories):
	"""Resolve the territory's manager, falling back to the nearest parent manager."""
	if not territory_name or territory_name not in territories:
		return None

	terr = territories[territory_name]
	if terr.get("territory_manager"):
		return terr.get("territory_manager")

	curr_name = terr.get("parent_territory")
	visited = {territory_name}
	while curr_name and curr_name in territories and curr_name not in visited:
		visited.add(curr_name)
		parent_terr = territories[curr_name]
		if parent_terr.get("territory_manager"):
			return parent_terr.get("territory_manager")
		curr_name = parent_terr.get("parent_territory")

	return None
