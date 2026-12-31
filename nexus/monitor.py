"""The diagram, state table and event history share the same execution log."""

from html import escape

ROLES = {
    "Supervisor": (
        "Principal Investigator",
        "Plan the task and route work to the required specialists.",
    ),
    "Research": ("Literature Scholar", "Retrieve PDF passages and scholarly records."),
    "Math": ("Mathematical Analyst", "Evaluate equations and symbolic expressions."),
    "Engineering": (
        "Engineering Specialist",
        "Calculate circuit and capacitance parameters.",
    ),
    "Data": (
        "Data Analyst",
        "Compare measurements, summarize CSV data and fit a line.",
    ),
    "Simulation": (
        "Simulation Scientist",
        "Review model assumptions or simulate decay and logistic growth.",
    ),
    "Verify": (
        "Scientific Reviewer",
        "Check numerical results, source metadata and evidence limits.",
    ),
    "Report": (
        "Scientific Writer",
        "Synthesize findings and prepare the response for export.",
    ),
}
TOOLS_TO_ROLES = dict(
    pdf="Research",
    literature="Research",
    math="Math",
    rc="Engineering",
    capacitance="Engineering",
    data="Data",
    ode="Simulation",
)
NAMES = [
    "Supervisor",
    "Research",
    "Mathematics",
    "Engineering",
    "Data analysis",
    "Simulation",
    "Verification",
    "Synthesis & reporting",
]
STYLE = """
<style>
.stMainBlockContainer{padding:3.9rem 3.2vw 4rem!important;max-width:1660px!important}
.nxcover{container-type:inline-size;isolation:isolate;position:relative;overflow:hidden;border-radius:20px;background:radial-gradient(ellipse at 47% 55%,#064269,#03243e 38%,#01162e 75%);box-shadow:0 6px 24px #001c3620;color:white;font-family:Arial,sans-serif}
.nxcover:before{content:"";position:absolute;inset:0;z-index:-1;background:var(--hero) center/100.6% 102% no-repeat;
 mask-image:linear-gradient(to right,transparent 19%,black 20.5%),linear-gradient(to right,transparent 55%,black 61%),linear-gradient(transparent 67%,black 76%),linear-gradient(to right,transparent 45%,black 51%),linear-gradient(transparent 55%,black 68%);
 mask-composite:intersect,add,add,intersect,add}
.nxbrand{height:20.49cqw;display:flex;align-items:center;gap:2.55cqw;padding-left:3.4cqw}
.nxmark{height:13.3cqw;width:13.3cqw;position:relative;overflow:hidden;border:.17cqw solid #7be4ff;border-radius:3cqw;background:#010d24;box-shadow:0 0 1.6cqw #088bd8,inset 0 0 1cqw #14437e}
.nxmark>div{position:absolute;inset:0 0 29%;background:var(--hero) -4.68cqw -2.97cqw/100cqw auto no-repeat;mask-image:linear-gradient(black 92%,transparent)}
.nxmark b{position:absolute;bottom:1.52cqw;width:100%;text-align:center;letter-spacing:-.07cqw;font-size:2.07cqw;line-height:1;color:#fff}
.nxmark span,.nxtitle span{color:#54edff}


.nxmark>div{bottom:31%}
.nxcopy{transform:translateY(-2.45cqw)}
.nxtitle{font-size:5.25cqw;letter-spacing:-.21cqw;line-height:1.04;font-weight:800;color:white}
.nxversion{font-size:1.76cqw;line-height:1.4;font-weight:600;margin:.62cqw 0 .54cqw;color:#f3fbff}
.nxwords{font-size:1.37cqw;line-height:1.35;white-space:nowrap;color:#75aacc;word-spacing:.18cqw}
.nxwords span{color:white;font-weight:600}
.nxwords b{color:#65ecff;font-size:1.17em}
@container(max-width:750px){
 .nxbrand{height:21.5cqw;padding-left:3cqw}

 .nxversion{font-size:1.97cqw}
 .nxwords{font-size:1.42cqw;word-spacing:0}
}
@container(max-width:570px){
 .nxbrand{height:82cqw;align-items:flex-start;padding:4cqw 0 0 2.7cqw;gap:3.3cqw}
 .nxcover:before{background-image:var(--hand);background-size:100% auto;background-position:center bottom;mask-image:linear-gradient(to bottom,transparent 31%,black 47%)}
 .nxmark{transform:scale(1.28);margin:4cqw 2cqw}
 .nxcopy{transform:none}
 .nxtitle{font-size:8.6cqw}
 .nxversion{font-size:3.55cqw;margin:1cqw 0}
 .nxwords{font-size:2.87cqw;word-spacing:-.13cqw}
}
.processwrap{container-type:inline-size}
.processgrid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px}
.process{position:relative;isolation:isolate;background:#02162e;color:white;border-radius:16px;overflow:hidden;min-height:268px;height:21cqw;box-shadow:0 6px 15px #0a35531f;font-family:"Times New Roman",Times,serif}
.process:before{content:"";position:absolute;inset:0 0 10% 0;z-index:-2;background-image:var(--panels);background-size:200% 200%;background-position:0 0;mask-image:linear-gradient(black 78%,transparent 98%)}
.process:nth-child(2):before{background-position:100% 0}
.process:nth-child(3):before{background-position:0 100%}
.process:nth-child(4):before{background-position:100% 100%}
.process:first-child:before{mask-image:linear-gradient(to right,transparent 31.5%,black 43%),linear-gradient(black 75%,transparent 86%);mask-composite:intersect}
.process:after{content:"";position:absolute;inset:0;z-index:-1;background:linear-gradient(90deg,#03162df5 0%,#03162d99 29%,transparent 59%),linear-gradient(0deg,#03162d 0%,#03162dc9 14%,transparent 39%)}
.process .nxstep-number{position:absolute;left:4.5%;top:6%;border-radius:10px;padding:5px 11px;border:1px solid #70c7ec94;font:bold clamp(32px,2.6vw,44px)/1.05 Arial,sans-serif;color:#def9ff;background:#08213ae0;font-variant-numeric:tabular-nums}
.stepname{position:absolute;left:5%;bottom:31%;font-size:clamp(21px,1.6vw,28px);line-height:1.12;font-weight:600;text-shadow:0 2px 5px #001226}
.stepdesc{position:absolute;left:5%;right:4%;bottom:6.5%;font-size:17px;line-height:1.26;color:#f5faff;text-shadow:0 1px 4px #001125}
@container(min-width:945px) and (max-width:1170px){.stepname{font-size:20px}.stepdesc{font-size:16px}.process .nxstep-number{font-size:31px}.process{min-height:255px}}
@container(max-width:944px){.processgrid{grid-template-columns:repeat(2,minmax(0,1fr))}.process{height:34cqw}}
@container(max-width:580px){.processgrid{grid-template-columns:1fr}.process{height:70cqw;min-height:252px}}
.nxhead{display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;font-size:24px;font-weight:750;color:#0b2944}
.nxhead span{font-size:15px;color:#355574;font-weight:500}
.nxsteps.nxsteps-art{margin:0;gap:15px}
.nxsteps .nxstep.nxstep-art{min-height:clamp(248px,19vw,330px);padding:18px;border-radius:18px}
.stApp .nxstep-art .nxstep-copy b{font-size:clamp(21px,1.6vw,28px);line-height:1.12}
.nxsteps .nxstep-art .nxstep-number{color:#e3fcff!important;font-size:clamp(32px,2.6vw,44px);font-weight:800;line-height:1.04;font-variant-numeric:tabular-nums;padding:8px 12px;border-radius:12px;border:1px solid #58cee7a8;background:#041d37de}
.stApp .nxstep-art .nxstep-copy small{font-size:17px;line-height:1.32}
.nxsteps .nxstep-copy{padding-top:74px}
.nxroles{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}
.nxroles>div{border:1px solid #d5e2ed;background:white;padding:14px;border-radius:12px}
.nxroles b{display:block;font-size:17px;color:#103451;margin:5px 0}
.nxroles small,.kicker{font-size:12px;font-weight:750;letter-spacing:1.5px;color:#006774;text-transform:uppercase}
.nxboard{container-type:inline-size;color:#102c46}
.nxpanels{display:grid;grid-template-columns:1.06fr 1fr;gap:16px;align-items:stretch}
.nxpanel{border:1px solid #cedeee;background:white;border-radius:20px;padding:18px;min-width:0}
.nxpanel .kicker{display:flex;justify-content:space-between;margin:0 0 14px}
.nxpanel .kicker span{letter-spacing:.6px}
.flowbox{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:9px;text-align:center;align-items:stretch}
.flowbox>div,.singlebox>div{padding:9px 4px;border-radius:12px;border:1px solid var(--edge);background:var(--bg);display:flex;flex-direction:column;justify-content:center;overflow-wrap:anywhere}
.flowbox>div:nth-child(-n+3){position:relative;margin-bottom:10px}.flowbox>div:nth-child(-n+3)::after{content:"↓";position:absolute;top:100%;left:50%;transform:translateX(-50%);font-size:16px;line-height:19px;color:#60849e}.flowbox strong,.singlebox strong{font-size:16px;line-height:1.16;margin:4px 0}
.singlebox{width:68%;margin:auto;text-align:center}
.nxpanel small{font-size:12px;display:block;color:#415670}
.nxstate{color:var(--ink);font-size:13px;font-weight:750;white-space:nowrap}
.wait{--ink:#51667b;--edge:#c9d7e1;--bg:#f5f8fc}
.busy{--ink:#1242b4;--edge:#458cff;--bg:#e0efff}
.good{--ink:#00654d;--edge:#73cbb4;--bg:#eafaf5}
.warn{--ink:#904000;--edge:#f1b860;--bg:#fff5db}
.bad{--ink:#a00d27;--edge:#e48c9e;--bg:#ffedf0}
.skip{--ink:#586577;--edge:#d7dfea;--bg:#f2f4f7}
.nxwire{display:block;width:100%;height:32px}
.nxbridge{text-align:center;color:#496478;font-size:13px;padding:4px}
.nxpanel table{width:100%;border-collapse:collapse!important;font-size:14px;line-height:1.3}
.nxpanel table th,.nxpanel table td{text-align:left;padding:10px 6px!important;border:0!important;border-bottom:1px solid #e0e9f2!important}
.nxpanel table th{background:#edf3f9;color:#294863}
.nxpanel table td:first-child{font-weight:650;width:28%}
.nxpanel table td:last-child{overflow-wrap:anywhere}
.nxpanel table .nxstate{padding:5px;border-radius:6px;background:var(--bg);display:inline-block}
.nxfoot{background:#eaf1ff;color:#173b70;border-radius:9px;padding:11px;text-align:center;font-weight:650;margin-top:12px}
.nxhistory{line-height:1.8;margin-top:14px;font-size:14px;overflow-wrap:anywhere}
@container(max-width:1030px){.nxpanels{grid-template-columns:1fr}}
@container(max-width:530px){.nxpanel{padding:10px}.flowbox{gap:4px}.flowbox strong,.nxpanel table{font-size:13px}.nxpanel small,.nxstate{font-size:11px}.singlebox{width:90%}.nxpanel .kicker{letter-spacing:0;font-size:11px}.nxpanel table th,.nxpanel table td{padding:6px 3px!important}}
@media(max-width:1200px) and (min-width:980px){.nxsteps.nxsteps-art{grid-template-columns:repeat(4,minmax(0,1fr))}}
@media(max-width:979px){.nxroles{grid-template-columns:repeat(2,1fr)}}
@media(max-width:540px){.nxroles{grid-template-columns:1fr}}
.nxpanel:first-child{background:#06192d!important}.nxpanel:first-child .kicker{color:#b3efff}.nxkey{display:flex;flex-wrap:wrap;justify-content:center;gap:5px 16px;font-size:13px;font-weight:650}.nxboard img{margin:0!important}@container(max-width:520px){.nxpanel:first-child{overflow-x:auto}.nxpanel img{min-width:360px}}</style>"""


