"""Task routing, local evidence analysis and optional scientific calculations."""

import re
from collections import Counter
import numpy as np
import pandas as pd
import streamlit as st

SPECIALISTS = ["Research", "Math", "Engineering", "Data", "Simulation"]
LABELS = dict(
    Research="Literature Scholar",
    Math="Mathematical Analyst",
    Engineering="Engineering Specialist",
    Data="Data Analyst",
    Simulation="Simulation Scientist",
)
LENSES = {
    "Math": (
        "Equation candidates",
        r"(?i)[=≈∝∫∑]|\b(equation|derivative|formula|regression|model parameters?|boundary condition)\b",
        "Supply an expression and variable to run a symbolic calculation.",
    ),
    "Engineering": (
        "Design parameters and test conditions",
        r"(?i)\b(materials?|design|fabricat\w+|temperature|conditions?|apparatus|electrode|geometry|device|specification|standards?|circuits?|resistor|capacitor|sample preparation|operating conditions)\b|\d\s*(?:mm|GHz|MHz|dB|MPa|°C|mV|kW|mA)\b",
        "Provide an RC pair or discharge parameters for a device calculation.",
    ),
    "Data": (
        "Quantitative findings",
        r"(?i)\d\s*(?:%|±|mg|s\b|mV|mm|GHz|mA|F/g|dB|K\b|V\b|ohm|microfarad)|\b(mean|precision|accuracy|sample size|variance|median|standard deviation|confidence interval)\b.{0,35}\d",
        "Provide a numerical CSV for statistics or regression.",
    ),
    "Simulation": (
        "Model and reproducibility evidence",
        r"(?i)\b(simulat\w+|numerical|initial conditions?|boundary conditions?|finite element|solver|time step|mesh|differential equation|decay|logistic|rate constant)\b",
        "Provide model parameters to run a supported simulation.",
    ),
}


def evidence_pass(role, items):
    label, pat, need = LENSES[role]
    texts = []
    papers = []
    for item in items:
        if item["tool"] == "pdf":
            for part in re.split(
                r"\[(D\d+ p\. \d+|PDF page \d+)\]", item["output"]["excerpts"]
            )[1:]:
                texts.append(part)
        if item["tool"] == "literature":
            papers.extend(item["output"]["papers"])
    hits = []

    def scan(source, paragraph):
        for sentence in re.split(r"(?<=[.!?])\s+|\n+", paragraph):
            m = re.search(pat, sentence)
            if not m or len(sentence) < 8:
                continue
            line = (
                source
                + " · "
                + sentence[max(0, m.start() - 90) : m.end() + 190].strip()
            )
            if line not in hits:
                hits.append(line)
            if len(hits) >= 5:
                break

    for n, paragraph in zip(texts[::2], texts[1::2]):
        if len(hits) < 5:
            scan(n, paragraph)
    for p in papers:
        if len(hits) < 5:
            scan(p["doi"], p.get("record", {}).get("abstract") or "")
    summary = ""
    if role == "Data" and papers:
        years = Counter(str(x["year"]) for x in papers if x.get("year"))
        summary = f"{len(papers)} retrieved records. Counts by year — " + str(
            dict(sorted(years.items()))
        )
    if role == "Simulation" and hits:
        t = " ".join(hits)
        present = [
            k
            for k in ("initial", "boundary", "mesh", "solver", "time step")
            if k in t.lower()
        ]
        summary = "Reproducibility terms in excerpts — " + (
            ", ".join(present) or "none found"
        )
    if role == "Math" and hits:
        summary = "Check equation notation against the typeset source."
    if role == "Engineering" and hits:
        summary = (
            "Check that test conditions and units match before comparing performance."
        )
    return dict(
        label=label,
        summary=summary,
        passages=hits,
        required=need,
        available=bool(hits or summary),
    )


def fit(df, args):
    x, y = args["x"], args["y"]
    if x == y or df is None:
        raise ValueError("Select two different numeric CSV columns.")
    clean = df[[x, y]].replace([np.inf, -np.inf], np.nan).dropna().astype(float)
    a, b = clean[x].to_numpy(), clean[y].to_numpy()
    if len(a) < 3 or np.ptp(a) == 0:
        raise ValueError("Use at least three valid pairs and a varying predictor.")
    m, c = np.polyfit(a, b, 1)
    res = b - (m * a + c)
    ss = float(((b - b.mean()) ** 2).sum())
    import matplotlib.pyplot as plt, io

    fig, ax = plt.subplots(figsize=(7, 3.6))
    ax.scatter(a, b, s=14, color="#096b93", alpha=0.58)
    xx = np.array([a.min(), a.max()])
    ax.plot(xx, m * xx + c, color="#c35416", lw=2)
    ax.set(xlabel=x, ylabel=y, title="Ordinary least squares")
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150)
    plt.close(fig)
    return (
        dict(
            slope=float(m),
            intercept=float(c),
            R2=float(1 - res @ res / ss) if ss else None,
            pairs=len(a),
            excluded=len(df) - len(a),
            check=bool(np.isclose(res.mean(), 0, atol=1e-8 * max(1, abs(b).max()))),
            partial=True,
            method="Checked the mean residual. Assess independence, outliers and linearity separately.",
        ),
        buf.getvalue(),
    )


