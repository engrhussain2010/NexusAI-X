from unittest import TestCase
from unittest.mock import patch
from io import BytesIO
from zipfile import ZipFile
from nexus import workspace as app, evidence as ev, monitor


class Evidence(TestCase):
    def setUp(self):
        self.pages = [
            ("D1 p. 2", "Peak antenna gain was 9 dBi at 7 GHz."),
            (
                "D2 p. 2",
                "The antenna gain was 6 dBi. Future work should assess stability.",
            ),
        ]

    def test_pdf(self):
        hits = ev.passages(self.pages, "antenna gain")
        self.assertEqual(len(hits), 2)
        self.assertTrue(
            all(h["status"] == "Verified" for h in ev.check_pages(hits, self.pages))
        )
        self.assertEqual(
            ev.audit("[D1 p. 2] [D2 p. 4]", hits), (["D1 p. 2"], ["D2 p. 4"])
        )
        hits[0]["text"] = "Wrong"
        self.assertEqual(
            ev.check_pages(hits, self.pages)[0]["status"], "Correction required"
        )

    def test_local(self):
        r = app.run_workflow(
            {"offline": True}, "antenna", self.pages, None, lambda *a: None, False
        )
        self.assertEqual(len(r["matched"]), 2)
        self.assertNotIn("retry", str(r["links"]))

    def test_ai_context(self):
        with patch.object(
            app, "llm", side_effect=['{"steps":[]}', "Test [D3 p. 1]"]
        ) as llm:
            r = app.run_workflow({}, "gain", self.pages, None, lambda *a: None, False)
            for n, t in self.pages:
                self.assertIn(n, llm.call_args.args[2])
            self.assertIn("Citation warning", r["answer"])

    def run_doi(self, results):
        logs = []
        row = dict(doi="10.0000/example", title="Example")
        with patch.object(
            app, "llm", side_effect=['{"steps":[]}', "test"]
        ), patch.object(app, "search_literature", return_value=[row]), patch.object(
            app, "lookup_doi", side_effect=results
        ) as look, patch.object(
            app.time, "sleep"
        ):
            r = app.run_workflow(
                {}, "test", [], None, lambda a, m: logs.append(a + ": " + m)
            )
            return (
                r,
                monitor.workflow_diagram(logs, finished=True, links=r["links"]),
                look.call_count,
            )

    def test_success(self):
        r, h, n = self.run_doi(
            [RuntimeError("HTTP 503"), dict(doi="10.0000/example", title="Example")]
        )
        self.assertEqual(n, 2)
        self.assertIn("↩ Retry", h)
        self.assertIn("✓ Verified", h)
        self.assertNotIn("! Review", h)
        self.assertEqual(len(r["history"]), 2)

    def test_stop(self):
        r, h, n = self.run_doi([TimeoutError("timed out")] * 3)
        self.assertEqual(n, 3)
        self.assertIn("! Review", h)
        self.assertEqual(r["checks"][0]["status"], "Unverified")

    def test_mismatch(self):
        r, h, n = self.run_doi([dict(doi="10.0000/example", title="different")])
        self.assertEqual(n, 1)
        self.assertNotIn("↩ Retry", h)
        self.assertEqual(r["checks"][0]["status"], "Correction required")

    def test_quota(self):
        r, h, n = self.run_doi([app.RateLimitError(5)])
        self.assertEqual(n, 1)
        self.assertNotIn("↩ Retry", h)

    def test_exports(self):
        docs = ev.corpus(self.pages, {}, [])
        df = ev.compare(docs, "Antenna & RF")
        self.assertIn("9 dBi", df["Gain"][0])
        self.assertIn("D2 p. 2", df["Limitations"][1])
        self.assertTrue(ev.novelty(docs, "antenna"))
        files = {ext: d for _, d, ext in ev.exports(df)}
        self.assertEqual(len(files), 4)
        for k in ["docx", "xlsx"]:
            self.assertIsNone(ZipFile(BytesIO(files[k])).testzip())

    def test_plots(self):
        for fmt, header in [("png", b"\x89PNG"), ("pdf", b"%PDF"), ("svg", b"<?xml")]:
            self.assertTrue(
                ev.figure(
                    [1, 2], [2, 4], "X", "Y", "Line", "#004488", fmt, 300
                ).startswith(header)
            )
