import random
from collections import defaultdict

from odoo.tests import tagged

from .common import ShortageCase


@tagged("post_install", "-at_install")
class TestRandom(ShortageCase):

    def test_random_orders(self):
        """Missing quantities agree with a separate calculation, and every order that Odoo calls late is in the list."""
        for seed in range(12):
            rng = random.Random(seed)
            parts = [self._product(f"Part {seed}.{number}") for number in range(3)]
            stock = {part: rng.choice([0, 0, 3, 9, 20]) for part in parts}
            for part, quantity in stock.items():
                if quantity:
                    self._stock(part, quantity)
            bom = self._bom(self._product(f"Machine {seed}"), *((part, rng.randint(1, 3)) for part in parts))
            productions = self.env["mrp.production"].union(*(
                self._production(bom, rng.randint(1, 6), start=rng.randint(1, 30)) for _number in range(rng.randint(1, 4))))
            incoming = defaultdict(float)
            for _number in range(rng.randint(0, 5)):
                part, quantity = rng.choice(parts), rng.randint(1, 12)
                order = self._purchase(part, quantity, arrival=rng.randint(1, 25))
                incoming[part] += quantity
                if rng.random() < 0.4:
                    order.order_line.date_planned = self._day(rng.randint(26, 60))
            lines = self._lines().filtered(lambda line, orders=productions: line.production_id in orders)
            for part in parts:
                with self.subTest(seed=seed, part=part.name):
                    demand = sum(productions.move_raw_ids.filtered(lambda move, p=part: move.product_id == p).mapped("product_uom_qty"))
                    of_part = lines.filtered(lambda line, p=part: line.product_id == p)
                    missing = sum(of_part.filtered(lambda line: line.problem == "none").mapped("quantity"))
                    self.assertAlmostEqual(missing, max(demand - stock[part] - incoming[part], 0))
                    self.assertAlmostEqual(sum(of_part.mapped("quantity")), max(demand - stock[part], 0))
            for production in productions:
                with self.subTest(seed=seed, production=production.name):
                    problems = lines.filtered(lambda line, p=production: line.production_id == p and line.problem != "in_time")
                    if production.components_availability_state in ("late", "unavailable"):
                        self.assertTrue(problems)
                    elif problems:
                        self.assertTrue(any(problems.mapped("date_differs")), "Only a changed vendor date may add a problem")
