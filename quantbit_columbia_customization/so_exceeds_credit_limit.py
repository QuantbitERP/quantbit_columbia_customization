import frappe
from frappe.utils import cint, escape_html, flt, get_url_to_form
from erpnext.selling.doctype.customer.customer import get_credit_limit, get_customer_outstanding


def _get_territory_manager(customer):
	territory = frappe.db.get_value("Customer", customer, "territory")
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

	parent_manager = (
		frappe.db.get_value("Territory", territory_doc.parent_territory, "territory_manager")
		if territory_doc.parent_territory
		else None
	)
	return parent_manager or territory_doc.territory_manager


def _get_manager_email(manager):
	if not manager:
		return None

	user = frappe.db.get_value("Sales Person", manager, "custom_user_id")
	if not user:
		return None

	return frappe.db.get_value("User", user, "email") or user


def notify_sales_order_credit_limit_exceeded(doc, method=None):
	"""Email the customer's parent territory manager when a draft order crosses its credit limit."""
	if doc.doctype != "Sales Order" or cint(doc.docstatus) != 0:
		return

	customer_credit_limit = frappe.db.get_value(
		"Customer Credit Limit",
		{"parent": doc.customer, "parenttype": "Customer", "company": doc.company},
		["credit_limit", "bypass_credit_limit_check"],
		as_dict=True,
	)
	if customer_credit_limit and cint(customer_credit_limit.bypass_credit_limit_check):
		return

	credit_limit = get_credit_limit(doc.customer, doc.company)
	if credit_limit <= 0:
		return

	outstanding = get_customer_outstanding(doc.customer, doc.company)
	order_amount = flt(doc.base_grand_total) * (100 - flt(doc.per_billed)) / 100
	new_exposure = flt(outstanding) + order_amount
	if new_exposure <= credit_limit:
		return

	previous_doc = doc.get_doc_before_save()
	if (
		previous_doc
		and previous_doc.docstatus == 0
		and previous_doc.customer == doc.customer
		and previous_doc.company == doc.company
	):
		previous_amount = flt(previous_doc.base_grand_total) * (
			100 - flt(previous_doc.per_billed)
		) / 100
		if flt(outstanding) + previous_amount > credit_limit:
			return

	manager = _get_territory_manager(doc.customer)
	recipient = _get_manager_email(manager)
	if not recipient:
		frappe.logger("so_exceeds_credit_limit").warning(
			f"No parent territory manager email found for customer {doc.customer}; "
			f"skipping credit-limit notification for Sales Order {doc.name}."
		)
		return

	sales_order_url = get_url_to_form(doc.doctype, doc.name)
	customer_name = escape_html(doc.customer_name or doc.customer)
	message = f"""
		<p>Dear Territory Manager,</p>
		<p>Sales Order <a href="{sales_order_url}">{escape_html(doc.name)}</a> for
		<strong>{customer_name}</strong> exceeds the customer's credit limit.</p>
		<table>
			<tr><td>Sales Order amount</td><td>{order_amount:,.2f}</td></tr>
			<tr><td>Customer exposure after this order</td><td>{new_exposure:,.2f}</td></tr>
			<tr><td>Credit limit</td><td>{credit_limit:,.2f}</td></tr>
		</table>
	"""

	try:
		frappe.sendmail(
			recipients=[recipient],
			subject=f"Credit Limit Exceeded: Sales Order {doc.name}",
			message=message,
			reference_doctype=doc.doctype,
			reference_name=doc.name,
			now=True,
		)
	except Exception:
		frappe.log_error(
			title=f"Failed credit-limit email for Sales Order {doc.name}",
			message=frappe.get_traceback(),
		)