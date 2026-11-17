let salesZoneCache = {};

function fetchCustomerSalesZone(frm, customer, salesZoneField, isCurrentCustomer) {
	if (!customer) {
		frm.set_value(salesZoneField, "");
		return;
	}

	if (salesZoneCache[customer] !== undefined) {
		frm.set_value(salesZoneField, salesZoneCache[customer]);
		frm.refresh_field(salesZoneField);
		return;
	}
	frappe.db.get_value("Customer", customer, "custom_sales_zone").then((response) => {
		if (!isCurrentCustomer()) return;

		const zone = response.message?.custom_sales_zone || "";
		salesZoneCache[customer] = zone;
		frm.set_value(salesZoneField, zone);
		frm.refresh_field(salesZoneField);
	});
}

function fetchQuotationSalesZone(frm) {
	const customer = frm.doc.quotation_to === "Customer" ? frm.doc.party_name : null;

	fetchCustomerSalesZone(
		frm,
		customer,
		"custom_sales_zone",
		() => frm.doc.quotation_to === "Customer" && frm.doc.party_name === customer
	);
}

function fetchCustomerTerritorySalesZone(frm) {
	const territory = frm.doc.territory;
	const isCurrentTerritory = () => frm.doc.territory === territory;

	if (!territory) {
		frm.set_value("custom_sales_zone", "");
		return;
	}

	frappe.db.get_value("Territory", territory, "parent_territory").then((response) => {
		if (!isCurrentTerritory()) return;

		const parentTerritory = response.message?.parent_territory;
		
		if (!parentTerritory) {
			frm.set_value("custom_sales_zone", "");
			return;
		}

		frappe.db.get_value("Sales Zone", parentTerritory, "name").then((salesZoneResponse) => {
			if (!isCurrentTerritory()) return;

			if (!salesZoneResponse.message?.name) {
				frm.set_value("custom_sales_zone", "");
				frappe.msgprint(
					__("Parent Territory {0} does not match an existing Sales Zone.", [parentTerritory])
				);
				return;
			}

			frm.set_value("custom_sales_zone", salesZoneResponse.message.name);
			frm.refresh_field("custom_sales_zone");
		});
	});
}

frappe.ui.form.on("Customer", {
	territory: fetchCustomerTerritorySalesZone,
	refresh(frm) {
		if (frm.doc.territory && !frm.doc.custom_sales_zone) {
			fetchCustomerTerritorySalesZone(frm);
		}	
	},
	kyc_approval_date: function (frm) {
        if (frm.doc.kyc_approval_date) {
            frm.set_value(
                'custom_kyc_next_aproval_date',
                frappe.datetime.add_months(frm.doc.kyc_approval_date, 3)
            );
        } else {
            frm.set_value('custom_kyc_next_aproval_date', null);
        }
    }
});

frappe.ui.form.on("Quotation", {
	party_name: fetchQuotationSalesZone,
	quotation_to(frm) {
		fetchQuotationSalesZone(frm);
	},
	refresh(frm) {
		if (frm.doc.quotation_to === "Customer" && frm.doc.party_name && !frm.doc.custom_sales_zone) {
			fetchQuotationSalesZone(frm);
		}
	},
});

// const salesZoneFieldByDoctype = {
// 	"Sales Order": "sales_zone",
// 	"Sales Invoice": "sales_zone",
// 	"Delivery Note": "sales_zone",
// };

// for (const [doctype, salesZoneField] of Object.entries(salesZoneFieldByDoctype)) {
// 	frappe.ui.form.on(doctype, {
// 		customer(frm) {
// 			const customer = frm.doc.customer;

// 			fetchCustomerSalesZone(frm, customer, salesZoneField, () => frm.doc.customer === customer);
// 		},
// 	});
// }