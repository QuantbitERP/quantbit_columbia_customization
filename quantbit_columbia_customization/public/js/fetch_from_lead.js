// Custom script to fetch city, state, territory, and sales zone from Lead
// Used in Quotation, Opportunity, Lead, Sales Order, Sales Invoice, and Delivery Note

function setFieldIfExists(frm, fieldnames, value) {
    for (const fn of fieldnames) {
        if (frm.fields_dict && frm.fields_dict[fn]) {
            frm.set_value(fn, value);
            frm.refresh_field(fn);
            return true;
        }
    }
    return false;
}

// Set Sales Zone on doc header and child item table
function setSalesZone(frm, zone) {
    if (!zone) return;
    setFieldIfExists(frm, ["sales_zone", "custom_sales_zone"], zone);
    if (frm.doc.items && frm.doc.items.length) {
        frm.doc.items.forEach((row) => {
            if (!row.sales_zone) {
                frappe.model.set_value(row.doctype, row.name, "sales_zone", zone);
            }
        });
    }
}

// Resolve Sales Zone from Territory's parent territory
function resolveTerritorySalesZone(frm, territory) {
    if (!territory) return;

    frappe.db.get_value("Territory", territory, "parent_territory").then((res) => {
        const parentTerritory = res.message?.parent_territory;
        if (!parentTerritory) return;

        frappe.db.get_value("Sales Zone", parentTerritory, "name").then((szRes) => {
            const zoneName = szRes.message?.name;
            if (zoneName) {
                setSalesZone(frm, zoneName);
            }
        });
    });
}

// Keep city lookup available to quotation and opportunity field handlers.
function fetchCityDetails(frm, cityName) {
    if (!cityName) return;

    frappe.db.get_value("City Master", cityName, ["state", "territory"]).then((res) => {
        if (!res || !res.message) return;

        const { state, territory } = res.message;
        if (state) {
            setFieldIfExists(frm, ["custom_state", "custom_state_name"], state);
        }
        if (territory) {
            setFieldIfExists(frm, ["territory"], territory);
            resolveTerritorySalesZone(frm, territory);
        }
    });
}

// Fetch City, State, Territory, and Sales Zone from Lead
function fetchFromLead(frm, leadName) {
    if (!leadName) {
        setFieldIfExists(frm, ["custom_city_name"], "");
        setFieldIfExists(frm, ["custom_state", "custom_state_name"], "");
        setFieldIfExists(frm, ["territory"], "");
        setFieldIfExists(frm, ["custom_sales_zone", "sales_zone"], "");
        setFieldIfExists(frm, ["whatsapp", "whatsapp_no"], "");
        return;
    }

    frappe.db
        .get_value("Lead", leadName, [
            "custom_city_name",
            "city",
            "custom_state_name",
            "state",
            "territory",
            "custom_sales_zone",
            "whatsapp_no",
        ])
        .then((response) => {
            if (!response || !response.message) return;

            // Verify lead is still the active party
            const currentParty =
                frm.doc.quotation_to === "Lead" || frm.doc.opportunity_from === "Lead"
                    ? frm.doc.party_name
                    : frm.doc.lead || frm.doc.lead_name;

            if (currentParty && currentParty !== leadName) return;

            const data = response.message;
            const city = data.custom_city_name || "";
            const state = data.custom_state_name || "";
            const territory = data.territory || "";
            const salesZone = data.custom_sales_zone || "";
            const whatsappNo = data.whatsapp_no || "";

            // Fetch the WhatsApp number from the Lead and set it on the target form.
            setFieldIfExists(frm, ["whatsapp", "whatsapp_no"], whatsappNo);

            // 2. City Name
            if (city) {
                setFieldIfExists(frm, ["custom_city_name"], city);
            } else if (data.city) {
                frappe.db.exists("City Master", data.city).then((exists) => {
                    if (exists) {
                        setFieldIfExists(frm, ["custom_city_name"], data.city);
                    }
                });
            }

            // 3. State
            if (state) {
                setFieldIfExists(frm, ["custom_state", "custom_state_name"], state);
            } else if (data.state) {
                frappe.db.exists("State Master", data.state).then((exists) => {
                    if (exists) {
                        setFieldIfExists(frm, ["custom_state", "custom_state_name"], data.state);
                    }
                });
            }

            // 4. Territory
            if (territory) {
                setFieldIfExists(frm, ["territory"], territory);
            }

            // 5. Sales Zone
            if (salesZone) {
                setSalesZone(frm, salesZone);
            } else if (territory) {
                resolveTerritorySalesZone(frm, territory);
            } else if (city) {
                fetchCityDetails(frm, city);
            }
        });
}