def logistic(a, plot):
    rate, y0, cap, end = [float(a[k]) for k in ("rate", "y0", "capacity", "end")]
    if not (
        0 < rate <= 1e6
        and 0 < y0 < cap <= 1e12
        and 0 < end <= 1e6
        and rate * end <= 500
    ):
        raise ValueError(
            "Require positive inputs, initial value below capacity and rate × duration ≤ 500."
        )
    x = np.linspace(0, end, 301)
    y = cap / (1 + (cap / y0 - 1) * np.exp(-rate * x))
    return dict(
        final_value=float(y[-1]),
        initial=y0,
        capacity=cap,
        rate=rate,
        end=end,
        check=bool(np.isclose(y[0], y0) and (np.diff(y) >= 0).all() and y[-1] <= cap),
        method="Analytic logistic growth. Checked initial value, monotonicity and upper bound. No empirical calibration.",
        partial=True,
    ), plot(x, y, "Time", "Model value")


def controls(df):
    st.markdown("#### Choose how agents work")
    mode = st.radio(
        "Execution mode",
        ["Intelligent Auto", "Custom Agents", "Comprehensive Research"],
        horizontal=True,
        key="routing",
    )
    custom = mode == "Custom Agents"
    selected = list(SPECIALISTS)
    if custom:
        st.write("Choose specialists to include. Their test questions appear below.")
        cols = st.columns(3)
        selected = [
            role
            for i, role in enumerate(SPECIALISTS)
            if cols[i % 3].checkbox(
                LABELS[role], value=role in ("Research", "Data"), key="use_" + role
            )
        ]
    st.caption(
        {
            "Intelligent Auto": "The planner chooses tools for your objective. Explicit calculations below are always included.",
            "Custom Agents": "Choose the specialists. Planning, verification and writing stay on. Include Literature Scholar to use PDF excerpts or search publications.",
            "Comprehensive Research": "All eight roles participate. Each specialist calculates when possible or checks the available evidence and identifies missing inputs.",
        }[mode]
    )
    manual = []
    with st.expander("Optional calculations · enter exact inputs"):
        st.caption(
            "Use only values with known units. These settings override AI choices for the same specialist."
        )
        if "Math" in selected and st.checkbox("Symbolic mathematics"):
            op = st.selectbox(
                "Operation", ["differentiate", "integrate", "solve", "evaluate"]
            )
            expr = st.text_input(
                "Expression · use * for multiplication and ** for powers",
                placeholder="5*exp(-2*x)",
            )
            manual.append(
                dict(
                    tool="math",
                    args=dict(
                        operation=op,
                        expression=expr,
                        variable=st.selectbox("Variable", ["x", "y", "t"]),
                    ),
                )
            )

        def val(label):
            return st.number_input(
                label, value=None, format="%.9g", placeholder="Required"
            )

        if "Engineering" in selected and st.checkbox("Engineering calculation"):
            if (
                st.radio(
                    "Calculation",
                    ["RC discharge", "Specific capacitance"],
                    horizontal=True,
                )
                == "RC discharge"
            ):
                manual.append(
                    dict(
                        tool="rc",
                        args=dict(
                            resistance_ohm=val("Resistance (Ω)"),
                            capacitance_F=val("Capacitance (F)"),
                        ),
                    )
                )
            else:
                manual.append(
                    dict(
                        tool="capacitance",
                        args=dict(
                            current_A=val("Current (A)"),
                            time_s=val("Discharge time (s)"),
                            voltage_V=val("Voltage window (V)"),
                            mass_g=val("Active mass (g)"),
                            configuration=st.selectbox(
                                "Mass basis", ["device", "three-electrode"]
                            ),
                        ),
                    )
                )
        if "Data" in selected and df is not None:
            cols = list(df.select_dtypes(include="number").columns)
            if len(cols) >= 2 and st.checkbox("Specify a CSV analysis"):
                tool = st.radio(
                    "Analysis",
                    ["Descriptive statistics", "Linear regression"],
                    horizontal=True,
                )
                manual.append(
                    dict(
                        tool="fit" if tool == "Linear regression" else "data",
                        args=dict(
                            x=st.selectbox("Predictor", cols),
                            y=st.selectbox("Response", cols, index=1),
                        ),
                    )
                )
        if "Simulation" in selected and st.checkbox("Run a simulation"):
            model = st.selectbox(
                "Model",
                ["Exponential decay", "Logistic growth"]
                + (
                    ["Use computed RC time constant"]
                    if any(x["tool"] == "rc" for x in manual)
                    else []
                ),
            )
            args = {"y0": val("Initial value"), "end": val("Duration")}
            if model == "Logistic growth":
                args.update(rate=val("Growth rate"), capacity=val("Carrying capacity"))
            elif model == "Exponential decay":
                args.update(k=val("Decay rate"))
            else:
                args.update(from_rc=True)
            manual.append(
                dict(
                    tool="logistic" if model == "Logistic growth" else "ode", args=args
                )
            )
    valid = bool(selected) and all(
        v is not None and str(v).strip()
        for step in manual
        for v in step["args"].values()
    )
    if not valid:
        st.warning(
            "Choose at least one specialist and fill in all enabled calculation fields."
        )
    return mode, selected, manual, valid
