# Copyright (c) 2026, Quantbit Technologies Pvt.Ltd. and contributors
# For license information, please see license.txt

"""Item Approval Reminder

Finds items that are pending approval (workflow_state != 'Approved')
and were created more than 24 hours ago, and sends a consolidated
HTML notification email to nandrekarshravani@gmail.com.

Can be triggered via:
- Scheduled Tasks (added to hooks.py scheduler_events)
- bench --site <site> execute \
      quantbit_columbia_customization.item_approval_reminder.send_unapproved_items_alert
- Whitelisted API call
"""

import frappe
from frappe import _
from frappe.utils import (
    add_to_date,
    escape_html,
    format_datetime,
    get_datetime,
    get_url_to_form,
    get_url_to_list,
    now_datetime,
    time_diff_in_hours,
    today,
)

DEFAULT_RECIPIENT = "nandrekarshravani@gmail.com"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def format_pending_duration(creation_dt) -> str:
    """Return a human-readable duration since creation."""
    if not creation_dt:
        return "N/A"

    hours = time_diff_in_hours(now_datetime(), get_datetime(creation_dt))
    if hours < 24:
        return f"{int(hours)} hrs"
    days = int(hours // 24)
    rem_hours = int(hours % 24)
    if rem_hours == 0:
        return f"{days}d"
    return f"{days}d {rem_hours}h"


# ---------------------------------------------------------------------------
# Email Builder
# ---------------------------------------------------------------------------

def build_unapproved_items_email(
    items: list[dict],
    recipient_name: str = "Shravani",
) -> tuple[str, str]:
    """Generate a responsive HTML email listing items pending approval > 24 hours."""
    count = len(items)

    if count == 1:
        subject = f"Action Required: Item Approval Pending - {items[0].get('name')}"
        intro_text = "The following item has been pending approval for more than <strong>24 hours</strong> and requires your review:"
    else:
        subject = f"Action Required: {count} Items Pending Approval"
        intro_text = f"The following <strong>{count} items</strong> have been pending approval for more than <strong>24 hours</strong> and require your review:"

    item_rows_html = ""
    for idx, it in enumerate(items, 1):
        item_code = escape_html(it.get("name") or it.get("item_code") or "")
        item_name = escape_html(it.get("item_name") or "")
        item_group = escape_html(it.get("item_group") or "All Item Groups")
        stock_uom = escape_html(it.get("stock_uom") or "-")
        workflow_state = escape_html(it.get("workflow_state") or "Pending")
        creation_dt = it.get("creation")
        creation_str = format_datetime(creation_dt, "dd-MMM-yyyy, hh:mm a") if creation_dt else "-"
        duration = format_pending_duration(creation_dt)
        doc_url = get_url_to_form("Item", it.get("name"))

        row_bg = "#ffffff" if idx % 2 != 0 else "#f8fafc"

        name_display = f"""
            <a href="{doc_url}" style="color: #2563eb; text-decoration: none; font-weight: 600; font-size: 13px;">{item_code}</a>
            {f'<div style="font-size: 12px; color: #64748b; margin-top: 2px;">{item_name}</div>' if item_name and item_name != item_code else ''}
        """

        item_rows_html += f"""
            <tr style="background-color: {row_bg}; border-bottom: 1px solid #e2e8f0;">
                <td style="padding: 12px 14px; text-align: center; color: #94a3b8; font-size: 12px; font-weight: 500;">
                    {idx}
                </td>
                <td style="padding: 12px 14px;">
                    {name_display}
                </td>
                <td style="padding: 12px 14px; color: #334155; font-size: 13px;">
                    <span style="background-color: #f1f5f9; color: #334155; padding: 3px 8px; border-radius: 4px; font-weight: 500; font-size: 12px;">
                        {item_group}
                    </span>
                </td>
                <td style="padding: 12px 14px; color: #475569; font-size: 12px; text-align: center;">
                    {stock_uom}
                </td>
                <td style="padding: 12px 14px; color: #475569; font-size: 12px; white-space: nowrap;">
                    {creation_str}
                </td>
                <td style="padding: 12px 14px; text-align: center; white-space: nowrap;">
                    <span style="background-color: #fee2e2; color: #b91c1c; border: 1px solid #fecaca; padding: 3px 10px; border-radius: 12px; font-weight: 600; font-size: 11px; display: inline-block;">
                        ⏱ {duration}
                    </span>
                </td>
                <td style="padding: 12px 14px; text-align: center;">
                    <span style="background-color: #fef3c7; color: #92400e; padding: 3px 8px; border-radius: 4px; font-weight: 600; font-size: 11px;">
                        {workflow_state}
                    </span>
                </td>
            </tr>
        """

    item_list_url = get_url_to_list("Item")

    html_message = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{escape_html(subject)}</title>
</head>
<body style="margin: 0; padding: 0; background-color: #f1f5f9; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;">
    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="background-color: #f1f5f9; padding: 30px 10px;">
        <tr>
            <td align="center">
                <!-- Main Container -->
                <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="max-width: 760px; background-color: #ffffff; border-radius: 8px; overflow: hidden; box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05); border: 1px solid #e2e8f0;">
                    <tr>
                        <td style="padding: 28px 32px;">
                            <p style="margin: 0 0 10px 0; font-size: 15px; color: #1e293b;">
                                Dear <strong>{escape_html(recipient_name)}</strong>,
                            </p>
                            <p style="margin: 0 0 20px 0; font-size: 14px; color: #475569; line-height: 1.5;">
                                {intro_text}
                            </p>

                            <!-- Items Table -->
                            <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="border-collapse: separate; border-spacing: 0; width: 100%; border: 1px solid #e2e8f0; border-radius: 6px; overflow: hidden;">
                                <thead>
                                    <tr style="background-color: #f8fafc; border-bottom: 2px solid #e2e8f0;">
                                        <th style="padding: 11px 14px; text-align: center; font-size: 11px; font-weight: 700; color: #475569; text-transform: uppercase; letter-spacing: 0.5px; width: 36px;">
                                            #
                                        </th>
                                        <th style="padding: 11px 14px; text-align: left; font-size: 11px; font-weight: 700; color: #475569; text-transform: uppercase; letter-spacing: 0.5px;">
                                            Item Details
                                        </th>
                                        <th style="padding: 11px 14px; text-align: left; font-size: 11px; font-weight: 700; color: #475569; text-transform: uppercase; letter-spacing: 0.5px;">
                                            Item Group
                                        </th>
                                        <th style="padding: 11px 14px; text-align: center; font-size: 11px; font-weight: 700; color: #475569; text-transform: uppercase; letter-spacing: 0.5px;">
                                            UOM
                                        </th>
                                        <th style="padding: 11px 14px; text-align: left; font-size: 11px; font-weight: 700; color: #475569; text-transform: uppercase; letter-spacing: 0.5px;">
                                            Created On
                                        </th>
                                        <th style="padding: 11px 14px; text-align: center; font-size: 11px; font-weight: 700; color: #475569; text-transform: uppercase; letter-spacing: 0.5px;">
                                            Pending Time
                                        </th>
                                        <th style="padding: 11px 14px; text-align: center; font-size: 11px; font-weight: 700; color: #475569; text-transform: uppercase; letter-spacing: 0.5px;">
                                            Status
                                        </th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {item_rows_html}
                                </tbody>
                            </table>

                            <!-- CTA Button -->
                            <div style="margin-top: 24px; text-align: center;">
                                <a href="{item_list_url}" style="background-color: #2563eb; color: #ffffff; padding: 10px 22px; text-decoration: none; border-radius: 6px; font-weight: 600; font-size: 13px; display: inline-block;">
                                    View Pending Items in ERPNext
                                </a>
                            </div>

                            <p style="margin: 24px 0 0 0; font-size: 14px; color: #334155; line-height: 1.5;">
                                Please review and take appropriate approval action.<br><br>
                                Regards,<br>
                                <strong>Inventory Administration</strong>
                            </p>
                        </td>
                    </tr>
                </table>
            </td>
        </tr>
    </table>
</body>
</html>
    """
    return subject, html_message


# ---------------------------------------------------------------------------
# Main Whitelisted Function
# ---------------------------------------------------------------------------

@frappe.whitelist()
def send_unapproved_items_alert(
    hours: int = 24,
    recipient: str | None = None,
    force: bool = False,
    now: bool = True,
) -> dict:
    """Send an email alert to nandrekarshravani@gmail.com for items pending approval > 24 hours.

    Parameters:
        hours: Threshold hours since item creation (default: 24)
        recipient: Override recipient email (default: nandrekarshravani@gmail.com)
        force: If True, bypass daily duplicate email check
        now: If True, send email immediately via SMTP

    Returns:
        dict: Summary of items found and email delivery status
    """
    logger = frappe.logger("item_approval_reminder")
    target_recipient = recipient or DEFAULT_RECIPIENT
    effective_hours = int(hours)
    cutoff_time = add_to_date(now_datetime(), hours=-effective_hours)

    # 1. Fetch unapproved items older than cutoff time
    items = frappe.get_all(
        "Item",
        filters={
            "creation": ["<=", cutoff_time],
            "workflow_state": ["!=", "Approved"],
            "disabled": 0,
            "docstatus": ["<", 2],
        },
        fields=["name", "item_code", "item_name", "item_group", "stock_uom", "workflow_state", "creation"],
        order_by="creation asc",
    )

    if not items:
        logger.info(f"No items pending approval older than {effective_hours} hours found.")
        return {
            "status": "success",
            "message": f"No items pending approval older than {effective_hours} hours.",
            "items_count": 0,
            "email_sent": False,
        }

    logger.info(f"Found {len(items)} items pending approval older than {effective_hours} hours.")

    # 2. Check daily deduplication to avoid repetitive spamming on identical item sets
    today_str = today()
    current_item_ids = sorted([it["name"] for it in items])
    cache_key = f"unapproved_items_alert_{today_str}"
    last_notified = frappe.cache.get_value(cache_key)

    if not force and last_notified == current_item_ids:
        logger.info(
            f"Skipping notification to {target_recipient}. Already notified for these {len(items)} items today ({today_str})."
        )
        return {
            "status": "skipped",
            "message": f"Already notified {target_recipient} for these {len(items)} items today ({today_str}). Use force=True to resend.",
            "items_count": len(items),
            "recipient": target_recipient,
            "email_sent": False,
        }

    # 3. Build email content
    subject, html_message = build_unapproved_items_email(items=items)

    # 4. Send email
    try:
        frappe.sendmail(
            recipients=[target_recipient],
            subject=subject,
            message=html_message,
            now=now,
        )
        frappe.db.commit()

        # Update cache on successful delivery
        frappe.cache.set_value(cache_key, current_item_ids, expires_in_sec=86400)
        logger.info(f"Sent item approval reminder for {len(items)} items to {target_recipient}.")

        return {
            "status": "success",
            "items_count": len(items),
            "recipient": target_recipient,
            "email_sent": True,
            "items": [it["name"] for it in items],
        }
    except Exception as e:
        logger.error(f"Failed to send item approval reminder to {target_recipient}: {e}")
        return {
            "status": "error",
            "error": str(e),
            "items_count": len(items),
            "recipient": target_recipient,
            "email_sent": False,
        }
