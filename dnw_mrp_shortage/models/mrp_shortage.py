from collections import defaultdict

from odoo import _, api, fields, models
from odoo.tools import format_date


class MrpShortage(models.TransientModel):
    _name = "dnw.mrp.shortage"
    _description = "Production Shortage"
    _order = "needed_date, id"
    # A cleaned list would look as if no part is missing. Each user has one list, a refresh replaces it.
    _transient_max_hours = 0
    _transient_max_count = 0

    production_id = fields.Many2one("mrp.production", string="Manufacturing Order", readonly=True)
    company_id = fields.Many2one("res.company", readonly=True)
    warehouse_id = fields.Many2one("stock.warehouse", readonly=True)
    product_id = fields.Many2one("product.product", string="Part", readonly=True)
    uom_id = fields.Many2one(related="product_id.uom_id", string="Unit")
    quantity = fields.Float("Missing", digits="Product Unit", readonly=True)
    needed_date = fields.Date("Production Start", readonly=True, help="Planned start of the manufacturing order.")
    problem = fields.Selection([
        ("none", "Not ordered"),
        ("overdue", "Overdue"),
        ("late", "Late"),
        ("blocked", "Blocked"),
        ("in_time", "In time"),
    ], readonly=True, help="Not ordered: no stock and no confirmed order brings this part.\n"
                           "Overdue: the part should already be here.\n"
                           "Late: the part comes after production starts.\n"
                           "Blocked: the part is made here, and its own manufacturing order has a problem in this list.\n"
                           "In time: the part is not here yet, but comes before production starts.")
    expected_date = fields.Date(
        "Expected", readonly=True,
        help="The later date of the receipt and the purchase order, or the end of the manufacturing order that makes the part.")
    days_late = fields.Integer(
        readonly=True, aggregator="max",
        help="Overdue: days since the expected date. Late: days between the start of production and the expected date.")
    res_model = fields.Char(readonly=True)
    res_id = fields.Many2oneReference(model_field="res_model", readonly=True)
    document = fields.Char("Comes From", readonly=True)
    partner_id = fields.Many2one(
        "res.partner", string="Vendor", readonly=True,
        help="Vendor of the purchase order. If nothing is ordered, the first vendor of the part.")
    user_id = fields.Many2one("res.users", string="Buyer", readonly=True)
    date_differs = fields.Boolean(readonly=True)
    note = fields.Char(readonly=True)
    create_date = fields.Datetime("Calculated On", readonly=True)

    # -------------------------------------------------------------------------
    # Actions
    # -------------------------------------------------------------------------

    @api.model
    def action_open_shortages(self):
        """Menu entry: calculate for the current user and show the list."""
        self.action_refresh()
        action = self.env["ir.actions.act_window"]._for_xml_id("dnw_mrp_shortage.action_mrp_shortage")
        # After a page reload or a company switch the web client shows its stored action again, with old
        # lines. It does not do that for an action with active_ids, then it runs this menu entry again.
        action["context"] = {"search_default_problems": 1, "active_ids": self.env.companies.ids}
        return action

    def action_refresh(self):
        """Replace the list of this user."""
        self.browse().check_access("read")
        lines = self.env["dnw.mrp.shortage"].sudo()
        lines.search([("create_uid", "=", self.env.uid)]).unlink()
        lines.create(self._get_shortages())

    def action_open_production(self):
        self.ensure_one()
        return self._get_document_action("mrp.production", self.production_id.id)

    def action_open_document(self):
        """Open the order that brings the part."""
        self.ensure_one()
        if self.res_model == "purchase.order" and not self.env.user.has_group("purchase.group_purchase_user"):
            # Odoo's purchase order form also needs rights on bills. The receipt does not.
            pickings = self.env["purchase.order"].sudo().browse(self.res_id).picking_ids
            if picking := pickings.filtered(lambda picking: picking.state not in ("done", "cancel"))[:1]:
                return self._get_document_action("stock.picking", picking.id)
        return self._get_document_action(self.res_model, self.res_id)

    def action_open_forecast(self):
        """Open Odoo's own forecast of the part."""
        self.ensure_one()
        action = self.product_id.action_product_forecast_report()
        action["context"] = {
            "active_id": self.product_id.id, "active_model": "product.product", "warehouse_id": self.warehouse_id.id,
        }
        return action

    @api.model
    def _get_document_action(self, res_model, res_id):
        return {
            "type": "ir.actions.act_window", "res_model": res_model, "res_id": res_id,
            "views": [(False, "form")], "target": "current",
        }

    # -------------------------------------------------------------------------
    # Calculation
    # -------------------------------------------------------------------------

    @api.model
    def _get_shortages(self):
        """Values of one line per part and incoming order, for all open orders the user may see.

        Odoo's forecast decides which stock or incoming order goes to which manufacturing order.
        """
        productions = self.env["mrp.production"].search([
            ("state", "in", ("confirmed", "progress", "to_close")), ("company_id", "in", self.env.companies.ids),
        ])
        # The forecast needs all stock and purchase documents, also those the user may not read.
        # Parts at a subcontractor are left out, Odoo has no forecast there.
        moves = productions.sudo().filtered(lambda production: production.bom_id.type != "subcontract").move_raw_ids.filtered(
            lambda move: move.product_id.is_storable and move.state in ("confirmed", "waiting", "partially_available"))
        vals_list = []
        # a location can be outside all warehouses, then the forecast is made for the location
        for (warehouse, location), area_moves in moves.grouped(lambda move: (
                move.location_id.warehouse_id, move.location_id.warehouse_id.lot_stock_id or move.location_id)).items():
            locations = self.env["stock.location"].sudo()._search(
                [("id", "child_of", (warehouse.view_location_id or location).id)])
            forecast = self.env["stock.forecasted_product_product"].sudo().with_company(area_moves.company_id[:1])
            quantities = defaultdict(float)
            for line in forecast._get_report_lines(False, area_moves.product_id.ids, locations, location, read=False):
                move, incoming = line["move_out"], line["move_in"]
                if move and move in area_moves and (incoming or not line["replenishment_filled"]):
                    key = (move.raw_material_production_id, move.product_id, incoming or self.env["stock.move"])
                    quantities[key] += line["quantity"]
            vals_list += [
                {**self._prepare_shortage(*key), "warehouse_id": warehouse.id, "quantity": quantity}
                for key, quantity in quantities.items()
            ]
        self._add_requests(vals_list)
        self._set_blocked(vals_list)
        return sorted(vals_list, key=lambda vals: (vals["needed_date"], vals["production_id"], vals["product_id"]))

    @api.model
    def _prepare_shortage(self, production, product, incoming):
        """Dates, problem and source of one part. `incoming` is empty if nothing brings it."""
        needed_date = self._get_day(production.date_start)
        vals = {
            "production_id": production.id, "company_id": production.company_id.id, "product_id": product.id,
            "needed_date": needed_date, "problem": "none", "expected_date": False, "days_late": 0,
            "res_model": False, "res_id": False, "document": False, "user_id": False,
            "partner_id": False, "date_differs": False, "note": False,
        }
        if not incoming:
            sellers = product.with_company(production.company_id)._get_filtered_sellers(quantity=None)
            vals["partner_id"] = sellers[:1].partner_id.id
            return vals

        order_line, expected = incoming.purchase_line_id, incoming.date
        if order_line.date_planned and order_line.date_planned > incoming.date:
            # receipts from before the upgrade to Odoo 20 can still have the date from before a change
            expected = order_line.date_planned
        if self._get_day(expected) > self._get_day(incoming.date):
            vals["date_differs"] = True
            vals["note"] = _("Receipt still says %s", format_date(self.env, self._get_day(incoming.date)))
        expected_date = self._get_day(expected)
        today = fields.Date.context_today(self)
        if expected_date < today:
            vals.update(problem="overdue", days_late=(today - expected_date).days)
        elif expected > production.date_start:
            vals.update(problem="late", days_late=(expected_date - needed_date).days)
        else:
            vals["problem"] = "in_time"
        source = order_line.order_id or incoming.production_id or incoming.picking_id
        vals.update({
            "expected_date": expected_date,
            "res_model": source._name if source else False, "res_id": source.id, "document": source.display_name,
            "partner_id": order_line.order_id.partner_id.id, "user_id": order_line.order_id.user_id.id,
        })
        return vals

    @api.model
    def _add_requests(self, vals_list):
        """Name the open requests for quotation of parts that nobody ordered yet."""
        missing = [vals for vals in vals_list if vals["problem"] == "none"]
        requests = self.env["purchase.order.line"].sudo()._read_group([
            ("product_id", "in", [vals["product_id"] for vals in missing]),
            ("company_id", "in", self.env.companies.ids), ("state", "in", ("draft", "sent", "to approve")),
        ], ["product_id", "company_id"], ["order_id:recordset"])
        names = {(product.id, company.id): ", ".join(orders.mapped("name")) for product, company, orders in requests}
        for vals in missing:
            if name := names.get((vals["product_id"], vals["company_id"])):
                vals["note"] = _("Not confirmed yet: %s", name)

    @api.model
    def _set_blocked(self, vals_list):
        """A part that is made here is not in time if its own order has a problem. Goes up all levels."""
        waiting = defaultdict(list)
        for vals in vals_list:
            if vals["problem"] == "in_time" and vals["res_model"] == "mrp.production":
                waiting[vals["res_id"]].append(vals)
        production_ids = [vals["production_id"] for vals in vals_list if vals["problem"] != "in_time"]
        while production_ids:
            for vals in waiting.pop(production_ids.pop(), []):
                vals.update(problem="blocked", note=_("%s waits for parts", vals["document"]))
                production_ids.append(vals["production_id"])

    @api.model
    def _get_day(self, value):
        """The day of a date and time, in the time zone of the user."""
        return fields.Datetime.context_timestamp(self, value).date()