async function fetchFromCustomer(frm, customerName) {
    if (!customerName) return;

    const response = await frappe.db.get_value("Customer", customerName, [
        "custom_city",
        "territory",
        "custom_sales_zone",
        "default_price_list",
    ]);

    if (
        frm.doc.opportunity_from !== "Customer" ||
        frm.doc.party_name !== customerName ||
        !response?.message
    ) {
        return;
    }

    const customer = response.message;
    const city = customer.custom_city || "";
    let cityMaster = "";
    let salesZone = customer.custom_sales_zone || "";

    if (city && (await frappe.db.exists("City Master", city))) {
        cityMaster = city;
    }

    if (frm.doc.opportunity_from !== "Customer" || frm.doc.party_name !== customerName) return;

    if (!salesZone && customer.territory) {
        const territoryResponse = await frappe.db.get_value(
            "Territory",
            customer.territory,
            "parent_territory"
        );

        if (frm.doc.opportunity_from !== "Customer" || frm.doc.party_name !== customerName) return;

        const parentTerritory = territoryResponse.message?.parent_territory;
        if (parentTerritory) {
            const salesZoneResponse = await frappe.db.get_value("Sales Zone", parentTerritory, "name");
            salesZone = salesZoneResponse.message?.name || "";
        }
    }

    if (frm.doc.opportunity_from !== "Customer" || frm.doc.party_name !== customerName) return;

    frm._setting_opportunity_customer_details = true;
    try {
        await frm.set_value("city", city);
        await frm.set_value("custom_city_name", cityMaster);
        await frm.set_value("territory", customer.territory || "");
        await frm.set_value("custom_sales_zone", salesZone);
        await frm.set_value("custom_price_list", customer.default_price_list || "");
    } finally {
        frm._setting_opportunity_customer_details = false;
    }
}

async function clearOpportunityCustomerDetails(frm) {
    frm._setting_opportunity_customer_details = true;
    try {
        await frm.set_value("city", "");
        await frm.set_value("custom_city_name", "");
        await frm.set_value("territory", "");
        await frm.set_value("custom_sales_zone", "");
        await frm.set_value("whatsapp", "");
        // await frm.set_value("custom_price_list", "");
    } finally {
        frm._setting_opportunity_customer_details = false;
    }
}

async function fetchCustomerCity(frm, customerName, isCurrentCustomer) {
    if (!customerName) return;

    const response = await frappe.db.get_value("Customer", customerName, [
        "custom_city",
        "custom_state",
    ]);
    if (!isCurrentCustomer() || !response?.message) return;

    const customer = response.message;
    const city = customer.custom_city || "";
    const cityMaster = city && (await frappe.db.exists("City Master", city)) ? city : "";
    if (!isCurrentCustomer()) return;

    frm._setting_opportunity_customer_details = true;
    try {
        await frm.set_value("custom_city_name", cityMaster);
        if (!isCurrentCustomer()) return;
        await frm.set_value("custom_state", customer.custom_state || "");
    } finally {
        frm._setting_opportunity_customer_details = false;
    }
}

function fetchPriceListFromOpportunity(frm, opportunityName) {
    if (!opportunityName) return;

    frappe.db.get_value("Opportunity", opportunityName, "custom_price_list").then((response) => {
        const priceList = response?.message?.custom_price_list;
        const opportunityStillApplies =
            frm.doctype === "Sales Order" || frm.doc.opportunity === opportunityName;

        if (priceList && opportunityStillApplies) {
            frm.set_value("selling_price_list", priceList);
        }
    });
}

