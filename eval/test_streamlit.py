import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from src.main import answer


class StreamlitTests(unittest.TestCase):
    def setUp(self):
        key = patch("src.model.api_key", return_value="")
        key.start()
        self.addCleanup(key.stop)
        self.app = AppTest.from_file("../streamlit_app.py", default_timeout=10)

    def submit(self, text):
        self.app.text_input[0].input(text)
        self.app.button[0].click().run()
        self.assertFalse(self.app.exception)

    def test_default_fallback_and_expansion(self):
        self.app.query_params["q"] = "kurta in xxl"
        with patch("src.main.answer", wraps=answer) as call:
            self.app.run()
            self.assertEqual(self.app.text_input[0].value, "kurta in xxl")
            call.assert_not_called()
            self.submit("kurta in xxl")
            self.assertIn("missing OPENAI_API_KEY", self.app.caption[1].value)
            self.assertEqual(self.app.get("html")[0].proto.body.count("<article"), 5)
            self.app.button(key="expand").click().run()
            rows = self.app.get("html")[0].proto.body
            self.assertEqual(rows.count("<article"), 20)
            self.assertEqual(rows.count("P-04215 / GEN-8470"), 1)
            self.app.button(key="expand").click().run()
            self.assertEqual(self.app.get("html")[0].proto.body.count("<article"), 5)
            call.assert_called_once_with("kurta in xxl", "openai")

    def test_short_results_and_reset(self):
        self.app.run().radio[0].set_value("rules").run()
        self.submit("kurta in xxl")
        self.app.button(key="expand").click().run()
        self.submit("dress")
        self.assertEqual(self.app.get("html")[0].proto.body.count("<article"), 5)
        for text in ["shirt L under 1000", "black dress M", "dress under 700rs", "is delivery free", ""]:
            self.submit(text)
            self.assertFalse(any(button.key == "expand" for button in self.app.button))

    def test_example_uses_selected_mode_and_current_policy(self):
        self.app.run().radio[0].set_value("rules").run()
        with patch("src.main.propose") as propose:
            next(b for b in self.app.button if b.label == "Return window").click().run()
            propose.assert_not_called()
        self.assertFalse(self.app.exception)
        self.assertIn("HC-014", self.app.expander[0].label)
        self.assertIn("#returning-for-a-refund", self.app.caption[-1].value)
        self.assertIn("How long", self.app.text_input[0].value)
        self.assertFalse(self.app.get("html"))
