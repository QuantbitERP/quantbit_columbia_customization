# # Copyright (c) 2026, Quantbit Technologies Pvt.Ltd. and contributors
# # For license information, please see license.txt

# from collections import defaultdict
# import frappe
# from frappe import _
# from frappe.utils import (
# 	add_to_date,
# 	escape_html,
# 	format_datetime,
# 	get_datetime,
# 	get_url_to_form,
# 	get_url_to_list,
# 	now_datetime,
# 	time_diff_in_hours,
# 	today,
# )


# def get_territory_manager(territory_name: str | None, territories: dict) -> str | None:
# 	"""Resolve territory manager using the same logic as the Customer Report.

# 	- If Territory has (Is Group) checked -> take that territory's manager
# 	- If NOT (Is Group) checked -> go to parent territory through the territory and take that territory's manager
# 	- Fallback to territory's own manager if parent has none set
# 	"""
# 	if not territory_name or territory_name not in territories:
# 		return None

# 	terr = territories[territory_name]
# 	if terr.get("is_group"):
# 		return terr.get("territory_manager")

# 	parent_name = terr.get("parent_territory")
# 	if parent_name and parent_name in territories:
# 		parent_manager = territories[parent_name].get("territory_manager")
# 		if parent_manager:
# 			return parent_manager

# 	# Fallback if parent territory does not have a manager assigned
# 	return terr.get("territory_manager")


# def resolve_customer_zone(cust: dict, territories: dict) -> str | None:
# 	"""Resolve customer zone from custom_sales_zone or territory hierarchy."""
# 	zone = cust.get("custom_sales_zone")
# 	if zone:
# 		return zone

# 	territory_name = cust.get("territory")
# 	if territory_name and territory_name in territories:
# 		terr = territories[territory_name]
# 		if terr.get("is_group"):
# 			return terr.get("name")
# 		parent = terr.get("parent_territory")
# 		if parent and parent != "All Territories":
# 			return parent

# 	return None


# def get_zone_manager(zone_name: str | None, territories: dict) -> str | None:
# 	"""Resolve manager for the given zone.

# 	Looks up the Territory record matching zone_name (e.g. North, East, South, West)
# 	and retrieves its territory_manager.
# 	"""
# 	if not zone_name:
# 		return None

# 	if zone_name in territories:
# 		terr = territories[zone_name]
# 		if terr.get("territory_manager"):
# 			return terr.get("territory_manager")

# 	return None


# def get_manager_email(sales_person_name: str | None, sales_persons: dict) -> str | None:
# 	"""Fetch the manager's User email from Sales Person custom_user_id."""
# 	if not sales_person_name or sales_person_name not in sales_persons:
# 		return None

# 	custom_user_id = sales_persons[sales_person_name].get("custom_user_id")
# 	if not custom_user_id:
# 		return None

# 	user_email = frappe.db.get_value("User", custom_user_id, "email")
# 	return user_email or custom_user_id


# def format_pending_duration(creation_dt) -> str:
# 	"""Return human-readable duration since creation."""
# 	if not creation_dt:
# 		return "N/A"

# 	hours = time_diff_in_hours(now_datetime(), get_datetime(creation_dt))
# 	if hours < 24:
# 		return f"{int(hours)} hrs"
# 	days = int(hours // 24)
# 	rem_hours = int(hours % 24)
# 	if rem_hours == 0:
# 		return f"{days}d"
# 	return f"{days}d {rem_hours}h"


# def build_email_content(
# 	manager_name: str,
# 	customers: list[dict],
# 	zone: str | None = None,
# 	hours: int = 24,
# ) -> tuple[str, str]:
# 	"""Generate an executive-grade HTML email for customer approval reminder grouped by zone."""
# 	count = len(customers)
# 	zone_desc = f" in Zone <strong>{escape_html(zone)}</strong>" if zone else ""

# 	if count == 1:
# 		subject = f"Action Required: Customer Approval Pending - {customers[0].get('name')}"
# 		intro_text = f"The following customer{zone_desc} is pending approval and requires your review:"
# 	else:
# 		subject = f"Action Required: {count} Customers Pending Approval"
# 		intro_text = f"The following <strong>{count} customers</strong>{zone_desc} are pending approval and require your review:"

