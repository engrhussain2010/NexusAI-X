import re, math, itertools
from collections import Counter
import numpy as np, networkx as nx
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import TruncatedSVD
from sklearn.metrics.pairwise import cosine_similarity
import streamlit as st

METHODS = {
    "deep learning": "deep learning|neural networks?|cnn|lstm",
    "transformer": "transformers?|bert|attention|swin|distilbert|roberta",
    "simulation": "simulation|finite element|monte carlo|computational fluid dynamics",
    "experiment": "experimental|experiment|measurements?",
    "meta-analysis": "meta.analysis|systematic review",
    "regression": "regression|least squares",
    "imaging": "imaging|microscopy|image recognition",
    "distillation": "distill(ed|ation)",
    "spectroscopy": "spectroscopy|eis|xps",
    "retrieval": "retrieval|rag",
    "optimization": "optimisation|optimization|optimized",
}


def overlap(a, b):
    return len(a & b) / math.sqrt(len(a) * len(b)) if a and b else 0


def concepts(txt):
    return {k for k, r in METHODS.items() if re.search(r"\b(" + r + r")\b", txt, re.I)}


@st.cache_data(max_entries=10, show_spinner=False)
def scores(rows, topic):
    texts = [x["title"] + " " + x["title"] + " " + x["abstract"] for x in rows]
    methods = list(map(concepts, texts))
    vec = TfidfVectorizer(stop_words="english", max_features=9000, sublinear_tf=True)
    try:
        X = vec.fit_transform(texts + [topic])
    except ValueError:
        X = vec.fit_transform(["unknown" + str(i) for i in range(len(texts) + 1)])
    terms = vec.get_feature_names_out()

    def words(i):
        a = X.getrow(i)
        return [terms[j] for j in a.indices[a.data.argsort()[::-1][:10]]]

    keywords = [words(i) for i in range(len(rows))]
    sims = cosine_similarity(X)
    k = min(70, int(len(rows) * 0.65), X.shape[1] - 1)
    if k >= 3:
        concept = TruncatedSVD(k, random_state=7).fit_transform(X)
        sims = 0.6 * sims + 0.4 * np.clip(cosine_similarity(concept), 0, 1)
    lookup = {a: i for i, p in enumerate(rows) for a in p["aliases"]}

    def resolve(a):
        return "@" + str(lookup[a]) if a in lookup else a

    refs = [set(map(resolve, r["refs"])) for r in rows]
    cit = [set(map(resolve, r["cited"])) for r in rows]
    for i, r in enumerate(refs):
        for a in r:
            if a.startswith("@"):
                cit[int(a[1:])].add("@" + str(i))
    for i, c in enumerate(cit):
        for a in c:
            if a.startswith("@"):
                refs[int(a[1:])].add("@" + str(i))
    links = []
    for i, j in itertools.combinations(range(len(rows)), 2):
        direct = [
            f"{a+1} → {b+1}" for a, b in [(i, j), (j, i)] if "@" + str(b) in refs[a]
        ]
        bc = overlap(refs[i], refs[j])
        cc = overlap(cit[i], cit[j])
        sem = float(sims[i, j])
        kw = overlap(set(keywords[i]), set(keywords[j]))
        method = overlap(methods[i], methods[j])
        strength = 1 - (1 - 0.86 * bool(direct)) * (1 - 0.68 * bc) * (1 - 0.68 * cc) * (
            1 - 0.60 * sem
        ) * (1 - 0.25 * kw) * (1 - 0.22 * method)
        if strength >= 0.01:
            links.append(
                dict(
                    a=i,
                    b=j,
                    weight=round(strength, 4),
                    direct=", ".join(direct),
                    coupling=round(bc, 4),
                    cocitation=round(cc, 4),
                    semantic=round(sem, 4),
                    keywords=round(kw, 4),
                    methods=round(method, 4),
                    shared_refs=len(refs[i] & refs[j]),
                    shared_citers=len(cit[i] & cit[j]),
                )
            )
    return (
        keywords,
        [sorted(m) for m in methods],
        sims[:-1, -1].clip(0, 1).tolist(),
        links,
    )


@st.cache_data(max_entries=12, show_spinner=False)
def layout(ids, links):
    g = nx.Graph()
    g.add_nodes_from(ids)
    for e in links:
        g.add_edge(e["a"], e["b"], weight=e["weight"])
    groups = (
        nx.community.louvain_communities(g, seed=13) if links else [{i} for i in ids]
    )
    groups = sorted(groups, key=lambda x: (-len(x), min(x)))
    pos = nx.spring_layout(g, seed=17, iterations=70, weight="weight")
    # Normalize both coordinates to the viewport.
    coords = np.array([pos[i] for i in ids])
    coords = (coords - coords.min(axis=0)) / np.maximum(0.001, np.ptp(coords, axis=0))
    if len(ids) == 1:
        coords[:] = 0.5
    # Apply a collision pass in display coordinates, preserving spring neighborhoods.
    if len(ids) > 1:
        span = np.array([740.0, 400.0])
        coords *= span
        radius = (
            np.array([175.0, 103.0])
            if len(ids) <= 14
            else (
                np.array([80.0, 80.0])
                if len(ids) <= 36
                else np.array([max(23, 410 / len(ids) ** 0.5)] * 2)
            )
        )
        for iteration in range(50 if len(ids) < 40 else 15):
            diff = (coords[:, None, :] - coords[None, :, :]) / radius
            dist = np.max(abs(diff), axis=-1)
            forces = np.clip(1 - dist, 0, 1) / np.maximum(0.001, dist)
            coords = np.clip(
                coords + 0.43 * (diff * forces[:, :, None]).sum(axis=1) * radius,
                0,
                span,
            )
        coords = coords / span
    return {
        i: [round(100 + 740 * x), round(65 + 400 * y)] for i, (x, y) in zip(ids, coords)
    }, groups