def guide():
    return (
        '<div class="nxroles">'
        + "".join(
            f"<div><small>{i+1:02} · {NAMES[i]}</small><b>{name}</b>{desc}</div>"
            for i, (name, desc) in enumerate(ROLES.values())
        )
        + "</div>"
    )


def workflow_diagram(
    logs,
    finished=False,
    failed=False,
    links=None,
    svg_only=False,
    pulse=None,
    interactive=False,
):
    from nexus.graph import picture, render

    states = {}
    links = links or []
    events = {role: [] for role in ROLES}
    active = None
    sequence = []
    for step, entry in enumerate(logs, 1):
        role, _, msg = entry.partition(": ")
        if role not in events:
            continue
        events[role].append((step, msg))
        if role != active:
            sequence.append(NAMES[list(ROLES).index(role)])
        active = role
    done = finished or failed
    nodes = {}
    rows = []
    for i, (role, (name, desc)) in enumerate(ROLES.items()):
        hist = events[role]
        step, msg = (
            hist[-1]
            if hist
            else (
                0,
                (
                    "Not required"
                    if finished
                    else "Not reached" if failed else "Awaiting assignment"
                ),
            )
        )
        issues = [
            m
            for _, m in hist[-1:]
            if m.startswith(
                (
                    "Failed",
                    "Review needed",
                    "Synthesis unavailable",
                    "Correction unavailable",
                )
            )
        ]
        if active == role and failed:
            state, label = "bad", "× Failed"
        elif active == role and not done and not msg.startswith("Failed"):
            state, label = "busy", (
                "↻ Rechecking" if msg.startswith("Rechecking") else "● Running"
            )
        elif issues:
            state, label = (
                ("bad", "× Failed")
                if msg.startswith(("Failed", "Synthesis unavailable"))
                else ("warn", "! Review")
            )
            msg = issues[-1]
            step = next(n for n, m in reversed(hist) if m == msg)
        elif hist:
            state, label = "good", (
                "✓ Verified"
                if role == "Verify" and msg.startswith("Checks passed")
                else "✓ Completed"
            )
        elif done:
            state, label = "skip", "– Skipped"
        else:
            state, label = "wait", "○ Waiting"
        states[role] = (state, label)
        badge = f'<span class="nxstate">{label}</span>'
        nodes[role] = (
            f'<div class="{state}" title="{escape(desc)}">{badge}<strong>{name}</strong><small>{NAMES[i]}</small></div>'
        )
        mark = f"{step:02} · " if step else ""
        rows.append(
            f'<tr class="{state}"><td>{NAMES[i]}</td><td>{badge}</td><td>{mark}{escape(msg[:100])}</td></tr>'
        )
    if svg_only:
        from nexus.graph import render

        return render(states, links)
    title = (
        "Run interrupted"
        if failed
        else (
            "Response ready"
            if finished and not any("Synthesis unavailable" in e for e in logs)
            else "Review tool outputs" if finished else "In progress"
        )
    )
    route = " → ".join(map(escape, sequence)) or "Waiting for task"
    return "".join(
        [
            '<div class="nxboard"><div class="nxpanels"><div class="nxpanel"><div class="kicker">Actual agent workflow<span>',
            title,
            "</span></div>",
            (
                render(states, links, interactive=True).decode()
                if interactive
                else picture(states, links, pulse)
            ),
            '<div class="nxkey"><span style="color:#68bbff">┄ Assignment</span><span style="color:#3ce2d4">➜ Evidence</span><span style="color:#c69cff">➜ Computation</span><span style="color:#63e6a3">➜ Review</span>'
            + (
                '<span style="color:#ffab52">↩ Retry</span>'
                if any(k == "retry" for a, b, k in links)
                else ""
            )
            + '</div></div><div class="nxpanel"><div class="kicker">Agent transitions<span>',
            str(len(logs)),
            " events</span></div><table><thead><tr><th>Agent</th><th>State</th><th>Latest operation</th></tr></thead><tbody>",
            *rows,
            '</tbody></table><div class="nxhistory"><b>Execution order</b><br>',
            route,
            "</div><small>Verified covers the listed checks only. Inspect sources before interpreting results.</small></div></div></div>",
        ]
    )


