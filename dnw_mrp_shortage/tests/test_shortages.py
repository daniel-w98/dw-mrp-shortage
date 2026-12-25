from datetime import datetime

from freezegun import freeze_time
from lxml import etree

from odoo.tests import Form, tagged
from odoo.tools import format_date
from odoo.tools.safe_eval import safe_eval

from .common import ShortageCase


@tagged("post_install", "-at_install")
class TestShortages(ShortageCase):

    # what is missing ---------------------------------------------------------

    def test_nothing_ordered(self):
        part, production = self._simple(5, seller_ids=[(0, 0, {"partner_id": self.vendor.id})])
        self._assert_line(
            self._lines(), production_id=production, product_id=part, quantity=5, problem="none", expected_date=False,
            days_late=0, document=False, partner_id=self.vendor, needed_date=self._day(10).date(), warehouse_id=self.warehouse)

    def test_vendor_of_variant(self):
        """Each variant has its own vendor."""
        color = self.env["product.attribute"].create({"name": "Color", "value_ids": [(0, 0, {"name": "Red"}), (0, 0, {"name": "Blue"})]})
        template = self.env["product.template"].create({
            "name": "Cap", "is_storable": True,
            "attribute_line_ids": [(0, 0, {"attribute_id": color.id, "value_ids": [(6, 0, color.value_ids.ids)]})],
        })
        red, blue = template.product_variant_ids
        other = self.env["res.partner"].create({"name": "Other Vendor"})
        self.env["product.supplierinfo"].create([
            {"product_tmpl_id": template.id, "product_id": red.id, "partner_id": self.vendor.id, "sequence": 1},
            {"product_tmpl_id": template.id, "product_id": blue.id, "partner_id": other.id, "sequence": 2}])
        self._production(self._bom(self._product("Machine"), (blue, 1)))
        self._assert_line(self._lines(), product_id=blue, partner_id=other)

    def test_vendor_expired(self):
        """A vendor price that ended is not proposed. The first of the others is, in the order of the product form."""
        good, cheap = self.env["res.partner"].create([{"name": "Good"}, {"name": "Cheap"}])
        self._simple(5, seller_ids=[
            (0, 0, {"partner_id": self.vendor.id, "sequence": 1, "date_end": self._day(-1).date()}),
            (0, 0, {"partner_id": good.id, "sequence": 2, "price": 9, "min_qty": 100}),
            (0, 0, {"partner_id": cheap.id, "sequence": 3, "price": 1})])
        self._assert_line(self._lines(), partner_id=good)

    def test_part_twice(self):
        """The same part on two lines of the bill of materials is one row."""
        part = self._product()
        self._production(self._bom(self._product("Machine"), (part, 1), (part, 2)), 5)
        self._assert_line(self._lines(), quantity=15, problem="none")

    def test_location_outside_warehouse(self):
        """Components can be taken from a location that belongs to no warehouse."""
        location = self.env["stock.location"].create({"name": "Outside", "usage": "internal", "company_id": self.company.id})
        self.assertFalse(location.warehouse_id)
        part, other = self._product(), self._product("Other")
        self.env["stock.quant"]._update_available_quantity(part, location, 2)
        self.env["stock.quant"]._update_available_quantity(other, location, 50)
        self._stock(part, 100)
        self._production(self._bom(self._product("Machine"), (part, 1), (other, 1)), 5, location_src_id=location.id)
        self._assert_line(self._lines(), product_id=part, quantity=3, problem="none", warehouse_id=self.env["stock.warehouse"])

    def test_enough_stock(self):
        part = self._product()
        self._stock(part, 5)
        self._production(self._bom(self._product("Machine"), (part, 1)), 5)
        self.assertFalse(self._lines())

    def test_partly_in_stock(self):
        part = self._product()
        self._stock(part, 2)
        production = self._production(self._bom(self._product("Machine"), (part, 1)), 5)
        self._assert_line(self._lines(), production_id=production, quantity=3, problem="none")

    def test_stock_arrived_but_not_reserved(self):
        """Stock came in after the order was confirmed. Nothing is missing, it only needs a reservation."""
        part, _production = self._simple(5)
        self._stock(part, 5)
        self.assertFalse(self._lines())

    def test_request_for_quotation(self):
        """A request that is not confirmed does not bring the part, but its name is shown."""
        part, _production = self._simple(5)
        order = self._purchase(part, confirm=False)
        line = self._lines()
        self._assert_line(line, problem="none", quantity=5)
        self.assertIn(order.name, line.note)

    def test_order_states(self):
        """Only confirmed orders wait for parts."""
        bom = self._bom(self._product("Machine"), (self._product(), 1))
        self._production(bom, confirm=False)
        self._production(bom).action_cancel()
        self.assertFalse(self._lines())
        production = self._production(bom)
        self.assertEqual(self._lines().production_id, production)

    def test_part_without_stock_tracking(self):
        self._production(self._bom(self._product("Machine"), (self._product(is_storable=False), 1)))
        self.assertFalse(self._lines())

    def test_production_done(self):
        _part, production = self._simple(1)
        production.qty_producing = 1
        production._set_qty_producing()
        production.with_context(skip_consumption=True).button_mark_done()
        self.assertEqual(production.state, "done")
        self.assertFalse(self._lines())

    def test_unit_of_part(self):
        """The bill of materials is in dozens, the part is in units."""
        part = self._product()
        self._stock(part, 6)
        self._production(self._bom(self._product("Machine"), (part, 2, self.env.ref("uom.product_uom_dozen"))), 1)
        self._assert_line(self._lines(), quantity=18, uom_id=self.unit)

    def test_kit(self):
        """A kit in the bill of materials shows its parts."""
        part, kit = self._product("Screw"), self._product("Kit", is_storable=False)
        self._bom(kit, (part, 4), type="phantom")
        self._production(self._bom(self._product("Machine"), (kit, 1)), 2)
        self._assert_line(self._lines(), product_id=part, quantity=8, problem="none")

    # when it comes -----------------------------------------------------------

    def test_in_time(self):
        part, production = self._simple(5, start=10)
        order = self._purchase(part, arrival=4)
        self._assert_line(
            self._lines(), problem="in_time", quantity=5, expected_date=self._day(4).date(), days_late=0,
            document=order.name, res_model="purchase.order", res_id=order.id, partner_id=self.vendor, date_differs=False)
        self.assertEqual(production.components_availability_state, "expected")

    def test_late(self):
        part, production = self._simple(5, start=10)
        self._purchase(part, arrival=14)
        self._assert_line(self._lines(), problem="late", expected_date=self._day(14).date(), days_late=4)
        self.assertEqual(production.components_availability_state, "late")

    def test_vendor_changes_date(self):
        """The buyer enters a later date. Odoo moves the receipt too."""
        part, production = self._simple(5, start=10)
        order = self._purchase(part, arrival=4)
        order.order_line.date_planned = self._day(20)
        line = self._lines()
        self.assertEqual(production.components_availability_state, "late")
        self._assert_line(line, problem="late", expected_date=self._day(20).date(), days_late=10, date_differs=False)

    def test_old_receipt_date(self):
        """A receipt from before the upgrade to Odoo 20 can still have the old date."""
        part, production = self._simple(5, start=10)
        order = self._purchase(part, arrival=20)
        order.picking_ids.move_ids.with_context(date_planned_set_ids=set(order.order_line.ids)).date = self._day(4)
        self.assertEqual(order.order_line.date_planned.date(), self._day(20).date())
        line = self._lines()
        self.assertEqual(production.components_availability_state, "expected", "Odoo does not see the delay")
        self._assert_line(line, problem="late", expected_date=self._day(20).date(), days_late=10, date_differs=True)
        self.assertIn(format_date(self.env, self._day(4).date()), line.note)

    def test_receipt_moved(self):
        """The later date of the two counts. A receipt that was moved needs no note."""
        part, _production = self._simple(5, start=10)
        self._purchase(part, arrival=4).picking_ids.move_ids.date = self._day(15)
        self._assert_line(self._lines(), problem="late", expected_date=self._day(15).date(), date_differs=False)

    def test_vendor_is_earlier(self):
        part, _production = self._simple(5, start=10)
        self._purchase(part, arrival=14).order_line.date_planned = self._day(3)
        self._assert_line(self._lines(), problem="in_time", expected_date=self._day(3).date(), date_differs=False)

    def test_overdue(self):
        part, production = self._simple(5, start=10)
        order = self._purchase(part, arrival=2)
        order.order_line.date_planned = order.picking_ids.move_ids.date = self._day(-3)
        self._assert_line(self._lines(), problem="overdue", expected_date=self._day(-3).date(), days_late=3)
        self.assertEqual(production.components_availability_state, "expected", "Odoo does not see the delay")

    def test_later_on_the_same_day(self):
        """The purchase order says evening, production starts at noon. Late, and the note is not needed."""
        part, _production = self._simple(5, start=10)
        self._purchase(part, arrival=9).order_line.date_planned = self._day(10).replace(hour=18)
        self._assert_line(self._lines(), problem="late", days_late=0)

    def test_expected_today(self):
        """Today is not overdue."""
        part, _production = self._simple(5, start=10)
        self._purchase(part, arrival=0)
        self._assert_line(self._lines(), problem="in_time")

    def test_partly_received(self):
        part, _production = self._simple(5, start=10)
        order = self._purchase(part, 5, arrival=4)
        order.picking_ids.move_ids.write({"quantity": 2, "picked": True})
        order.picking_ids.with_context(skip_backorder=True)._action_done()
        order.order_line.date_planned = self._day(20)
        self._assert_line(self._lines(), problem="late", quantity=3, document=order.name)

    def test_two_sources(self):
        """One part of the need is ordered, the rest is not."""
        part, _production = self._simple(5, start=10)
        self._purchase(part, 2, arrival=4)
        lines = self._lines().sorted("quantity")
        self.assertEqual(lines.mapped("quantity"), [2, 3])
        self.assertEqual(lines.mapped("problem"), ["in_time", "none"])

    def test_two_orders_share(self):
        """The order that starts first gets the parts that come."""
        part = self._product()
        bom = self._bom(self._product("Machine"), (part, 1))
        later, first = self._production(bom, 5, start=20), self._production(bom, 5, start=10)
        self._purchase(part, 5, arrival=4)
        self._assert_line(self._lines(first), problem="in_time")
        self._assert_line(self._lines(later), problem="none", quantity=5)

    # where it comes from -----------------------------------------------------

    def test_part_is_made_here(self):
        """The part has its own manufacturing order, which also waits for something."""
        raw, part = self._product("Raw"), self._product("Sub-assembly")
        child = self._production(self._bom(part, (raw, 1)), 5, start=12)
        production = self._production(self._bom(self._product("Machine"), (part, 1)), 5, start=10)
        lines = self._lines()
        self._assert_line(
            lines.filtered(lambda line: line.production_id == production), problem="late", document=child.name,
            res_model="mrp.production", res_id=child.id, partner_id=self.env["res.partner"])
        self._assert_line(lines.filtered(lambda line: line.production_id == child), product_id=raw, problem="none")

    def test_blocked(self):
        """A missing part at the lowest level blocks all orders above it, and no other order."""
        raw, low, middle, other = (self._product(name) for name in ("Raw", "Low", "Middle", "Other"))
        lowest = self._production(self._bom(low, (raw, 1)), 1, start=2)
        between = self._production(self._bom(middle, (low, 1)), 1, start=10)
        top = self._production(self._bom(self._product("Machine"), (middle, 1), (other, 1)), 1, start=20)
        self._purchase(other, 1, arrival=4)
        self._assert_line(self._lines(lowest), problem="none")
        self._assert_line(self._lines(between), problem="blocked", document=lowest.name, days_late=0)
        lines = self._lines(top)
        self._assert_line(lines.filtered(lambda line: line.product_id == middle), problem="blocked", document=between.name)
        self._assert_line(lines.filtered(lambda line: line.product_id == other), problem="in_time", note=False)
        self._stock(raw, 1)
        self.assertEqual(set(self._lines().mapped("problem")), {"in_time"})

    def test_make_to_order(self):
        """Odoo creates the child order and the purchase itself."""
        route = self.env.ref("stock.route_warehouse0_mto")
        route.active = True
        (route | self.warehouse.manufacture_pull_id.route_id | self.warehouse.buy_pull_id.route_id).product_selectable = True
        routes = [(6, 0, (route | self.warehouse.manufacture_pull_id.route_id).ids)]
        buy = [(6, 0, (route | self.warehouse.buy_pull_id.route_id).ids)]
        raw = self._product("Raw", route_ids=buy, seller_ids=[(0, 0, {"partner_id": self.vendor.id, "delay": 3})])
        part = self._product("Sub-assembly", route_ids=routes)
        self._bom(part, (raw, 1))
        production = self._production(self._bom(self._product("Machine"), (part, 1)), 5, start=30)
        child = self.env["mrp.production"].search([("product_id", "=", part.id)])
        self._assert_line(self._lines(production), res_model="mrp.production", res_id=child.id)
        order = self.env["purchase.order.line"].search([("product_id", "=", raw.id)]).order_id
        self.assertIn(order.name, self._lines(child).note)
        order.button_confirm()
        order.order_line.date_planned = self._day(60)
        self._assert_line(self._lines(child), problem="late", document=order.name, date_differs=False)

    def test_steps(self):
        """Receipt in three steps, production in three steps."""
        self.warehouse.write({"reception_steps": "three_steps", "manufacture_steps": "pbm_sam"})
        part, _production = self._simple(5, start=10)
        order = self._purchase(part, 3, arrival=4)
        order.order_line.date_planned = self._day(20)
        lines = self._lines().sorted("quantity")
        self.assertEqual(lines.mapped("quantity"), [2, 3])
        self.assertEqual(lines.mapped("problem"), ["none", "late"])
        self.assertEqual(lines[1].document, order.name)

    def test_part_waits_in_input(self):
        """The part is in the warehouse, but not put away yet. Nothing is missing."""
        self.warehouse.reception_steps = "two_steps"
        part, _production = self._simple(5, start=10)
        receipt = self._purchase(part, 5, arrival=4).picking_ids[:1]
        receipt.move_ids.write({"quantity": 5, "picked": True})
        receipt._action_done()
        self.assertFalse(self._lines())

    def test_warehouses(self):
        """Stock of another warehouse does not help, Odoo does not take it from there."""
        other = self.env["stock.warehouse"].create({"name": "Second", "code": "SEC", "company_id": self.company.id})
        part = self._product()
        self._stock(part, 100, other)
        bom = self._bom(self._product("Machine"), (part, 1))
        here = self._production(bom, 5)
        there = self._production(bom, 5, picking_type_id=other.manu_type_id.id)
        self._assert_line(self._lines(), production_id=here, warehouse_id=self.warehouse, quantity=5)
        self.assertFalse(self._lines(there))

    def test_subcontractor(self):
        """Known limit: Odoo has no forecast at the subcontractor."""
        if "subcontractor_ids" not in self.env["mrp.bom"]._fields:
            self.skipTest("mrp_subcontracting is not installed")
        part, product = self._product(), self._product("Machine")
        self._bom(product, (part, 1), type="subcontract", subcontractor_ids=[(6, 0, self.vendor.ids)])
        self._purchase(product, 3)
        self.assertTrue(self.env["mrp.production"].search([("product_id", "=", product.id)]))
        self.assertFalse(self._lines())

    @freeze_time("2026-03-10 20:00:00")
    def test_time_zone(self):
        """Days are shown and compared in the time zone of the user."""
        part = self._product()
        self._production(self._bom(self._product("Machine"), (part, 1)), 5, date_start=datetime(2026, 3, 20, 20))
        order = self._purchase(part)
        order.order_line.date_planned = order.picking_ids.move_ids.date = datetime(2026, 3, 10, 10)
        self._assert_line(self._lines(), problem="in_time", needed_date=datetime(2026, 3, 20).date())
        self.env = self.env(context=dict(self.env.context, tz="Asia/Jakarta"))
        self._assert_line(self._lines(), problem="overdue", needed_date=datetime(2026, 3, 21).date(),
                          expected_date=datetime(2026, 3, 10).date())

    # screen ------------------------------------------------------------------

    def test_only_reads(self):
        """The report changes no order, no stock and no date."""
        part, production = self._simple(5, start=10)
        order = self._purchase(part, arrival=4)
        order.order_line.date_planned = self._day(20)
        moves = production.move_raw_ids | order.picking_ids.move_ids
        before = moves.read(["date", "date_deadline", "state", "quantity"]), production.date_start, order.date_planned
        self._lines()
        self.assertEqual(
            (moves.read(["date", "date_deadline", "state", "quantity"]), production.date_start, order.date_planned), before)

    def test_buttons(self):
        part, production = self._simple(5)
        order = self._purchase(part)
        line = self._lines()
        action = line.action_open_production()
        self.assertEqual((action["res_model"], action["res_id"]), ("mrp.production", production.id))
        action = line.action_open_document()
        self.assertEqual((action["res_model"], action["res_id"]), ("purchase.order", order.id))
        action = line.action_open_forecast()
        self.assertEqual(
            action["context"], {"active_id": part.id, "active_model": "product.product", "warehouse_id": self.warehouse.id})

    def test_filters(self):
        """The filters of the screen, used the way Odoo joins them."""
        view = self.env["dnw.mrp.shortage"].get_view(self.env.ref("dnw_mrp_shortage.view_mrp_shortage_search").id, "search")
        domains = {node.get("name"): safe_eval(node.get("domain"), {"uid": self.env.uid})
                   for node in etree.fromstring(view["arch"]).iter("filter") if node.get("domain")}
        part, soon = self._simple(5, start=3)
        self._purchase(part, arrival=1)
        _part, later = self._simple(5, start=20)
        lines = self._lines()
        self.assertEqual(lines.filtered_domain(domains["problems"]).production_id, later)
        self.assertEqual(lines.filtered_domain(domains["in_time"]).production_id, soon)
        self.assertEqual(lines.search(domains["next_days"]).production_id, soon)
        for name in ("none", "overdue", "late", "blocked", "date_differs", "my_orders"):
            lines.search(domains[name])

    def test_list_stays(self):
        """Odoo cleans temporary records. An empty list would look as if nothing is missing."""
        self._simple(5)
        lines = self._lines()
        self.env.cr.execute("UPDATE dnw_mrp_shortage SET create_date = create_date - interval '9 days', write_date = write_date - interval '9 days'")
        self.env["dnw.mrp.shortage"]._transient_vacuum()
        self.assertTrue(lines.exists())

    def test_solved_after_refresh(self):
        """The planner moves the order in the form, then refreshes the list."""
        part, production = self._simple(5, start=10)
        self._purchase(part, arrival=14)
        self._assert_line(self._lines(), problem="late")
        with Form(production) as form:
            form.date_start = self._day(16)
        self._assert_line(self._lines(), problem="in_time")
