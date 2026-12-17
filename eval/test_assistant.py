import unittest

from src.catalog import ROWS, search
from src.help import INDEX
from src.main import answer
from src.query import parse


class AssistantTests(unittest.TestCase):
    def test_contractions_and_negated_caps(self):
        query = parse("I'm after a maroon kurta that won't cost more than 1400")
        self.assertNotIn("size", query.options)
        self.assertEqual(query.maximum, 1400)
        self.assertIsNone(query.minimum)
        self.assertEqual(parse("I’m looking for a shirt in M").options, {"size": "m"})

    def test_budget_boundary(self):
        self.assertEqual(answer("navy shirt in L under 1600").kind, "empty")
        self.assertEqual(answer("navy shirt in L up to 1600").rows[0]["price"], 1600)
        self.assertEqual(answer("shirt below 0").kind, "empty")

    def test_legacy(self):
        rows = search(parse("navy oxford cotton shirt L"))
        self.assertIn("GEN-8895", [r["sku"] for r in rows])
        self.assertTrue(all(r["facts"]["color"] == "navy" for r in rows))

    def test_factual_attributes(self):
        for query, key, values in [
            ("kurta but not embroidered", "work", {"plain", "printed"}),
            ("half sleeve cotton shirt L", "sleeve", {"half"}),
            ("something for a wedding, not too flashy", "embellishment", {"none"}),
        ]:
            rows = search(parse(query))
            self.assertTrue(rows)
            self.assertTrue(all(r["facts"].get(key) in values for r in rows))

    def test_variant_identity(self):
        self.assertEqual(len(ROWS), 537)
        self.assertEqual(len({(r["product_id"], r["sku"]) for r in ROWS}), len(ROWS))
        self.assertEqual({r["price"] for r in search(parse("rust dress S"))
                          if r["sku"] == "LC-DR-RUS-S-157"}, {1200, 2600})

    def test_safe_fallbacks(self):
        for text in ["is this available in XL", "purple cotton dress", "shirt size S and XL"]:
            self.assertEqual(answer(text).kind, "clarify")
        self.assertEqual(answer("where is my order").kind, "unknown")

    def test_help(self):
        self.assertFalse(any(key[0] == "HC-009" for key in INDEX))
        reply = answer("Can I return this?")
        self.assertIn("10 days", reply.message)
        self.assertTrue(reply.source.url.endswith("#returning-for-a-refund"))