def inspect_run(result):
    import json
    from pathlib import Path
    from streamlit.components.v1 import declare_component

    chart = declare_component(
        "agent_network", path=str(Path(__file__).with_name("workflow"))
    )
    logs = result["logs"]
    links = result["links"]
    board = workflow_diagram(logs, finished=True, links=links, interactive=True)
    details = {}
    for key, (title, desc) in ROLES.items():
        operations = [x.split(": ", 1)[1] for x in logs if x.startswith(key + ": ")]
        rows = [title, desc]
        if not operations:
            rows += ["Skipped for this objective."]
        else:
            inputs = [ROLES[a][0] for a, b, k in links if b == key]
            rows += [
                "Input · " + (", ".join(dict.fromkeys(inputs)) or result["task"][:450]),
                "Operations · " + " → ".join(operations),
            ]
            if key == "Supervisor":
                rows.append(
                    "Assigned · "
                    + ", ".join(ROLES[b][0] for a, b, k in links if a == key)
                )
            if key == "Report":
                rows.append(result["answer"][:950])
            if key == "Verify":
                rows.extend(
                    str(t["item"]) + " · " + t["status"] for t in result["checks"][:15]
                )
            for t in result["results"]:
                if TOOLS_TO_ROLES[t["tool"]] != key:
                    continue
                out = t["output"]
                rows.append(
                    "Parameters · "
                    + json.dumps(t["args"], default=str, ensure_ascii=False)[:300]
                )
                rows.append(
                    "Result · "
                    + (
                        " / ".join(x["title"] for x in out["papers"][:4])
                        if "papers" in out
                        else str(
                            out.get("excerpts")
                            or json.dumps(out, default=str, ensure_ascii=False)
                        )
                    )[:650]
                )
            f = result["findings"].get(key)
            if f:
                rows.extend([f["summary"], *f["passages"][:3], f["required"]])
        details[key] = "\n\n".join(filter(None, rows))
    chart(board=board, style=STYLE, details=details, key="inspect_network")
