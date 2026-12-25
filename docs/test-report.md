# Production Shortages: test report for Odoo 20

Date: 25 December 2026. Odoo 20.0, Community and Enterprise. Module version 20.0.1.0.0.

**Result: no serious problem is open.** No production planner outside our team has reviewed the list yet.

## Automatic tests

There are 46 tests. They cover stock, purchase orders, vendor dates, receipts with an old date, sub-assemblies over several levels, kits, units, warehouses, receipts and production in several steps, time zones, companies, access and the filters. One test makes random orders and compares the missing quantities with a separate calculation.

Every run used a new database, installed the module and ran its tests.

| Database | Failed |
|---|---|
| Community, only this module and what it needs | 0 |
| Community with many apps | 0 |
| Enterprise with many apps | 0 |

## A week in a small factory

Measured on Odoo 19, not repeated on Odoo 20. A tester worked out by hand which rows a planner should see for 12 manufacturing orders, before running the module. All 24 rows agreed, on Community and Enterprise. The tester then found that a part made in house looked in time while its own order was waiting. The problem **Blocked** was added for this.

## Screens

Clicked through in a browser on the Odoo 20 demo company, without errors.

| Case | Community | Enterprise |
|---|---|---|
| The list: 13 rows | Pass | Pass |
| Group by vendor | Pass | Pass |
| The button opens the purchase order | Pass | Pass |

## Speed

Measured on Odoo 19. Speed was not measured on Odoo 20.

| Open manufacturing orders, 10 parts each | Refresh |
|---|---|
| 100 | 0.1 seconds |
| 500 | 0.6 seconds |

## Found and fixed before release

- The forecast button could open another part.
- A vendor of another product variant, or an expired vendor price, was shown.
- The same part on two lines of a bill of materials gave two rows.
- Parts taken from a location outside all warehouses were not checked.
- A page reload or a company switch showed old rows.
- A user without Purchase rights got an error when opening the purchase order. The receipt opens instead.

## Points found, not changed

- When rows are grouped, **Missing** adds up different parts. The total only makes sense when you group by **Part**.
- If stock is in the warehouse but not in the location where production takes its parts, the list says **Not ordered**.
- A part that comes from another warehouse shows the transfer. The list does not check if the other warehouse has stock.

## Install, update and uninstall

On Community: installed alone, updated, uninstalled and installed again without errors. A comparison of tables, fields, views, menus and scheduled actions before and after showed no leftovers.

## Not tested

- A real company database with years of history.
- The export button on the screen. The export itself was tested by script.
- Two refreshes by the same user at the same moment.
- Upgrade of an Odoo 19 database with data to Odoo 20.
- Speed on Odoo 20.
