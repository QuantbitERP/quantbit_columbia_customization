import frappe


def fetch_payment_terms_from_quotation(doc, method=None):
	if doc.doctype != "Sales Order" or not doc.is_new():
		return

	quotation_names = {
		row.prevdoc_docname
		for row in doc.get("items") or []
		if row.get("prevdoc_docname")
	}
	if len(quotation_names) != 1:
		return

	quotation = frappe.get_doc("Quotation", quotation_names.pop())
	if not quotation.payment_terms_template and not quotation.get("payment_schedule"):
		return

	doc.payment_terms_template = quotation.payment_terms_template
	doc.set("payment_schedule", [])
	schedule_fields = [
		field.fieldname
		for field in frappe.get_meta("Payment Schedule").fields
		if field.fieldname
		and field.fieldtype not in ("Section Break", "Column Break", "Tab Break", "HTML", "Button")
		and field.fieldname
		not in {
			"name",
			"parent",
			"parentfield",
			"parenttype",
			"idx",
			"doctype",
			"docstatus",
			"owner",
			"creation",
			"modified",
			"modified_by",
		}
	]
	for schedule_row in quotation.get("payment_schedule") or []:
		doc.append("payment_schedule", {field: schedule_row.get(field) for field in schedule_fields})
