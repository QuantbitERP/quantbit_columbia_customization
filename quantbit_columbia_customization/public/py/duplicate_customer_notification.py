# Copyright (c) 2026, Quantbit Technologies Pvt.Ltd. and contributors
# For license information, please see license.txt

"""Duplicate Customer Notification.

Detect duplicate Mobile No., GST, or PAN among customers.
A duplicate conflict is triggered if EITHER Mobile No., GST, OR PAN matches another customer.

Rules:
- Checks are performed on each field independently (EITHER Mobile No., GST, OR PAN).
- If duplicate customers are in DIFFERENT territories -> email goes to all affected territory managers.
- If duplicate customers are in the SAME territory -> email goes to that single territory manager only.
- The territory's manager takes precedence; if unassigned, the nearest parent territory with a manager is used.
"""

from collections import defaultdict

import frappe
from frappe import _
from frappe.utils import escape_html, get_url_to_form

from quantbit_columbia_customization.public.py.customer_approval_reminder import (
    get_manager_email,
)


# ---------------------------------------------------------------------------
# Helpers & territory hierarchy resolution
# ---------------------------------------------------------------------------

def _clean_val(val: str | None) -> str:
    """Normalize and trim strings for comparison, ignoring empty or placeholder values."""
    if not val:
        return ""
    s = str(val).strip()
    if s.lower() in ("", "-", "none", "null", "na", "n/a"):
        return ""
    return s


def resolve_territory_manager(
    territory_name: str | None,
    territories: dict,
) -> str | None:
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


# ---------------------------------------------------------------------------
# Duplicate detection and grouping
# ---------------------------------------------------------------------------

def find_duplicate_groups(customers: list[dict], territories: dict) -> list[dict]:
    # """Find all duplicate groups for GST, PAN, and Mobile No.

    # Returns a list of duplicate group dicts:
    # {
    #     "field_key": "mobile_no",
    #     "field_label": "Mobile No.",
    #     "value": "21345678",
    #     "customers": [cust1, cust2, ...],
    #     "is_same_territory": True/False,
    #     "territories": ["Delhi", "karanataka"],
    #     "managers": ["Shravani", "Shravan"],
    # }
    # """
    # Pre-attach resolved manager to each customer dict
    for c in customers:
        c["_resolved_manager"] = resolve_territory_manager(c.get("territory"), territories)

    duplicate_groups: list[dict] = []
    checked_fields = [
        ("gstin", "GST"),
        ("pan", "PAN"),
        ("mobile_no", "Mobile No."),
    ]

    for field_key, field_label in checked_fields:
        val_map: dict[str, list[dict]] = defaultdict(list)
        for c in customers:
            val = _clean_val(c.get(field_key))
            if field_key in ("gstin", "pan"):
                val = val.upper()
            if val:
                val_map[val].append(c)

        for val, custs in val_map.items():
            if len(custs) > 1:
                territories_set = {c.get("territory") for c in custs if c.get("territory")}
                managers_set = {c.get("_resolved_manager") for c in custs if c.get("_resolved_manager")}
                is_same_territory = len(territories_set) <= 1

                duplicate_groups.append({
                    "field_key": field_key,
                    "field_label": field_label,
                    "value": val,
                    "customers": custs,
                    "is_same_territory": is_same_territory,
                    "territories": sorted([t for t in territories_set if t]),
                    "managers": sorted([m for m in managers_set if m]),
                })

    return duplicate_groups


# ---------------------------------------------------------------------------
# Email Builder
# ---------------------------------------------------------------------------

