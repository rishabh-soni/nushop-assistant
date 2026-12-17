import unittest
from unittest.mock import patch

from pydantic import ValidationError

from src.main import answer
from src.model import Interpretation


@patch("src.model.propose")
class HybridTests(unittest.TestCase):
    def test_direct_queries_skip_model(self, propose):
        for text in ["navy shirt L under 1500", "is delivery free", "where is my order",
                     "are returns free?", "shirt size M and XL", "purple cotton dress"]:
            self.assertEqual(answer(text, "local"), answer(text))
        propose.assert_not_called()

    def test_rewrite_must_preserve_constraints(self, propose):
        text = "Could you find black dresses in M under 3000?"
        for phrase in ["black dress M", "black dress L under 3000", "dress M under 3000",
                       "black dress M up to 3000", "black dress M over 3000"]:
            propose.return_value = Interpretation(intent="search", phrase=phrase)
            self.assertEqual(answer(text, "local").kind, "clarify")
        propose.return_value = Interpretation(intent="search", phrase="black dress M under 3000")
        self.assertEqual(answer(text, "local").rows, answer(propose.return_value.phrase).rows)

    def test_exclusion_cannot_disappear(self, propose):
        propose.return_value = Interpretation(intent="search", phrase="kurta")
        self.assertFalse(answer("Could I see kurtas without embroidery?", "local").rows)

    def test_section_is_local(self, propose):
        propose.return_value = Interpretation(intent="policy", phrase="delivery charges")
        self.assertEqual(answer("Is postage included?", "local").source, answer("is delivery free").source)

    def test_failure_does_not_fabricate(self, propose):
        propose.side_effect = TimeoutError()
        reply = answer("Could I see black dresses?", "local")
        self.assertIn("unavailable", reply.route)
        self.assertEqual(reply.kind, "clarify")
        with self.assertRaises(ValidationError):
            Interpretation.model_validate({"intent": "search", "phrase": "dress", "price": 10})
