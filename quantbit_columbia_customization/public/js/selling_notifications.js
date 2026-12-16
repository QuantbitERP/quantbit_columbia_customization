(() => {
	const notification_doctypes = ["Quotation", "Sales Order", "Customer", "Item"];

	function position_notification_bell() {
		const sidebar = frappe.app?.sidebar;
		if (!sidebar?.wrapper?.length) return;

		const $bell = sidebar.wrapper.find(".sidebar-notification").first();
		const $standard_items = sidebar.$standard_items_sections;
		const $slot = sidebar.wrapper.find(".quantbit-selling-notification-slot");

		if (!$bell.length || !$standard_items?.length) return;

		if (sidebar.current_module !== "Selling" || sidebar.edit_mode) {
			remove_notification_filters(sidebar);
			$bell.appendTo($standard_items);
			$slot.remove();
			return;
		}

		setup_notification_filters(sidebar);

		const $sales_invoice = sidebar.wrapper
			.find('.sidebar-items [item-name="Sales Invoice"]')
			.last();
		if (!$sales_invoice.length) {
			if (!$slot.length) {
				$bell.appendTo($standard_items);
			} else {
				$bell.appendTo($slot);
				setup_sidebar_doctype_menu(sidebar, $bell);
			}
			return;
		}

		let $notification_slot = $slot;
		if (!$notification_slot.length) {
			$notification_slot = $('<div class="standard-items-sections quantbit-selling-notification-slot"></div>');
		}

		$sales_invoice.after($notification_slot);
		$bell.appendTo($notification_slot);
		setup_sidebar_doctype_menu(sidebar, $bell);
	}

	function setup_sidebar_doctype_menu(sidebar, $bell) {
		const view = sidebar.notifications?.tabs?.notifications;
		const panel = sidebar.notifications?.panel;
		if (!view?.quantbit_filters_installed || !panel) return;

		let $menu = sidebar.wrapper.find(".quantbit-selling-notification-menu");
		if (!$menu.length) {
			$menu = $('<div class="quantbit-selling-notification-menu"></div>');
		}
		$bell.after($menu);

		if (!$menu.children().length) {
			notification_doctypes.forEach((doctype) => {
				const $item = $(
					`<button type="button" class="quantbit-selling-notification-menu-item">
						<span>${__(doctype)}</span>
						<span class="sidebar-notification-count hidden"></span>
					</button>`
				).attr("data-doctype", doctype);
				$item.on("click", (event) => {
					event.preventDefault();
					event.stopImmediatePropagation();
					$menu.removeClass("open");
					view.quantbit_open_doctype(doctype);
				});
				$menu.append($item);
			});
		}

		view.quantbit_refresh_sidebar_counts = () => {
			frappe.call({
				method: "quantbit_columbia_customization.public.py.selling_notifications.get_notifications",
				args: { doctype: notification_doctypes.join(","), limit: 1 },
				type: "GET",
			}).then((response) => {
				if (!response.message?.counts) {
					console.error("Selling notification count response is missing counts");
					return;
				}
				view.quantbit_counts = response.message.counts;
				$menu.find(".quantbit-selling-notification-menu-item").each((_, element) => {
					const $count = $(element).find(".sidebar-notification-count");
					const count = Number(view.quantbit_counts[$(element).attr("data-doctype")] || 0);
					$count
						.text(count > 99 ? "99+" : count)
						.attr("aria-label", __("{0} notifications", [count]))
						.toggleClass("hidden", count === 0);
				});
			}).catch((error) => {
				console.error("Could not load Selling notification counts", error);
			});
		};

		$bell.find(".item-anchor").off("click.quantbitSellingNotifications");
		$bell.find(".item-anchor").on("click.quantbitSellingNotifications", (event) => {
			event.preventDefault();
			event.stopImmediatePropagation();
			panel.hide();
			$menu.toggleClass("open");
			if ($menu.hasClass("open")) view.quantbit_refresh_sidebar_counts();
		});
	}

	function setup_notification_filters(sidebar) {
		const view = sidebar.notifications?.tabs?.notifications;
		const panel = sidebar.notifications?.panel;
		if (!view || !panel || view.quantbit_filters_installed) return;

		view.quantbit_filters_installed = true;

		if (!$("#quantbit-selling-notification-style").length) {
			$(`<style id="quantbit-selling-notification-style">
				.quantbit-notification-detail-header {
					display: flex; align-items: center; gap: 8px; padding: 10px 16px;
					border-bottom: 1px solid var(--border-color); font-weight: 600;
				}
				.quantbit-notification-back { border: 0; background: transparent; padding: 2px; }
				.quantbit-notification-empty { display: block; padding: 12px 16px; }
				.quantbit-selling-notification-menu { display: none; padding: 4px 0 8px; }
				.quantbit-selling-notification-menu.open { display: block; }
				.quantbit-selling-notification-menu-item {
					display: flex; align-items: center; justify-content: space-between;
					width: 100%; border: 0; background: transparent; padding: 8px 16px 8px 48px;
					color: var(--text-color); text-align: left;
				}
				.quantbit-selling-notification-menu-item:hover { background: var(--fg-hover-color); }
				.quantbit-selling-notification-menu-item .sidebar-notification-count {
					min-width: 20px; padding: 1px 7px; border-radius: 10px;
					background: var(--surface-gray-2); color: var(--text-muted);
					font-size: var(--text-sm); font-weight: 400; line-height: 1.2; text-align: center;
				}
			</style>`).appendTo("head");
		}
		view.quantbit_notification_doctypes = notification_doctypes;
		view.quantbit_doctype = notification_doctypes.join(",");
		view.quantbit_selected_doctype = null;
		view.quantbit_counts = {};
		view.quantbit_request_id = 0;
		view.dropdown_items = view.dropdown_items || [];
		view.quantbit_original_get_notifications_list = view.get_notifications_list;
		view.quantbit_original_update_dropdown = view.update_dropdown;
		view.quantbit_original_render_notifications_dropdown = view.render_notifications_dropdown;

		view.get_notifications_list = (limit) =>
			frappe.call({
				method: "quantbit_columbia_customization.public.py.selling_notifications.get_notifications",
				args: { doctype: view.quantbit_doctype, limit: limit || view.max_length },
				type: "GET",
			});

		view.quantbit_open_doctype = (doctype) => {
			view.quantbit_selected_doctype = doctype;
			view.quantbit_doctype = doctype;
			const notifications_fetched = view.notifications_fetched;
			panel.show();
			if (notifications_fetched) view.render_notifications_dropdown();
		};

		view.update_dropdown = () => {
			view.get_notifications_list(1).then((response) => {
				if (!response.message) return;

				frappe.update_user_info(response.message.user_info);
				if (view.quantbit_selected_doctype) {
					view.render_notifications_dropdown();
				}
			}).catch((error) => {
				console.error("Could not update Selling notifications", error);
			});
		};

		view.render_notifications_dropdown = () => {
			const request_id = ++view.quantbit_request_id;
			view.container.empty().append(
				$('<div class="text-center text-muted py-3"></div>').text(__("Loading..."))
			);

			view.get_notifications_list(view.max_length).then((response) => {
				if (!view.quantbit_filters_installed || request_id !== view.quantbit_request_id) {
					return;
				}
				if (!response.message) return;

				view.dropdown_items = response.message.notification_logs;
				if (response.message.counts) {
					view.quantbit_counts = response.message.counts;
				}
				frappe.update_user_info(response.message.user_info);
				view.container.empty();

				const $header = $(
					`<div class="quantbit-notification-detail-header">
						<button type="button" class="quantbit-notification-back" title="${__("Back")}">
							${frappe.utils.icon("arrow-left")}
						</button>
						<span>${__(view.quantbit_selected_doctype)}</span>
					</div>`
				);
				$header.find(".quantbit-notification-back").on("click", (event) => {
					event.stopImmediatePropagation();
					view.quantbit_request_id++;
					view.quantbit_selected_doctype = null;
					panel.hide();
					sidebar.wrapper.find(".quantbit-selling-notification-menu").addClass("open");
				});
				view.container.append($header);

				if (view.settings && !view.settings.enabled) {
					view.container.append(
						$(`<li class="recent-item notification-item"><span class="text-muted">${__(
							"Notifications Disabled"
						)}</span></li>`)
					);
				} else if (view.dropdown_items.length) {
					view.dropdown_items.forEach((notification) => {
						view.container.append(view.get_dropdown_item_html(notification));
					});
					view.container.append(
						$(`<a class="list-footer" href="/desk/List/Notification Log">
							<div class="full-log-btn">${__("See all Activity")}</div>
						</a>`)
					);
				} else {
					view.container.append(
						$('<div class="text-muted quantbit-notification-empty"></div>').text(
							__("No new notifications")
						)
					);
				}
			}).catch((error) => {
				if (request_id !== view.quantbit_request_id) return;
				console.error("Could not load Selling notifications", error);
				view.container.empty().append(
					$('<div class="text-center text-danger py-3"></div>').text(
						__("Could not load notifications. Please try again.")
					)
				);
			});
		};
	}

	function remove_notification_filters(sidebar) {
		const view = sidebar.notifications?.tabs?.notifications;
		if (!view?.quantbit_filters_installed) return;

		view.quantbit_filters_installed = false;
		view.quantbit_request_id++;
		view.get_notifications_list = view.quantbit_original_get_notifications_list;
		view.update_dropdown = view.quantbit_original_update_dropdown;
		view.render_notifications_dropdown = view.quantbit_original_render_notifications_dropdown;
		view.container.prev(".quantbit-notification-doctype-dropdown").remove();
		sidebar.wrapper.find(".sidebar-notification .item-anchor")
			.off("click.quantbitSellingNotifications");
		sidebar.wrapper.find(".quantbit-selling-notification-menu").remove();
		view.container.empty();
		view.get_notifications_list(view.max_length).then((response) => {
			if (!response.message) return;
			view.dropdown_items = response.message.notification_logs;
			frappe.update_user_info(response.message.user_info);
			view.render_notifications_dropdown();
		});
	}

	$(document).on("sidebar_setup", () => setTimeout(position_notification_bell, 0));
	$(document).on("page-change", position_notification_bell);
	setTimeout(position_notification_bell, 0);
})();
