app_name = "quantbit_columbia_customization"
app_title = "Quantbit Columbia Customization"
app_publisher = "Quantbit Technologies Pvt.Ltd."
app_description = "Customizations for Columbia ERPNext"
app_email = "contact@erpdata.in"
app_license = "mit"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "quantbit_columbia_customization",
# 		"logo": "/assets/quantbit_columbia_customization/logo.png",
# 		"title": "Quantbit Columbia Customization",
# 		"route": "/quantbit_columbia_customization",
# 		"has_permission": "quantbit_columbia_customization.api.permission.has_app_permission"
# 	}
# ]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/quantbit_columbia_customization/css/quantbit_columbia_customization.css"
app_include_js = "/assets/quantbit_columbia_customization/js/selling_notifications.js"

# include js, css files in header of web template
# web_include_css = "/assets/quantbit_columbia_customization/css/quantbit_columbia_customization.css"
# web_include_js = "/assets/quantbit_columbia_customization/js/quantbit_columbia_customization.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "quantbit_columbia_customization/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
doctype_js = {
    "Customer": [
        "public/js/fetch_sales_zone_from_customer.js",
        "public/js/fetch_from_city.js",
    ],
    "Quotation": [
        "public/js/quotation_lost_custom.js",
        "public/js/fetch_sales_zone_from_customer.js",
        "public/js/fetch_from_lead.js",
    ],
    "Sales Order": [
        "public/js/fetch_sales_zone_from_customer.js",
        "public/js/fetch_from_lead.js",
        "public/js/custom_sales_order.js",
    ],
    "Sales Invoice": "public/js/fetch_sales_zone_from_customer.js",
    "Delivery Note": "public/js/fetch_sales_zone_from_customer.js",
    "Lead": [
        "public/js/custom_opportunity.js",
        "public/js/fetch_from_city.js",
        "public/js/fetch_from_lead.js",
        "public/js/custom_lead.js",
    ],
    "Opportunity": [
        "public/js/custom_opportunity.js",
        "public/js/fetch_from_lead.js",
    ],
}

doc_events = {
    "Quotation": {
        # "on_update": "quantbit_columbia_customization.public.py.events.notify_document_approval",
        # "on_submit": "quantbit_columbia_customization.public.py.events.notify_document_approval",
    },
    "Customer": {
        "on_update": [
            # "quantbit_columbia_customization.public.py.duplicate_customer_notification.check_and_notify_customer_duplicates",
            "quantbit_columbia_customization.public.py.so_exceeds_credit_limit.notify_approved_customer_credit_limit_changed",
            
        ],
        
    },
    "Sales Order": {
        "validate": "quantbit_columbia_customization.public.py.custom_sales_order.fetch_payment_terms_from_quotation",
        "before_insert": "quantbit_columbia_customization.public.py.custom_sales_order.fetch_payment_terms_from_quotation",
        "on_update": [
            "quantbit_columbia_customization.public.py.so_exceeds_credit_limit.notify_sales_order_credit_limit_exceeded",
            # "quantbit_columbia_customization.public.py.events.notify_document_approval",
        ],
        # "on_submit": "quantbit_columbia_customization.public.py.events.notify_document_approval",
    },
}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"} 

# Override Quotation class to handle Lost Type
override_doctype_class = {
    "Quotation": "quantbit_columbia_customization.public.py.custom_quotation.Quotation",
    "Customer": "quantbit_columbia_customization.public.py.custom_customer.CustomCustomer",
} 
after_migrate = ["quantbit_columbia_customization.public.py.setup.configure_quotation_lost_workflow",
        "quantbit_columbia_customization.public.py.custom_user.create_user_fields"]
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "quantbit_columbia_customization/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# automatically load and sync documents of this doctype from downstream apps
# importable_doctypes = [doctype_1]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "quantbit_columbia_customization.utils.jinja_methods",
# 	"filters": "quantbit_columbia_customization.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "quantbit_columbia_customization.install.before_install"
# after_install = "quantbit_columbia_customization.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "quantbit_columbia_customization.uninstall.before_uninstall"
# after_uninstall = "quantbit_columbia_customization.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "quantbit_columbia_customization.utils.before_app_install"
# after_app_install = "quantbit_columbia_customization.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "quantbit_columbia_customization.utils.before_app_uninstall"
# after_app_uninstall = "quantbit_columbia_customization.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "quantbit_columbia_customization.build.after_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "quantbit_columbia_customization.notifications.get_notification_config"

# Awesome Bar
# -----------
# Extra search results: list of dicts with label, description, route, index.
# route: ["List", "ToDo"], "/desk/docs/some/page", or "https://example.com"
# awesomebar_search = ["quantbit_columbia_customization.search.awesomebar_results"]

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# Document Events
# ---------------
# Hook on document methods and events



fixtures = [
    {
        "dt": "Custom Field",
        "filters": [
            [
                "module",
                "=",
                "Quantbit Columbia Customization",
            ]
        ]
    },
    
    {
        "dt": "Accounting Dimension",
        "filters": [
            [
                "name",
                "=",
                "Sales Zone",
            ]
        ]
    },
    
    {
        "dt": "Property Setter",
        "filters": [
            [
                "module",
                "=",
                "Quantbit Columbia Customization"
            ]
        ]
    },
    {
        "dt": "Client Script",
        "filters": [
            [
                "module",
                "=",
                "Quantbit Columbia Customization"
            ]
        ]
    },
    {
        "dt": "Server Script",
        "filters": [
            [
                "module",
                "=",
                "Quantbit Columbia Customization"
            ]
        ]
    }
]

# Scheduled Tasks
# ---------------

scheduler_events = {
	"cron": {
		"0 11 * * *": [
			"quantbit_columbia_customization.public.py.events.notify_unapproved_customers",
			"quantbit_columbia_customization.public.py.item_approval_reminder.send_unapproved_items_alert",
            "quantbit_columbia_customization.public.py.item_approval_reminder.send_stock_reorder_alert",
            "quantbit_columbia_customization.public.py.kyc_expiry_reminder.send_kyc_expiry_reminder",
            # "quantbit_columbia_customization.duplicate_customer_notification.notify_duplicate_customers",
		],
	},
}

# Testing
# -------

# before_tests = "quantbit_columbia_customization.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
extend_doctype_class = {
    "Notification": "quantbit_columbia_customization.public.py.custom_notification.ZoneWiseNotificationMixin"
}

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "quantbit_columbia_customization.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "quantbit_columbia_customization.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["quantbit_columbia_customization.utils.before_request"]
# after_request = ["quantbit_columbia_customization.utils.after_request"]

# Job Events
# ----------
# before_job = ["quantbit_columbia_customization.utils.before_job"]
# after_job = ["quantbit_columbia_customization.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"quantbit_columbia_customization.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []
