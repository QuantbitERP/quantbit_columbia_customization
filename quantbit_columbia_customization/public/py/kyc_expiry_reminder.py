import frappe
from frappe.utils import add_days, escape_html, get_url_to_form, today


def _get_parent_territory_manager(territory):
	"""Return the parent territory manager for a customer's territory."""
	if not territory:
		return None

	territory_doc = frappe.db.get_value(
		"Territory",
		territory,
		["parent_territory", "is_group", "territory_manager"],
		as_dict=True,
	)
	if not territory_doc:
		return None

	if territory_doc.is_group:
		return territory_doc.territory_manager

	if territory_doc.parent_territory:
		parent_manager = frappe.db.get_value(
			"Territory",
			territory_doc.parent_territory,
			"territory_manager",
		)
		if parent_manager:
			return parent_manager

	return territory_doc.territory_manager


def _get_sales_person_email(sales_person):
	"""Get the enabled user's email linked to a Sales Person."""
	if not sales_person:
		return None

	user = frappe.db.get_value("Sales Person", sales_person, "custom_user_id")
	if user:
		return frappe.db.get_value("User", {"name": user, "enabled": 1}, "email")

	return frappe.db.get_value("User", {"name": sales_person, "enabled": 1}, "email")


def send_kyc_expiry_reminder():
	"""Email parent territory managers when a customer's KYC expires in 7 days."""
	reminder_date = add_days(today(), 7)
	customers = frappe.get_all(
		"Customer",
		filters={"kyc_expiry_date": reminder_date, "disabled": 0},
		fields=["name", "customer_name", "territory", "kyc_expiry_date"],
	)

	for customer in customers:
		manager = _get_parent_territory_manager(customer.territory)
		recipient = _get_sales_person_email(manager)
		if not recipient:
			frappe.logger("kyc_expiry_reminder").warning(
				f"No enabled email recipient found for parent territory manager "
				f"{manager or 'not set'} on Customer {customer.name}"
			)
			continue

		customer_name = escape_html(customer.customer_name or customer.name)
		customer_url = get_url_to_form("Customer", customer.name)
		title = f"KYC Expiry Reminder - {customer.name}"
		message = f"""
		<p>Dear Sales Manager,</p>
		<p>The KYC for customer
		<a href="{customer_url}"><strong>{customer_name}</strong></a>
		(<strong>{escape_html(customer.name)}</strong>) is due to expire on
		<strong>{reminder_date}</strong>, in 7 days.</p>
		<p>Please review and initiate the required renewal or approval process.</p>
		"""

		try:
			frappe.sendmail(
				recipients=[recipient],
				subject=title,
				message=message,
				reference_doctype="Customer",
				reference_name=customer.name,
			)
		except Exception:
			frappe.log_error(
				title=f"Failed to send KYC expiry reminder for Customer {customer.name}",
				message=frappe.get_traceback(),
			)
