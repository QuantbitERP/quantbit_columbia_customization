function fetchPaymentTermsFromQuotation(frm) {
	if (!frm.is_new() || frm.__quotation_payment_terms_loading || frm.__quotation_payment_terms_loaded) {
		return;
	}

	const quotationNames = [
		...new Set((frm.doc.items || []).map((item) => item.prevdoc_docname).filter(Boolean)),
	];
	if (quotationNames.length !== 1) {
		return;
	}

	const quotationName = quotationNames[0];
	if (frm.doc.payment_terms_template || (frm.doc.payment_schedule || []).length) {
		return;
	}

	frm.__quotation_payment_terms_loading = true;
	frappe.model
		.with_doc("Quotation", quotationName)
		.then(async () => {
			if (!frm.is_new()) return;

			const quotation = locals["Quotation"]?.[quotationName];
			if (!quotation) {
				throw new Error(`Quotation ${quotationName} could not be loaded.`);
			}

			const currentQuotationNames = [
				...new Set((frm.doc.items || []).map((item) => item.prevdoc_docname).filter(Boolean)),
			];
			if (
				currentQuotationNames.length !== 1 ||
				currentQuotationNames[0] !== quotationName ||
				frm.doc.payment_terms_template ||
				(frm.doc.payment_schedule || []).length
			) {
				return;
			}

			frm.doc.payment_terms_template = quotation.payment_terms_template;
			frm.clear_table("payment_schedule");
			const systemFields = new Set([
				"name",
				"parent",
				"parentfield",
				"parenttype",
				"idx",
				"doctype",
				"docstatus",
				"owner",
				"creation",
				"modified",
				"modified_by",
			]);

			for (const sourceRow of quotation.payment_schedule || []) {
				const paymentScheduleRow = frm.add_child("payment_schedule");
				for (const [fieldname, value] of Object.entries(sourceRow)) {
					if (!systemFields.has(fieldname) && !fieldname.startsWith("__")) {
						paymentScheduleRow[fieldname] = value;
					}
				}
			}

			frm.refresh_field("payment_terms_template");
			frm.refresh_field("payment_schedule");
			frm.dirty();
			frm.__quotation_payment_terms_loaded = true;
		})
		.catch((error) => {
			console.error("Could not copy payment terms from Quotation to Sales Order", error);
			frappe.msgprint(__("Could not fetch Payment Terms from Quotation {0}.", [quotationName]));
		})
		.finally(() => {
			frm.__quotation_payment_terms_loading = false;
		});
}

frappe.ui.form.on("Sales Order", {
	refresh(frm) {
		fetchPaymentTermsFromQuotation(frm);
	},
});
