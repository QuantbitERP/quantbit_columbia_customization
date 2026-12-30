# Copyright (c) 2026, Quantbit Technologies Pvt.Ltd. and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document


class DailyDispatchRegister(Document):
	def validate(self):
		self.total = sum(frappe.utils.flt(row.quantity) for row in self.customer_details)