# 	customer_rows_html = ""
# 	for idx, cust in enumerate(customers, 1):
# 		cust_id = escape_html(cust.get("name") or "")
# 		cust_name = escape_html(cust.get("customer_name") or "")
# 		territory = escape_html(cust.get("territory") or "Unassigned")
# 		creation_dt = cust.get("creation")
# 		creation_str = format_datetime(creation_dt, "dd-MMM-yyyy, hh:mm a") if creation_dt else "-"
# 		duration = format_pending_duration(creation_dt)
# 		doc_url = get_url_to_form("Customer", cust.get("name"))

# 		row_bg = "#ffffff" if idx % 2 != 0 else "#f8fafc"

# 		name_display = f"""
# 			<a href="{doc_url}" style="color: #2563eb; text-decoration: none; font-weight: 600; font-size: 13px;">{cust_id}</a>
# 			{f'<div style="font-size: 12px; color: #64748b; margin-top: 2px;">{cust_name}</div>' if cust_name and cust_name != cust_id else ''}
# 		"""

# 		customer_rows_html += f"""
# 			<tr style="background-color: {row_bg}; border-bottom: 1px solid #e2e8f0;">
# 				<td style="padding: 12px 14px; text-align: center; color: #94a3b8; font-size: 12px; font-weight: 500;">
# 					{idx}
# 				</td>
# 				<td style="padding: 12px 14px;">
# 					{name_display}
# 				</td>
# 				<td style="padding: 12px 14px; color: #334155; font-size: 13px;">
# 					<span style="background-color: #f1f5f9; color: #334155; padding: 3px 8px; border-radius: 4px; font-weight: 500; font-size: 12px;">
# 						{territory}
# 					</span>
# 				</td>
# 				<td style="padding: 12px 14px; color: #475569; font-size: 12px; white-space: nowrap;">
# 					{creation_str}
# 				</td>
# 				<td style="padding: 12px 14px; text-align: center; white-space: nowrap;">
# 					<span style="background-color: #fef3c7; color: #92400e; border: 1px solid #fde68a; padding: 3px 10px; border-radius: 12px; font-weight: 600; font-size: 11px; display: inline-block;">
# 						⏱ {duration}
# 					</span>
# 				</td>
# 			</tr>
# 		"""

# 	customer_list_url = get_url_to_list("Customer")

# 	html_message = f"""
# <!DOCTYPE html>
# <html>
# <head>
# 	<meta charset="utf-8">
# 	<meta name="viewport" content="width=device-width, initial-scale=1.0">
# 	<title>{escape_html(subject)}</title>
# </head>
# <body style="margin: 0; padding: 0; background-color: #f1f5f9; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;">
# 	<table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="background-color: #f1f5f9; padding: 30px 10px;">
# 		<tr>
# 			<td align="center">
# 				<!-- Main Container -->
# 				<table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="max-width: 720px; background-color: #ffffff; border-radius: 8px; overflow: hidden; box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05); border: 1px solid #e2e8f0;">
# 					<tr>
# 						<td style="padding: 28px 32px;">
# 							<p style="margin: 0 0 10px 0; font-size: 15px; color: #1e293b;">
# 								Dear <strong>{escape_html(manager_name)}</strong>,
# 							</p>
# 							<p style="margin: 0 0 20px 0; font-size: 14px; color: #475569; line-height: 1.5;">
# 								{intro_text}
# 							</p>

# 							<!-- Customer Records Table -->
# 							<table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="border-collapse: separate; border-spacing: 0; width: 100%; border: 1px solid #e2e8f0; border-radius: 6px; overflow: hidden;">
# 								<thead>
# 									<tr style="background-color: #f8fafc; border-bottom: 2px solid #e2e8f0;">
# 										<th style="padding: 11px 14px; text-align: center; font-size: 11px; font-weight: 700; color: #475569; text-transform: uppercase; letter-spacing: 0.5px; width: 36px;">
# 											#
# 										</th>
# 										<th style="padding: 11px 14px; text-align: left; font-size: 11px; font-weight: 700; color: #475569; text-transform: uppercase; letter-spacing: 0.5px;">
# 											Customer Details
# 										</th>
# 										<th style="padding: 11px 14px; text-align: left; font-size: 11px; font-weight: 700; color: #475569; text-transform: uppercase; letter-spacing: 0.5px;">
# 											Territory
# 										</th>
# 										<th style="padding: 11px 14px; text-align: left; font-size: 11px; font-weight: 700; color: #475569; text-transform: uppercase; letter-spacing: 0.5px;">
# 											Created On
# 										</th>
# 										<th style="padding: 11px 14px; text-align: center; font-size: 11px; font-weight: 700; color: #475569; text-transform: uppercase; letter-spacing: 0.5px;">
# 											Time Elapsed
# 										</th>
# 									</tr>
# 								</thead>
# 								<tbody>
# 									{customer_rows_html}
# 								</tbody>
# 							</table>

