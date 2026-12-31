"""Paired figure editor. Smoothing functions adapted from the supplied CSV visualization app."""

from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED
import matplotlib as mpl
from matplotlib.figure import Figure
import streamlit as st
import pandas as pd
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import savgol_filter, medfilt


def apply_smoothing(data, method, **params):
    data = np.asarray(data, dtype=float)

    if method == "None":
        return data

    elif method == "Moving Average":
        window = int(params.get("window_size", 5))
        return (
            pd.Series(data)
            .rolling(window, center=True, min_periods=1)
            .mean()
            .to_numpy()
        )

    elif method == "Gaussian":
        sigma = float(params.get("sigma", 2.0))
        return gaussian_filter1d(data, sigma=sigma)

    elif method == "Savitzky-Golay":
        window = int(params.get("window_size", 21))
        poly = int(params.get("poly_order", 3))
        window = _make_valid_odd_window(window, len(data), poly + 2)
        return savgol_filter(data, window, poly)

    elif method == "Median":
        kernel = int(params.get("kernel_size", 5))
        kernel = _make_valid_odd_window(kernel, len(data), 1)
        return medfilt(data, kernel_size=kernel)
    return data


def _make_valid_odd_window(window, data_len, minimum):
    window = max(int(window), int(minimum))
    if window % 2 == 0:
        window += 1
    if window > data_len:
        window = data_len if data_len % 2 == 1 else max(1, data_len - 1)
    if window < minimum:
        window = minimum if minimum % 2 == 1 else minimum + 1
    if window > data_len:
        window = data_len if data_len % 2 == 1 else max(1, data_len - 1)
    return max(window, 1)


