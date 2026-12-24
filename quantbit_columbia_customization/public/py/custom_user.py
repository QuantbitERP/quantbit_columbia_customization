import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_field


def create_user_fields():

    obsolete_sales_zone_fields = ("sales_zone",)

    for custom_field_name in frappe.get_all(
        "Custom Field",
        filters={
            "dt": "User",
            "fieldname": ["in", obsolete_sales_zone_fields],
        },
        pluck="name",
    ):
        frappe.delete_doc(
            "Custom Field",
            custom_field_name,
            ignore_permissions=True,
            force=True,
        )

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
            "insert_after": "email_recipient"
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
            "insert_after": "send_welcome_email"
        },
        {
            "fieldname": "north_zone",
            "label": "North Zone",
            "fieldtype": "Check",
            "insert_after": "south_zone"
        }
    ]

    for field in fields:

        custom_field_name = frappe.db.get_value(
            "Custom Field",
            {
                "dt": "User",
                "fieldname": field["fieldname"]
            },
            "name",
        )

        if not custom_field_name:
            create_custom_field(
                "User",
                field,
                ignore_validate=True
            )

            print(
                f"Custom field '{field['fieldname']}' created in User."
            )

        else:
            frappe.db.set_value(
                "Custom Field",
                custom_field_name,
                {
                    "insert_after": field["insert_after"],
                    "hidden": 0,
                },
            )
            print(f"Custom field '{field['fieldname']}' updated in User.")

    frappe.clear_cache(doctype="User")
            