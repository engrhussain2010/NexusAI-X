from unittest import TestCase
from unittest.mock import patch
from nexus import integrity, settings, manuscript, workspace as app
from streamlit.testing.v1 import AppTest


class Checks(TestCase):
    def test_overlap(self):
        text = "One two three four five six SEVEN eight nine."
        check = integrity.check(text, [("a", text), ("b", text)])
        self.assertEqual(check["matched"], 9)
        self.assertEqual(len(check["examples"]), 2)
        self.assertEqual(integrity.check("one two three", [("d", text)])["matched"], 0)

    def test_paths(self):
        for model in ("@cf/meta/llama-3.1-8b-instruct", "openai/gpt-oss-120b"):
            self.assertTrue(settings.valid_model(model))
        for bad in ("https://example.org", "gsk_example", "../path", "text\n"):
            self.assertFalse(settings.valid_model(bad))

    def test_cf(self):
        cfg = dict(
            provider="Cloudflare Workers AI",
            model="@cf/openai/gpt-oss-120b",
            key="test",
            account="a" * 32,
        )
        with patch.object(
            app,
            "http_json",
            return_value={
                "output": [{"content": [{"type": "output_text", "text": "Test."}]}]
            },
        ) as api:
            self.assertEqual(app._llm_once(cfg, "text", "input"), "Test.")
            self.assertTrue(api.call_args.args[0].endswith("/responses"))

    def test_review_action(self):
        a = AppTest.from_string(
            """
from nexus import manuscript
r=dict(run_id="xyz",checks=[dict(item="10.0000/demo",status="Verified metadata"),dict(item="10.0000/empty",status="Verified metadata")])
papers=[dict(doi="10.0000/demo",title="Source",record=dict(abstract="The results show a trend in the study data.")),dict(doi="10.0000/empty",title="Empty",record={})]
manuscript.panel(r,papers,dict(provider="Groq",model="example"),True,lambda *a:"This was demonstrated in the selected study [1].",None,[])
""",
            default_timeout=45,
        ).run()
        next(
            b for b in a.button if b.label == "Generate literature review"
        ).click().run()
        self.assertFalse(a.exception)
        self.assertTrue(any("demonstrated" in e.value for e in a.text_area))
        self.assertEqual(a.multiselect[0].value, [0])
        self.assertNotIn("Download Overleaf ZIP", str(a))
        self.assertIn("Download Word review", str(a))

    def test_credentials(self):
        a = AppTest.from_string(
            """
from nexus.settings import sidebar
import streamlit as st
c,ready,consent=sidebar(lambda name:"admin",["chat-model"],["@cf/chat"],None,lambda *args:"OK")
st.write("READY" if ready else "OFFLINE")
""",
            default_timeout=40,
        ).run()
        a.radio[0].set_value("My credentials").run()
        self.assertEqual(a.markdown[0].value, "OFFLINE")
        a.text_input[0].set_value("synthetic-private")
        next(x for x in a.button if x.label == "Use for this session").click().run()
        self.assertFalse(a.exception)
        self.assertEqual(a.markdown[0].value, "READY")
        self.assertFalse(a.checkbox[0].value)
        next(
            x for x in a.button if x.label == "Clear personal credentials"
        ).click().run()
        self.assertFalse(a.exception)
        self.assertEqual(a.markdown[0].value, "OFFLINE")