def _build_duplicate_email(
    manager_name: str,
    duplicate_groups: list[dict],
) -> tuple[str, str]:
    """Generate an HTML email listing duplicate customer groups for a territory manager."""
    total_groups = len(duplicate_groups)
    subject = (
        f"Duplicate Customer Alert: {total_groups} duplicate conflict(s) detected"
        if total_groups > 1
        else "Duplicate Customer Alert: Duplicate conflict detected"
    )

    sections_html = ""
    for g_idx, group in enumerate(duplicate_groups, 1):
        field_label = escape_html(group["field_label"])
        dup_value = escape_html(group["value"])
        is_same = group["is_same_territory"]

        if is_same:
            terr_str = ", ".join(escape_html(t) for t in group["territories"]) or "Same Territory"
            badge_html = (
                f'<span style="background-color: #fef3c7; color: #b45309; padding: 4px 10px; '
                f'border-radius: 4px; font-weight: 600; font-size: 12px;">'
                f'Same Territory ({terr_str})</span>'
            )
        else:
            terr_str = " vs ".join(escape_html(t) for t in group["territories"])
            badge_html = (
                f'<span style="background-color: #fee2e2; color: #dc2626; padding: 4px 10px; '
                f'border-radius: 4px; font-weight: 600; font-size: 12px;">'
                f'Different Territories ({terr_str})</span>'
            )

        rows_html = ""
        for c_idx, cust in enumerate(group["customers"], 1):
            cust_name = escape_html(cust.get("name") or "")
            doc_url = get_url_to_form("Customer", cust.get("name"))
            cust_terr = escape_html(cust.get("territory") or "Unassigned")
            cust_mgr = escape_html(cust.get("_resolved_manager") or "Unassigned")
            gstin = escape_html(cust.get("gstin") or "-")
            pan = escape_html(cust.get("pan") or "-")
            mobile = escape_html(cust.get("mobile_no") or "-")

            # Highlight the customer under this manager's territory
            is_own = cust.get("_resolved_manager") == manager_name
            row_bg = "#eff6ff" if is_own else ("#ffffff" if c_idx % 2 != 0 else "#f8fafc")
            own_tag = ' <span style="color: #2563eb; font-size: 11px; font-weight: 700;">(Your Territory)</span>' if is_own else ""

            # Highlight matched field
            gst_style = 'font-weight:700; color:#dc2626;' if group["field_key"] == "gstin" else "color:#334155;"
            pan_style = 'font-weight:700; color:#dc2626;' if group["field_key"] == "pan" else "color:#334155;"
            mob_style = 'font-weight:700; color:#dc2626;' if group["field_key"] == "mobile_no" else "color:#334155;"

            rows_html += f"""
                <tr style="background-color: {row_bg}; border-bottom: 1px solid #e2e8f0;">
                    <td style="padding: 10px 12px; text-align: center; color: #64748b; font-size: 12px;">{c_idx}</td>
                    <td style="padding: 10px 12px;">
                        <a href="{doc_url}" style="color: #2563eb; text-decoration: none; font-weight: 600; font-size: 13px;">{cust_name}</a>{own_tag}
                    </td>
                    <td style="padding: 10px 12px; color: #334155; font-size: 13px;">{cust_terr}</td>
                    <td style="padding: 10px 12px; color: #334155; font-size: 13px; font-weight: 500;">{cust_mgr}</td>
                    <td style="padding: 10px 12px; font-size: 13px; {gst_style}">{gstin}</td>
                    <td style="padding: 10px 12px; font-size: 13px; {pan_style}">{pan}</td>
                    <td style="padding: 10px 12px; font-size: 13px; {mob_style}">{mobile}</td>
                </tr>
            """

        sections_html += f"""
        <div style="margin-bottom: 24px; border: 1px solid #e2e8f0; border-radius: 8px; overflow: hidden; background: #ffffff;">
            <div style="padding: 12px 16px; background-color: #f8fafc; border-bottom: 1px solid #e2e8f0; display: flex; justify-content: space-between; align-items: center;">
                <div>
                    <span style="font-size: 13px; font-weight: 700; color: #1e293b;">Conflict #{g_idx}: Duplicate {field_label}: </span>
                    <span style="font-size: 13px; font-family: monospace; font-weight: 700; color: #dc2626; background: #fee2e2; padding: 2px 6px; border-radius: 4px;">{dup_value}</span>
                </div>
                <div style="margin-top: 4px;">{badge_html}</div>
            </div>
            <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="border-collapse: collapse;">
                <thead>
                    <tr style="background-color: #f1f5f9; border-bottom: 1px solid #cbd5e1;">
                        <th style="padding: 9px 12px; text-align: center; font-size: 11px; font-weight: 700; color: #475569; text-transform: uppercase;">#</th>
                        <th style="padding: 9px 12px; text-align: left; font-size: 11px; font-weight: 700; color: #475569; text-transform: uppercase;">Customer</th>
                        <th style="padding: 9px 12px; text-align: left; font-size: 11px; font-weight: 700; color: #475569; text-transform: uppercase;">Territory</th>
                        <th style="padding: 9px 12px; text-align: left; font-size: 11px; font-weight: 700; color: #475569; text-transform: uppercase;">Manager</th>
                        <th style="padding: 9px 12px; text-align: left; font-size: 11px; font-weight: 700; color: #475569; text-transform: uppercase;">GST</th>
                        <th style="padding: 9px 12px; text-align: left; font-size: 11px; font-weight: 700; color: #475569; text-transform: uppercase;">PAN</th>
                        <th style="padding: 9px 12px; text-align: left; font-size: 11px; font-weight: 700; color: #475569; text-transform: uppercase;">Mobile No.</th>
                    </tr>
                </thead>
                <tbody>{rows_html}</tbody>
            </table>
        </div>
        """

    html = f"""
<!DOCTYPE html>
<html>
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"></head>
<body style="margin:0; padding:0; background-color:#f1f5f9; font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Arial,sans-serif;">
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="background-color:#f1f5f9; padding:25px 10px;">
<tr><td align="center">
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0"
       style="max-width:820px; background:#fff; border-radius:8px; border:1px solid #e2e8f0; box-shadow:0 2px 8px rgba(0,0,0,.05);">
<tr><td style="padding:28px 32px;">

    <p style="margin:0 0 10px; font-size:15px; color:#1e293b;">
        Dear <strong>{escape_html(manager_name)}</strong>,
    </p>
    <p style="margin:0 0 20px; font-size:14px; color:#475569; line-height:1.5;">
        The system detected <strong>{total_groups}</strong> duplicate contact conflict(s) involving customer(s) in your territory.
        Please review the details below:
    </p>

    {sections_html}

    <p style="margin:24px 0 0; font-size:14px; color:#334155; line-height:1.5;">
        Please coordinate with the relevant team to update or merge any duplicate customer records.<br><br>
        Regards,<br><strong>Sales Administration</strong>
    </p>

</td></tr>
</table>
</td></tr>
</table>
</body>
</html>
    """
    return subject, html


