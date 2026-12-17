import unittest
from unittest.mock import patch

from pydantic import ValidationError

from src.main import answer
from src.model import Interpretation


def intent(**fields):
    defaults = dict(intent="search", category=None, attributes=[], exclude=[], size=None,
                    waist=None, inseam=None, max_price=None, strict_max=False,
                    min_price=None, simple=False, topic=None)
    return Interpretation(**(defaults | fields))


@patch("src.model.propose")
class HybridTests(unittest.TestCase):
    def test_compact_currency_reaches_model_verbatim(self, propose):
        for text, amount, strict, expected in [
            ("dress under 700rs", 700, True, "empty"),
            ("dress below 1,200INR", 1200, True, "empty"),
            ("dress up to 1.2kRs", 1200, False, "products"),
        ]:
            with self.subTest(text=text):
                propose.reset_mock()
                propose.return_value = intent(category="dress", max_price=amount, strict_max=strict)
                reply = answer(text, "local")
                propose.assert_called_once_with(text, "local")
                self.assertEqual((reply.route, reply.kind), ("local", expected))
                self.assertEqual(reply.rows, answer(text).rows)

    def test_bad_compact_price_cannot_relax_budget(self, propose):
        for amount, strict in [(None, False), (1200, False), (1800, True)]:
            propose.return_value = intent(category="dress", max_price=amount, strict_max=strict)
            reply = answer("dress under 1200rs", "local")
            self.assertEqual(reply.kind, "empty")
            self.assertIn("price disagreed", reply.route)
        propose.side_effect = TimeoutError()
        reply = answer("dress up to 1200rs", "local")
        self.assertIn("unavailable", reply.route)
        self.assertEqual(reply.rows[0]["price"], 1200)

    def test_direct_queries_skip_model(self, propose):
        for text in ["navy shirt L under 1500", "is delivery free", "where is my order",
                     "are returns free?", "shirt size M and XL"]:
            self.assertEqual(answer(text, "local"), answer(text))
        propose.assert_not_called()

    def test_open_categories_without_recognised_filters(self, propose):
        for category in ["backpack", "windbreaker", "moccasins", "scarf", "raincoat"]:
            with self.subTest(category=category):
                text = f"Do you sell {category}?"
                propose.return_value = intent(category=category)
                result = answer(text, "local")
                propose.assert_called_with(text, "local")
                self.assertEqual(result.kind, "unavailable")
                self.assertIn(category, result.message)
                self.assertEqual(result.rows, [])

    def test_compound_is_not_base_category(self, propose):
        propose.return_value = intent(category="t-shirt", size="L", max_price=1000, strict_max=True)
        for word in ["tshirt", "T-shirt", "t shirt", "T-shirts"]:
            result = answer(f"I want a {word} L under 1000", "local")
            self.assertEqual(result.kind, "unavailable")
            self.assertIn("₹700", result.message)
            self.assertIn("₹999", result.message)
            self.assertIn("switch", result.message)
            self.assertFalse(result.rows)

    def test_no_alternative_if_outside_budget(self, propose):
        propose.return_value = intent(category="t-shirt")
        reply = answer("tshirt L under 600", "local")
        self.assertEqual(reply.kind, "unavailable")
        self.assertNotIn("switch", reply.message)

    def test_repeated_model_fields_are_displayed_once(self, propose):
        propose.return_value = intent(category="hoodie", attributes=["burgundy", "hoodie", "burgundy"])
        reply = answer("a burgundy hoodie in L", "local")
        summary = reply.message.splitlines()[0]
        self.assertEqual(summary, "hoodie · burgundy · size L")
        self.assertFalse(reply.rows)

    def test_unlisted_attributes(self, propose):
        for term in ["purple", "wool", "velvet", "waterproof"]:
            propose.return_value = intent(category="dress", attributes=[term])
            result = answer(f"{term} dress in M", "local")
            self.assertEqual(result.kind, "unavailable")
            self.assertIn(term, result.message)
            self.assertFalse(result.rows)

    def test_cannot_invent_details_or_replace_categories(self, propose):
        for reply in [intent(category="dress", size="XL"), intent(category="pants"),
                      intent(category="dress", attributes=["magenta"]),
                      intent(category="dress", max_price=3500)]:
            propose.return_value = reply
            result = answer("Could I see black dresses in M under 3000?", "local")
            self.assertEqual(result.kind, "clarify")
            self.assertFalse(result.rows)

    def test_preserve_price_boundary_and_exclusions(self, propose):
        propose.return_value = intent(category="dress", max_price=3000, strict_max=False)
        rows = answer("Could I see black dresses in M under 3000?", "local").rows
        self.assertEqual([r["price"] for r in rows], [2899])
        propose.return_value = intent(category="kurta")
        rows = answer("Could I see kurtas without embroidery?", "local").rows
        self.assertTrue(rows)
        self.assertTrue(all(r["facts"]["work"] in {"plain", "printed"} for r in rows))

    def test_clarify_and_empty_are_distinct(self, propose):
        propose.return_value = intent(intent="clarify")
        self.assertEqual(answer("Something nice", "local").kind, "clarify")
        self.assertEqual(answer("navy shirt L under 1500", "local").kind, "empty")

    def test_section_is_local(self, propose):
        propose.return_value = intent(intent="policy", topic="delivery charges")
        self.assertEqual(answer("Is postage included?", "local").source, answer("is delivery free").source)

    def test_failure_does_not_fabricate(self, propose):
        propose.side_effect = TimeoutError()
        reply = answer("Could I see black dresses?", "local")
        self.assertIn("unavailable", reply.route)
        self.assertEqual(reply.kind, "clarify")
        with self.assertRaises(ValidationError):
            intent(category="shirt", price=10)
