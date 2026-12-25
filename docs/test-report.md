# Production Shortages: test report for Odoo 17

Date: 25 December 2026. Odoo 17.0, Community and Enterprise. Module version 17.0.1.0.0.

**Result: no serious problem is open.** No production planner outside our team has reviewed the list yet.

## Automatic tests

There are 43 tests. They cover stock, purchase orders, vendor dates, sub-assemblies over several levels, kits, units, warehouses, receipts and production in several steps, time zones, companies, access and the filters. One test makes random orders and compares the missing quantities with a separate calculation.

| Database | Failed | Skipped |
|---|---|---|
| Community with the related apps | 0 | 0 |
| Enterprise with the related apps | 0 | 0 |
| Only this module and what it needs | 0 | 1 |

The skipped test needs the subcontracting app.

## Compared with the Odoo 19 version

The module was made and tested on Odoo 19 first. A tester then compared every changed line with the source of Odoo 17 and ran the earlier test cases again on Community: stock, receipts, orders, vendors, lots, units, sub-assemblies over three levels, companies, time zones and access. They passed on Odoo 17.

The two delays that Odoo does not show were checked again on Odoo 17. A later date on the purchase order leaves the receipt and the component status on the old date. An overdue receipt still says **Exp** with the old date.

The module updates without warnings and uninstalls cleanly.

## Screens

Tested in the browser with scripts on the demo company, pictures checked.

| Case | Community | Enterprise |
|---|---|---|
| The list: 13 problems, same rows | Pass | Pass |
| **Refresh** | Pass | Pass |
| The buttons open the purchase order and the forecast of the right part | Pass | Pass |
| A reload of the page calculates again | Pass | Pass |
| Filters **In Time**, **Blocked** and **Starts Within 7 Days**, group by vendor | Pass | Pass |
| User with only Manufacturing rights: sees the list, opens the receipt | Pass | Pass |
| Switch to another company: the list is calculated for that company | Pass | Not tested |

## Speed

| Open manufacturing orders, 10 parts each | Refresh |
|---|---|
| 100 | 0.2 seconds |
| 500 | 0.7 to 0.8 seconds |

## Found and fixed in this version

- The forecast button opened the main warehouse, also for a part that is missing in another warehouse.

## Points found, not changed

- When rows are grouped, **Missing** adds up different parts. The total only makes sense when you group by **Part**.
- If stock is in the warehouse but not in the location where production takes its parts, the list says **Not ordered**.
- A part that comes from another warehouse shows the transfer. The list does not check if the other warehouse has stock.

## Not tested

- A real company database with years of history.
- The export button on the screen. The export itself was tested by script.
- Two refreshes by the same user at the same moment.
