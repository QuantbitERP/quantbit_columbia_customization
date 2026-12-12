import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_field


def create_user_fields():

    fields = [
        {
            "fieldname": "sales_zone",
            "label": "Sales Zone",
            "fieldtype": "Link",
            "options": "Sales Zone",
            "insert_after": "username"
        },
        {
            "fieldname": "designation",
            "label": "Designation",
            "fieldtype": "Link",
            "options": "Designation",
            "insert_after": "sales_zone"
        },
        {
            "fieldname": "email_recipient",
            "label": "Email Recipient",
            "fieldtype": "Check",
            "insert_after": "designation"
        }
    ]

    for field in fields:

        if not frappe.db.exists(
            "Custom Field",
            {
                "dt": "User",
                "fieldname": field["fieldname"]
            }
        ):

            create_custom_field(
                "User",
                field,
                ignore_validate=True
            )

            print(
                f"Custom field '{field['fieldname']}' created in User."
            )

        else:

            print(
                f"Custom field '{field['fieldname']}' already exists."
            )
            