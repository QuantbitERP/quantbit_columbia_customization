function fetchCustomerSalesZone(frm, customer, salesZoneField, isCurrentCustomer) {
	if (!customer) {
		frm.set_value(salesZoneField, "");
		return;
	}

	frappe.db.get_value("Customer", customer, "custom_sales_zone").then((response) => {
		if (!isCurrentCustomer()) return;

		frm.set_value(salesZoneField, response.message?.custom_sales_zone || "");
	});
}

frappe.ui.form.on("Quotation", {
	party_name(frm) {
		const customer = frm.doc.quotation_to === "Customer" ? frm.doc.party_name : null;

		fetchCustomerSalesZone(
			frm,
			customer,
			"custom_sales_zone",
			() => frm.doc.quotation_to === "Customer" && frm.doc.party_name === customer
		);
	},
	quotation_to(frm) {
		if (frm.doc.quotation_to !== "Customer") {
			frm.set_value("custom_sales_zone", "");
		}
	},
});

const salesZoneFieldByDoctype = {
	"Sales Order": "sales_zone",
	"Sales Invoice": "sales_zone",
	"Delivery Note": "sales_zone",
};

for (const [doctype, salesZoneField] of Object.entries(salesZoneFieldByDoctype)) {
	frappe.ui.form.on(doctype, {
		customer(frm) {
			const customer = frm.doc.customer;

			fetchCustomerSalesZone(frm, customer, salesZoneField, () => frm.doc.customer === customer);
		},
	});
}