async function fetchPriceListFromQuotationOpportunity(frm) {
    if (!frm.is_new() || !frm.doc.items?.length) return;

    const quotationNames = [...new Set(frm.doc.items.map((row) => row.prevdoc_docname).filter(Boolean))];
    for (const quotationName of quotationNames) {
        const response = await frappe.db.get_value("Quotation", quotationName, "opportunity");
        const opportunityName = response?.message?.opportunity;
        if (opportunityName) {
            fetchPriceListFromOpportunity(frm, opportunityName);
            return;
        }
    }
}

// ---------------- Sales Order / Sales Invoice / Delivery Note Fetch Logic ----------------
function fetchSalesZoneForSalesOrder(frm) {
    const wasNew = frm.is_new();
    const customer = frm.doc.customer;

    // Check 1: Quotation link from items
    let quotationName = null;
    if (frm.doc.items && frm.doc.items.length) {
        for (const item of frm.doc.items) {
            if (item.prevdoc_docname) {
                quotationName = item.prevdoc_docname;
                break;
            }
        }
    }

    if (quotationName) {
        frappe.db
            .get_value("Quotation", quotationName, [
                "quotation_to",
                "party_name",
                "custom_sales_zone",
                "territory",
                "custom_city_name",
                "custom_state",
            ])
            .then((qRes) => {
                if (wasNew && !frm.is_new()) return;
                const qDoc = qRes?.message;
                if (!qDoc) return;

                if (qDoc.quotation_to === "Lead" && qDoc.party_name) {
                    // Fetch city and state from the source Lead when the Sales Order
                    // is created using Create > Sales Order from a Quotation.
                    fetchLeadSalesZoneForSalesOrder(frm, qDoc.party_name);
                } else if (qDoc.custom_sales_zone) {
                    setSalesZone(frm, qDoc.custom_sales_zone);
                }

                if (!frm.doc.territory && qDoc.territory) {
                    setFieldIfExists(frm, ["territory"], qDoc.territory);
                }
                if (!frm.doc.custom_city_name && qDoc.custom_city_name) {
                    setFieldIfExists(frm, ["custom_city_name"], qDoc.custom_city_name);
                }
                if (!frm.doc.custom_state && qDoc.custom_state) {
                    setFieldIfExists(frm, ["custom_state", "custom_state_name"], qDoc.custom_state);
                }
            });
    }

    // Check 2: Customer and its linked Lead
    if (customer) {
        frappe.db
            .get_value("Customer", customer, [
                "custom_sales_zone",
                "lead_name",
                "territory",
                "customer_name",
            ])
            .then((cRes) => {
                if (wasNew && !frm.is_new()) return;
                const cDoc = cRes?.message;
                if (!cDoc) return;

                if (cDoc.custom_sales_zone) {
                    setSalesZone(frm, cDoc.custom_sales_zone);
                } else if (cDoc.lead_name) {
                    fetchLeadSalesZoneForSalesOrder(frm, cDoc.lead_name);
                } else if (cDoc.territory || frm.doc.territory) {
                    const terr = cDoc.territory || frm.doc.territory;
                    resolveTerritorySalesZone(frm, terr);
                }
            });
    }
}