# 							<p style="margin: 24px 0 0 0; font-size: 14px; color: #334155; line-height: 1.5;">
# 								Regards,<br>
# 								<strong>Sales Administration</strong>
# 							</p>
# 						</td>
# 					</tr>
# 				</table>
# 			</td>
# 		</tr>
# 	</table>
# </body>
# </html>
# 	"""

# 	return subject, html_message


# @frappe.whitelist()
# def send_unapproved_customers_alert(
# 	hours: int = 24,
# 	now: bool = True,
# 	force: bool = False,
# ) -> dict:
# 	"""Automatically collect customers by same Zone, then send email to that Zone's manager after 24 hours.

# 	Runs automatically in the background daily at 11:00 AM via Frappe's cron scheduler.
# 	Avoids sending duplicate emails if already sent on the same day for the exact same customers.

# 	Can be triggered via:
# 	- Scheduled Tasks (cron: 0 11 * * * in hooks.py)
# 	- Bench execute:
# 	  bench --site <site> execute quantbit_columbia_customization.events.notify_unapproved_customers
# 	- Whitelisted API call
# 	"""
# 	logger = frappe.logger("customer_approval_alert")
# 	effective_hours = int(hours)
# 	cutoff_time = add_to_date(now_datetime(), hours=-effective_hours)

# 	# 1. Fetch unapproved customers created more than `hours` ago (default 24h)
# 	customers = frappe.get_all(
# 		"Customer",
# 		filters={
# 			"creation": ["<=", cutoff_time],
# 			"workflow_state": ["!=", "Approved"],
# 			"disabled": 0,
# 			"docstatus": ["<", 2],
# 		},
# 		fields=["name", "customer_name", "territory", "custom_sales_zone", "workflow_state", "creation"],
# 		order_by="creation asc",
# 	)

# 	if not customers:
# 		logger.info(f"No customers pending approval older than {effective_hours} hours found.")
# 		return {
# 			"status": "success",
# 			"message": f"No customers pending approval older than {effective_hours} hours.",
# 			"emails_sent": 0,
# 			"customers_notified": 0,
# 		}

# 	# 2. Pre-fetch territories and sales persons for fast in-memory lookup
# 	territories = {
# 		t.name: t
# 		for t in frappe.get_all(
# 			"Territory",
# 			fields=["name", "parent_territory", "is_group", "territory_manager"],
# 		)
# 	}

# 	sales_persons = {
# 		sp.name: sp
# 		for sp in frappe.get_all(
# 			"Sales Person",
# 			fields=["name", "sales_person_name", "custom_user_id"],
# 		)
# 	}

# 	# 3. Collect customers by Zone
# 	zone_customer_map = defaultdict(list)
# 	unassigned_customers = []

# 	for cust in customers:
# 		zone = resolve_customer_zone(cust, territories)
# 		if zone:
# 			zone_customer_map[zone].append(cust)
# 		else:
# 			unassigned_customers.append(cust)

# 	emails_sent = []
# 	failed_emails = []
# 	skipped_zones = []

# 	# 4. For each Zone, find that Zone's manager and send one consolidated email
# 	today_str = today()
# 	for zone_name, zone_custs in zone_customer_map.items():
# 		current_cust_ids = sorted([c["name"] for c in zone_custs])
# 		cache_key = f"unapproved_customers_alert_{zone_name}_{today_str}"
# 		last_notified = frappe.cache().get_value(cache_key)

# 		# If already notified for this exact list of customers today, skip repeat
# 		if not force and last_notified == current_cust_ids:
# 			logger.info(
# 				f"Skipping notification for Zone '{zone_name}'. Already notified for these {len(zone_custs)} customers today ({today_str})."
# 			)
# 			skipped_zones.append(
# 				{
# 					"zone": zone_name,
# 					"reason": f"Already notified today ({today_str})",
# 					"customer_count": len(zone_custs),
# 				}
# 			)
# 			continue

# 		manager_name = get_zone_manager(zone_name, territories)

