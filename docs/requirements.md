# Requirements: Production Shortages

Module `dnw_mrp_shortage`, Odoo 20, Community and Enterprise.

## The problem

A planner has many open manufacturing orders. The question every morning is: **which parts are missing or late, for which order, and who must be called?**

Standard Odoo shows part of the answer:

| Standard Odoo | What is missing for the planner |
|---|---|
| Component Status on the manufacturing order | One status per order. You open each order to find the part. |
| Forecast of a product | One product at a time. |
| Overview of a manufacturing order | One order at a time. |
| Replenishment | Suggests what to buy. It does not say which order waits, or that an ordered part comes too late. |

Odoo also does not see this delay: the receipt should have come last week, and the manufacturing order still says "expected". An automatic test shows this on Odoo 20.

A later date on the purchase order is no longer a problem: Odoo 20 moves the receipt too. Receipts from before an upgrade to Odoo 20 can still have the old date, so the list checks both.

## What the module does

One list under **Manufacturing > Planning > Shortages**. One row for each part and the order that brings it.

| Nr | Requirement |
|---|---|
| R1 | Show parts of confirmed and running manufacturing orders that are not in stock. |
| R2 | Show the missing quantity in the unit of the part. |
| R3 | Show the problem: Not ordered, Overdue, Late, Blocked. Parts that come in time are hidden, a filter shows them. |
| R4 | Expected date is the later of the receipt and the purchase order line. If the two differ, say so. |
| R5 | A part made in house takes the date of its own manufacturing order. |
| R6 | Show the order that brings the part, the vendor and the buyer. One click opens the order. |
| R7 | If nothing is ordered, name the open requests for quotation. |
| R8 | Filter, group and export with the normal Odoo tools. |
| R9 | Never change an order, a date or stock. |
| R10 | Show only manufacturing orders the user may see, of the companies that are switched on. |
| R11 | A planner without purchase rights can use the whole list. |

## Rules

- **Which order gets the part:** the same as Odoo's own forecast. Reserved parts belong to the order that reserved them. After that, orders go by their reservation date, priority and start.
- **Not ordered:** no stock and no confirmed order brings the part. A request for quotation is not an order.
- **Overdue:** the expected day is before today.
- **Late:** the expected time is after the planned start of the manufacturing order.
- **Blocked:** the part is made in house in time, but its own manufacturing order has a problem in the list. This goes up all levels.
- **In time:** all others.
- **Days late:** for Overdue the days since the expected day, for Late the days between the planned start and the expected day.

## Not in this version

- Parts at a subcontractor. Odoo has no forecast there.
- Customer orders that wait for the product.
- Changing dates from the list, and emails.
