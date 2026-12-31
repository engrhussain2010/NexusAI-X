"""Run locally with python -m unittest. No external requests."""

import unittest
from unittest.mock import patch
from nexus import workspace as app, sources as db, analysis_net as net, literature as lit
from zipfile import ZipFile
from io import BytesIO


class NexusTests(unittest.TestCase):
    def test_citation_signals(self):
        def p(x, refs):
            return db.paper("fixture", x, "", aliases=[x], refs=refs)

        rows = [
            p("alpha", ["beta", "ref"]),
            p("beta", ["ref"]),
            p("third", ["alpha", "beta"]),
        ]
        edges = net.scores(rows, "alpha")[3]
        e = next(x for x in edges if x["a"] == 0 and x["b"] == 1)
        self.assertEqual(e["direct"], "1 → 2")
        self.assertEqual((e["shared_refs"], e["shared_citers"]), (1, 1))
        self.assertTrue(all(0 <= x["weight"] <= 1 for x in edges))

    def test_merge(self):
        a = db.cross(
            {
                "DOI": "10.1234/ABC",
                "title": ["Testing data"],
                "reference": [{"DOI": "10.1234/REF"}],
            }
        )
        b = db.alex(
            {
                "id": "https://openalex.org/W1",
                "doi": "https://doi.org/10.1234/abc",
                "title": "Testing data",
                "abstract_inverted_index": {"first": [0], "second": [1]},
            }
        )
        c = db.scholar(
            {
                "paperId": "example",
                "externalIds": {"DOI": "10.1234/abc"},
                "title": "Testing data",
                "citations": [{"paperId": "other"}],
            }
        )
        rows = db.merge([a, b, c])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["abstract"], "first second")
        self.assertEqual(rows[0]["refs"], ["10.1234/ref"])
        self.assertEqual(rows[0]["cited"], ["s2:other"])

    def test_sample(self):
        r = db.merge(db.sample())
        e = net.scores(r, "attention")[3]
        self.assertTrue(e)
        self.assertFalse(any(x["direct"] for x in e))
        bib, ris = lit.biblios(r, list(range(len(r))))
        self.assertEqual(bib.count("@misc"), 12)
        self.assertEqual(ris.count("ER  -"), 12)

    def test_exercise(self):
        events = []
        result = app.run_workflow(
            {"exercise": True},
            "exercise",
            [(1, "decay rate")],
            None,
            lambda a, m: events.append(a),
            False,
        )
        self.assertEqual(set(events), set(app.ROLES))
        self.assertTrue(result["results"][1]["output"]["check"])
        self.assertFalse(result["errors"])
        self.assertTrue(
            app.pdf_report(result["answer"], result["images"]).startswith(b"%PDF")
        )
        for fn in [app.word_report, app.ppt_report]:
            with ZipFile(BytesIO(fn(result["answer"], result["images"]))) as z:
                self.assertIsNone(z.testzip())

    def test_too_large(self):
        with patch.object(
            app, "_llm_once", side_effect=[RuntimeError("HTTP 413"), "ok"]
        ) as call:
            self.assertEqual(
                app.llm({"provider": "test", "model": "test"}, "test", "x" * 24000),
                "ok",
            )
            self.assertLess(len(call.call_args.args[2]), 5000)



class MonitorTests(unittest.TestCase):
    def test_states(self):
        from nexus.monitor import workflow_diagram
        logs=["Supervisor: Plan", "Research: Retrieve"]
        self.assertIn("Running",workflow_diagram(logs))
        self.assertIn("Waiting",workflow_diagram(logs))
        self.assertIn("Skipped",workflow_diagram(logs,finished=True))
        self.assertIn("× Failed",workflow_diagram(logs,failed=True))
        self.assertIn("! Review",workflow_diagram(logs+["Verify: Review needed"],finished=True))
    def test_handoff(self):
        recorded=[]
        result=app.run_workflow({"exercise":True},"exercise",[(1,"RC discharge")],None,lambda a,m:recorded.append(a),False)
        tools={r["tool"]:r for r in result["results"]}
        self.assertEqual(tools["rc"]["output"]["tau_s"],.5)
        self.assertEqual(tools["ode"]["args"]["k"],2)
        self.assertEqual(tools["data"]["output"]["plot_rows"],101)
        self.assertEqual(recorded[-1],"Report")
        self.assertIn("101 simulated points",result["answer"])

if __name__=="__main__":
    unittest.main()
