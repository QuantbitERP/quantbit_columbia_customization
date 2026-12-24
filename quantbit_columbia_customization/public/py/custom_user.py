import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_field


def create_user_fields():

    fields = [
        {
            "fieldname": "designation",
            "label": "Designation",
            "fieldtype": "Link",
            "options": "Designation",
            "insert_after": "username"
        },
        {
            "fieldname": "email_recipient",
            "label": "Email Recipient",
            "fieldtype": "Check",
            "insert_after": "designation"
        },
        {
            "fieldname": "east_zone",
            "label": "East Zone",
            "fieldtype": "Check",
            "insert_after": "designation"
        },
        {
            "fieldname": "west_zone",
            "label": "West Zone",
            "fieldtype": "Check",
            "insert_after": "east_zone"
        },
        {
            "fieldname": "south_zone",
            "label": "South Zone",
            "fieldtype": "Check",
            "insert_after": "west_zone"
        },
        {
            "fieldname": "north_zone",
            "label": "North Zone",
            "fieldtype": "Check",
            "insert_after": "south_zone"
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
            