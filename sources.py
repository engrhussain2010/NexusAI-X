"""Public metadata only. No provider receives an uploaded file here."""

import re, html, time, requests, streamlit as st
from urllib.parse import quote
from concurrent.futures import ThreadPoolExecutor, as_completed


def clean(s):
    return " ".join(html.unescape(re.sub("<[^>]*>", " ", str(s or ""))).split())[:12000]


def doi(s):
    m = re.search(r'10\.\d{4,9}/[^\s<>"]+', str(s or ""), re.I)
    return m[0].lower().rstrip(".,;") if m else ""


def norm(s):
    return re.sub(r"[^\w]", "", s.casefold())


def paper(
    source,
    title,
    url,
    identifier="",
    year=None,
    authors=(),
    abstract="",
    count=None,
    fields=(),
    refs=(),
    cited=(),
    aliases=(),
    venue="",
):
    d = doi(identifier)
    return dict(
        title=clean(title),
        source=[source + " · " + url],
        url=url,
        doi=d,
        year=int(year) if str(year).isdigit() else None,
        authors=clean(", ".join(filter(None, authors))),
        abstract=clean(abstract),
        count=count,
        fields=sorted(set(filter(None, fields))),
        refs=sorted(set(filter(None, refs))),
        cited=sorted(set(filter(None, cited))),
        aliases=sorted(set(filter(None, [*aliases, d]))),
        venue=clean(venue),
    )


def cross(p):
    d = doi(p.get("DOI"))
    return paper(
        "Crossref",
        (p.get("title") or [""])[0],
        "https://doi.org/" + d,
        d,
        p.get("published", {}).get("date-parts", [[None]])[0][0],
        [
            " ".join(filter(None, [a.get("given"), a.get("family") or a.get("name")]))
            for a in p.get("author", [])
        ],
        p.get("abstract"),
        p.get("is-referenced-by-count"),
        p.get("subject", []),
        [doi(x.get("DOI")) for x in p.get("reference", [])],
        venue=(p.get("container-title") or [""])[0],
    )


def alex(p):
    idx = p.get("abstract_inverted_index") or {}
    abstract = " ".join(
        w for _, w in sorted((i, w) for w, ix in idx.items() for i in ix)
    )
    return paper(
        "OpenAlex",
        p.get("title"),
        p["id"],
        p.get("doi"),
        p.get("publication_year"),
        [a["author"].get("display_name") for a in p.get("authorships", [])],
        abstract,
        p.get("cited_by_count"),
        [(x.get("field") or {}).get("display_name") for x in p.get("topics", [])],
        p.get("referenced_works", []),
        aliases=[p["id"]],
        venue=((p.get("primary_location") or {}).get("source") or {}).get(
            "display_name"
        ),
    )


def sid(p):
    return "s2:" + p["paperId"] if p and p.get("paperId") else ""


def scholar(p):
    return paper(
        "Semantic Scholar",
        p.get("title"),
        "https://www.semanticscholar.org/paper/" + p["paperId"],
        (p.get("externalIds") or {}).get("DOI"),
        p.get("year"),
        [a.get("name") for a in p.get("authors", [])],
        p.get("abstract"),
        p.get("citationCount"),
        p.get("fieldsOfStudy") or [],
        [sid(x) for x in p.get("references") or []],
        [sid(x) for x in p.get("citations") or []],
        [sid(p)],
        p.get("venue"),
    )


def fetch(url, params, headers):
    for i in range(2):
        r = requests.get(url, params=params, headers=headers, timeout=(4, 12))
        if r.status_code in (502, 503, 504) and not i:
            time.sleep(0.5)
            continue
        if not r.ok:
            raise ValueError("HTTP " + str(r.status_code))
        return r.json()


@st.cache_data(ttl=1800, max_entries=80, show_spinner=False)
def query(src, q, n, _key="", expand=""):
    d = doi(q)
    h = {"User-Agent": "NexusAI-X/2.2 (academic research)"}
    if src == "PubMed":
        return pubmed(q, n, h)
    if src == "Crossref":
        url = "https://api.crossref.org/works"
        m = fetch(
            url + ("/" + quote(d, safe="/") if d else ""),
            {} if d else {"query.bibliographic": q, "rows": n},
            h,
        )["message"]
        return [cross(x) for x in ([m] if d else m["items"])]
    if src == "OpenAlex":
        url = "https://api.openalex.org/works"
        args = {"api_key": _key} if _key else {}
        if expand:
            args.update({"filter": "cites:" + expand.split("/")[-1], "per_page": n})
        elif d:
            url += "/https://doi.org/" + quote(d, safe="/")
        else:
            args.update({"search": q, "per_page": n})
        r = fetch(url, args, h)
        return [alex(x) for x in r.get("results", [r])]
    url = "https://api.semanticscholar.org/graph/v1/paper/"
    if _key:
        h["x-api-key"] = _key
    args = {
        "fields": "title,year,authors,abstract,citationCount,externalIds,fieldsOfStudy,venue,references.paperId,citations.paperId"
    }
    if d:
        url += "DOI:" + quote(d, safe="/")
    else:
        url += "search"
        args.update({"query": q, "limit": n})
    r = fetch(url, args, h)
    return [scholar(x) for x in r.get("data", [r]) if x.get("paperId")]


