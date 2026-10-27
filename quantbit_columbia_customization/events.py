import frappe


def notify_document_approval(doc, method=None):
	"""Send a formatted email to the territory manager when a Quotation or Sales Order is approved."""

	# Avoid duplicate notifications in the same request
	if getattr(doc.flags, "approval_notified", False):
		return

	# Only send when workflow state is "Approved" (if workflow is configured)
	if getattr(doc, "workflow_state", None):
		if doc.workflow_state != "Approved":
			return
	elif doc.docstatus != 1:
		# If no workflow_state, only proceed when submitted
		return

	doc.flags.approval_notified = True

	# Determine customer & territory
	customer = doc.party_name if doc.doctype == "Quotation" else getattr(doc, "customer", None)
	territory = getattr(doc, "territory", None)
	if not territory and getattr(doc, "party_name", None):
		if getattr(doc, "quotation_to", None) == "Lead":
			territory = frappe.db.get_value("Lead", doc.party_name, "territory")
		else:
			territory = frappe.db.get_value("Customer", doc.party_name, "territory")
	elif not territory and customer:
		territory = frappe.db.get_value("Customer", customer, "territory")

	# Determine dynamic recipient: Territory manager's User ID
	manager_sales_person = frappe.db.get_value("Territory", territory, "territory_manager") if territory else None
	manager_user = frappe.db.get_value("Sales Person", manager_sales_person, "custom_user_id") if manager_sales_person else None
	recipient_email = (
		manager_user
		or (frappe.db.get_value("User", manager_sales_person, "email") if manager_sales_person else None)
		or getattr(doc, "owner", None)
	)

	if not recipient_email:
		frappe.logger("events").warning(f"No recipient found for approval notification of {doc.doctype} {doc.name}")
		return

	# Format labels based on DocType
	if doc.doctype == "Quotation":
		doc_type_lower = "quotation"
		number_label = "Quotation Number"
		doc_type_display = "Sales Quotation"
		button_label = "VIEW QUOTATION"
		subject = f"Quotation Approved: {doc.name}"
	else:
		doc_type_lower = "sales order"
		number_label = "Sales Order Number"
		doc_type_display = "Sales Order"
		button_label = "VIEW SALES ORDER"
		subject = f"Sales Order Approved: {doc.name}"

	doc_url = frappe.utils.get_url_to_form(doc.doctype, doc.name)
	doc_name = frappe.utils.escape_html(doc.name)
	customer_name = frappe.utils.escape_html(doc.customer_name or customer or "")

	message = f"""
	<div style="font-family: Arial, sans-serif; color: #333333; max-width: 650px; margin: auto;">
		<p>Dear Team,</p>

		<p>A {doc_type_lower} has been <strong>Approved</strong>. Please find the {doc_type_lower} details below.</p>

		<table style="width: 100%; border-collapse: collapse; margin: 20px 0;">
			<tr style="background-color: #f5f5f5;">
				<td style="padding: 10px 14px; border: 1px solid #dddddd; font-weight: bold; width: 40%;">{number_label}</td>
				<td style="padding: 10px 14px; border: 1px solid #dddddd;">{doc_name}</td>
			</tr>
			<tr>
				<td style="padding: 10px 14px; border: 1px solid #dddddd; font-weight: bold;">Customer Name</td>
				<td style="padding: 10px 14px; border: 1px solid #dddddd;">{customer_name}</td>
			</tr>
			<tr style="background-color: #f5f5f5;">
				<td style="padding: 10px 14px; border: 1px solid #dddddd; font-weight: bold;">Status</td>
				<td style="padding: 10px 14px; border: 1px solid #dddddd;">Approved</td>
			</tr>
			<tr>
				<td style="padding: 10px 14px; border: 1px solid #dddddd; font-weight: bold;">Document Type</td>
				<td style="padding: 10px 14px; border: 1px solid #dddddd;">{doc_type_display}</td>
			</tr>
		</table>

		<p style="text-align: center; margin: 25px 0;">
			<a href="{doc_url}"
			   style="background-color: #4CAF50; color: #ffffff; padding: 12px 28px;
			          text-decoration: none; border-radius: 5px; font-weight: bold;
			          display: inline-block; font-size: 14px;">
				{button_label}
			</a>
		</p>

		<p>The {doc_type_lower} PDF is attached to this email for your reference.</p>
		<p>Please review the {doc_type_lower} details in ERPNext.</p>

		<br>
		<p>Regards,<br><strong>Sales Team</strong></p>

		<hr style="border: none; border-top: 1px solid #dddddd; margin: 20px 0;">
		<p style="font-size: 12px; color: #888888;">Automated notification from ERPNext.</p>
	</div>
	"""

	# Determine print format: use selected Print Format if set on document, else fallback to default/Standard
	selected_print_format = (
		getattr(doc, "custom_print_format", None)
		or getattr(doc, "print_format", None)
		or doc.meta.default_print_format
		or "Standard"
	)

	try:
		frappe.sendmail(
			recipients=[recipient_email],
			subject=subject,
			message=message,
			attachments=[
				{
					"print_format_attachment": 1,
					"doctype": doc.doctype,
					"name": doc.name,
					"print_format": selected_print_format,
					"file_name": doc.name,
				}
			],
			reference_doctype=doc.doctype,
			reference_name=doc.name,
			now=True,
		)
	except Exception:
		frappe.log_error(
			title=f"Failed to send {doc.doctype} approval email for {doc.name}",
			message=frappe.get_traceback(),
		)


def notify_quotation_approval(doc, method=None):
	notify_document_approval(doc, method=method)


def notify_sales_order_approval(doc, method=None):
	notify_document_approval(doc, method=method)


@frappe.whitelist()
def notify_unapproved_customers(hours: int = 24, now: bool = True):
	"""Send consolidated email reminder to territory managers for customers pending approval > 24 hours."""
	from quantbit_columbia_customization.customer_approval_reminder import (
		send_unapproved_customers_alert,
	)

	return send_unapproved_customers_alert(hours=hours, now=now)

