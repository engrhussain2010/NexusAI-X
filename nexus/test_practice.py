import unittest
from unittest.mock import patch
from xml.etree import ElementTree
from nexus import workspace as app, practice, graph


class Examples(unittest.TestCase):
    def test_every_role(self):
        self.assertEqual(set(app.ROLES), set(practice.EXAMPLES))
        for role, (q, _) in practice.EXAMPLES.items():
            with self.subTest(role=role), patch.object(
                app, "llm", side_effect=AssertionError("remote inference")
            ):
                cfg, pages, df = practice.inputs(role)
                events = []
                r = app.run_workflow(
                    cfg, q, pages, df, lambda a, m: events.append(a), False
                )
                self.assertIn(role, events)
                self.assertFalse(r["errors"])
                out = r["results"][0]["output"]
                if role == "Math":
                    self.assertEqual(out["result"], "6*x + 2")
                if role == "Engineering":
                    self.assertEqual(out["tau_s"], 0.5)
                if role == "Research":
                    self.assertIn("500 µF", out["excerpts"])
                if role == "Data":
                    self.assertAlmostEqual(out["slope"], 2)
                if role == "Simulation":
                    self.assertTrue(out["check"])

    def test_pulse(self):
        states = {a: ("good", "Done") for a in app.ROLES}
        links = [("Supervisor", "Research", "assign"), ("Research", "Verify", "review")]
        raw = graph.render(states, links, pulse=[links[-1]], interactive=True)
        ElementTree.fromstring(raw)
        self.assertEqual(raw.count(b"<animateMotion"), 1)
        self.assertEqual(raw.count(b"data-role="), 8)
        self.assertNotIn(b"<animateMotion", graph.render(states, links))
