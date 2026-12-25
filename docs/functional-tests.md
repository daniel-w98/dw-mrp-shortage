# Production Shortages: functional tests

These tests show that the module does its job. Use a test database, never your real one.

## Before you start

1. Use an empty test company with one warehouse, one step receipt and one step manufacturing.
2. Install **Production Shortages**.
3. "You" means a user with Manufacturing **Administrator** rights who may also use Purchase and Inventory.
4. Create the vendor "Test Vendor".
5. **For each test, make new products.** The part is **Goods** with **Track Inventory** (if lots are turned on: **Tracking** By Quantity) and Test Vendor on the Purchase tab. The finished product has a bill of materials with one line: 1 part, unless the test says otherwise.
6. **Production order:** create a manufacturing order of 5, set **Scheduled Date** to today plus 10 days and confirm it.
7. **Buy:** create a purchase order to Test Vendor, set **Expected Arrival**, confirm it.

**How to check:** open **Manufacturing > Planning > Shortages**. Press **Refresh** after every change. Find the lines of your manufacturing order. "No line" means there is no line for that order.

"Today plus 5" means the date five days after today.

## Tests

### FT-SHT-01 Not ordered
Requirements: R1, R2, R3
- Steps: make the production order. Check.
- Expected: one line. Missing 5, Problem Not ordered, Expected empty, Vendor Test Vendor.

### FT-SHT-02 Enough stock (negative)
Requirements: R1
- Steps: count 5 of the part into stock. Make the production order. Check.
- Expected: no line.

### FT-SHT-03 Request for quotation
Requirements: R7
- Steps: make the production order. Create a purchase order of 5 with arrival today plus 5 and **do not** confirm it. Check. Confirm it. Check.
- Expected: first Not ordered, Note "Not confirmed yet:" with the number of the request. After confirming, no line with the default filter.

### FT-SHT-04 Parts in time are hidden
Requirements: R3
- Steps: continue from FT-SHT-03 after confirming. Check with the default filter **Problems**. Then add the filter **In Time**.
- Expected: first no line. Then one line: Missing 5, Problem In time, Expected today plus 5, Days Late empty.

### FT-SHT-05 Late
Requirements: R3, R4, R6
- Steps: make the production order. Buy 5 with arrival today plus 14. Check.
- Expected: Problem Late, Expected today plus 14, Days Late 4, Comes From is the purchase order. The button next to it opens the purchase order.

### FT-SHT-06 The vendor gives a later date
Requirements: R4
- Steps: make the production order. Buy 5 with arrival today plus 5. Then change **Expected Arrival** on the confirmed order line to today plus 15. Check. Open the receipt and look at its **Scheduled Date**.
- Expected: Late, Expected today plus 15, Days Late 5, no Note. The receipt has moved to today plus 15, and the manufacturing order shows late too.

### FT-SHT-07 Overdue
Requirements: R3
- Steps: make the production order. Buy 5 with **Expected Arrival** three days ago and confirm. Do not receive. Check.
- Expected: Problem Overdue, Expected three days ago, Days Late 3. The manufacturing order itself does not say late.

### FT-SHT-08 Partial receipt
Requirements: R1, R2
- Steps: make a production order of 10. Buy 10 with arrival today plus 5. On the receipt, receive 4 and create a backorder. Add the filter **In Time** and check.
- Expected: one line, Missing 6, In time, Expected today plus 5. The manufacturing order has 4 reserved.

### FT-SHT-09 Only a part of the need is ordered
Requirements: R2, R3, R6
- Steps: make the production order. Buy 2 with arrival today plus 5. Add the filter **In Time** and check.
- Expected: two lines for the same part: 2 In time from the purchase order, and 3 Not ordered.

### FT-SHT-10 Sub-assembly made in house
Requirements: R3, R5
- Setup: finished product uses 1 sub-assembly. The sub-assembly has its own bill of materials with 1 raw part, and **Manufacturing Lead Time** 2 days (tab **Miscellaneous** of the bill of materials). The raw part has Test Vendor.
- Steps: make the production order of the finished product. Make a production order of 5 sub-assemblies with Scheduled Date today plus 3 and confirm it. Buy 5 raw parts with arrival today plus 20. Check. Then change **Expected Arrival** of the raw parts to today plus 1 on the purchase order. Check.
- Expected: first two lines. The raw part of the sub-assembly order: Late, Expected today plus 20, Days Late 17. The sub-assembly of the finished product: Blocked, Expected today plus 5, Comes From the sub-assembly order, Note "waits for parts". Then no line with the default filter.

### FT-SHT-11 A later order holds the stock
Requirements: R1, Rules
- Steps: confirm a production order of 5 with Scheduled Date today plus 20. Count 5 of the part into stock. On that order choose **Reserve** in the gear menu. Then make a second order of 5 with Scheduled Date today plus 5. Check.
- Expected: the order of today plus 5 shows 5 Not ordered, although 5 are in the warehouse. The later order has no line. To solve it, unreserve the later order.

### FT-SHT-12 Draft and cancelled orders (negative)
Requirements: R1
- Steps: create a production order and keep it in draft. Create a second one, confirm it and cancel it. Check.
- Expected: no line for either.

### FT-SHT-13 Part without stock tracking (negative)
Requirements: R1
- Setup: the part is Goods **without** Track Inventory.
- Steps: make the production order. Check.
- Expected: no line.

### FT-SHT-14 Solved after moving the order
Requirements: R8, R9
- Steps: make the production order. Buy 5 with arrival today plus 14. Check. Change the Scheduled Date of the manufacturing order to today plus 16. Press **Refresh**.
- Expected: first Late by 4 days. Then no line with the default filter. The purchase order did not change.

### FT-SHT-15 Who sees the menu (negative)
Requirements: R10
- Steps: log in as a user with Inventory rights and no Manufacturing rights.
- Expected: there is no **Shortages** menu.
