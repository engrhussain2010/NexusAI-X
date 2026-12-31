from unittest import TestCase
from unittest.mock import patch
import pandas as pd
from nexus import workspace as app
from nexus.graph import render
from xml.etree.ElementTree import fromstring


class Modes(TestCase):
    def run_case(self, mode, selected=None, manual=None, df=None, pages=None):
        events = []
        cfg = dict(mode=mode, offline=True, manual=manual or [])
        if selected is not None:
            cfg["selected"] = selected
        with patch.object(
            app, "llm", side_effect=AssertionError("offline AI request")
        ), patch.object(
            app,
            "search_literature",
            side_effect=AssertionError("offline database request"),
        ):
            r = app.run_workflow(
                cfg,
                "Review methods",
                pages or [],
                df,
                lambda a, m: events.append(a),
                True,
            )
        self.assertFalse(r["errors"])
        self.assertTrue(all(a in events and b in events for a, b, _ in r["links"]))
        fromstring(render({a: ("good", "Done") for a in app.ROLES}, r["links"]))
        return r, set(events)

    def test_custom(self):
        r, events = self.run_case(
            "Custom Agents",
            ["Math"],
            [
                dict(
                    tool="math",
                    args={"operation": "differentiate", "expression": "x**2"},
                )
            ],
            pages=[(1, "secret")],
        )
        self.assertEqual(events, {"Supervisor", "Math", "Verify", "Report"})
        self.assertEqual(r["results"][0]["output"]["result"], "2*x")

    def test_review(self):
        r, events = self.run_case(
            "Comprehensive Research",
            pages=[
                (
                    7,
                    "The model equation is y = 5. The device measured accuracy was 90%. The simulation uses a solver.",
                )
            ],
        )
        self.assertEqual(events, set(app.ROLES))
        self.assertEqual(len(r["findings"]), 4)
        for row in r["findings"].values():
            self.assertIn("D1 p. 7", row["passages"][0])
        self.assertEqual([x["tool"] for x in r["results"]], ["pdf"])

    def test_missing(self):
        r, events = self.run_case(
            "Comprehensive Research", pages=[(1, "Short introduction only.")]
        )
        self.assertFalse(any(f["available"] for f in r["findings"].values()))

    def test_regression(self):
        r, events = self.run_case(
            "Custom Agents",
            ["Data"],
            [dict(tool="fit", args=dict(x="x", y="y"))],
            pd.DataFrame(dict(x=[0, 1, 2], y=[1, 3, 5])),
        )
        self.assertAlmostEqual(r["results"][0]["output"]["slope"], 2)

    def test_logistic(self):
        r, e = self.run_case(
            "Custom Agents",
            ["Simulation"],
            [dict(tool="logistic", args=dict(rate=0.1, y0=1, capacity=10, end=20))],
        )
        self.assertTrue(1 < r["results"][0]["output"]["final_value"] < 10)

    def test_auto(self):
        r, e = self.run_case("Intelligent Auto", pages=[(4, "A sample text")])
        self.assertEqual(e, {"Supervisor", "Research", "Verify", "Report"})

    def test_custom_planner_exclusions(self):
        cfg = dict(mode="Custom Agents", selected=["Math"])
        events = []
        with patch.object(
            app,
            "llm",
            side_effect=[
                '{"steps":[{"tool":"literature","args":{}},{"tool":"math","args":{"expression":"2+3"}}]}',
                "Five.",
            ],
        ), patch.object(app, "search_literature") as search:
            r = app.run_workflow(
                cfg,
                "Evaluate 2+3",
                [(1, "private")],
                None,
                lambda a, m: events.append(a),
                True,
            )
            search.assert_not_called()
        self.assertNotIn("Research", events)
        self.assertEqual(r["results"][0]["output"]["result"], "5")

    def test_comprehensive_no_invented_model(self):
        with patch.object(
            app,
            "llm",
            side_effect=[
                '{"steps":[{"tool":"ode","args":{"k":5,"end":7,"y0":30}}]}',
                "No parameters.",
            ],
        ):
            r = app.run_workflow(
                dict(mode="Comprehensive Research"),
                "Review this paper",
                [(2, "A short abstract.")],
                None,
                lambda a, m: None,
                False,
            )
        self.assertEqual([x["tool"] for x in r["results"]], ["pdf"])
        self.assertFalse(r["findings"]["Simulation"]["available"])
