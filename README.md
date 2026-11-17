### Quantbit Columbia Customization

Customizations for Columbia ERPNext

### Stock reorder alerts

Items with a positive warehouse reorder level are checked every 15 minutes against actual stock (`Bin.actual_qty`) in the configured warehouse or warehouse group. An email is sent to `nandrekarshravani@gmail.com` when stock is below the reorder level or below zero, including items without a configured reorder row. Each condition is emailed once until stock recovers above its threshold. To resend for currently low items, run `bench --site <site> execute quantbit_columbia_customization.public.py.item_approval_reminder.send_stock_reorder_alert --kwargs '{"force": True}'`.

### Installation

You can install this app using the [bench](https://github.com/frappe/bench) CLI:

```bash
cd $PATH_TO_YOUR_BENCH
bench get-app $URL_OF_THIS_REPO --branch version-16
bench install-app quantbit_columbia_customization
```

### Contributing

This app uses `pre-commit` for code formatting and linting. Please [install pre-commit](https://pre-commit.com/#installation) and enable it for this repository:

```bash
cd apps/quantbit_columbia_customization
pre-commit install
```

Pre-commit is configured to use the following tools for checking and formatting your code:

- ruff
- eslint
- prettier
- pyupgrade
### CI

This app can use GitHub Actions for CI. The following workflows are configured:

- CI: Installs this app and runs unit tests on every push to `develop` branch.
- Linters: Runs [Frappe Semgrep Rules](https://github.com/frappe/semgrep-rules) and [pip-audit](https://pypi.org/project/pip-audit/) on every pull request.


### License

mit