def draw(specs, fmt, dpi, font, size, width, grid):
    with mpl.rc_context(
        {
            "font.family": font,
            "font.size": size,
            "svg.fonttype": "none",
            "pdf.fonttype": 42,
            "text.parse_math": False,
            "axes.unicode_minus": False,
        }
    ):
        fig = Figure(figsize=(5.6 * len(specs), 4.1), layout="constrained")
        for ax, s in zip(fig.subplots(1, len(specs), squeeze=False)[0], specs):
            x, y = s["x"], s["y"]
            c = s["color"]
            if s["style"] == "Bars":
                ax.bar(x, y, color=c, width=0.66, edgecolor="#1d3446", linewidth=0.7)
                if isinstance(x[0], str):
                    ax.tick_params(
                        axis="x",
                        rotation=35 if len(x) > 4 or max(map(len, x)) > 9 else 0,
                    )
                    if len(x) > 12:
                        ax.set_xticks(range(0, len(x), max(1, len(x) // 8)))
            else:
                if s["smooth"] != "None":
                    ax.scatter(
                        x, y, color="#708499", alpha=0.48, s=13, label="Raw data"
                    )
                    y = apply_smoothing(
                        y,
                        s["smooth"],
                        window_size=s["win"],
                        sigma=s["win"] / 5,
                        poly_order=2,
                    )
                ax.plot(
                    x,
                    y,
                    color=c,
                    lw=width,
                    ls="none" if s["style"] == "Scatter" else s["line"],
                    marker=s["marker"],
                    markersize=5,
                    markevery=1 if s["style"] == "Scatter" else max(1, len(x) // 36),
                    label=s["smooth"] if s["smooth"] != "None" else s["ylabel"],
                )
                if s["legend"] != "Off" or s["smooth"] != "None":
                    ax.legend(
                        loc=s["legend"] if s["legend"] != "Off" else "best",
                        frameon=False,
                        fontsize=max(8, size - 3),
                    )
                if s["log"]:
                    ax.set_yscale("log")
                ax.minorticks_on()
            ax.set_xlabel(s["xlabel"], weight="bold")
            ax.set_ylabel(s["ylabel"], weight="bold")
            ax.set_title(
                "(" + s["letter"] + ")  " + s["title"],
                loc="left",
                fontsize=size,
                weight="bold",
            )
            ax.set_axisbelow(True)
            if grid:
                ax.grid(True, color="#c3cdd8", ls="--", lw=0.7)
            for sp in ax.spines.values():
                sp.set_linewidth(1.4)
            ax.tick_params(
                which="both",
                direction="in",
                top=True,
                right=True,
                width=1.2,
                pad=6,
                labelsize=size - 2,
            )
            ax.tick_params(which="major", length=6)
        buf = BytesIO()
        fig.savefig(buf, format=fmt, dpi=dpi, facecolor="white")
        fig.clear()
        return buf.getvalue()


def panel(options, df, run):
    st.markdown("#### Publication figures")
    st.caption(
        "Two panels per row. Values remain in source order. Smoothing affects the view and its downloads only."
    )
    with st.expander("Shared style & resolution"):
        cols = st.columns(4)
        family = cols[0].selectbox(
            "Font", ["Times New Roman", "DejaVu Serif", "DejaVu Sans"]
        )
        from matplotlib.font_manager import fontManager

        if family == "Times New Roman" and family not in {
            f.name for f in fontManager.ttflist
        }:
            family = (
                "Liberation Serif"
                if "Liberation Serif" in {f.name for f in fontManager.ttflist}
                else "DejaVu Serif"
            )
            st.caption(
                "Times New Roman is unavailable on this host. Using " + family + "."
            )
        size = cols[1].slider("Font size", 10, 19, 14)
        width = cols[2].slider("Line width", 1.0, 5.0, 3.0, 0.25)
        dpi = cols[3].selectbox("PNG resolution (dpi)", [300, 600, 1200], index=1)
        grid = st.checkbox("Show grid", value=True)
    prefs = (family, size, width, grid)
    inputs = list(options)
    if "CSV measurements" in inputs:
        inputs = ["CSV measurements"] + [x for x in inputs if x != "CSV measurements"]
    specs = []
    for i, col in enumerate(st.columns(2)):
        with col:
            key = run + "fig" + str(i)
            name = st.selectbox(
                "Panel " + ("A" if not i else "B"),
                inputs,
                index=0 if inputs[0] == "CSV measurements" else min(i, len(inputs) - 1),
                key=key,
            )
            key += name
            csv = options[name] is None
            if csv:
                cols = list(df.select_dtypes("number").columns)
                a, b = st.columns(2)
                xl = a.selectbox("X variable", cols, key=key + "x")
                yl = b.selectbox(
                    "Y variable", cols, index=min(i + 1, len(cols) - 1), key=key + "y"
                )
                data = df[[xl, yl]].replace([np.inf, -np.inf], np.nan).dropna()
                if data.empty:
                    st.warning("Choose columns with finite paired measurements.")
                    continue
                x, y = data.iloc[:, 0].tolist(), data.iloc[:, 1].tolist()
                key += str((xl, yl))
            else:
                x, y, xl, yl = options[name]
            with st.expander("Axes, series & legend"):
                title = st.text_input(
                    "Heading", yl if csv else name, key=key + "t", max_chars=60
                )
                xlabel = st.text_input("X label", xl, key=key + "xl", max_chars=50)
                ylabel = st.text_input("Y label", yl, key=key + "yl", max_chars=50)
                color = st.color_picker(
                    "Series color", ["#175D98", "#B6432F"][i], key=key + "c"
                )
                style, line, marker, smooth, win, legend, log = (
                    "Bars",
                    "-",
                    "None",
                    "None",
                    5,
                    "Off",
                    False,
                )
                if csv:
                    style = st.selectbox(
                        "Plot type", ["Line", "Scatter", "Bars"], index=i, key=key + "s"
                    )
                    if style != "Bars":
                        line = st.selectbox(
                            "Line pattern", ["-", "--", ":", "-."], key=key + "l"
                        )
                        marker = st.selectbox(
                            "Symbol",
                            ["o", "s", "^", "D", "x"]
                            + ([] if style == "Scatter" else ["None"]),
                            key=key + "m",
                        )
                        legend = st.selectbox(
                            "Legend",
                            ["best", "upper left", "lower right", "Off"],
                            key=key + "leg",
                        )
                        log = (
                            st.checkbox(
                                "Logarithmic Y", disabled=min(y) <= 0, key=key + "log"
                            )
                            and min(y) > 0
                        )
                        if len(y) >= 5 and style == "Line":
                            smooth = st.selectbox(
                                "Smoothing",
                                [
                                    "None",
                                    "Moving Average",
                                    "Gaussian",
                                    "Savitzky-Golay",
                                ],
                                key=key + "sm",
                            )
                            if smooth != "None":
                                win = st.selectbox(
                                    "Window in samples (Gaussian σ = window / 5)",
                                    list(range(5, min(len(y) + 1, 52), 2)),
                                    key=key + "win",
                                )
                                st.caption(
                                    "Uses row spacing. Compare the grey raw points before interpreting peaks."
                                )
            spec = dict(
                x=x,
                y=y,
                xlabel=xlabel,
                ylabel=ylabel,
                color=color,
                title=title,
                style=style,
                line=line,
                marker=marker,
                smooth=smooth,
                win=win,
                legend=legend,
                log=log,
                letter="ab"[i],
            )
            specs.append(spec)
            st.image(draw([spec], "png", 115, *prefs), use_container_width=True)
    if specs and st.button("Prepare figure files"):
        for col, fmt in zip(st.columns(3), ["png", "svg", "pdf"]):
            col.download_button(
                "Download " + fmt.upper(),
                draw(specs, fmt, dpi if fmt == "png" else 150, *prefs),
                "NexusAI-X_panels." + fmt,
                on_click="ignore",
            )
