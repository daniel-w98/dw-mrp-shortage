# Production Shortages for Odoo 20

One list of all parts that are missing or late for your manufacturing orders: which part, how many, which order waits, when the part comes, and who to call. It only reads and never changes an order. Free and open source.

**Example** from the demo company:

| Part | Missing | Production start | Problem | Expected | Comes from |
|---|---|---|---|---|---|
| Shaft seal | 4 | Dec 28 | Overdue | Dec 21 | Purchase order |
| Pump housing | 1 | Dec 28 | Late, 8 days | Jan 5 | Purchase order |
| Impeller | 4 | Jan 1 | Blocked | Dec 31 | Manufacturing order that waits for steel |
| Pressure gauge | 2 | Jan 6 | Not ordered | | Request for quotation, not confirmed |

## Module

| Module | What it does |
|---|---|
| [Production Shortages](dnw_mrp_shortage) | The list **Shortages** under Manufacturing > Planning |

## Install

1. Download this repository, branch `20.0`, and add its folder to `addons_path`.
2. Restart Odoo. Turn on developer mode and choose **Apps > Update Apps List**.
3. Remove the **Apps** filter, search for **Production Shortages** and press **Activate**.

It also installs Manufacturing, Purchase and Inventory. Try new modules on a copy of your database first.

## Good to know

- This branch is for Odoo 20. Branches `19.0`, `18.0` and `17.0` are for Odoo 19, 18 and 17.
- Parts sent to a subcontractor are not checked. All limits are in the [module README](dnw_mrp_shortage/README.md).

## Documents

- [Requirements](docs/requirements.md)
- [User guide](docs/user-guide.md)
- [Functional tests](docs/functional-tests.md)
- [Test report](docs/test-report.md)
- [How we work](docs/TEAM.md)

## Help and contact

Found a problem or missing something? Write to [hello@danielwidjojo.dev](mailto:hello@danielwidjojo.dev). Please add your Odoo version, the edition and the steps.

Need an Odoo implementation, a custom module or training? See [danielwidjojo.dev](https://danielwidjojo.dev).

## Licence

[LGPL-3](LICENSE). Odoo is a trademark of Odoo S.A. This module is not made or endorsed by Odoo S.A.
