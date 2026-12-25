# Production Shortages: test report for Odoo 19

Date: 25 December 2026. Odoo 19.0, Community and Enterprise. Module version 19.0.1.0.0.

**Result: no serious problem is open.** No production planner outside our team has reviewed the list yet.

## Automatic tests

There are 43 tests. They cover stock, purchase orders, vendor dates, sub-assemblies over several levels, kits, units, warehouses, receipts and production in several steps, time zones, companies, access and the filters. One test makes random orders and compares the missing quantities with a separate calculation.

| Database | Failed | Skipped |
|---|---|---|
| Community with the related apps | 0 | 0 |
| Enterprise with the related apps | 0 | 0 |
| Only this module and what it needs | 0 | 1 |

The skipped test needs the subcontracting app.

## A week in a small factory

A tester worked out by hand which rows a planner should see for 12 manufacturing orders, before running the module. All 24 rows agreed, on Community and Enterprise. The tester then found that a part made in house looked in time while its own order was waiting. The problem **Blocked** was added for this.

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

## Not tested

- A real company database with years of history.
- The export button on the screen. The export itself was tested by script.
- Two refreshes by the same user at the same moment.
