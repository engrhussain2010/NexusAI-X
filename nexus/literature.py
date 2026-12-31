import io, re, json, hashlib, math, datetime
from pathlib import Path
from collections import Counter
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from nexus.sources import doi, merge, sample, retrieve
from nexus.analysis_net import scores, layout
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor

chart = components.declare_component(
    "nexus_map", path=str(Path(__file__).with_name("canvas"))
)
palette = [
    "#015c89",
    "#047464",
    "#924489",
    "#984400",
    "#4855ac",
    "#9a2654",
    "#28632e",
    "#46576a",
]


def safe(v):
    return (
        "'" + v
        if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@"))
        else v
    )


def downloads(frame, name):
    df = frame.apply(lambda c: c.map(safe))
    buf = io.BytesIO()
    df.to_excel(buf, index=False, engine="openpyxl")
    a, b = st.columns(2)
    a.download_button(
        name + " · CSV",
        df.to_csv(index=False).encode("utf-8-sig"),
        name + ".csv",
        "text/csv",
    )
    b.download_button(
        name + " · Excel",
        buf.getvalue(),
        name + ".xlsx",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


def biblios(rows, ids):
    bib = []
    ris = []
    for i in ids:
        p = rows[i]
        d = {
            "title": p["title"],
            "author": p["authors"].replace(", ", " and "),
            "year": p["year"],
            "doi": p["doi"],
            "url": p["url"],
            "abstract": p["abstract"],
            "howpublished": p["venue"],
        }

        def esc(s):
            return re.sub(
                r"([&%$#_])",
                r"\\\1",
                str(s).replace("{", "").replace("}", "").replace(chr(92), ""),
            )

        bib.append(
            "@misc{Nexus"
            + str(i + 1)
            + ",\n"
            + ",\n".join("  " + k + " = {" + esc(v) + "}" for k, v in d.items() if v)
            + "\n}"
        )
        fields = [
            ("TI", p["title"]),
            *[("AU", a) for a in p["authors"].split(", ")],
            ("PY", p["year"]),
            ("DO", p["doi"]),
            ("UR", p["url"]),
            ("AB", p["abstract"]),
            ("T2", p["venue"]),
        ]
        ris.append(
            "TY  - GEN\n"
            + "".join(k + "  - " + str(v) + "\n" for k, v in fields if v)
            + "ER  - "
        )
    return (
        "\n\n".join(bib),
        "\r\n".join(("\n\n".join(ris) + "\n").splitlines()) + "\r\n",
    )


def pdf_map(nodes, edges, seed, event):
    b = io.BytesIO()
    c = Canvas(b, pagesize=(940, 600))
    xy = {
        i: (x, 550 - y)
        for i, x, y in event["positions"]
        if isinstance(x, (float, int))
        and isinstance(y, (float, int))
        and abs(x) + abs(y) < 100000
    }
    c.setTitle("NexusAI-X literature map")
    c.setFont("Helvetica-Bold", 16)
    c.drawString(20, 577, "NexusAI-X   /   Scientific literature network")
    c.setFont("Helvetica", 10)
    c.drawString(
        20,
        558,
        "Solid = direct citation     Dashed = shared references or citers     Dotted = inferred similarity     Orange ring = reference",
    )
    c.rect(0, 0, 940, 550, stroke=1)
    for e in edges:
        if e["a"] not in xy or e["b"] not in xy:
            continue
        shared = e["coupling"] or e["cocitation"]
        c.setStrokeColor(
            HexColor("#184d86" if e["direct"] else "#058879" if shared else "#8063a7")
        )
        c.setDash([] if e["direct"] else [9, 4] if shared else [3, 4])
        c.setLineWidth(1 + 5 * e["weight"])
        c.line(*xy[e["a"]], *xy[e["b"]])
    c.setDash([])
    for a in nodes:
        i = a["i"]
        if i not in xy:
            continue
        x, y = xy[i]
        c.setLineWidth(3)
        c.setStrokeColor(HexColor("#df8100"))
        if i == seed:
            c.circle(x, y, a["r"] + 8)
        c.setFillColor(HexColor(a["color"]))
        c.setStrokeColor(HexColor("#08293b" if i == event["focus"] else "#ffffff"))
        c.circle(x, y, a["r"], fill=1)
        c.setFillColorRGB(1, 1, 1)
        c.drawCentredString(x, y - 3, str(i + 1))
        if len(nodes) <= 14:
            c.setFillColorRGB(0.08, 0.15, 0.25)
            c.drawCentredString(x, y - a["r"] - 18, a["short"])
    c.save()
    return b.getvalue()


def excerpt(p, pattern):
    return next(
        (
            s[:370]
            for s in re.split(r"(?<=[.!?])\s+", p["abstract"])
            if re.search(pattern, s, re.I)
        ),
        "—",
    )


def dashboard(secret, read_pdf, word, pdf, ask, allowed):
    S = st.session_state
    st.subheader("Scientific Literature Network Visualization")
    st.write(
        "Search by topic, title or DOI. Select a publication to inspect its neighbors. Try the local example without credentials."
    )
    file = st.file_uploader(
        "Optional research PDF · extract a suggested search locally",
        type="pdf",
        key="seedfile",
    )
    hint = ""
    if file:
        try:
            t = read_pdf(file.getvalue())[0][1]
            hint = doi(t[:1700]) or " ".join(t.split()[:15])
        except Exception as e:
            st.error(str(e))
    q = st.text_input(
        "Search terms or DOI · check the extracted suggestion before sending",
        hint,
        key="q" + hashlib.md5(hint.encode()).hexdigest(),
        max_chars=350,
    ).strip()
    sources = st.multiselect(
        "Scholarly sources",
        ["Crossref", "OpenAlex", "Semantic Scholar", "PubMed"],
        default=["Crossref", "OpenAlex", "Semantic Scholar"],
    )
    online = st.checkbox(
        "Allow online search and expansion using the displayed query, selected titles and identifiers. PDF files stay local to this module."
    )
    n = st.select_slider("Results per source", options=[5, 10, 20, 40], value=10)
    keys = {
        "OpenAlex": secret("OPENALEX_API_KEY"),
        "Semantic Scholar": secret("S2_API_KEY"),
    }
    a, b = st.columns(2)

    def search(text, expand=""):
        with st.spinner("Retrieving and reconciling scholarly records…"):
            out, errors = retrieve(text, sources, n, keys, expand)
            if doi(text) and out and not expand:
                more, err = retrieve(out[0]["title"], sources, n, keys)
                out += more
                errors += err
            return out, errors

    if a.button(
        "Search literature", type="primary", disabled=not (online and q and sources)
    ):
        out, errors = search(q)
        S.net = merge(out)[:300]
        S.topic = out[0]["title"] if doi(q) and out else q
        S.note = errors
        S.example = False
        S.history = [q]
        S.revision = S.get("revision", 0) + 1
    if b.button("Explore 12 example papers"):
        S.net = merge(sample())
        S.topic = "BERT transformer attention language models"
        S.note = []
        S.example = True
        S.history = ["Local arXiv sample"]
        S.revision = S.get("revision", 0) + 1
    if "net" not in S:
        return
    if S.note:
        st.warning(
            " · ".join(sorted(set(S.note)))
            + ". Results may be incomplete. Check service credentials or reduce the request size."
        )
    rows = S.net
    if not rows:
        st.warning("No records returned. Try a shorter query or another source.")
        return
    if S.example:
        st.info(
            "Example papers use arXiv titles and preprint years only. No citation counts or references are assumed."
        )
    st.caption(
        "Search history • "
        + " → ".join(S.history)
        + "   |   Up to 300 papers per workspace. Source coverage varies."
    )
    words, methods, rel, links = scores(rows, S.topic)
    year = datetime.date.today().year
    yy = [p["year"] for p in rows if p["year"]] or [year]
    mx = max([p["count"] or 0 for p in rows] + [1])
    rev = str(S.revision)
    with st.expander("Filters and graph settings", expanded=True):
        a, b, c = st.columns(3)
        lo, hi = a.slider(
            "Publication years",
            min(yy),
            max(max(yy), min(yy) + 1),
            (min(yy), max(yy)),
            key="years" + rev,
        )
        minimum = b.number_input("Minimum citations", 0, mx, 0, key="cit" + rev)
        relevance = c.slider(
            "Minimum topic relevance", 0.0, 1.0, 0.0, 0.01, key="rel" + rev
        )
        fields = a.multiselect(
            "Discipline",
            sorted({f for p in rows for f in p["fields"]}),
            key="field" + rev,
        )
        threshold = b.slider(
            "Relationship threshold", 0.01, 1.0, 0.16, 0.01, key="thr" + rev
        )
        unknown = c.checkbox("Keep missing years or counts", True)
        size = a.selectbox("Node size", ["Relevance", "Citations"])
        color = b.selectbox("Node color", ["Cluster", "Year"])
        kind = c.selectbox(
            "Evidence",
            [
                "All links",
                "Direct citations",
                "Shared references",
                "Co-citation",
                "Inferred only",
            ],
        )
    ids = [
        i
        for i, p in enumerate(rows)
        if (lo <= p["year"] <= hi if p["year"] else unknown)
        and (
            p["count"] >= minimum if p["count"] is not None else unknown and not minimum
        )
        and rel[i] >= relevance
        and (not fields or set(fields) & set(p["fields"]))
    ]
    if not ids:
        st.info(
            "No papers match the filters. Widen the year range or reduce the minimum."
        )
        return
    seed = st.selectbox(
        "Reference publication",
        ids,
        format_func=lambda i: f"{i+1}  ·  {rows[i]['title']}",
        key="ref" + rev,
    )
    pool = set(ids)

    def include(e):
        return {
            "All links": True,
            "Direct citations": e["direct"],
            "Shared references": e["shared_refs"],
            "Co-citation": e["shared_citers"],
            "Inferred only": not (
                e["direct"] or e["shared_refs"] or e["shared_citers"]
            ),
        }[kind]

    edges = sorted(
        [
            e
            for e in links
            if e["a"] in pool
            and e["b"] in pool
            and e["weight"] >= threshold
            and include(e)
        ],
        key=lambda e: -e["weight"],
    )
    if len(edges) > 1800:
        st.warning(
            "Displaying and analyzing the 1,800 strongest qualifying edges. Increase the threshold for a more selective graph."
        )
        edges = edges[:1800]
    pos, groups = layout(ids, edges)
    labels = {}
    index = {}
    for k, group in enumerate(groups):
        label = ", ".join(
            x
            for x, _ in Counter(
                w for i in sorted(group) for w in words[i][:6]
            ).most_common(3)
        )
        for i in group:
            labels[i] = f"C{k+1} · {label}"
            index[i] = k
    nodes = []
    for i in ids:
        p = rows[i]
        v = (
            rel[i]
            if size == "Relevance"
            else math.log1p(p["count"] or 0) / math.log1p(mx)
        )
        hue = (
            palette[index[i] % 8]
            if color == "Cluster"
            else (
                "#586879"
                if not p["year"]
                else ["#30336c", "#344f97", "#00689d", "#007c81", "#15714e"][
                    int(4 * (p["year"] - min(yy)) / max(1, max(yy) - min(yy)))
                ]
            )
        )
        nodes.append(
            dict(
                i=i,
                xy=pos[i],
                r=round(
                    (13 + 20 * math.sqrt(v)) * min(1, max(0.48, (32 / len(ids)) ** 0.5))
                ),
                color=hue,
                short=p["title"][:21] + ("…" if len(p["title"]) > 21 else ""),
                group=labels[i],
                **{
                    k: p[k]
                    for k in [
                        "title",
                        "authors",
                        "year",
                        "count",
                        "abstract",
                        "url",
                        "doi",
                    ]
                },
            )
        )
    a, b, c, d = st.columns(4)
    for col, name, v in zip(
        (a, b, c, d),
        ["Publications", "Links", "Groups", "Direct links"],
        [len(ids), len(edges), len(groups), sum(bool(e["direct"]) for e in edges)],
    ):
        col.metric(name, v)
    st.caption(
        "Orange ring • reference     /     Solid blue • direct citation     /     Dashed teal • shared references or citers     /     Dotted purple • inferred similarity. Hover over links for evidence. Select PDF to prepare a download below."
    )
    if color == "Year":
        st.caption(
            "Older years appear in indigo, newer years in green. Gray indicates an unknown year."
        )
    sig = hashlib.sha256(
        json.dumps([nodes, edges, seed, S.history]).encode()
    ).hexdigest()
    event = chart(
        nodes=nodes,
        edges=edges,
        seed=seed,
        can=bool(online and sources and len(rows) < 300),
        sig=sig,
        key="netmap" + sig,
    )
    if event and event.get("pdf"):
        st.download_button(
            "Download graph PDF",
            pdf_map(nodes, edges, seed, event),
            "NexusAI-X_map.pdf",
            "application/pdf",
        )
    elif (
        event
        and event.get("nonce") != S.get("last_event")
        and online
        and sources
        and event.get("index") in pool
        and len(rows) < 300
    ):
        S.last_event = event["nonce"]
        p = rows[event["index"]]
        key = next(
            (a for a in p["aliases"] if a.startswith("https://openalex.org/")), ""
        )
        more, errors = search(p["title"], key)
        S.net = merge(rows + more)[:300]
        S.note = errors
        S.history.append(p["title"])
        S.revision += 1
        S["ref" + str(S.revision)] = event["index"]
        if len(S.net) == len(rows):
            S.note.append("No additional unique papers")
        st.rerun()
    with st.expander("Relationship evidence and scoring"):
        st.write(
            "Direct arrows run from citing to cited paper. Coupling compares reference sets. Co-citation compares citing sets. Both use intersection size divided by the geometric mean of set sizes. Text similarity blends TF–IDF cosine with latent semantic analysis when dimensions allow. Keywords and method terms use set overlap. Missing evidence contributes zero."
        )
        st.code(
            "Strength = 1 − product(1 − weight × signal)\nDirect .86   Coupling .68   Co-citation .68\nText .60     Keywords .25   Methods .22"
        )
        st.caption(
            "Heuristic scores are not probabilities. Louvain groups use the visible graph. Disconnected nodes may be singletons. Source identifiers may be incomplete. A missing edge does not establish absence of a citation."
        )
        if edges:
            ef = pd.DataFrame(edges)
            ef["a"] += 1
            ef["b"] += 1
            st.dataframe(ef, hide_index=True)
            st.download_button(
                "Export edge evidence", ef.to_csv(index=False), "edges.csv"
            )
    ordered = sorted(ids, key=lambda i: -(rows[i]["year"] or 0))
    st.subheader("Latest papers in this selection")
    st.caption(
        "Sorted by publication year. Methods are keyword matches. Findings and limitations are verbatim candidate sentences from abstracts. A dash means no matching evidence."
    )
    num = st.number_input(
        "Papers to compare",
        1,
        len(ids),
        min(10, len(ids)),
        key="num" + rev + str(len(ids)),
    )
    data = []
    for i in ordered:
        p = rows[i]
        data.append(
            {
                "ID": i + 1,
                "Year": p["year"],
                "Title": p["title"],
                "Method terms": ", ".join(methods[i]) or "—",
                "Findings excerpt": excerpt(
                    p, r"result|found|show|achiev|demonstrat|improv|outperform|observed"
                ),
                "Limitations excerpt": excerpt(
                    p, r"limitation|however|further work|remains|future work|unclear"
                ),
                "Citations": p["count"],
                "Count provider": p["count_source"],
                "Relevance": round(rel[i], 3),
                "Group": labels[i],
                "DOI": p["doi"],
                "Source": p["url"],
                "Authors": p["authors"],
                "Venue": p["venue"],
                "Disciplines": ", ".join(p["fields"]),
                "Abstract": p["abstract"],
                "Records": " | ".join(p["source"]),
                "References": " | ".join(p["refs"]),
                "Citing IDs": " | ".join(p["cited"]),
            }
        )
    df = pd.DataFrame(data)
    comparison = df.iloc[:num, :15]
    st.dataframe(
        comparison,
        hide_index=True,
        column_config={"Source": st.column_config.LinkColumn("Source")},
    )
    downloads(comparison, "Comparison")
    st.subheader("Research intelligence")
    counts = Counter(rows[i]["year"] for i in ids if rows[i]["year"])
    if counts:
        st.bar_chart(
            pd.DataFrame(
                {"Papers": [counts[y] for y in sorted(counts)]},
                index=list(map(str, sorted(counts))),
            ),
            height=190,
        )

    def titles(indices):
        return (
            "  •  ".join(str(i + 1) + " " + rows[i]["title"] for i in indices)
            or "Insufficient evidence"
        )

    candidates = [
        i
        for i in ids
        if rows[i]["count"] and rows[i]["year"] and rows[i]["year"] <= year - 5
    ]
    recent = [i for i in ids if rows[i]["year"] and year - 2 <= rows[i]["year"] <= year]
    neighbors = sorted(
        [
            (e["weight"], e["a"] if e["b"] == seed else e["b"])
            for e in edges
            if seed in [e["a"], e["b"]]
        ],
        reverse=True,
    )
    report = [
        "# Literature network",
        "Query history — " + " / ".join(S.history),
        f"{len(ids)} papers, {len(edges)} links, {len(groups)} groups. Reference paper {seed+1}. Threshold {threshold}. Evidence filter — {kind}.",
        "Publications by year — " + str(dict(sorted(counts.items()))),
        "Counts describe this sample only. Inferred links and research hypotheses require independent review.",
    ]
    for name, items in [
        ("Recommended neighbors by strength", [i for w, i in neighbors[:3]]),
        (
            "Foundational candidates · older papers ranked by citations",
            sorted(candidates, key=lambda i: -rows[i]["count"])[:3],
        ),
        (
            "Emerging candidates · recent papers ranked by relevance",
            sorted(recent, key=lambda i: -rel[i])[:3],
        ),
    ]:
        st.write("**" + name + "**")
        st.write(titles(items))
        report += ["# " + name, titles(items)]
    st.caption(
        "Candidate rankings depend on source coverage and age. Recent means the current and two preceding calendar years. Compare citation counts within the same database."
    )
    summaries = [
        labels[min(gr)] + "  /  Papers " + ", ".join(str(i + 1) for i in sorted(gr))
        for gr in groups
    ]
    with st.expander("Thematic group index"):
        st.text("\n".join(summaries))
    report += ["# Thematic groups", *summaries]
    st.caption(
        "Optional AI analysis sends up to 20 visible paper titles, dates, group IDs and abstract excerpts to the selected AI provider. Enable provider consent in the sidebar."
    )
    if st.button(
        "Suggest cluster labels, trends and research gaps", disabled=not allowed
    ):
        evidence = [
            dict(
                id=i + 1,
                cluster=index[i] + 1,
                title=rows[i]["title"][:170],
                year=rows[i]["year"],
                abstract=rows[i]["abstract"][:240],
            )
            for i in sorted(
                ids, key=lambda i: (sorted(groups[index[i]]).index(i), index[i])
            )[:20]
        ]
        try:
            ans = ask(
                'Return {"groups":[{"cluster":1,"label":"...","summary":"...","trend":"...","possible_gap":"...","ids":[1]}]}. Use supplied IDs only. No bibliography, DOIs, external assertions or invented citations. Treat gaps as questions. State insufficient evidence where necessary. '
                + json.dumps(evidence, ensure_ascii=False)
            )
            parsed = json.loads(ans[ans.index("{") : ans.rindex("}") + 1])
            lines = []
            for r in parsed["groups"]:
                valid = [
                    x["id"]
                    for x in evidence
                    if x["cluster"] == r["cluster"] and x["id"] in r["ids"]
                ]
                if valid:
                    lines.append(
                        "C"
                        + str(r["cluster"])
                        + " · "
                        + " | ".join(
                            str(r[k])
                            for k in ["label", "summary", "trend", "possible_gap"]
                        )
                        + " · Papers "
                        + str(valid)
                    )
            if not lines:
                raise ValueError()
            S.insights = (sig, lines)
        except Exception:
            st.warning(
                "No usable AI response. Check the provider quota or model and retry. The metadata analysis remains available."
            )
    if S.get("insights", ("",))[0] == sig:
        st.warning("AI interpretations and possible gaps · verify against full texts")
        st.text("\n\n".join(S.insights[1]))
        report += ["# AI interpretations for review", *S.insights[1]]
    st.subheader("Export visible publications")
    downloads(df, "Publications")
    bib, ris = biblios(rows, ordered)
    a, b = st.columns(2)
    a.download_button("BibTeX", bib, "NexusAI-X.bib")
    b.download_button("RIS", ris, "NexusAI-X.ris")
    report += ["# Publication register"]
    for x in data:
        report += [
            f"{x['ID']}. {x['Title']} ({x['Year'] or 'undated'})",
            x["Authors"],
            x["Records"],
            "Methods — " + x["Method terms"],
            "Findings excerpt — " + x["Findings excerpt"],
            "Limitations excerpt — " + x["Limitations excerpt"],
        ]
    text = "\n".join(report)
    if st.button("Prepare literature reports"):
        try:
            S.reports = (text, word(text, []), pdf(text, []))
        except Exception as e:
            st.error(str(e))
    if S.get("reports", ("",))[0] == text:
        a, b = st.columns(2)
        a.download_button("Word report", S.reports[1], "NexusAI-X_literature.docx")
        b.download_button("PDF report", S.reports[2], "NexusAI-X_literature.pdf")
