import frappe


def notify_quotation_submission(doc, method=None):
	quotation_url = frappe.utils.get_url_to_form("Quotation", doc.name)
	quotation_name = frappe.utils.escape_html(doc.name)
	customer_name = frappe.utils.escape_html(doc.party_name or "")

	frappe.sendmail(
		recipients=["tejal.kumbhar@erpdata.in"],
		subject=f"Quotation submitted: {doc.name}",
		message=(
			"<p>A quotation has been submitted.</p>"
			f"<p>Quotation: {quotation_name}<br>"
			f"Customer: {customer_name}</p>"
			f'<p><a href="{quotation_url}">View quotation</a></p>'
		),
		attachments=[
			{
				"print_format_attachment": 1,
				"doctype": "Quotation",
				"name": doc.name,
				"print_format": doc.meta.default_print_format or "Standard",
				"file_name": doc.name,
			}
		],
		reference_doctype="Quotation",
		reference_name=doc.name,
		now=True,
	)
