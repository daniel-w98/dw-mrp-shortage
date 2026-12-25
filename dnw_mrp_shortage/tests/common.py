from datetime import timedelta

from odoo import Command, fields
from odoo.tests import TransactionCase


class ShortageCase(TransactionCase):

    @classmethod
    def setUpClass(cls):
        """Own company, so that other data in the database does not matter."""
        super().setUpClass()
        cls.company = cls.env["res.company"].create({"name": "Shortage Test"})
        cls.env.user.write({"company_ids": [Command.link(cls.company.id)], "company_id": cls.company.id, "tz": "UTC"})
        cls.env = cls.env(context=dict(cls.env.context, allowed_company_ids=cls.company.ids, tz="UTC", tracking_disable=True))
        cls.company = cls.company.with_env(cls.env)
        cls.warehouse = cls.env["stock.warehouse"].search([("company_id", "=", cls.company.id)], limit=1)
        cls.vendor = cls.env["res.partner"].create({"name": "Vendor"})
        cls.now = fields.Datetime.now().replace(hour=12, minute=0, second=0)
        cls.unit = cls.env.ref("uom.product_uom_unit")

    # helpers ---------------------------------------------------------------

    def _day(self, days):
        return self.now + timedelta(days=days)

    def _product(self, name="Part", **values):
        return self.env["product.product"].create({"name": name, "is_storable": True, **values})

    def _stock(self, product, quantity, warehouse=None):
        self.env["stock.quant"]._update_available_quantity(product, (warehouse or self.warehouse).lot_stock_id, quantity)

    def _bom(self, product, *parts, **values):
        """parts: (product, quantity) or (product, quantity, unit)"""
        return self.env["mrp.bom"].create({
            "product_tmpl_id": product.product_tmpl_id.id, "product_qty": 1, "company_id": self.env.company.id,
            "bom_line_ids": [Command.create({
                "product_id": part[0].id, "product_qty": part[1], "product_uom_id": (part[2:] or [part[0].uom_id])[0].id,
            }) for part in parts], **values,
        })

    def _production(self, bom, quantity=1, start=10, confirm=True, **values):
        production = self.env["mrp.production"].create({
            "product_id": bom.product_tmpl_id.product_variant_id.id, "bom_id": bom.id, "product_qty": quantity,
            "date_start": self._day(start), **values,
        })
        if confirm:
            production.action_confirm()
        return production

    def _simple(self, quantity=5, start=10, **values):
        """A manufacturing order with one part, one piece each."""
        part = self._product(**values)
        return part, self._production(self._bom(self._product("Machine"), (part, 1)), quantity, start)

    def _purchase(self, product, quantity=5, arrival=5, confirm=True, **values):
        order = self.env["purchase.order"].create({
            "partner_id": self.vendor.id,
            "order_line": [Command.create({
                "product_id": product.id, "product_qty": quantity, "price_unit": 1, "date_planned": self._day(arrival)})],
            **values,
        })
        if confirm:
            order.button_confirm()
        return order

    def _lines(self, production=None):
        """Calculate again, as the menu does."""
        self.env.flush_all()
        self.env.invalidate_all()
        shortages = self.env["dnw.mrp.shortage"]
        shortages.action_open_shortages()
        lines = shortages.search([("create_uid", "=", self.env.uid)])
        return lines.filtered(lambda line: line.production_id == production) if production else lines

    def _assert_line(self, line, **values):
        self.assertEqual(len(line), 1)
        self.assertEqual({name: line[name] for name in values}, values)
