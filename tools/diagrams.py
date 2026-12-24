"""Render editable DOT sources. Requires Graphviz."""

from pathlib import Path
from subprocess import run
import json

folder = Path(__file__).resolve().parents[1] / "docs" / "diagrams"
for name, paths in {
    "architecture": [
        "Phone browser|TLS edge|Django views|Role + record scope|Services",
        "Services|SQLite",
        "Services|Private documents",
        "Services|Key directory",
        "Services|Event chain|Independent checkpoint",
    ],
    "data-flow": [
        "Untrusted browser|TLS · login and files|Nginx · plaintext|Local socket|Django · plaintext",
        "Django · plaintext|AES-GCM|Private disk",
        "Django · plaintext|IDs only|HMAC chain",
        "Django · plaintext|RSA-PSS|Signed decisions",
    ],
    "entities": [
        "User|Profile|Application|Decision|Loan|Installment",
        "Loan|Receipt",
        "User|Device",
        "User|Recovery",
        "Application|Document",
        "User|Notice",
        "Officer (User)|Profile",
        "Event|EventItem",
        "User|Change",
        "User|Event",
        "User|Role (enum)",
    ],
    "lifecycle": [
        "Submitted|Pending|In review|Approved|Active|Paid in full",
        "In review|Rejected",
        "Active|Overdue|Paid in full",
    ],
    "authentication": [
        "Password|Pending session|Enroll or TOTP|Fresh step|Rotate session|Dashboard",
        "Pending session|One recovery code|Rotate session",
        "Dashboard|Expiry or logout|Password",
    ],
    "network": [
        "Staff · .20|Host-only switch|Server · .10|Nginx · 443|Unix socket|Gunicorn",
        "Monitor · .30|Host-only switch",
        "Staff · .20|Local capture|Offline analysis · .30",
    ],
}.items():
    lines = [
        "digraph G {",
        'rankdir=LR; bgcolor="transparent"; nodesep=.24; ranksep=.32;',
        'node [fontname="DejaVu Sans", shape=box, style="rounded,filled", color="#d1e3f6",fillcolor="#eaf3ff",fontcolor="#103455",margin=".17,.13"]; edge [color="#2476ab",penwidth=1.5,arrowsize=.7];',
    ]
    edges = set()
    for path in paths:
        items = path.split("|")
        for a, b in zip(items, items[1:]):
            if (a, b) not in edges:
                lines.append(json.dumps(a) + " -> " + json.dumps(b) + ";")
            edges.add((a, b))
    f = folder / (name + ".dot")
    f.write_text("\n".join(lines + ["}"]))
    run(["dot", "-Tsvg", str(f), "-o", str(f.with_suffix(".svg"))], check=True)