def retrieve(q, sources, n, keys, expand=""):
    out = []
    errors = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = {
            pool.submit(
                query, s, q, n, keys.get(s, ""), expand if s == "OpenAlex" else ""
            ): s
            for s in sources
        }
        for f in as_completed(jobs):
            try:
                out.extend(f.result())
            except Exception as e:
                errors.append(
                    jobs[f]
                    + " · "
                    + (
                        str(e)
                        if re.fullmatch("HTTP [0-9]+", str(e))
                        else "timeout or incomplete response"
                    )
                )
    return out, errors


def merge(records):
    result = []
    for raw in records:
        p = raw.copy()
        if not p["title"]:
            continue
        old = next(
            (
                x
                for x in result
                if set(x["aliases"]) & set(p["aliases"])
                or (
                    not (x["doi"] and p["doi"])
                    and norm(x["title"]) == norm(p["title"])
                    and x["year"] == p["year"]
                    and (
                        not x["authors"]
                        or not p["authors"]
                        or norm(x["authors"].split(",")[0])
                        == norm(p["authors"].split(",")[0])
                    )
                )
            ),
            None,
        )
        if old is None:
            p["count_source"] = p.get("count_source") or (
                p["source"][0].split(" · ")[0] if p["count"] is not None else ""
            )
            result.append(p)
            continue
        for k in ("source", "aliases", "refs", "cited", "fields"):
            old[k] = sorted(set(old[k] + p[k]))
        for k in ("doi", "year", "authors", "abstract", "venue"):
            if not old[k]:
                old[k] = p[k]
        if old["count"] is None and p["count"] is not None:
            old.update(
                count=p["count"],
                count_source=p.get("count_source") or p["source"][0].split(" · ")[0],
            )
    return result


def sample():
    items = [
        ("1706.03762", "Attention Is All You Need"),
        (
            "1810.04805",
            "BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding",
        ),
        ("1907.11692", "RoBERTa: A Robustly Optimized BERT Pretraining Approach"),
        (
            "1908.10084",
            "Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks",
        ),
        (
            "1910.01108",
            "DistilBERT, a distilled version of BERT: smaller, faster, cheaper and lighter",
        ),
        (
            "1910.10683",
            "Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer",
        ),
        (
            "2010.11929",
            "An Image is Worth 16x16 Words: Transformers for Image Recognition at Scale",
        ),
        (
            "2012.12877",
            "Training data-efficient image transformers & distillation through attention",
        ),
        (
            "2103.14030",
            "Swin Transformer: Hierarchical Vision Transformer using Shifted Windows",
        ),
        ("2106.09685", "LoRA: Low-Rank Adaptation of Large Language Models"),
        (
            "2005.11401",
            "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks",
        ),
        ("2005.14165", "Language Models are Few-Shot Learners"),
    ]
    return [
        paper("arXiv", title, "https://arxiv.org/abs/" + i, year=2000 + int(i[:2]))
        for i, title in items
    ]


def pubmed(q, n, h):
    from xml.etree import ElementTree as ET

    base = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
    ids = fetch(
        base + "esearch.fcgi",
        dict(
            db="pubmed",
            term=doi(q) + "[doi]" if doi(q) else q,
            retmode="json",
            retmax=n,
            sort="relevance",
        ),
        h,
    )["esearchresult"]["idlist"]
    if not ids:
        return []
    time.sleep(0.36)
    r = requests.get(
        base + "efetch.fcgi",
        params=dict(db="pubmed", id=",".join(ids), retmode="xml"),
        headers=h,
        timeout=(4, 12),
    )
    if not r.ok:
        raise ValueError("HTTP " + str(r.status_code))
    out = []
    for item in ET.fromstring(r.content).findall("PubmedArticle"):
        a = item.find("MedlineCitation/Article")
        pm = item.findtext("MedlineCitation/PMID")
        if a is None or not pm:
            continue

        def text(path):
            return " ".join("".join(x.itertext()) for x in a.findall(path))

        authors = [
            (x.findtext("ForeName", "") + " " + x.findtext("LastName", "")).strip()
            or x.findtext("CollectiveName", "")
            for x in a.findall("AuthorList/Author")
        ]
        refs = [
            doi(x.text) if x.get("IdType") == "doi" else "pmid:" + str(x.text)
            for x in item.findall(".//Reference/ArticleIdList/ArticleId")
            if x.get("IdType") in ("doi", "pubmed")
        ]
        out.append(
            paper(
                "PubMed",
                text("ArticleTitle"),
                "https://pubmed.ncbi.nlm.nih.gov/" + pm + "/",
                item.findtext("PubmedData/ArticleIdList/ArticleId[@IdType='doi']"),
                text("Journal/JournalIssue/PubDate/Year") or text("ArticleDate/Year"),
                authors,
                text("Abstract/AbstractText"),
                fields=["Medicine and life sciences"],
                refs=refs,
                aliases=["pmid:" + pm],
                venue=text("Journal/Title"),
            )
        )
    return out
