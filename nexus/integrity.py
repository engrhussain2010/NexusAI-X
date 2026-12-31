"""Local plagiarism-screening agent. Measures exact overlap, never authorship."""

from collections import defaultdict
import re, unicodedata
import streamlit as st
import json, hashlib


def words(s):
    return re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", s).casefold())


def check(body, sources, n=8):
    # Index the shorter draft. Retain source locations, never count tokens twice.
    draft = words(re.sub(r"\[\d+\]", " ", body))
    index = defaultdict(list)
    for i in range(len(draft) - n + 1):
        index[tuple(draft[i : i + n])].append(i)
    covered = set()
    findings = []
    for ref, text in sources:
        src = words(text)
        if len(src) < n:
            continue
        hits = set()
        for j in range(len(src) - n + 1):
            key = tuple(src[j : j + n])
            if key in index:
                hits.add(key)
                if len(hits) == len(index):
                    break
        positions = sorted(i for k in hits for i in index[k])
        start = end = None
        for i in positions + [None]:
            if start is not None and (i is None or i != end - n + 1):
                covered.update(range(start, end))
                if len(findings) < 120:
                    findings.append(
                        dict(
                            source=ref,
                            words=end - start,
                            position=start + 1,
                            matched_text=" ".join(draft[start:end]),
                        )
                    )
                start = None
            if i is not None:
                if start is None:
                    start = i
                end = i + n
    return dict(
        tokens=len(draft),
        matched=len(covered),
        sources=len(sources),
        minimum=n,
        examples=findings,
    )


def panel(body, selected, pages, papers):
    st.markdown("#### Plagiarism screening agent")
    st.caption(
        "Matches require at least eight consecutive words. Shorter quotations can be missed. Compares against extracted PDF pages, available abstracts and selected excerpts. Quoted material also matches. No web index, proprietary database or paraphrase detection."
    )
    inputs = [(str(p), s) for p, s in pages if s.strip()]
    inputs.extend(
        (p["doi"], p["record"]["abstract"])
        for p in papers
        if p.get("record", {}).get("abstract")
    )
    inputs.extend((f"Review source [{i+1}]", s) for i, s in enumerate(selected))
    stamp = hashlib.sha256(body.encode())
    for ref, txt in inputs:
        stamp.update((ref + txt).encode())
    sig = stamp.hexdigest()
    if st.button("Check text overlap", key="check_overlap"):
        with st.spinner("Comparing eight-word sequences locally"):
            st.session_state.review_scan = (sig, check(body, inputs))
    old, report = st.session_state.get("review_scan", (None, {}))
    if sig != old:
        return
    if report["tokens"] < 8:
        st.info("At least eight words are needed for this comparison.")
        return
    pct = 100 * report["matched"] / report["tokens"]
    st.metric("Draft words in matching sequences", f"{pct:.1f}%")
    st.caption(
        f"{report['matched']} of {report['tokens']} words · {len(inputs)} source passages checked. This is not a plagiarism verdict. Inspect quotations, attribution and technical terminology."
    )
    if report["examples"]:
        st.dataframe(report["examples"], hide_index=True)
        st.caption(
            "Up to 120 matches shown, normalized for case and punctuation. Position is the starting word number in the draft."
        )
    else:
        st.info(
            "No eight-word sequence matched in the checked material. This cannot establish originality."
        )
    st.download_button(
        "Save overlap report",
        json.dumps(report, ensure_ascii=False, indent=2),
        "NexusAI-X_overlap.json",
        "application/json",
        on_click="ignore",
    )
