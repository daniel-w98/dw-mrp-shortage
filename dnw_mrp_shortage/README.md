# Production Shortages

One list of all parts that are missing or late for your manufacturing orders. Odoo 20, Community and Enterprise.

It only reads. It never changes an order, a date or stock.

## What it does

- A list **Shortages** under **Manufacturing > Planning**. One row for each part and the order that brings it.
- Shows the missing quantity, the manufacturing order, its start, the problem, the expected date, the order that brings the part, the vendor and the buyer.
- Sees a delay that the component status of Odoo 20 does not show: a receipt that should already be here.
- Takes the later of the receipt date and the purchase order date. Odoo 20 moves the receipt when the date on the order changes, so they differ mostly on receipts from before an upgrade.
- Follows parts that are made in house. If their own order has a problem, the order above it is shown as blocked.

## Set up

Install **Production Shortages**. There is nothing to configure. Users need the Manufacturing right **User** or **Administrator**. They need no Purchase right.

## How to read the list

The list is calculated when you open the menu. Press **Refresh** to calculate it again.

| Problem | Meaning |
|---|---|
| Not ordered | No stock and no confirmed order brings this part. If a request for quotation is open, the note names it |
| Overdue | The part should already be here |
| Late | The part comes after the planned start of production |
| Blocked | The part is made in house, and its own manufacturing order has a problem in this list |
| In time | The part is not here yet, but comes before production starts. Hidden until you choose the filter **In Time** |

| Column | Meaning |
|---|---|
| Missing | Quantity that is not in stock for this order, in the unit of the part |
| Production Start | Planned start of the manufacturing order. Red if it is in the past |
| Expected | The later date of the receipt and the purchase order, or the end of the manufacturing order that makes the part |
| Days Late | Overdue: days since the expected date. Late: days between the start of production and the expected date |
| Comes From | The purchase order, manufacturing order or transfer that brings the part |
| Vendor | Vendor of the purchase order. If nothing is ordered, the first vendor of the part |

Click a row to open the manufacturing order. The buttons open the order that brings the part, and Odoo's forecast of the part. Users without Purchase rights get the receipt instead of the purchase order, because Odoo does not let them open the order.

## Limits

- Parts sent to a subcontractor are not checked. Odoo has no forecast there.
- Odoo decides which order gets which part. Stock that is reserved for one order is not counted for another, also if the other starts earlier.
- Stock in another warehouse is not counted.
- Blocked does not calculate a new date.
- The list does not refresh itself while it is open.
- Speed was not measured on Odoo 20. Measured on Odoo 19, with 500 open manufacturing orders of 10 parts each: about half a second.

## Technical notes

- One temporary model, `dnw.mrp.shortage`. Each user has one own list, a refresh replaces it.
- The pairing of parts and orders comes from Odoo: `stock.forecasted_product_product._get_report_lines`. No core method is changed.
- The calculation reads stock and purchase documents with system rights. It starts from the manufacturing orders the user may see, of the companies that are switched on.

## Tests

```
odoo-bin -d TEST_DATABASE -i dnw_mrp_shortage --test-tags /dnw_mrp_shortage --stop-after-init
```

The test for subcontracting is skipped when that module is not installed.

## Support and licence

hello@danielwidjojo.dev

LGPL-3. Author: Daniel Widjojo.
