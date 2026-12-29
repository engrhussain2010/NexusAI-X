"""Render a directed graph from the handoff ledger. Nodes have fixed roles."""

from html import escape
from base64 import b64encode

POINTS = {
    "Supervisor": (450, 63),
    "Research": (450, 220),
    "Math": (117, 394),
    "Engineering": (339, 394),
    "Simulation": (561, 394),
    "Data": (783, 394),
    "Verify": (450, 574),
    "Report": (450, 740),
}
TEXT = {
    "Supervisor": ["Principal Investigator"],
    "Research": ["Literature Scholar"],
    "Math": ["Mathematical", "Analyst"],
    "Engineering": ["Engineering", "Specialist"],
    "Simulation": ["Simulation", "Scientist"],
    "Data": ["Data", "Analyst"],
    "Verify": ["Scientific Reviewer"],
    "Report": ["Scientific Writer"],
}
COLORS = {
    "good": ("#e1faf3", "#057961"),
    "bad": ("#fff1ee", "#af2541"),
    "skip": ("#f4f6fa", "#728196"),
    "wait": ("#f2f6fc", "#65758f"),
    "busy": ("#d9edff", "#1557bd"),
    "warn": ("#fff2d5", "#995815"),
}
LINES = {
    "assign": "#607e9e",
    "evidence": "#007e88",
    "compute": "#7242b5",
    "review": "#18765f",
    "retry": "#b45309",
}


def render(states, links):
    chunks = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 819" font-family="DejaVu Sans,Arial,sans-serif" text-anchor="middle">'
    ]
    for k, c in LINES.items():
        chunks.append(
            f'<marker id="{k}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto"><path d="M0 0L10 5L0 10Z" fill="{c}"/></marker>'
        )
    for a, b, k in dict.fromkeys(map(tuple, links)):
        x, y = POINTS[a]
        u, v = POINTS[b]
        h = 60 if y == 394 else 48
        j = 60 if v == 394 else 48
        if k == "retry":
            path = "M 640 574 C 961 574 975 63 644 63"
        elif a == "Supervisor" and b == "Verify":
            path = "M 262 63 C 10 63 4 106 4 320 L4 471 Q4 574 260 574"
        elif a == "Research" and b == "Verify":
            path = "M 260 220 C 28 220 4 260 4 325 L4 474 Q4 574 260 574"
        elif y == v:
            path = f"M{x} {y+h} C{x} 510 {u} 510 {u} {v+j+3}"
        elif a == "Supervisor" and v == 394:
            s = 1 if u > 450 else -1
            path = f"M{450+s*165} 111 C{450+s*330} 157 {u+s*90} 233 {u+s*50} 331"
        else:
            mid = (y + h + v - j) / 2
            path = f"M{x} {y+h} C{x} {mid} {u} {mid} {u} {v-j-4}"
        dash = 'stroke-dasharray="8 6"' if k in ("retry", "assign") else ""
        chunks.append(
            f'<path d="{path}" fill="none" stroke="{LINES[k]}" stroke-width="3.6" {dash} marker-end="url(#{k})"/>'
        )
    for role, (x, y) in POINTS.items():
        status, label = states[role]
        bg, ink = COLORS[status]
        w, h = (204, 120) if y == 394 else (380, 96)
        chunks.append(
            f'<rect x="{x-w/2}" y="{y-h/2}" width="{w}" height="{h}" rx="19" stroke="{ink}" fill="{bg}" stroke-width="{4 if status=="busy" else 2}"/>'
        )
        for n, line in enumerate(TEXT[role]):
            chunks.append(
                f'<text x="{x}" y="{y-h/2+33+25*n}" font-size="{21 if y==394 else 24}" font-weight="700" fill="#112f4b">{line}</text>'
            )
        chunks.append(
            f'<text x="{x}" y="{y+h/2-18}" font-size="19" font-weight="600" fill="{ink}">{escape(label)}</text>'
        )
    chunks.append("</svg>")
    return "".join(chunks).encode()


def picture(states, links):
    encoded = b64encode(render(states, links)).decode()
    return f'<img alt="Directed agent handoffs. Agent status and sequence are in the adjacent table." style="display:block;width:100%;max-height:650px" src="data:image/svg+xml;base64,{encoded}">'
