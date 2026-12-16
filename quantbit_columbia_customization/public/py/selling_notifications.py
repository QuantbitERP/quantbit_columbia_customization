import frappe


ALLOWED_NOTIFICATION_DOCTYPES = {"Quotation", "Sales Order", "Customer", "Item"}


@frappe.whitelist()
def get_notifications(doctype: str = None, limit: int = 20):
	try:
		limit = min(max(int(limit), 1), 100)
	except (TypeError, ValueError):
		frappe.throw("Notification limit must be a positive integer.")

	if doctype:
		requested_doctypes = [item.strip() for item in doctype.split(",") if item.strip()]
	else:
		requested_doctypes = list(ALLOWED_NOTIFICATION_DOCTYPES)

	if not requested_doctypes or any(
		item not in ALLOWED_NOTIFICATION_DOCTYPES for item in requested_doctypes
	):
		frappe.throw("Notifications are not available for this DocType.")

	filters = {"document_type": ["in", requested_doctypes]}
	if len(requested_doctypes) == 1:
		filters = {"document_type": requested_doctypes[0]}

	notification_logs = frappe.get_list(
		"Notification Log",
		fields=["*"],
		filters=filters,
		limit_page_length=limit,
		order_by="creation desc",
	)

	counts = {}
	for notification_doctype in ALLOWED_NOTIFICATION_DOCTYPES:
		counts[notification_doctype] = frappe.db.count(
			"Notification Log",
			filters={
				"document_type": notification_doctype,
				"for_user": frappe.session.user,
				"read": 0,
			},
		)

	users = {log.from_user for log in notification_logs if log.from_user}
	user_info = frappe._dict()
	for user in users:
		frappe.utils.add_user_info(user, user_info)

	return {
		"notification_logs": notification_logs,
		"user_info": user_info,
		"counts": counts,
	}
