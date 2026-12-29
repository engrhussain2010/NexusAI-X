"""Session-only document search and evidence analysis for NexusAI-X."""

import re
import io
import hashlib
import json
import html
from collections import Counter
import pandas as pd
import numpy as np
import streamlit as st
from sklearn.feature_extraction.text import TfidfVectorizer


def ingest(files, reader):
    if len(files) > 8 or sum(f.size for f in files) > 40 * 1024**2:
        raise ValueError("Select up to eight PDFs, at most 40 MB combined.")
    pages, names, seen = [], {}, set()
    digest = hashlib.sha256()
    for f in files:
        if f.size > 15 * 1024**2:
            raise ValueError(f"{f.name} exceeds 15 MB.")
        raw = f.getvalue()
        key = hashlib.sha256(raw).digest()
        if key in seen:
            continue
        seen.add(key)
        digest.update(key + f.name.encode())
        doc = f"D{len(names)+1}"
        names[doc] = f.name
        try:
            group = reader(raw)
        except Exception as err:
            raise ValueError(f"{f.name} — {err}") from err
        pages.extend((f"{doc} p. {n}", t) for n, t in group)
        if len(pages) > 300:
            raise ValueError("Use at most 300 pages across the selected PDFs.")
    return pages, names, digest.hexdigest()


def label(n):
    return str(n) if str(n).startswith("D") else f"D1 p. {n}"


def rank(texts, query):
    try:
        v = TfidfVectorizer(
            stop_words="english",
            ngram_range=(1, 2),
            max_features=35000,
            sublinear_tf=True,
        )
        matrix = v.fit_transform(texts)
        return (matrix @ v.transform([query]).T).toarray().ravel()
    except ValueError:
        return np.zeros(len(texts))


def passages(pages, query):
    chunks = [
        (label(n), t[i : i + 1100].strip())
        for n, t in pages
        for i in range(0, len(t), 960)
        if t[i : i + 1100].strip()
    ]
    if not chunks:
        return []
    scores = rank([t for _, t in chunks], str(query))
    order = sorted(range(len(chunks)), key=lambda i: -scores[i])
    chosen = {}
    for i in order:
        chosen.setdefault(chunks[i][0].split()[0], i)
    selection = list(chosen.values())
    selection.extend(i for i in order if i not in chosen.values() and scores[i] > 0)
    return [
        dict(ref=chunks[i][0], text=chunks[i][1], score=round(float(scores[i]), 5))
        for i in selection[:10]
    ]


def formatted(hits, limit=1100):
    return "\n\n".join(f"[{h['ref']}] {h['text'][:limit]}" for h in hits)


def check_pages(hits, pages):
    originals = {label(n): text for n, text in pages}
    return [
        dict(
            item=h["ref"],
            status=(
                "Verified"
                if h["text"] and h["text"] in originals.get(h["ref"], "")
                else "Correction required"
            ),
            detail="Exact excerpt and page check only. "
            + (
                "No query terms matched. Inspect manually."
                if not h["score"]
                else "Interpretation requires human review."
            ),
        )
        for h in hits
    ]


def title_key(t):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", str(t))).casefold().split())


def transient(err):
    return bool(
        re.search(
            r"timeout|timed out|network request failed|HTTP (?:408|50[0234])\b",
            str(err),
            re.I,
        )
    )


def audit(answer, hits):
    known = {h["ref"] for h in hits}
    cited = set(re.findall(r"\[(D\d+ p\. \d+)\]", answer))
    return sorted(cited & known), sorted(cited - known)