function fetchLeadSalesZoneForSalesOrder(frm, leadName) {
    if (!leadName) return;
    const wasNew = frm.is_new();

    frappe.db
        .get_value("Lead", leadName, [
            "custom_sales_zone",
            "territory",
            "custom_city_name",
            "custom_state_name",
            "city",
            "state",
        ])
        .then((lRes) => {
            if (wasNew && !frm.is_new()) return;
            const lData = lRes?.message;
            if (!lData) return;

            const zone = lData.custom_sales_zone;
            if (zone) {
                setSalesZone(frm, zone);
            } else if (lData.territory) {
                resolveTerritorySalesZone(frm, lData.territory);
            }

            if (lData.territory && !frm.doc.territory) {
                setFieldIfExists(frm, ["territory"], lData.territory);
            }
            const cityName = lData.custom_city_name || lData.city || "";
            const stateName = lData.custom_state_name || lData.state || "";

            if (cityName && !frm.doc.custom_city_name) {
                setFieldIfExists(frm, ["custom_city_name"], cityName);
            }
            if (stateName && !frm.doc.custom_state && !frm.doc.custom_state_name) {
                setFieldIfExists(frm, ["custom_state", "custom_state_name"], stateName);
            } else if (cityName && !frm.doc.custom_state && !frm.doc.custom_state_name) {
                frappe.db.get_value("City Master", cityName, "state").then((cityRes) => {
                    if (wasNew && !frm.is_new()) return;
                    const cityState = cityRes?.message?.state;
                    if (cityState && !frm.doc.custom_state && !frm.doc.custom_state_name) {
                        setFieldIfExists(frm, ["custom_state", "custom_state_name"], cityState);
                    }
                });
            }
        });
}

// ---------------- Quotation Form Events ----------------
frappe.ui.form.on("Quotation", {
    opportunity(frm) {
        fetchPriceListFromOpportunity(frm, frm.doc.opportunity);
    },
    party_name(frm) {
        if (frm.doc.quotation_to === "Lead" && frm.doc.party_name) {
            fetchFromLead(frm, frm.doc.party_name);
        } else if (frm.doc.quotation_to === "Customer" && frm.doc.party_name) {
            const customer = frm.doc.party_name;
            fetchCustomerCity(frm, customer, () => (
                frm.doc.quotation_to === "Customer" && frm.doc.party_name === customer
            ));
        }
    },
    quotation_to(frm) {
        if (frm.doc.quotation_to === "Lead" && frm.doc.party_name) {
            fetchFromLead(frm, frm.doc.party_name);
        } else if (frm.doc.quotation_to === "Customer" && frm.doc.party_name) {
            const customer = frm.doc.party_name;
            fetchCustomerCity(frm, customer, () => (
                frm.doc.quotation_to === "Customer" && frm.doc.party_name === customer
            ));
        }
    },
    custom_city_name(frm) {
        if (!frm._setting_opportunity_customer_details) {
            fetchCityDetails(frm, frm.doc.custom_city_name);
        }
    },
    territory(frm) {
        if (!frm._setting_opportunity_customer_details && frm.doc.territory) {
            resolveTerritorySalesZone(frm, frm.doc.territory);
        }
    },
    refresh(frm) {
        if (frm.is_new() && frm.doc.opportunity) {
            fetchPriceListFromOpportunity(frm, frm.doc.opportunity);
        }
        if (frm.doc.quotation_to === "Lead" && frm.doc.party_name) {
            if (
                !frm.doc.custom_city_name ||
                !frm.doc.custom_state ||
                !frm.doc.territory ||
                !frm.doc.custom_sales_zone
            ) {
                fetchFromLead(frm, frm.doc.party_name);
            }
        } else if (
            frm.doc.quotation_to === "Customer" &&
            frm.doc.party_name &&
            (!frm.doc.custom_city_name || !frm.doc.custom_state)
        ) {
            const customer = frm.doc.party_name;
            fetchCustomerCity(frm, customer, () => (
                frm.doc.quotation_to === "Customer" && frm.doc.party_name === customer
            ));
        }
    },
});

