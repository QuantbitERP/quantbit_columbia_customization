import frappe
from erpnext.selling.doctype.quotation.quotation import Quotation as BaseQuotation

class Quotation(BaseQuotation):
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

        # Store lost_type if provided. Assumes a custom Link field 'lost_type' exists on Quotation.
        if lost_type:
            self.db_set('custom_lost_type', lost_type)

        # Call the original implementation to handle the rest of the workflow.
        super().declare_enquiry_lost(lost_reasons_list, competitors, detailed_reason)