FIELDS = {
    "Antenna & RF": {
        "Frequency": r"\b(?:ghz|mhz|thz)\b",
        "Gain": r"\bgain\b|dbi",
        "Bandwidth": r"bandwidth|\bBW\b",
        "ECC": r"\becc\b|envelope correlation",
        "Dimensions": r"dimensions|footprint|\bmm\b",
        "Polarization": r"polariz|polarisa|axial ratio",
    },
    "Energy storage": {
        "Electrolyte": r"electrolyte|koh",
        "Capacitance": r"capacitance|F/g",
        "Current density": r"current density|A/g",
        "Retention": r"retention|cycling stability",
        "Energy density": r"energy density|Wh/kg",
    },
    "Fuel cells": {
        "Temperature": r"°C|temperature",
        "ASR": r"\basr\b|area.specific resistance",
        "Conductivity": r"conductivity",
        "Impedance": r"impedance|\beis\b",
        "Composition": r"composition|doping",
    },
    "Fluid mechanics": {
        "Model": r"newtonian|navier|constitutive",
        "Boundary conditions": r"boundary condition|no.slip",
        "Solver": r"solver|runge|finite (?:element|difference|volume)",
        "Validation": r"validation|benchmark|convergence",
        "Transport": r"nusselt|pressure|heat transfer",
    },
    "General research": {
        "Method": r"method|approach|experiment",
        "Data": r"sample|dataset|observations",
        "Result": r"found|results|observed|achieved",
        "Validation": r"validation|replicat|uncertainty",
    },
}
DOMAIN = {
    "Antenna & RF": r"\bantenna|mimo|dipole|dBi",
    "Energy storage": r"supercapacitor|capacitance|battery",
    "Fuel cells": r"fuel cell|sofc|cathode",
    "Fluid mechanics": r"peristaltic|navier|fluid flow|reynolds",
}
LIMIT = r"\blimitations?\b|future (?:work|research|studies)|remains? (?:unclear|unknown)|further (?:research|investigation)"


def corpus(pages, names, papers):
    docs = {}
    for n, t in pages:
        ref = label(n)
        d = ref.split()[0]
        docs.setdefault(d, dict(title=names.get(d, d), source="PDF", parts=[]))[
            "parts"
        ].append((ref, t))
    for i, p in enumerate(
        sorted(papers, key=lambda p: p.get("year") or 0, reverse=True), 1
    ):
        abstract = p.get("record", {}).get("abstract") or ""
        docs[f"R{i}"] = dict(
            title=p["title"],
            source=p.get("doi", ""),
            year=p.get("year"),
            parts=[(f"R{i} abstract", abstract)] if abstract else [],
        )
    return docs


def snippets(doc):
    for ref, t in doc["parts"]:
        for s in re.split(r"(?<=[.?!])\s+", " ".join(t.split())):
            if len(s) > 12:
                yield ref, s