// ---------------- Opportunity Form Events ----------------
frappe.ui.form.on("Opportunity", {
    party_name(frm) {
        if (frm.doc.opportunity_from === "Lead" && frm.doc.party_name) {
            fetchFromLead(frm, frm.doc.party_name);
        } else if (frm.doc.opportunity_from === "Customer" && frm.doc.party_name) {
            fetchFromCustomer(frm, frm.doc.party_name);
        } else if (frm.doc.opportunity_from === "Customer") {
            clearOpportunityCustomerDetails(frm);
        }
    },
    opportunity_from(frm) {
        if (frm.doc.opportunity_from === "Lead" && frm.doc.party_name) {
            fetchFromLead(frm, frm.doc.party_name);
        } else if (frm.doc.opportunity_from === "Customer" && frm.doc.party_name) {
            fetchFromCustomer(frm, frm.doc.party_name);
        } else if (frm.doc.opportunity_from !== "Customer") {
            clearOpportunityCustomerDetails(frm);
        }
    },
    custom_city_name(frm) {
        if (!frm._setting_opportunity_customer_details) {
            fetchCityDetails(frm, frm.doc.custom_city_name);
        }
    },
    territory(frm) {
        if (!frm._setting_opportunity_customer_details && frm.doc.territory) {
            resolveTerritorySalesZone(frm, frm.doc.territory);
        }
    },
    refresh(frm) {
        if (
            frm.doc.opportunity_from === "Customer" &&
            frm.doc.party_name &&
            (!frm.doc.city ||
                !frm.doc.custom_city_name ||
                !frm.doc.territory ||
                !frm.doc.custom_sales_zone)
                // !frm.doc.custom_price_list)
        ) {
            fetchFromCustomer(frm, frm.doc.party_name);
        }

        if (frm.doc.opportunity_from === "Lead" && frm.doc.party_name) {
            const stateVal = frm.doc.custom_state_name || frm.doc.custom_state;
            if (
                !frm.doc.custom_city_name ||
                !stateVal ||
                !frm.doc.territory ||
                !frm.doc.custom_sales_zone ||
                !frm.doc.whatsapp
            ) {
                fetchFromLead(frm, frm.doc.party_name);
            }
        }
    },
});

function showLeadCustomerName(frm) {
    const customer = frm.doc.custom_organization_name;
    const requestId = (frm.__organization_name_request || 0) + 1;
    frm.__organization_name_request = requestId;

    if (!customer) return;

    frappe.db
        .get_value("Customer", customer, "customer_name")
        .then((response) => {
            if (
                frm.__organization_name_request !== requestId ||
                frm.doc.custom_organization_name !== customer
            ) {
                return;
            }

            const customerName = response?.message?.customer_name;
            const control = frm.fields_dict.custom_organization_name;
            if (!customerName || !control) return;

            control.title_value_map ||= {};
            control.title_value_map[customerName] = customer;
            control.set_input_value(customerName);
        })
        .catch((error) => {
            console.error(`Could not load Customer Name for ${customer}`, error);
            frappe.msgprint(__("Could not load the selected Customer Name."));
        });
}

// ---------------- Lead Form Events ----------------
frappe.ui.form.on("Lead", {
    refresh(frm) {
        showLeadCustomerName(frm);
    },
    custom_organization_name(frm) {
        showLeadCustomerName(frm);
    },
    territory(frm) {
        if (frm.doc.territory) {
            resolveTerritorySalesZone(frm, frm.doc.territory);
        } else {
            setFieldIfExists(frm, ["custom_sales_zone"], "");
        }
    },
});

// ---------------- Sales Order Form Events ----------------
frappe.ui.form.on("Sales Order", {
    customer(frm) {
        fetchSalesZoneForSalesOrder(frm);
    },
    territory(frm) {
        if (frm.doc.territory && !frm.doc.sales_zone) {
            resolveTerritorySalesZone(frm, frm.doc.territory);
        }
    },
    refresh(frm) {
        fetchPriceListFromQuotationOpportunity(frm);
        if (frm.is_new() && (frm.doc.customer || (frm.doc.items && frm.doc.items.length))) {
            fetchSalesZoneForSalesOrder(frm);
        }
    },
});

frappe.ui.form.on("Sales Order Item", {
    items_add(frm, cdt, cdn) {
        if (frm.doc.sales_zone) {
            frappe.model.set_value(cdt, cdn, "sales_zone", frm.doc.sales_zone);
        }
    },
});