# 		# Fallback: check if customers in this zone resolve to a manager via territory hierarchy
# 		if not manager_name:
# 			for c in zone_custs:
# 				m = get_territory_manager(c.get("territory"), territories)
# 				if m:
# 					manager_name = m
# 					break

# 		if not manager_name:
# 			logger.warning(
# 				f"Could not find Territory Manager for Zone '{zone_name}'. "
# 				f"Skipping notification for {len(zone_custs)} customers."
# 			)
# 			failed_emails.append(
# 				{
# 					"zone": zone_name,
# 					"reason": f"No manager assigned to Zone '{zone_name}'",
# 					"customers": [c["name"] for c in zone_custs],
# 				}
# 			)
# 			continue

# 		recipient_email = get_manager_email(manager_name, sales_persons)

# 		if not recipient_email:
# 			logger.warning(
# 				f"Could not find email address for Manager '{manager_name}' of Zone '{zone_name}'. "
# 				f"Skipping notification for {len(zone_custs)} customers."
# 			)
# 			failed_emails.append(
# 				{
# 					"zone": zone_name,
# 					"manager": manager_name,
# 					"reason": "Missing user email on Sales Person",
# 					"customers": [c["name"] for c in zone_custs],
# 				}
# 			)
# 			continue

# 		subject, message_html = build_email_content(
# 			manager_name=manager_name,
# 			customers=zone_custs,
# 			zone=zone_name,
# 			hours=effective_hours,
# 		)

# 		try:
# 			frappe.sendmail(
# 				recipients=[recipient_email],
# 				subject=subject,
# 				message=message_html,
# 				now=bool(now),
# 			)
# 			# Cache sent customer list for today
# 			frappe.cache().set_value(cache_key, current_cust_ids, expires_in_sec=86400)

# 			logger.info(
# 				f"Sent approval reminder for Zone '{zone_name}' to {recipient_email} ({manager_name}) "
# 				f"for {len(zone_custs)} customers."
# 			)
# 			emails_sent.append(
# 				{
# 					"zone": zone_name,
# 					"manager": manager_name,
# 					"email": recipient_email,
# 					"customer_count": len(zone_custs),
# 					"customers": [c["name"] for c in zone_custs],
# 				}
# 			)
# 		except Exception as e:
# 			logger.error(f"Failed to send email for Zone '{zone_name}' to {recipient_email}: {e}")
# 			failed_emails.append(
# 				{
# 					"zone": zone_name,
# 					"manager": manager_name,
# 					"email": recipient_email,
# 					"error": str(e),
# 					"customers": [c["name"] for c in zone_custs],
# 				}
# 			)

# 	# 5. Handle unassigned customers (customers without zone)
# 	if unassigned_customers:
# 		cache_key_unassigned = f"unapproved_customers_alert_unassigned_{today_str}"
# 		current_unassigned_ids = sorted([c["name"] for c in unassigned_customers])
# 		last_unassigned = frappe.cache().get_value(cache_key_unassigned)

# 		if force or last_unassigned != current_unassigned_ids:
# 			fallback_email = (
# 				frappe.db.get_value("User", "Administrator", "email")
# 				or frappe.conf.get("admin_email")
# 				or "contact@erpdata.in"
# 			)

# 			if fallback_email:
# 				subject, message_html = build_email_content(
# 					manager_name="Administrator",
# 					customers=unassigned_customers,
# 					zone="Unassigned",
# 					hours=effective_hours,
# 				)
# 				try:
# 					frappe.sendmail(
# 						recipients=[fallback_email],
# 						subject=f"[Unassigned] {subject}",
# 						message=message_html,
# 						now=bool(now),
# 					)
# 					frappe.cache().set_value(cache_key_unassigned, current_unassigned_ids, expires_in_sec=86400)
# 					emails_sent.append(
# 						{
# 							"zone": "Unassigned",
# 							"manager": "Administrator",
# 							"email": fallback_email,
# 							"customer_count": len(unassigned_customers),
# 							"customers": [c["name"] for c in unassigned_customers],
# 						}
# 					)
# 				except Exception as e:
# 					logger.error(f"Failed to send unassigned customers alert to {fallback_email}: {e}")

# 	return {
# 		"status": "success",
# 		"total_unapproved_customers": len(customers),
# 		"emails_sent_count": len(emails_sent),
# 		"emails_sent": emails_sent,
# 		"skipped_zones": skipped_zones,
# 		"failed": failed_emails,
# 	}