def compare(docs, field):
    rows = []
    for d, doc in docs.items():
        row = {
            "ID": d,
            "Document": doc["title"],
            "Year": doc.get("year") or "—",
            "Source": doc["source"],
        }
        for key, pat in {**FIELDS[field], "Limitations": LIMIT}.items():
            row[key] = (
                "Not reported in available text" if doc["parts"] else "Metadata only"
            )
            for ref, s in snippets(doc):
                m = re.search(pat, s, re.I)
                if m:
                    a = max(0, m.start() - 75)
                    row[key] = (
                        f"[{ref}] "
                        + ("…" if a else "")
                        + s[a : a + 215]
                        + ("…" if a + 215 < len(s) else "")
                    )
                    break
        rows.append(row)
    return pd.DataFrame(rows).replace(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", regex=True)


def novelty(docs, question):
    items = [
        (ref, s[:750])
        for doc in docs.values()
        for ref, s in snippets(doc)
        if len(s.split()) >= 3
    ][:25000]
    if not items or not question.strip():
        return []
    scores = rank([s for _, s in items], question)
    found = {}
    for i in np.argsort(-scores):
        if scores[i] <= 0 or len(found) >= 5:
            break
        ref, s = items[i]
        found.setdefault(
            ref.split()[0],
            dict(Source=ref, Overlap=round(float(scores[i]), 3), Passage=s),
        )
    return list(found.values())


def safe(df):
    return df.apply(
        lambda col: col.map(
            lambda x: (
                "'" + x if isinstance(x, str) and re.match(r"^\s*[=+@-]", x) else x
            )
        )
    )


def exports(df):
    from docx import Document
    from docx.shared import Pt, Inches

    clean = safe(df)
    yield "CSV", clean.to_csv(index=False).encode("utf-8-sig"), "csv"
    x = io.BytesIO()
    clean.to_excel(x, index=False, engine="openpyxl")
    yield "Excel", x.getvalue(), "xlsx"
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(12)
    for i, rec in enumerate(df.to_dict("records")):
        if i:
            doc.add_page_break()
        h = doc.add_paragraph().add_run(f"{rec['ID']}   {rec['Document']}")
        h.bold = True
        h.font.size = Pt(16)
        doc.add_paragraph(
            "Candidate excerpts. Check the original source before quoting."
        )
        table = doc.add_table(rows=0, cols=2)
        table.style = "Table Grid"
        table.columns[0].width = Inches(1.45)
        table.columns[1].width = Inches(4.55)
        for k, v in list(rec.items())[2:]:
            a, b = table.add_row().cells
            a.text = k
            b.text = str(v).replace("*", "")
    out = io.BytesIO()
    doc.save(out)
    yield "Word", out.getvalue(), "docx"
    yield "LaTeX", clean.melt(
        id_vars=["ID"], var_name="Field", value_name="Excerpt"
    ).sort_values("ID", kind="stable").to_latex(
        index=False, escape=True, longtable=True, column_format="p{1cm}p{3cm}p{9cm}"
    ).encode(), "tex"


def figure(x, y, xlabel, ylabel, kind, color, fmt, dpi):
    from matplotlib.figure import Figure
    from matplotlib import rc_context

    with rc_context(
        {
            "svg.fonttype": "none",
            "pdf.fonttype": 42,
            "font.size": 10,
            "text.parse_math": False,
        }
    ):
        fig = Figure(figsize=(5.5, 3.55), layout="constrained")
        ax = fig.subplots()
        if kind == "Bars":
            ax.bar(x, y, width=0.68, color=color)
        elif kind == "Scatter":
            ax.scatter(x, y, c=color, s=22, alpha=0.8)
        else:
            ax.plot(x, y, color=color, lw=1.7)
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", color="#dee6f0", lw=0.6)
        ax.set_axisbelow(True)
        ax.set_xlabel(xlabel)
        ax.set_ylabel(ylabel)
        if isinstance(x[0], str):
            ax.tick_params(axis="x", rotation=45 if len(x) > 6 else 0)
            if len(x) > 14:
                ax.set_xticks(range(0, len(x), max(1, len(x) // 9)))
        b = io.BytesIO()
        fig.savefig(b, format=fmt, dpi=dpi, facecolor="white")
        fig.clear()
        return b.getvalue()


def plot_panel(res, df):
    options = {}
    if res.get("years"):
        years = sorted(res["years"])
        options["Publications by year"] = (
            [str(y) for y in years],
            [res["years"][y] for y in years],
            "Publication year",
            "Retrieved publications",
        )
    counts = Counter(h["ref"].split()[0] for h in res.get("hits", []))
    if counts:
        options["Retrieved passages"] = (
            sorted(counts),
            [counts[d] for d in sorted(counts)],
            "Document",
            "Retrieved passages",
        )
    if res["checks"]:
        c = Counter(v["status"] for v in res["checks"])
        options["Review outcomes"] = (
            [s.replace(" ", "\n") for s in c],
            list(c.values()),
            "Check outcome",
            "Checks",
        )
    if df is not None and len(df.select_dtypes("number").columns) >= 2:
        options["CSV measurements"] = None
    if not options:
        return
    with st.expander("Publication figures · PNG, SVG and PDF"):
        choice = st.selectbox("Figure data", list(options))
        if options[choice] is None:
            columns = list(df.select_dtypes("number").columns)
            left, right = st.columns(2)
            a = left.selectbox("Horizontal variable", columns)
            b = right.selectbox("Vertical variable", columns, index=1)
            data = df[[a, b]].replace([np.inf, -np.inf], np.nan).dropna()
            if data.empty:
                st.warning("No paired finite values.")
                return
            x, y = data.iloc[:, 0].tolist(), data.iloc[:, 1].tolist()
            st.caption(
                f"{len(x)} paired rows in file order. Missing or nonfinite pairs excluded."
            )
            kind = st.radio("Plot", ["Scatter", "Line"], horizontal=True)
        else:
            x, y, a, b = options[choice]
            kind = "Bars"
        left, right = st.columns(2)
        a = left.text_input("X label", a, max_chars=65)
        b = right.text_input("Y label", b, max_chars=65)
        color = left.color_picker("Series color", "#086ba4")
        dpi = right.selectbox("PNG resolution (dpi)", [300, 600, 1200])
        st.image(figure(x, y, a, b, kind, color, "png", 120), width=570)
        if st.button("Prepare figure files"):
            for col, fmt in zip(st.columns(3), ("png", "svg", "pdf")):
                col.download_button(
                    fmt.upper(),
                    figure(x, y, a, b, kind, color, fmt, dpi if fmt == "png" else 150),
                    "NexusAI-X_figure." + fmt,
                    (
                        "image/" + fmt
                        if fmt == "png"
                        else "image/svg+xml" if fmt == "svg" else "application/pdf"
                    ),
                    on_click="ignore",
                )


def report_lines(res):
    lines = []
    for d, name in res.get("names", {}).items():
        lines.append(f"{d} — {name}")
    if res.get("hits"):
        lines.append(
            "Retrieved page excerpts · exact text locations, interpretation requires review"
        )
        lines.extend(f"[{h['ref']}] {h['text'][:330]}" for h in res["hits"])
    lines.extend(res.get("screen", []))
    if res.get("history"):
        lines.append(f"Automatic rechecks performed — {len(res['history'])-1}")
    return lines


def dashboard(res, pages, papers, df):
    checks = res["checks"]
    hits = res.get("hits", [])
    issues = [c for c in checks if c["status"] not in ("Verified", "Verified metadata")]
    doi = [c for c in checks if "title" in c]
    verified = {c["item"].lower() for c in doi if c["status"] == "Verified metadata"}
    st.markdown(
        """<style>
    .st-key-evidenceboard {background:white;border-radius:16px;border:1px solid #c9d9e9;padding:1.15rem;box-shadow:0 4px 16px #0e315808}
    .st-key-evidenceboard [data-testid=stMetric]{background:#edf6fc;border-radius:10px;padding:12px 16px;border-left:4px solid #1962a6}
    .st-key-evidenceboard [data-testid=stMetricValue]{color:#113761;font-weight:650}
    .st-key-evidenceboard [data-testid=stColumn]:nth-child(2) [data-testid=stMetric]{border-color:#0f9589}
    .st-key-evidenceboard [data-testid=stColumn]:nth-child(3) [data-testid=stMetric]{border-color:#7853bc}
    .st-key-evidenceboard [data-testid=stColumn]:nth-child(4) [data-testid=stMetric]{border-color:#dd9237}
    [data-testid=stCaptionContainer] p{color:#415870!important}
    </style>""",
        unsafe_allow_html=True,
    )
    with st.container(key="evidenceboard"):
        st.markdown("#### Evidence dashboard")
        cols = st.columns(4)
        cols[0].metric("PDFs searched", len(set(h["ref"].split()[0] for h in hits)))
        cols[1].metric("Passages", len(hits))
        cols[2].metric(
            "DOI & title", f"{len(verified)} / {len(papers)}" if papers else "—"
        )
        cols[3].metric("Checks to review", len(issues) if checks else "—")
        st.caption(
            "A match confirms the source location or bibliographic fields. Read the original before relying on a claim."
        )
        if res["errors"]:
            st.warning("A tool reported an error. See the Verification center below.")
        if issues:
            st.warning(issues[0]["detail"])
        if hits:
            if any(not h["score"] for h in hits):
                st.info(
                    "Some PDFs had no matching terms. Fallback passages are marked below. Refine the question before drawing conclusions."
                )
            st.caption(
                f"{len(res['matched'])} distinct page references in the response matched retrieved pages. {len(res['unknown'])} outside the retrieved set."
            )
            with st.expander("Inspect retrieved evidence"):
                for h in hits:
                    st.text(
                        f"[{h['ref']}]  "
                        + res["names"].get(h["ref"].split()[0], "Sample")
                        + "  ·  "
                        + ("query match" if h["score"] else "fallback passage")
                    )
                    st.text(h["text"])
        if len(res["history"]) > 1:
            with st.expander("Review and correction history"):
                st.json(res["history"])
        if papers:
            total = sum(len(it["output"].get("papers", [])) for it in res["results"])
            keyed = sum(
                bool(p.get("doi"))
                for it in res["results"]
                for p in it["output"].get("papers", [])
            )
            st.caption(
                f"{total} retrieved · {len(papers)} distinct DOIs · {keyed-len(papers)} duplicate DOI rows · {total-keyed} without DOI"
            )
        st.download_button(
            "Download evidence audit",
            json.dumps(
                {
                    k: res.get(k)
                    for k in (
                        "task",
                        "names",
                        "history",
                        "checks",
                        "errors",
                        "hits",
                        "matched",
                        "unknown",
                        "links",
                        "literature_options",
                    )
                },
                ensure_ascii=False,
                indent=2,
                default=str,
            ),
            "NexusAI-X_audit.json",
            "application/json",
        )
    docs = corpus(pages if hits else [], res["names"], papers)
    if docs:
        with st.expander(
            "Literature comparison · research gaps & novelty", expanded=True
        ):
            scope = " ".join(
                [res["task"]]
                + [
                    d["title"]
                    + " "
                    + (
                        " ".join(t[:1200] for _, t in d["parts"][:8])[:5000]
                        if d["parts"]
                        else ""
                    )
                    for d in docs.values()
                ]
            )
            scores = {k: len(re.findall(pat, scope, re.I)) for k, pat in DOMAIN.items()}
            auto = (
                max(scores, key=scores.get)
                if any(scores.values())
                else "General research"
            )
            field = st.selectbox(
                "Comparison discipline", list(FIELDS), index=list(FIELDS).index(auto)
            )
            table = compare(docs, field)
            st.caption(
                "PDFs in upload order, followed by Crossref records newest first. A paper can appear in both sets. Cells show the first matching excerpt, which may discuss prior work. Check units and experimental conditions."
            )
            st.dataframe(table, hide_index=True)
            if st.button("Prepare comparison downloads"):
                for col, (name, raw, ext) in zip(st.columns(4), exports(table)):
                    col.download_button(
                        name, raw, "NexusAI-X_comparison." + ext, on_click="ignore"
                    )
            st.markdown("##### Research gaps in this sample")
            available = table[table["Limitations"] != "Metadata only"]
            gaps = available[available["Limitations"].str.startswith("[")]
            lines = [
                f"Research screening — {field}. Coverage refers to matching terms in available text only."
            ]
            if len(available):
                coverage = {
                    k: int(available[k].str.startswith("[").sum())
                    for k in FIELDS[field]
                }
                st.caption(
                    "Documents with matching terms · "
                    + "  |  ".join(
                        f"{k} {n}/{len(available)}" for k, n in coverage.items()
                    )
                )
                for k, n in sorted(coverage.items(), key=lambda item: item[1]):
                    if n < len(available):
                        lines.append(
                            f"Candidate question — Do comparable studies use the same methods and conditions to assess {k.lower()}? Matching terms occurred in {n} of {len(available)} text sources. Check synonyms and full texts."
                        )
                        st.info(lines[-1])
                        break
                if len(gaps):
                    st.dataframe(gaps[["ID", "Limitations"]], hide_index=True)
                    lines.extend(gaps["Limitations"].tolist())
                else:
                    st.caption(
                        "No explicit limitation phrases matched. This does not establish a research gap."
                    )
                q = st.text_area(
                    "Proposed contribution",
                    key="proposal_" + res["run_id"],
                    value=res["task"][:500],
                    max_chars=1200,
                    help="Local comparison. Describe the method and what is new.",
                )
                matches = novelty(docs, q)
                if matches:
                    st.dataframe(pd.DataFrame(matches), hide_index=True)
                    lines.append("Proposed contribution — " + q)
                    lines.extend(
                        f"{m['Source']} · lexical overlap {m['Overlap']} — {m['Passage'][:230]}"
                        for m in matches
                    )
                else:
                    st.caption("No matching terms found. Try more specific keywords.")
                st.caption(
                    "Overlap is TF–IDF cosine similarity with the closest available sentence per source. Low overlap cannot establish novelty."
                )
                lines.append(
                    "Similarity is lexical. This screen cannot establish novelty or field-wide gaps."
                )
            else:
                st.info(
                    "No abstracts available. Upload full-text PDFs to compare methods, limitations and prior contributions."
                )
            res["screen"] = lines
    plot_panel(res, df)
