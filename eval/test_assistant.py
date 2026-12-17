import unittest
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory

from src.catalog import ROWS, search
from src.help import INDEX, offline_link
from src.main import baseline as answer
from src.query import parse


class AssistantTests(unittest.TestCase):
    def test_currency_suffixes(self):
        for amount in ["700rs", "700 Rs.", "700INR", "700rupees", "Rs700", "₹700"]:
            with self.subTest(amount=amount):
                self.assertEqual(parse(f"dress under {amount}"), parse("dress under 700"))
        self.assertEqual(answer("dress under 700rs").kind, "empty")
        self.assertEqual(answer("dress under 1,200Rs").kind, "empty")
        self.assertEqual(answer("dress up to 1.2kINR").rows[0]["price"], 1200)
        self.assertEqual(parse("shirts between 700rs and 1,500rs"), parse("shirts between 700 and 1500"))
        self.assertTrue(parse("dress under 700usd").unknown)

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

    def test_cli_links_work_without_a_server(self):
        with TemporaryDirectory() as tmp:
            for source in INDEX.values():
                link = offline_link(source, Path(tmp))
                target = next(p for p in Path(tmp).iterdir() if p.resolve().as_uri() == link)
                html = target.read_text(encoding="utf-8")
                self.assertIn(f"<h2>{escape(source.heading)}</h2><p>{escape(source.body)}</p>", html)
                self.assertEqual(html.split("<h2>")[1].split("</h2>")[0], escape(source.heading))
