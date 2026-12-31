"""Network of observed agent handoffs. No unrecorded edges."""

from base64 import b64encode
from html import escape

P = {
    "Supervisor": (450, 70),
    "Research": (450, 250),
    "Math": (123, 451),
    "Engineering": (341, 451),
    "Simulation": (559, 451),
    "Data": (777, 451),
    "Verify": (450, 654),
    "Report": (450, 834),
}
LABEL = [
    "Investigator",
    "Literature",
    "Mathematics",
    "Engineering",
    "Simulation",
    "Data analysis",
    "Reviewer",
    "Writer",
]
ICONS = [
    "M0 -23 L23 -5 L14 22 H-14 L-23 -5 Z M0 0L0 -23 M0 0L23 -5 M0 0L14 22 M0 0L-14 22 M0 0L-23 -5",
    "M0 21V-15Q-10 -23 -25 -18V16Q-10 12 0 21Q10 12 25 16V-18Q10 -23 0 -15 M-18 -7L-8 -5 M8 -5L18 -7",
    "M16 -14V-21H-17L0 0L-17 21H16V14",
    "M-22 -13L0 -26L22 -13V13L0 26L-22 13Z M0 26V0L-22 -13 M0 0L22 -13 M-11 -20L11 -7V5",
    "M-26 0H-17L-9 -23L0 23L10 -13L16 0H26",
    "M-24 -24V22H26M-13 12V-3H-7V12ZM0 12V-20H6V12ZM13 12V-10H19V12Z",
    "M0 -25L21 -16V-1Q19 16 0 26Q-19 16 -21 -1V-16Z M-10 -1L-2 7L11 -7",
    "M-18 22V-22H6L18 -10V22Z M6 -22V-10H18 M-9 -1H9 M-9 7H9 M-9 15H2",
]
COLORS = dict(
    good="#42efbb",
    busy="#5ebcff",
    warn="#ffb94f",
    bad="#ff717e",
    wait="#91a7c3",
    skip="#8ca2be",
)
LINES = dict(
    assign="#68bbff",
    evidence="#3ce2d4",
    compute="#c69cff",
    review="#63e6a3",
    retry="#ffab52",
)


def path(a, b):
    x, y = P[a]
    u, v = P[b]
    if a == "Verify":
        return (
            "M506 654 C915 635 926 78 508 70"
            if b == "Supervisor"
            else "M530 654 C663 654 663 834 530 834"
        )
    if b == "Verify" and a in ("Research", "Supervisor"):
        return f"M{x-56} {y} C5 {y} 24 204 24 450 Q24 654 392 654"
    if y == v:
        return f"M{x+55} {y}H{u-58}"
    if a == "Supervisor" and v == 451:
        d = 1 if u > 450 else -1
        return f"M{450+d*46} 104 Q{u+85*d} 171 {u+15*d} 394"
    if a == "Supervisor":
        return "M393 70 C239 70 239 250 391 250"
    if b == "Verify":
        return f"M{x+38} {y+41} C{x+90} 586 {u+(x-u)*.32} 550 {u+(x-u)*.13} {v-58}"
    return f"M{x+(u-x)*.14} {y+45} C{x+(u-x)*.52} 328 {u} 316 {u} {v-58}"


def render(states, links, pulse=(), interactive=False):
    s = [
        """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 975" font-family="Arial, sans-serif" text-anchor="middle"><defs>
    <radialGradient id="night"><stop stop-color="#0b2d4b"/><stop offset="1" stop-color="#041326"/></radialGradient>
    <pattern id="dots" width="28" height="28" patternUnits="userSpaceOnUse"><circle cx="3" cy="3" r="1.1" fill="#5ddafa" opacity=".2"/></pattern>
    <filter id="glow" x="-80%" y="-80%" width="260%" height="260%"><feGaussianBlur stdDeviation="8"/></filter>
    <style>.role:focus .outer,.role:hover .outer{stroke:white;stroke-width:6}.role{outline:none} @media(prefers-reduced-motion:reduce){.light{display:none}}</style>"""
    ]
    for k, c in LINES.items():
        s.append(
            f'<marker id="{k}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto"><path d="M0 0L10 5L0 10Z" fill="{c}"/></marker>'
        )
    s.append(
        '</defs><rect width="900" height="975" rx="24" fill="url(#night)"/><rect width="900" height="975" rx="24" fill="url(#dots)"/>'
    )
    for a, b, k in dict.fromkeys(map(tuple, links)):
        d = path(a, b)
        c = LINES[k]
        dash = 'stroke-dasharray="9 7"' if k in ["retry", "assign"] else ""
        s.append(
            f'<path d="{d}" stroke="{c}" fill="none" stroke-width="3.5" opacity=".84" {dash} marker-end="url(#{k})"/>'
        )
        if (a, b, k) in (pulse or []):
            s.append(
                f'<circle class="light" r="7" fill="white" stroke="{c}" stroke-width="4" visibility="hidden"><set attributeName="visibility" to="visible" dur=".6s"/><animateMotion dur=".6s" path="{d}"/></circle>'
            )
    for i, (key, (x, y)) in enumerate(P.items()):
        state, label = states[key]
        c = COLORS[state]
        name = LABEL[i]
        button = (
            f'role="button" tabindex="0" aria-label="{name}" data-role="{key}" style="cursor:pointer"'
            if interactive
            else ""
        )
        s.append(
            f'<g class="role" {button} transform="translate({x} {y})"><title>{name} · {escape(label)}</title>'
        )
        if state not in ("skip", "wait"):
            s.append(
                f'<circle r="53" stroke="{c}" fill="none" stroke-width="10" opacity=".43" filter="url(#glow)"/>'
            )
        if state == "busy":
            s.append(
                f'<circle class="light" r="57" stroke="{c}" stroke-width="3" fill="none"><animate attributeName="r" values="55;68;55" dur="1s" repeatCount="indefinite"/></circle>'
            )
        s.append(
            f'<circle r="51" class="outer" stroke="{c}" stroke-width="3" fill="#09233c"/><circle r="43" stroke="{c}" opacity=".42" fill="none"/><path d="{ICONS[i]}" stroke="{c}" fill="none" stroke-width="3.8" stroke-linecap="round" stroke-linejoin="round"/><text y="81" fill="#f4faff" font-size="23" font-weight="700" stroke="#06192d" stroke-width="7" paint-order="stroke">{name}</text><text y="107" fill="{c}" font-size="20" stroke="#06192d" stroke-width="5" paint-order="stroke">{escape(label)}</text></g>'
        )
    return "".join(s + ["</svg>"]).encode()


def picture(states, links, pulse=None):
    data = b64encode(render(states, links, pulse)).decode()
    return f'<img style="width:100%;display:block" alt="Agent transitions" src="data:image/svg+xml;base64,{data}">'