# ---------------------------------------------------------------------------
# Main Entry Point
# ---------------------------------------------------------------------------

@frappe.whitelist()
def notify_duplicate_customers():
    """Detect duplicate GST / PAN / Mobile No. among customers and email
    the affected Territory Manager(s).

    - If duplicate customers are in DIFFERENT territories -> email goes to all affected territory managers.
    - If duplicate customers are in the SAME territory -> email goes to that single territory manager.
    """
    logger = frappe.logger("duplicate_customer_notification")

    # 1. Fetch all customers
    customers = frappe.get_all(
        "Customer",
        fields=["name", "customer_name", "gstin", "pan", "mobile_no", "territory"],
    )

    # 2. Pre-fetch territories and sales persons
    territories = {
        t["name"]: t
        for t in frappe.get_all(
            "Territory",
            fields=["name", "parent_territory", "is_group", "territory_manager"],
        )
    }
    sales_persons = {
        sp["name"]: sp
        for sp in frappe.get_all(
            "Sales Person",
            fields=["name", "custom_user_id"],
        )
    }

    # 3. Find duplicate groups
    duplicate_groups = find_duplicate_groups(customers, territories)
    if not duplicate_groups:
        logger.info("No duplicate GST/PAN/Mobile No. found among customers.")
        return {
            "status": "success",
            "message": "No duplicate customers found.",
            "emails_sent": 0,
        }

    logger.info(f"Found {len(duplicate_groups)} duplicate conflict groups.")

    # 4. Group duplicate conflicts by territory manager
    # - If different territories -> group["managers"] has managers of each territory
    # - If same territory -> group["managers"] has the single territory manager
    manager_groups: dict[str, list[dict]] = defaultdict(list)
    for group in duplicate_groups:
        for manager in group["managers"]:
            manager_groups[manager].append(group)

    # 5. Send one consolidated email per manager
    emails_sent = []
    failed = []

    for manager, groups in manager_groups.items():
        manager_email = get_manager_email(manager, sales_persons)
        if not manager_email:
            logger.warning(
                f"No email found for Territory Manager '{manager}'. "
                f"Skipping notification for {len(groups)} conflicts."
            )
            failed.append({
                "manager": manager,
                "reason": "No email configured for Sales Person",
                "conflicts_count": len(groups),
            })
            continue

        subject, html = _build_duplicate_email(manager_name=manager, duplicate_groups=groups)
        try:
            frappe.sendmail(
                recipients=[manager_email],
                subject=subject,
                message=html,
                now=True,
            )
            logger.info(
                f"Sent duplicate-customer alert to {manager_email} ({manager}) "
                f"for {len(groups)} conflicts."
            )
            emails_sent.append({
                "manager": manager,
                "email": manager_email,
                "conflicts_count": len(groups),
                "conflicts": [
                    {
                        "field": g["field_label"],
                        "value": g["value"],
                        "same_territory": g["is_same_territory"],
                        "territories": g["territories"],
                        "customers": [c["name"] for c in g["customers"]],
                    }
                    for g in groups
                ],
            })
        except Exception as e:
            logger.error(f"Failed to send email to {manager_email}: {e}")
            failed.append({"manager": manager, "email": manager_email, "error": str(e)})
    if emails_sent:
        frappe.db.commit()

    return {
        "status": "success",
        "total_conflicts": len(duplicate_groups),
        "emails_sent": len(emails_sent),
        "details": emails_sent,
        "failed": failed,
    }


