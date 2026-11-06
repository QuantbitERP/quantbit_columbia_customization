import frappe


def configure_quotation_lost_workflow():
    workflow_state_field = ensure_quotation_lost_workflow_state()
    if not workflow_state_field:
        return

    frappe.db.set_value(
        "Quotation",
        {"status": "Lost", workflow_state_field: ["!=", "Lost"]},
        workflow_state_field,
        "Lost",
        update_modified=False,
    )


def ensure_quotation_lost_workflow_state():
    workflows = frappe.get_all(
        "Workflow",
        filters={"document_type": "Quotation", "is_active": 1},
        fields=["name"],
        limit=1,
    )
    if not workflows:
        return None

    workflow = frappe.get_doc("Workflow", workflows[0].name)
    if any(state.state == "Lost" for state in workflow.states):
        return workflow.workflow_state_field

    approved_state = next(
        (state for state in workflow.states if state.state == "Approved"),
        None,
    )
    if not approved_state:
        frappe.throw("Active Quotation Workflow must have an Approved state.")

    if not frappe.db.exists("Workflow State", "Lost"):
        frappe.get_doc(
            {
                "doctype": "Workflow State",
                "workflow_state_name": "Lost",
                "style": "Danger",
            }
        ).insert(ignore_permissions=True)

    workflow.append(
        "states",
        {
            "state": "Lost",
            "doc_status": approved_state.doc_status,
            "allow_edit": approved_state.allow_edit,
        },
    )
    workflow.save(ignore_permissions=True)
    frappe.clear_cache(doctype="Workflow")
    return workflow.workflow_state_field
