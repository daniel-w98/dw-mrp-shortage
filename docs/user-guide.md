# Production Shortages: user guide

For Odoo 20, Community and Enterprise. Free, LGPL-3.

## What it does

A planner wants to know every morning which parts are missing or late, for which manufacturing order, and who to call. This module answers that in one list. It never changes an order, a date or stock.

The list is under **Manufacturing > Planning > Shortages**. You need the Manufacturing right **User** or **Administrator**. You do not need Purchase rights.

## The morning routine

The example is the demo company Blue Harbor Supply on 25 December. It makes water pumps, impellers and pump stations.

### 1. Open the list

![The list of missing and late parts](../dnw_mrp_shortage/static/description/01_list_ee.png)

Each row is one part for one manufacturing order. The orders that start first are at the top.

| Row | What it tells you |
|---|---|
| Shaft seal, 4 missing, Overdue | P00001 should have arrived on 21 December. The first pump order waits for it |
| Pump housing, 1 missing, Late, 8 days | P00002 arrives on 5 January, after the pump order starts |
| Steel coil, 6 missing, Late, 3 days | It comes on 3 January, the impellers start on 31 December |
| Impeller, 4 missing, Blocked | The impellers are made in house, and their own order waits for the steel coil |
| Pressure gauge, 2 missing, Not ordered | There is only a request for quotation, P00005. Nobody confirmed it |

### 2. Call the vendors

Group by **Vendor**. All parts of one vendor are together, so one call is enough.

![The same list, grouped by vendor](../dnw_mrp_shortage/static/description/02_vendor_ee.png)

The button next to **Comes From** opens the purchase order. Enter the new date there. Without Purchase rights it opens the receipt.

### 3. Order what is missing

Choose the filter **Not Ordered**. If a request for quotation is open, the note names it. **Vendor** shows the first vendor of the part. The chart button at the end of the row opens Odoo's own forecast, where you can order.

### 4. Decide about production

Choose the filter **Starts Within 7 Days** and group by **Manufacturing Order**. These orders cannot start as planned. Click a row to open the order and move it, or start another order first.

Press **Refresh** after your changes.

## The problems

| Problem | Meaning | What to do |
|---|---|---|
| Not ordered | No stock and no confirmed order brings the part | Order it, or confirm the request for quotation |
| Overdue | The part should already be here | Call the vendor, or finish the manufacturing order that makes it |
| Late | The part comes after the planned start of production | Ask for an earlier date, or move production |
| Blocked | The part is made in house, and that order has a problem itself | Look at the order in **Comes From** first |
| In time | The part is on the way and comes before production starts | Nothing. Hidden until you choose the filter **In Time** |

## Questions and answers

**Why does an order that starts first miss a part that is in stock?**
The stock is reserved for another order. Odoo gives the part to the order that reserved it. Unreserve the other order, then press **Refresh**.

**The manufacturing order says expected, but the list says overdue. Who is right?**
The list. The receipt should already be here.

**What does the note "Receipt still says" mean?**
The date on the purchase order is later than the date on the receipt. Odoo 20 moves the receipt when you change the order, so you see this mostly on receipts from before an upgrade. The list takes the later date.

**Does it plan again for me?**
No. It only reads. You decide what to do.

**Why do I not see parts for my subcontractor?**
Odoo has no forecast at a subcontractor, so these parts are not checked.

**Does the list update itself?**
No. It is calculated when you open the menu and when you press **Refresh**.

**Can I export it?**
Yes. Select the rows and use Odoo's normal export.

## Contact

Free help by email with a problem in the module: hello@danielwidjojo.dev. Website: https://danielwidjojo.dev
