async function fetchCityDetailsForContact(frm, cityField, stateField, cityName) {
    const requestId = (frm._cityDetailsRequestId || 0) + 1;
    frm._cityDetailsRequestId = requestId;

    if (!cityName) {
        await frm.set_value(stateField, "");
        if (frm._cityDetailsRequestId !== requestId || frm.doc[cityField]) return;

        await frm.set_value("territory", "");
        return;
    }

    const response = await frappe.db.get_value("City Master", cityName, ["state", "territory"]);
    if (frm._cityDetailsRequestId !== requestId || frm.doc[cityField] !== cityName) return;

    const city = response.message;
    await frm.set_value(stateField, city?.state || "");
    if (frm._cityDetailsRequestId !== requestId || frm.doc[cityField] !== cityName) return;

    await frm.set_value("territory", city?.territory || "");
}

frappe.ui.form.on("Lead", {
    custom_city_name(frm) {
        return fetchCityDetailsForContact(
            frm,
            "custom_city_name",
            "custom_state_name",
            frm.doc.custom_city_name
        ).catch((error) => {
            console.error("Error fetching Lead location details:", error);
        });
    },
    refresh(frm) {
        if (frm.doc.custom_city_name && (!frm.doc.custom_state_name || !frm.doc.territory)) {
            return fetchCityDetailsForContact(
                frm,
                "custom_city_name",
                "custom_state_name",
                frm.doc.custom_city_name
            ).catch((error) => {
                console.error("Error fetching Lead location details:", error);
            });
        }
    },
});

frappe.ui.form.on("Customer", {
    custom_city(frm) {
        return fetchCityDetailsForContact(
            frm,
            "custom_city",
            "custom_state",
            frm.doc.custom_city
        ).catch((error) => {
            console.error("Error fetching Customer location details:", error);
        });
    },
    refresh(frm) {
        if (frm.doc.custom_city && (!frm.doc.custom_state || !frm.doc.territory)) {
            return fetchCityDetailsForContact(
                frm,
                "custom_city",
                "custom_state",
                frm.doc.custom_city
            ).catch((error) => {
                console.error("Error fetching Customer location details:", error);
            });
        }
    },
});