import hashlib
import os
import unittest
from urllib.parse import parse_qsl
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from src.help import INDEX
from src.main import answer


class StreamlitTests(unittest.TestCase):
    def setUp(self):
        local = patch.dict(os.environ, NUSHOP_LOCAL_DEMO="1", NUSHOP_REVIEW_SHA256="")
        local.start()
        self.addCleanup(local.stop)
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
        self.assertIn("HC-014", self.app.page_link[0].proto.label)
        link = self.app.page_link[0].proto
        self.assertEqual(link.page, "policy")
        self.assertEqual(dict(parse_qsl(link.query_string)),
                         {"article": "HC-014", "section": "Returning for a refund"})
        self.assertIn("#returning-for-a-refund", self.app.caption[-1].value)
        self.assertIn("How long", self.app.text_input[0].value)
        self.assertFalse(self.app.get("html"))

    def test_all_current_sections_and_stale_links(self):
        page = AppTest.from_string("from streamlit_app import policy_reader; policy_reader()")
        with patch("src.main.answer", side_effect=AssertionError("reader ran a search")):
            for (article, heading), section in INDEX.items():
                page.query_params.update(article=article, section=heading)
                page.run()
                self.assertFalse(page.exception)
                self.assertEqual(page.subheader[0].value, heading)
                self.assertEqual(page.text[0].value, section.body)
                self.assertEqual({t.value for t in page.text},
                                 {s.body for s in INDEX.values() if s.article == article})
            for article, heading in [("HC-009", "Overview"), ("HC-014", "missing"), ("../", "Overview")]:
                page.query_params.update(article=article, section=heading)
                page.run()
                self.assertTrue(page.warning)
                self.assertFalse(page.text)


class ReviewerTests(unittest.TestCase):
    def setUp(self):
        self.password = "unit-test-only"
        self.digest = hashlib.sha256(self.password.encode()).hexdigest()
        settings = patch.dict(os.environ, NUSHOP_LOCAL_DEMO="", NUSHOP_REVIEW_SHA256=self.digest)
        settings.start()
        self.addCleanup(settings.stop)
        self.app = AppTest.from_file("../streamlit_app.py", default_timeout=10)

    def enter(self, password):
        self.app.text_input[0].input(password)
        self.app.button[0].click().run()
        self.assertFalse(self.app.exception)

    def assert_locked(self, app):
        self.assertFalse(app.exception)
        self.assertEqual([b.label for b in app.button], ["Open demo"])
        self.assertFalse(app.radio or app.page_link or app.get("html"))
        self.assertEqual(app.text_input[0].value, "")

    def test_missing_or_invalid_settings_fail_closed(self):
        for value in ["", "malformed"]:
            os.environ["NUSHOP_REVIEW_SHA256"] = value
            self.app.run()
            self.assertFalse(self.app.exception)
            self.assertTrue(self.app.error)
            self.assertFalse(self.app.text_input or self.app.button or self.app.radio)

    def test_link_and_wrong_password_do_not_run_search(self):
        self.app.query_params.update({"q": "kurta", "password": self.password})
        with patch("src.main.answer") as call:
            self.assert_locked(self.app.run())
            for password in ["", "wrong", "₹"]:
                self.enter(password)
                self.assert_locked(self.app)
                self.assertTrue(self.app.error)
            call.assert_not_called()

    def test_session_isolation_and_sign_out(self):
        self.app.run()
        self.enter(self.password)
        self.assertEqual(self.app.radio[0].value, "openai")
        self.assertNotIn("review_password", self.app.session_state)
        self.app.radio[0].set_value("rules").run()
        next(b for b in self.app.button if b.label == "Return window").click().run()
        self.assertIn("HC-014", self.app.page_link[0].proto.label)
        self.assert_locked(AppTest.from_file("../streamlit_app.py").run())
        next(b for b in self.app.button if b.label == "Sign out").click().run()
        self.assert_locked(self.app)
        self.assertNotIn("result", self.app.session_state)

    def test_rotation_locks_an_existing_session(self):
        self.app.run()
        self.enter(self.password)
        self.assertTrue(self.app.radio)
        os.environ["NUSHOP_REVIEW_SHA256"] = hashlib.sha256(b"replacement").hexdigest()
        self.assert_locked(self.app.run())
