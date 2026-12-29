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
.nxcover{container-type:inline-size;position:relative;isolation:isolate;overflow:hidden;border-radius:20px;background:radial-gradient(ellipse at 40% 45%,#044465 0%,#02243c 38%,#02132a 82%);box-shadow:0 8px 25px #091f3926;color:white;font-family:Arial,sans-serif}
.nxcover:before{content:"";position:absolute;inset:0;z-index:-2;background:var(--hero) center/100% 100% no-repeat;mask-image:linear-gradient(to right,transparent 55.7%,black 66%);-webkit-mask-image:linear-gradient(to right,transparent 55.7%,black 66%)}
.nxcover:after{content:"";position:absolute;inset:0;z-index:-1;background:linear-gradient(to top,#001426fa,rgba(0,18,38,.70) 13%,transparent 31%)}
.nxbrand{height:17.7cqw;display:flex;align-items:center;gap:2.25cqw;padding:1cqw 4cqw 0}
.nxmark{height:13.3cqw;width:13.3cqw;position:relative;overflow:hidden;border:.17cqw solid #7be4ff;border-radius:3cqw;background:#010d24;box-shadow:0 0 1.6cqw #088bd8,inset 0 0 1cqw #14437e}
.nxmark>div{position:absolute;inset:0 0 29%;background:var(--hero) -4.68cqw -2.97cqw/100cqw auto no-repeat;mask-image:linear-gradient(black 92%,transparent)}
.nxmark b{position:absolute;bottom:1.52cqw;width:100%;text-align:center;letter-spacing:-.07cqw;font-size:2.07cqw;line-height:1;color:#fff}
.nxmark span,.nxtitle span{color:#54edff}
.nxtitle{font-size:5cqw;font-weight:800;letter-spacing:-.2cqw;line-height:1;color:white}
.nxversion,.nxmotto{font-size:1.48cqw;line-height:1.22;color:#f4fbff;font-weight:600;font-style:italic;margin-top:.65cqw;text-shadow:0 1px 4px #002035}
.nxmotto{font-size:1.58cqw;margin-top:.8cqw}
.nxwords{display:flex;justify-content:space-evenly;font-weight:600;letter-spacing:.04cqw;font-size:1.65cqw;color:white;align-items:center;height:4.5cqw;text-shadow:0 1px 4px #001029}
.nxwords b{color:#51edff;font-size:1.15em}
.nxwords div{width:24%;text-align:center;line-height:1}
.nxwords div+div{border-left:1px solid #78e6ff82}
@container(max-width:750px){
.nxbrand{height:27cqw;gap:3cqw;padding:1cqw 3cqw 0}
.nxmark{transform:scale(1.25);margin:0 1.8cqw}
.nxtitle{font-size:6.4cqw}
.nxversion,.nxmotto{font-size:2.3cqw;max-width:40cqw}
.nxwords{font-size:3cqw;height:8cqw}
.nxcover:before{background-size:128% 100%;background-position:80% center}
}
@container(max-width:500px){
.nxbrand{height:41cqw;padding-left:5cqw;gap:4.6cqw}
.nxmark{transform:scale(1.55);margin:0 3.5cqw}
.nxtitle{font-size:7.6cqw}
.nxversion,.nxmotto{font-size:3.15cqw;max-width:48cqw;line-height:1.2;margin-top:1.6cqw}
.nxcover:before{background-size:175% 100%;background-position:80% center;opacity:.46}
.nxwords{font-size:3.65cqw;display:grid;grid-template-columns:1fr 1fr;gap:2cqw;height:auto;padding:1cqw 0 4cqw}
.nxwords div{width:100%;border:none!important}
}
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
.nxkey{display:flex;flex-wrap:wrap;justify-content:center;gap:5px 16px;font-size:13px;font-weight:650}.nxboard img{margin:0!important}@container(max-width:520px){.nxpanel:first-child{overflow-x:auto}.nxpanel img{min-width:510px}}</style>"""


def guide():
    return (
        '<div class="nxroles">'
        + "".join(
            f"<div><small>{i+1:02} · {NAMES[i]}</small><b>{name}</b>{desc}</div>"
            for i, (name, desc) in enumerate(ROLES.values())
        )
        + "</div>"
    )


def workflow_diagram(logs, finished=False, failed=False, links=None, svg_only=False):
    from graph import picture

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
            for _, m in hist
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
            state, label = "busy", "● Running"
        elif issues:
            state, label = (
                ("bad", "× Failed")
                if msg.startswith(("Failed", "Synthesis unavailable"))
                else ("warn", "! Review")
            )
            msg = issues[-1]
            step = next(n for n, m in reversed(hist) if m == msg)
        elif hist:
            state, label = "good", "✓ Completed"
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
        from graph import render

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
            picture(states, links),
            '<div class="nxkey"><span style="color:#47688c">┄ Assignment</span><span style="color:#007e88">➜ Evidence</span><span style="color:#7242b5">➜ Computation</span><span style="color:#18765f">➜ Review</span><span style="color:#b45309">↩ Retry</span></div></div><div class="nxpanel"><div class="kicker">Agent transitions<span>',
            str(len(logs)),
            " events</span></div><table><thead><tr><th>Agent</th><th>State</th><th>Latest operation</th></tr></thead><tbody>",
            *rows,
            '</tbody></table><div class="nxhistory"><b>Execution order</b><br>',
            route,
            "</div><small>Completion records work performed. Review flags identify partial checks or missing evidence.</small></div></div></div>",
        ]
    )
