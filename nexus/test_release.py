import unittest
import io, zipfile
from docx import Document
from nexus import manuscript as m, figures as f


class Release(unittest.TestCase):
    refs = ["Demonstration A, 2025.", "Demonstration B, 2026."]
    text = "Test 50% [1].\n\nOther scenario [2]."

    def test_citations(self):
        for bad in ["Only [1]", "[3] [1] [2]", "[2] [1]", "[1,2]"]:
            with self.assertRaises(ValueError):
                m.validate(bad, self.refs)
        self.assertEqual(len(m.validate(self.text, self.refs)), 2)

    def test_official_styles(self):
        sample = Document()
        sample.add_paragraph("Example text")
        b = io.BytesIO()
        sample.save(b)
        new = Document(
            io.BytesIO(
                m.word(
                    "Sample",
                    "journal",
                    self.text.splitlines(),
                    self.refs,
                    b.getvalue(),
                    {"title": "Title"},
                )
            )
        )
        self.assertEqual(new.paragraphs[0].style.name, "Title")
        self.assertNotIn("Example text", [p.text for p in new.paragraphs])
        self.assertTrue(new.paragraphs[-1].text.startswith("[2]"))

    def test_tex(self):
        for kind in ("conference", "journal"):
            data = m.overleaf("RF & 50% / Ω", kind, self.text.splitlines(), self.refs)
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                s = z.read("main.tex").decode()
                self.assertIn("[" + kind + "]{IEEEtran}", s)
                self.assertIn(r"\cite{source2}", s)
                self.assertIn(r"\%", s)
                self.assertIn(r"\bibitem{source2}", z.read("references.tex").decode())

    def test_missing(self):
        with self.assertRaises(ValueError):
            m.draft(None, {}, "x", "journal", self.refs, ["text", ""], "")

    def test_plot(self):
        spec = dict(
            x=[1, 2, 3, 4, 5],
            y=[2, 4, 6, 8, 10],
            xlabel="X",
            ylabel="Y",
            color="#2563eb",
            title="Curve",
            style="Line",
            line="-",
            marker="o",
            smooth="Savitzky-Golay",
            win=5,
            legend="best",
            log=False,
            letter="a",
        )
        self.assertTrue(
            f.draw([spec, spec], "pdf", 100, "DejaVu Serif", 14, 3, True).startswith(
                b"%PDF"
            )
        )
