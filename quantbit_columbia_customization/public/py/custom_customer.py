import re

import frappe
from erpnext.selling.doctype.customer.customer import Customer as BaseCustomer
from frappe.model.naming import getseries


class CustomCustomer(BaseCustomer):
    def autoname(self):
        customer_name = (self.customer_name or "").strip()
        if not customer_name:
            frappe.throw("Customer Name is required")

        words = re.findall(r"[^\W_]+", customer_name, flags=re.UNICODE)
        initials = "".join(word[0].upper() for word in words)
        number = getseries("CUSTOMER-GLOBAL-", 5)

        self.name = f"{initials}-{number}"
        