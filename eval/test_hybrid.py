import unittest
from unittest.mock import patch

from pydantic import ValidationError

from src.help import INDEX, TOPICS, policy_section
from src.main import answer, baseline
from src.model import Interpretation, ModelError


def intent(**fields):
    defaults = dict(intent="search", category=None, attributes=[], exclude=[], size=None,
                    waist=None, inseam=None, max_price=None, max_operator=None,
                    min_price=None, min_operator=None, simple=False, topic=None)
    return Interpretation(**(defaults | fields))


@patch("src.main.propose")
class HybridTests(unittest.TestCase):
    def test_every_intent_calls_model_before_routing(self, propose):
        for text, proposal, expected in [
            ("shirt", intent(category="shirt"), "products"),
            ("is delivery free", intent(intent="policy", topic="delivery charges"), "help"),
            ("where is my order", intent(intent="unknown"), "unknown"),
            ("is this available in XL", intent(intent="clarify"), "clarify"),
        ]:
            with self.subTest(text=text):
                propose.reset_mock()
                propose.return_value = proposal
                with patch("src.main.baseline", side_effect=AssertionError("unexpected fallback")):
                    result = answer(text)
                propose.assert_called_once_with(text)
                self.assertEqual((result.route, result.kind), ("openai", expected))

    def test_model_precedes_price_validation(self, propose):
        from src.query import parse
        propose.return_value = intent(category="dress", max_price=700, max_operator="<")
        def verify(text):
            propose.assert_called_once_with(text)
            return parse(text)
        with patch("src.model.parse", side_effect=verify):
            result = answer("dress under 700rs")
        self.assertEqual((result.route, result.kind), ("openai", "empty"))

    def test_rules_and_invalid_input_are_offline(self, propose):
        self.assertEqual(answer("dress", "rules").kind, "products")
        for message in (" ", "a" * 401):
            self.assertEqual(answer(message).route, "input")
        propose.assert_not_called()

    def test_inclusive_and_strict(self, propose):
        for text, op, expected in [("dress under 1,200INR", "<", "empty"),
                                    ("dress up to 1.2kRs", "<=", "products")]:
            propose.return_value = intent(category="dress", max_price=1200, max_operator=op)
            result = answer(text)
            self.assertEqual((result.route, result.kind), ("openai", expected))
            self.assertEqual(result.rows, baseline(text).rows)

    def test_invalid_price_falls_back(self, propose):
        for amount, op in [(None, None), (1199, "<="), (1800, "<"), (1200, None)]:
            propose.return_value = intent(category="dress", max_price=amount, max_operator=op)
            reply = answer("dress under 1200rs")
            self.assertEqual(reply.kind, "empty")
            self.assertIn("unverified", reply.route)

    def test_comparison_correction_keeps_model_category(self, propose):
        propose.return_value = intent(category="tshirt", size="L", max_price=1000, max_operator="<=")
        result = answer("tshirt in L under 1000")
        self.assertEqual(result.kind, "unavailable")
        self.assertEqual(result.route, "openai (comparison corrected)")
        self.assertIn("₹999", result.message)
        self.assertFalse(result.rows)

    def test_new_phrasing_can_succeed_without_baseline(self, propose):
        propose.return_value = intent(category="dress", max_price=3000, max_operator="<=")
        text = "Can you find a dress? My spending ceiling is 3000"
        self.assertEqual(baseline(text).kind, "clarify")
        reply = answer(text)
        self.assertEqual(reply.route, "openai")
        self.assertTrue(reply.rows)
        self.assertTrue(all(r["price"] <= 3000 for r in reply.rows))

    def test_open_categories(self, propose):
        for category in ["backpack", "windbreaker", "moccasins", "scarf", "raincoat"]:
            propose.return_value = intent(category=category)
            result = answer(f"Do you sell {category}?")
            self.assertEqual(result.kind, "unavailable")
            self.assertIn(category, result.message)
            self.assertFalse(result.rows)

    def test_compound_is_not_base_category(self, propose):
        for amount in (600, 1000):
            propose.return_value = intent(category="t-shirt", size="L", max_price=amount, max_operator="<")
            for word in ["tshirt", "T-shirt", "t shirt", "T-shirts"]:
                result = answer(f"I want a {word} L under {amount}")
                self.assertEqual(result.kind, "unavailable")
                self.assertEqual("₹700" in result.message, amount == 1000)
                self.assertFalse(result.rows)

    def test_repeated_model_fields_are_displayed_once(self, propose):
        propose.return_value = intent(category="hoodie", attributes=["burgundy", "hoodie", "burgundy"], size="L")
        reply = answer("a burgundy hoodie in L")
        self.assertEqual(reply.message.splitlines()[0], "hoodie · burgundy · size L")
        self.assertFalse(reply.rows)

    def test_unlisted_attributes(self, propose):
        for term in ["purple", "wool", "velvet", "waterproof"]:
            propose.return_value = intent(category="dress", attributes=[term], size="M")
            result = answer(f"{term} dress in M")
            self.assertEqual(result.kind, "unavailable")
            self.assertIn(term, result.message)
            self.assertFalse(result.rows)

    def test_cannot_omit_or_invent_filters(self, propose):
        for proposal in [intent(category="dress", size="XL"), intent(category="pants"),
                         intent(category="dress", attributes=["magenta"], size="M"),
                         intent(category="dress", size="M")]:
            propose.return_value = proposal
            reply = answer("Could I see black dresses in M?")
            self.assertEqual(reply.kind, "clarify")
            self.assertFalse(reply.rows)

    def test_exclusions(self, propose):
        propose.return_value = intent(category="kurta", exclude=["embroidered"])
        result = answer("Could I see kurtas without embroidery?")
        self.assertEqual(result.route, "openai")
        self.assertTrue(result.rows)
        self.assertTrue(all(r["facts"]["work"] in {"plain", "printed"} for r in result.rows))
        propose.return_value = intent(category="kurta")
        self.assertIn("unverified", answer("kurta without embroidery").route)

    def test_unexplained_requirements_stop_search(self, propose):
        propose.return_value = intent(category="shirt", size="L", attributes=["navy"],
                                      max_price=2500, max_operator="<")
        for requirement in ["a dragon motif", "a concealed zip", "removable cuffs", "UV protection"]:
            with self.subTest(requirement=requirement):
                reply = answer(f"navy shirt size L under 2500 with {requirement}")
                self.assertEqual(reply.kind, "clarify")
                self.assertFalse(reply.rows)
                self.assertIn(requirement.split()[-1], reply.message.lower())
        self.assertTrue(answer("Could you recommend a navy shirt size L under 2500?").rows)

    def test_style_is_not_a_required_catalog_value(self, propose):
        propose.return_value = intent(attributes=["wedding", "subtle"], simple=True)
        reply = answer("Suggest something subtle for a wedding")
        self.assertTrue(reply.rows)
        self.assertTrue(all(row["facts"].get("embellishment") == "none" for row in reply.rows))
        propose.return_value = intent(attributes=["lovely"])
        self.assertEqual(answer("I'd like something lovely").kind, "clarify")

    def test_uncovered_policy_details_are_declined(self, propose):
        propose.return_value = intent(intent="policy", topic="returns")
        for message in ["Do returns require an invoice?", "Is a receipt necessary for an exchange?",
                        "Can I get my refund on a different card?"]:
            for mode in ("openai", "rules"):
                self.assertEqual(answer(message, mode).kind, "unknown")

    def test_all_topics_point_to_current_sections(self, propose):
        choices = Interpretation.model_json_schema()["properties"]["topic"]["anyOf"][0]["enum"]
        self.assertEqual(set(choices), set(TOPICS))
        self.assertEqual({policy_section(t) for t in choices}, set(INDEX.values()))
        self.assertIsNone(policy_section("retired"))
        propose.return_value = intent(intent="policy", topic="contact")
        with patch("src.main.lookup", side_effect=AssertionError("topic parsed twice")):
            reply = answer("I need to speak with a team member")
        self.assertEqual(reply.source.article, "HC-011")

    def test_section_is_local(self, propose):
        propose.return_value = intent(intent="policy", topic="delivery charges")
        self.assertEqual(answer("Is postage included?").source, baseline("is delivery free").source)
        self.assertEqual(answer("where is my order").kind, "unknown")

    def test_failure_uses_offline_response(self, propose):
        propose.side_effect = ModelError("model unavailable")
        for text in ("dress up to 1200rs", "do you exchange sizes", "where is my order"):
            result = answer(text)
            self.assertIn("unavailable", result.route)
            result.route = "rules"
            self.assertEqual(result, baseline(text))
        with self.assertRaises(ValidationError):
            intent(category="shirt", price=10)


class TransportTests(unittest.TestCase):
    @patch("src.model.api_key", return_value="")
    def test_no_key(self, key):
        self.assertIn("missing OPENAI_API_KEY", answer("shirt").route)

    @patch("src.model.api_key", return_value="test")
    @patch("src.model.build_opener")
    def test_network_and_broken_json(self, opener, key):
        opener.return_value.open.side_effect = TimeoutError()
        self.assertIn("unavailable", answer("shirt").route)
        opener.return_value.open.side_effect = None
        opener.return_value.open.return_value.__enter__.return_value.read.return_value = b"{}"
        self.assertIn("invalid model reply", answer("shirt").route)