# ---------------------------------------------------------------------------
# Real-time Customer Save Hook (doc_events)
# ---------------------------------------------------------------------------

def check_and_notify_customer_duplicates(doc, method=None):
    """Real-time duplicate check triggered whenever a Customer is created or saved.

    Rules:
    - Triggers if EITHER Mobile No., GST, OR PAN matches any existing customer.
    - If duplicate customers are in DIFFERENT territories -> email goes to all affected territory managers.
    - If duplicate customers are in the SAME territory -> email goes to that single territory manager only.
    """
    # Prevent duplicate invocation in the same request
    flag_key = f"_duplicate_check_done_{doc.name}"
    if getattr(frappe.flags, flag_key, False):
        return

    # Only run on new customers or when a checked field / territory has changed
    is_new = doc.flags.in_insert or doc.is_new()
    checked_fields = ("gstin", "pan", "mobile_no")
    has_relevant_change = is_new or any(
        doc.has_value_changed(f) for f in checked_fields + ("territory",)
    )
    if not has_relevant_change:
        return

    cleaned_vals = {
        "gstin": _clean_val(doc.get("gstin")).upper(),
        "pan": _clean_val(doc.get("pan")).upper(),
        "mobile_no": _clean_val(doc.get("mobile_no")),
    }

    # If all three fields are empty on this customer, no conflict can exist
    if not any(cleaned_vals.values()):
        return

    logger = frappe.logger("duplicate_customer_notification")

    # Pre-fetch lookup data
    territories = {
        t["name"]: t
        for t in frappe.get_all(
            "Territory",
            fields=["name", "parent_territory", "is_group", "territory_manager"],
        )
    }
    sales_persons = {
        sp["name"]: sp
        for sp in frappe.get_all(
            "Sales Person",
            fields=["name", "custom_user_id"],
        )
    }

    # Fetch other active customers
    other_customers = frappe.get_all(
        "Customer",
        filters={"name": ["!=", doc.name], "disabled": 0},
        fields=["name", "customer_name", "gstin", "pan", "mobile_no", "territory"],
    )
    if not other_customers:
        return

    doc_dict = doc.as_dict()
    doc_dict["_resolved_manager"] = resolve_territory_manager(doc.get("territory"), territories)

    for c in other_customers:
        c["_resolved_manager"] = resolve_territory_manager(c.get("territory"), territories)

    field_labels = {
        "gstin": "GST",
        "pan": "PAN",
        "mobile_no": "Mobile No.",
    }

    conflicts: list[dict] = []
    for f_key in checked_fields:
        target_val = cleaned_vals[f_key]
        if not target_val:
            continue

        matching = []
        for other in other_customers:
            other_val = _clean_val(other.get(f_key))
            if f_key in ("gstin", "pan"):
                other_val = other_val.upper()
            if other_val and other_val == target_val:
                matching.append(other)

        if matching:
            customers_in_conflict = [doc_dict] + matching
            territories_set = {c.get("territory") for c in customers_in_conflict if c.get("territory")}
            managers_set = {c.get("_resolved_manager") for c in customers_in_conflict if c.get("_resolved_manager")}
            is_same_territory = len(territories_set) <= 1

            conflicts.append({
                "field_key": f_key,
                "field_label": field_labels[f_key],
                "value": target_val,
                "customers": customers_in_conflict,
                "is_same_territory": is_same_territory,
                "territories": sorted([t for t in territories_set if t]),
                "managers": sorted([m for m in managers_set if m]),
            })

    if not conflicts:
        return

    setattr(frappe.flags, flag_key, True)
    logger.info(f"Customer '{doc.name}' triggered {len(conflicts)} real-time duplicate conflict(s).")

    # Group conflicts by manager
    manager_conflicts: dict[str, list[dict]] = defaultdict(list)
    for conf in conflicts:
        for mgr in conf["managers"]:
            manager_conflicts[mgr].append(conf)

    emails_sent = 0
    for manager, groups in manager_conflicts.items():
        manager_email = get_manager_email(manager, sales_persons)
        if not manager_email:
            logger.warning(
                f"No email found for Territory Manager '{manager}'. "
                f"Skipping real-time duplicate notification for customer '{doc.name}'."
            )
            continue

        subject, html = _build_duplicate_email(manager_name=manager, duplicate_groups=groups)
        try:
            frappe.sendmail(
                recipients=[manager_email],
                subject=subject,
                message=html,
                now=True,
            )
            logger.info(
                f"Sent real-time duplicate alert to {manager_email} ({manager}) for customer '{doc.name}'."
            )
            emails_sent += 1
        except Exception as e:
            logger.error(f"Failed to send real-time duplicate email to {manager_email}: {e}")

    if emails_sent:
        frappe.db.commit()

