import frappe
from frappe.utils import flt
from erpnext.selling.doctype.quotation.quotation import Quotation as BaseQuotation

from quantbit_columbia_customization.public.py.setup import ensure_quotation_lost_workflow_state


class Quotation(BaseQuotation):
    def validate(self):
        super().validate()
        freight_amount = flt(self.total_qty) * flt(self.custom_per_litre)
        self.custom_freight_amount = freight_amount
        self.base_total = flt(self.base_total) + freight_amount
        self.total = flt(self.total) + freight_amount
        self.base_net_total = flt(self.base_net_total) + freight_amount
        self.net_total = flt(self.net_total) + freight_amount

    @frappe.whitelist()
    def declare_enquiry_lost(self, lost_type=None, lost_reasons_list=None, competitors=None, detailed_reason=None):
        """Extended method to store Lost Type before invoking the standard lost workflow.

        Args:
            lost_type (str, optional): Name of the Lost Type selected by the user.
            lost_reasons_list (list, optional): List of lost reasons (as passed from client).
            competitors (list, optional): List of competitors.
            detailed_reason (str, optional): Detailed description.
        """
        # Ensure defaults for list parameters
        if lost_reasons_list is None:
            lost_reasons_list = []
        if competitors is None:
            competitors = []

        workflow_state_field = ensure_quotation_lost_workflow_state()

        # Store lost_type if provided. Assumes a custom Link field 'lost_type' exists on Quotation.
        if lost_type:
            self.db_set('custom_lost_type', lost_type)

        # Call the original implementation to handle the rest of the workflow.
        super().declare_enquiry_lost(lost_reasons_list, competitors, detailed_reason)

        self.db_set("status", "Lost")
        if workflow_state_field:
            self.db_set(workflow_state_field, "Lost")
