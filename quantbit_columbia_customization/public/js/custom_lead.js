frappe.ui.form.on('Lead', {
    refresh: function (frm) {
        // Ensure default buttons are rendered before removing
        setTimeout(() => {
            frm.remove_custom_button('Prospect', 'Create');
        }, 100);
    },
});