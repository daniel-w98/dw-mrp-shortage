from odoo import Command
from odoo.exceptions import AccessError
from odoo.tests import new_test_user, tagged

from .common import ShortageCase


@tagged("post_install", "-at_install")
class TestAccess(ShortageCase):

    def _user(self, login, groups, companies=None):
        companies = companies or self.company
        return new_test_user(self.env, login, groups, company_id=companies[0].id, company_ids=[Command.set(companies.ids)])

    def _lines_of(self, user, companies=None):
        shortages = self.env["dnw.mrp.shortage"].with_user(user).with_context(
            allowed_company_ids=(companies or user.company_id).ids)
        shortages.action_open_shortages()
        return shortages.search([])

    def test_production_user(self):
        """A planner without purchase rights sees the vendor, the order and the dates."""
        part, _production = self._simple(5)
        order = self._purchase(part, arrival=14)
        planner = self._user("planner", "mrp.group_mrp_user")
        line = self._lines_of(planner)
        self._assert_line(line, problem="late", document=order.name)
        self.assertEqual(line.partner_id.id, self.vendor.id)
        line.read()
        for method in ("action_open_production", "action_open_document", "action_open_forecast"):
            action = getattr(line, method)()
            if action.get("res_id"):
                self.env[action["res_model"]].with_user(planner).browse(action["res_id"]).check_access_rule("read")
        self.assertEqual(line.action_open_document()["res_id"], order.picking_ids.id, "The purchase order form needs more rights")
        with self.assertRaises(AccessError):
            line.write({"quantity": 0})
        with self.assertRaises(AccessError):
            line.unlink()

    def test_no_access(self):
        self._simple(5)
        for login, groups in (("stock", "stock.group_stock_user"), ("buyer", "purchase.group_purchase_user")):
            user = self._user(login, groups)
            with self.assertRaises(AccessError):
                self._lines_of(user)
            with self.assertRaises(AccessError):
                self.env["dnw.mrp.shortage"].with_user(user).action_refresh()
            menus = self.env["ir.ui.menu"].with_user(user)._visible_menu_ids()
            self.assertNotIn(self.env.ref("dnw_mrp_shortage.menu_mrp_shortage").id, menus)

    def test_own_list(self):
        """Two planners work at the same time. A refresh of one does not touch the list of the other."""
        self._simple(5)
        first = self._lines_of(self._user("one", "mrp.group_mrp_user"))
        second = self._lines_of(self._user("two", "mrp.group_mrp_user"))
        self.assertTrue(first.exists())
        self.assertFalse(first & second)
        first.env["dnw.mrp.shortage"].action_refresh()
        self.assertTrue(second.exists())
        self.assertFalse(first.exists())

    def test_companies(self):
        """Only the companies that are switched on."""
        other = self.env["res.company"].create({"name": "Other Shortage Test"})
        _part, mine = self._simple(5)
        self.env.user.company_ids += other
        base = self.env
        self.env = base(context=dict(base.context, allowed_company_ids=other.ids))
        _part, theirs = self._simple(7)
        self.env = base
        planner = self._user("both", "mrp.group_mrp_user", self.company | other)
        self.assertEqual(self._lines_of(planner, self.company).production_id.ids, mine.ids)
        self.assertEqual(self._lines_of(planner, other).production_id.ids, theirs.ids)
        self.assertEqual(self._lines_of(planner, self.company | other).production_id.ids, (mine | theirs).ids)
        self.assertEqual(self._lines_of(self._user("only", "mrp.group_mrp_user")).production_id.ids, mine.ids)
