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

	# System Notification

	manager = _get_territory_manager(doc.customer)
	recipient = _get_manager_email(manager)
	manager_user = frappe.db.get_value("Sales Person", manager, "custom_user_id") if manager else None
	notification_user = (
		frappe.db.get_value("User", {"name": manager_user, "enabled": 1}, "name")
		if manager_user
		else None
	)

	sales_order_url = get_url_to_form(doc.doctype, doc.name)
	customer_name = escape_html(doc.customer_name or doc.customer)
	if notification_user:
		try:
			frappe.get_doc(
				{
					"doctype": "Notification Log",
					"type": "Alert",
					"for_user": notification_user,
					"from_user": frappe.session.user,
					"document_type": doc.doctype,
					"document_name": doc.name,
					"title": f"Credit limit exceeded for Sales Order {doc.name}",
					"description": (
						f'Sales Order <a href="{sales_order_url}">{escape_html(doc.name)}</a> for '
						f"<strong>{customer_name}</strong> exceeds the customer's credit limit."
						"<table style='border-collapse: collapse;'>"
						f"<tr><th>Sales Order amount</th><td>{order_amount:,.2f}</td></tr>"
						f"<tr><th>Customer exposure</th><td>{new_exposure:,.2f}</td></tr>"
						f"<tr><th>Credit limit</th><td>{credit_limit:,.2f}</td></tr>"
						"</table>"
					),
				}
			).insert(ignore_permissions=True)
		except Exception:
			frappe.log_error(
				title=f"Failed system notification for Sales Order {doc.name}",
				message=frappe.get_traceback(),
			)
	else:
		frappe.logger("so_exceeds_credit_limit").warning(
			f"No enabled User account found for parent territory manager {manager} "
			f"on customer {doc.customer}; skipping system notification for Sales Order {doc.name}."
		)

	if not recipient:
		frappe.logger("so_exceeds_credit_limit").warning(
			f"No parent territory manager email found for customer {doc.customer}; "
			f"skipping email for Sales Order {doc.name}."
		)
		return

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


def notify_approved_customer_credit_limit_changed(doc, method=None):
	"""Notify the customer's territory manager when an approved customer's limit changes."""
	if doc.doctype != "Customer" or getattr(doc, "workflow_state", None) != "Approved":
		return

	previous_doc = doc.get_doc_before_save()
	if not previous_doc:
		return

	previous_limits = {
		row.company: flt(row.credit_limit)
		for row in (getattr(previous_doc, "credit_limits", None) or [])
		if row.company
	}
	current_limits = {
		row.company: flt(row.credit_limit)
		for row in (getattr(doc, "credit_limits", None) or [])
		if row.company
	}

	changed_limits = []
	for company in sorted(set(previous_limits) | set(current_limits)):
		old_limit = previous_limits.get(company)
		new_limit = current_limits.get(company)
		if old_limit is not None and old_limit != new_limit:
			changed_limits.append((company, old_limit, new_limit))

	if not changed_limits:
		return

	manager = _get_territory_manager(doc.name)
	recipient = _get_manager_email(manager)
	if not recipient:
		frappe.logger("customer_credit_limit").warning(
			f"No parent territory manager email found for customer {doc.name}; "
			"skipping approved customer credit-limit notification."
		)
		return

	customer_url = get_url_to_form(doc.doctype, doc.name)
	customer_name = escape_html(doc.customer_name or doc.name)
	limit_rows = "".join(
		f'<tr><td style="padding: 8px 12px; border: 1px solid #dddddd;">{escape_html(company)}</td>'
		f'<td style="padding: 8px 12px; border: 1px solid #dddddd;">'
		f'{"Not set" if old_limit is None else f"{old_limit:,.2f}"}</td>'
		f'<td style="padding: 8px 12px; border: 1px solid #dddddd;">'
		f'{"Not set" if new_limit is None else f"{new_limit:,.2f}"}</td></tr>'
		for company, old_limit, new_limit in changed_limits
	)
	message = f"""
		<p>Dear Sales manager.</p>
		<p>The credit limit for approved customer
		<a href="{customer_url}">{escape_html(doc.name)}</a>
		(<strong>{customer_name}</strong>) has changed.</p>
		<table style="border-collapse: collapse; width: 100%; max-width: 700px; margin: 16px 0;">
			<thead>
				<tr>
					<th style="padding: 8px 12px; border: 1px solid #dddddd; text-align: left;">Company</th>
					<th style="padding: 8px 12px; border: 1px solid #dddddd; text-align: left;">Previous credit limit</th>
					<th style="padding: 8px 12px; border: 1px solid #dddddd; text-align: left;">New credit limit</th>
				</tr>
			</thead>
			<tbody>
			{limit_rows}
			</tbody>
		</table>
	"""
	
	# System Notification

	manager_user = frappe.db.get_value("Sales Person", manager, "custom_user_id")
	manager_email = frappe.db.get_value("User", manager_user, "email") if manager_user else None
	notification_user = (
		frappe.db.get_value("User", {"email": manager_email, "enabled": 1}, "name")
		if manager_email
		else None
	)
	if notification_user:
		try:
			frappe.get_doc(
				{
					"doctype": "Notification Log",
					"type": "Alert",
					"for_user": notification_user,
					"from_user": frappe.session.user,
					"document_type": doc.doctype,
					"document_name": doc.name,
					"title": f"Credit limit changed for customer {doc.name}",
					"description": (
						f"The credit limit for approved customer {customer_name} has changed."
						'<table style="border-collapse: collapse;">'
						"<thead><tr><th>Company</th><th>Previous credit limit</th>"
						"<th>New credit limit</th></tr></thead>"
						f"<tbody>{limit_rows}</tbody></table>"
						f'<p><a href="{customer_url}">View customer</a></p>'
					),
				}
			).insert(ignore_permissions=True)
		except Exception:
			frappe.log_error(
				title=f"Failed system notification for Customer {doc.name}",
				message=frappe.get_traceback(),
			)
	else:
		frappe.logger("customer_credit_limit").warning(
			f"Could not resolve an enabled User for parent territory manager {manager} "
			f"on customer {doc.name}; skipping system notification."
		)

	try:
		frappe.sendmail(
			recipients=[recipient],
			subject=f"Customer Credit Limit Changed: {doc.name}",
			message=message,
			reference_doctype=doc.doctype,
			reference_name=doc.name,
			now=True,
		)
	except Exception:
		frappe.log_error(
			title=f"Failed credit-limit email for Customer {doc.name}",
			message=frappe.get_traceback(),
		)
