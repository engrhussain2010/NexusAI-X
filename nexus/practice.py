"""Small, reproducible test questions with explicit inputs and expected outcomes."""

import streamlit as st
import pandas as pd
from nexus.monitor import ROLES

EXAMPLES = {
    "Research": (
        "Which circuit components and initial conditions are specified on page 1? Quote the evidence.",
        "Look for a 1 kΩ resistor, a 500 µF capacitor and 5 V in the sample worksheet.",
    ),
    "Math": (
        "Differentiate 3*x**2 + 2*x with respect to x and show the derivative.",
        "Expected derivative • 6x + 2.",
    ),
    "Engineering": (
        "What is the RC time constant for a resistance of 1000 Ω and a capacitance of 0.0005 F?",
        "Expected time constant • 0.5 s. Decay rate • 2 per second.",
    ),
    "Data": (
        "Fit a straight line to the sample pairs (1,3), (2,5), (3,7), (4,9). What are the slope and intercept?",
        "Expected slope • 2. Intercept • 1. R² • 1.",
    ),
    "Simulation": (
        "Solve dy/dx = −2y for y(0) = 5 from x = 0 to 5. Plot the decay and check the initial value.",
        "Expected solution • 5 exp(−2x). The curve starts at 5.",
    ),
    "Supervisor": (
        "Which specialists are needed to calculate the time constant of a 1000 Ω and 0.0005 F circuit?",
        "Follow the fixed local route from the investigator to Engineering. Use AI mode to test automatic planning.",
    ),
    "Verify": (
        "Does the solution to dy/dx = −2y with y(0) = 5 satisfy the equation and the initial condition on [0, 5]?",
        "Look for the differential residual and initial-condition checks in the verification center.",
    ),
    "Report": (
        "Summarize the time constant for R = 1000 Ω and C = 0.0005 F and prepare an exportable result.",
        "The local writer assembles the 0.5 s result. Open the report downloads to see it.",
    ),
}


def inputs(role):
    target = {
        "Verify": "Simulation",
        "Supervisor": "Engineering",
        "Report": "Engineering",
    }.get(role, role)
    cases = {
        "Math": (
            "math",
            dict(expression="3*x**2 + 2*x", operation="differentiate", variable="x"),
        ),
        "Engineering": ("rc", dict(resistance_ohm=1000, capacitance_F=0.0005)),
        "Simulation": ("ode", dict(k=2, y0=5, end=5)),
        "Data": ("fit", dict(x="x", y="y")),
    }
    manual = []
    if target in cases:
        name, args = cases[target]
        manual = [dict(tool=name, args=args)]
    df = (
        pd.DataFrame(dict(x=[1, 2, 3, 4], y=[3, 5, 7, 9])) if target == "Data" else None
    )
    pages = (
        [
            (
                1,
                "Sample worksheet. The circuit contains a 1 kΩ resistor and a 500 µF capacitor. The initial voltage is 5 V.",
            )
        ]
        if target == "Research"
        else []
    )
    return (
        dict(mode="Custom Agents", selected=[target], offline=True, manual=manual),
        pages,
        df,
    )


def examples(mode, selected, task_key):
    test = None

    def load(q):
        st.session_state[task_key] = q

    with st.expander(
        "Test questions for selected agents", expanded=mode == "Custom Agents"
    ):
        st.caption(
            "Test locally uses built-in sample data and a fixed route. It ignores your uploads and other calculation settings. Use question copies the text into your objective for editing."
        )
        for role in [*selected, "Supervisor", "Verify", "Report"]:
            q, hint = EXAMPLES[role]
            with st.container(border=True):
                st.markdown(
                    "**"
                    + ROLES[role][0]
                    + "**"
                    + (
                        " · Always included"
                        if role in ["Supervisor", "Verify", "Report"]
                        else ""
                    )
                )
                st.write(q)
                st.caption(hint)
                a, b = st.columns(2)
                a.button("Use question", key="load_" + role, on_click=load, args=(q,))
                if b.button("Test locally", key="test_" + role):
                    test = role
    return test
