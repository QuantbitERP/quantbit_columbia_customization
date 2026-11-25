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

async function fetchSalesOrderCustomerLocation(frm) {
	const wasNew = frm.is_new();
	const customer = frm.doc.customer;

	if (!customer) {
		await frm.set_value("custom_city_name", "");
		await frm.set_value("custom_state", "");
		return;
	}

	const response = await frappe.db.get_value(
		"Customer",
		customer,
		["custom_city", "custom_state"]
	);

	if (frm.doc.customer !== customer) return;
	if (wasNew && !frm.is_new()) return;

	const customerLocation = response.message || {};
	let city = customerLocation.custom_city || "";
	let state = customerLocation.custom_state || "";

	if (city && !state) {
		const cityResponse = await frappe.db.get_value("City Master", city, "state");
		if (frm.doc.customer !== customer) return;
		if (wasNew && !frm.is_new()) return;
		state = cityResponse.message?.state || "";
	}

	if (wasNew && !frm.is_new()) return;
	await frm.set_value("custom_city_name", city);
	if (frm.doc.customer !== customer) return;
	if (wasNew && !frm.is_new()) return;
	await frm.set_value("custom_state", state);
}

async function fetchSalesOrderCustomerKycExpiryDate(frm) {
	const wasNew = frm.is_new();
	const customer = frm.doc.customer;

	if (!customer) {
		await frm.set_value("custom_kyc_expiry_date", null);
		return;
	}

	try {
		const response = await frappe.db.get_value("Customer", customer, "kyc_expiry_date");

		if (frm.doc.customer !== customer) return;
		if (wasNew && !frm.is_new()) return;

		await frm.set_value("custom_kyc_expiry_date", response.message?.kyc_expiry_date || null);
	} catch (error) {
		console.error(`Failed to fetch KYC Expiry Date for Customer ${customer}:`, error);
		frappe.msgprint(__("Could not fetch the KYC Expiry Date for Customer {0}.", [customer]));
	}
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

frappe.ui.form.on("Sales Order", {
	customer(frm) {
		fetchSalesOrderCustomerLocation(frm);
		fetchSalesOrderCustomerKycExpiryDate(frm);
	},
	refresh(frm) {
		if (frm.is_new() && frm.doc.customer) {
			fetchSalesOrderCustomerLocation(frm);
			fetchSalesOrderCustomerKycExpiryDate(frm);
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