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

// Auto-populate state and territory when a City Master is selected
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

            // 1. City Name
            if (city) {
                setFieldIfExists(frm, ["custom_city_name"], city);
            } else if (data.city) {
                frappe.db.exists("City Master", data.city).then((exists) => {
                    if (exists) {
                        setFieldIfExists(frm, ["custom_city_name"], data.city);
                    }
                });
            }

            // 2. State
            if (state) {
                setFieldIfExists(frm, ["custom_state", "custom_state_name"], state);
            } else if (data.state) {
                frappe.db.exists("State Master", data.state).then((exists) => {
                    if (exists) {
                        setFieldIfExists(frm, ["custom_state", "custom_state_name"], data.state);
                    }
                });
            }

            // 3. Territory
            if (territory) {
                setFieldIfExists(frm, ["territory"], territory);
            }

            // 4. Sales Zone
            if (salesZone) {
                setSalesZone(frm, salesZone);
            } else if (territory) {
                resolveTerritorySalesZone(frm, territory);
            } else if (city) {
                fetchCityDetails(frm, city);
            }
        });
}

// ---------------- Sales Order / Sales Invoice / Delivery Note Fetch Logic ----------------
function fetchSalesZoneForSalesOrder(frm) {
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
                const qDoc = qRes?.message;
                if (!qDoc) return;

                if (qDoc.custom_sales_zone) {
                    setSalesZone(frm, qDoc.custom_sales_zone);
                } else if (qDoc.quotation_to === "Lead" && qDoc.party_name) {
                    fetchLeadSalesZoneForSalesOrder(frm, qDoc.party_name);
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
            if (lData.custom_city_name && !frm.doc.custom_city_name) {
                setFieldIfExists(frm, ["custom_city_name"], lData.custom_city_name);
            }
            if (lData.custom_state_name && !frm.doc.custom_state) {
                setFieldIfExists(frm, ["custom_state", "custom_state_name"], lData.custom_state_name);
            }
        });
}

// ---------------- Quotation Form Events ----------------
frappe.ui.form.on("Quotation", {
    party_name(frm) {
        if (frm.doc.quotation_to === "Lead" && frm.doc.party_name) {
            fetchFromLead(frm, frm.doc.party_name);
        }
    },
    quotation_to(frm) {
        if (frm.doc.quotation_to === "Lead" && frm.doc.party_name) {
            fetchFromLead(frm, frm.doc.party_name);
        }
    },
    custom_city_name(frm) {
        fetchCityDetails(frm, frm.doc.custom_city_name);
    },
    territory(frm) {
        if (frm.doc.territory) {
            resolveTerritorySalesZone(frm, frm.doc.territory);
        }
    },
    refresh(frm) {
        if (frm.doc.quotation_to === "Lead" && frm.doc.party_name) {
            if (
                !frm.doc.custom_city_name ||
                !frm.doc.custom_state ||
                !frm.doc.territory ||
                !frm.doc.custom_sales_zone
            ) {
                fetchFromLead(frm, frm.doc.party_name);
            }
        }
    },
});

// ---------------- Opportunity Form Events ----------------
frappe.ui.form.on("Opportunity", {
    party_name(frm) {
        if (frm.doc.opportunity_from === "Lead" && frm.doc.party_name) {
            fetchFromLead(frm, frm.doc.party_name);
        }
    },
    opportunity_from(frm) {
        if (frm.doc.opportunity_from === "Lead" && frm.doc.party_name) {
            fetchFromLead(frm, frm.doc.party_name);
        }
    },
    custom_city_name(frm) {
        fetchCityDetails(frm, frm.doc.custom_city_name);
    },
    territory(frm) {
        if (frm.doc.territory) {
            resolveTerritorySalesZone(frm, frm.doc.territory);
        }
    },
    refresh(frm) {
        if (frm.doc.opportunity_from === "Lead" && frm.doc.party_name) {
            const stateVal = frm.doc.custom_state_name || frm.doc.custom_state;
            if (
                !frm.doc.custom_city_name ||
                !stateVal ||
                !frm.doc.territory ||
                !frm.doc.custom_sales_zone
            ) {
                fetchFromLead(frm, frm.doc.party_name);
            }
        }
    },
});

// ---------------- Lead Form Events ----------------
frappe.ui.form.on("Lead", {
    custom_city_name(frm) {
        fetchCityDetails(frm, frm.doc.custom_city_name);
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
        if (
            !frm.doc.sales_zone &&
            (frm.doc.customer || (frm.doc.items && frm.doc.items.length))
        ) {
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
