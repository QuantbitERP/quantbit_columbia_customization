import frappe

from frappe.core.doctype.role.role import get_info_based_on_role
from frappe.email.doctype.notification.notification import (
    _parse_receiver_by_document_field,
    get_assignees,
    get_condition_context,
    get_emails_from_template,
)
from frappe.utils import validate_email_address


class ZoneWiseNotificationMixin:

    ZONE_FIELD = "sales_zone"
    ZONE_DOCTYPE = "Sales Zone"

    def has_zone_permission(self, user, zone, doctype):
        """Check whether the user has permission for the document's Sales Zone."""

        if not user or not zone:
            return False

        permissions = frappe.get_all(
            "User Permission",
            filters={
                "user": user,
                "allow": self.ZONE_DOCTYPE,
                "for_value": zone,
            },
            fields=[
                "apply_to_all_doctypes",
                "applicable_for",
            ],
        )

        for permission in permissions:

            if permission.apply_to_all_doctypes:
                return True

            if permission.applicable_for == doctype:
                return True

        return False

    def get_zone_filtered_emails(self, role, zone, doctype):
        """Get role users whose Sales Zone permission matches the document."""

        if not role or not zone:
            return []

        emails = get_info_based_on_role(
            role,
            "email",
            ignore_permissions=True,
        )

        matching_emails = []

        for email in emails:

            email = email.strip()

            if not email or not validate_email_address(email):
                continue

            user = frappe.db.get_value(
                "User",
                {"email": email},
                "name",
            )

            if not user and frappe.db.exists("User", email):
                user = email

            if not user:
                continue

            enabled = frappe.db.get_value(
                "User",
                user,
                "enabled",
            )

            if not enabled:
                continue

            if self.has_zone_permission(user, zone, doctype):
                matching_emails.append(email)

        return matching_emails

    def get_list_of_recipients(self, doc, context):
        """Resolve notification recipients using Sales Zone permissions."""

        recipients = []
        cc = []
        bcc = []

        zone = doc.get(self.ZONE_FIELD)

        for recipient in self.recipients:

            if recipient.condition:
                if not frappe.safe_eval(
                    recipient.condition,
                    None,
                    {**context, **get_condition_context(doc)},
                ):
                    continue

            # Receiver By Document Field
            if recipient.receiver_by_document_field:

                data_field, child_field = (
                    _parse_receiver_by_document_field(
                        recipient.receiver_by_document_field
                    )
                )

                if child_field:

                    for row in doc.get(child_field) or []:

                        email_id = row.get(data_field)

                        if validate_email_address(email_id):
                            recipients.append(email_id)

                else:

                    email_ids_value = doc.get(data_field)

                    if email_ids_value:

                        email_ids = email_ids_value.replace(
                            ",", "\n"
                        )

                        for email in email_ids.split("\n"):

                            email = email.strip()

                            if validate_email_address(email):
                                recipients.append(email)

            # CC
            cc.extend(
                get_emails_from_template(
                    recipient.cc,
                    context,
                )
            )

            # BCC
            bcc.extend(
                get_emails_from_template(
                    recipient.bcc,
                    context,
                )
            )

            # Receiver By Role - Sales Zone Permission Filtering
            if recipient.receiver_by_role:

                matching_emails = self.get_zone_filtered_emails(
                    recipient.receiver_by_role,
                    zone,
                    doc.doctype,
                )

                recipients.extend(matching_emails)

        # Send To All Assignees
        if self.send_to_all_assignees:
            recipients.extend(get_assignees(doc))

        return (
            list(set(recipients)),
            list(set(cc)),
            list(set(bcc)),
        )