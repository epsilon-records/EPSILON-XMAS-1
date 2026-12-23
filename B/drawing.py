"""Generate 1:1 SVG drill drawing and assembly schedule from the saved board."""

import csv

import pcbnew as p

b = p.LoadBoard("Noel.kicad_pcb")
s = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="160mm" height="160mm" viewBox="0 0 160 160"><rect width="160" height="160" fill="white"/><g transform="translate(15 16)" font-family="monospace" font-size="2.25" fill="#163a3f">'
]


def txt(x, y, t):
    s.append(f'<text x="{x}" y="{y}">{t}</text>')


def rect(x, y, w, h, r=0):
    s.append(
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="none" stroke="#126763" stroke-width=".15"/>'
    )


rect(0, 0, 40.3, 128.5)
s.append('<g stroke-dasharray="1,1">')
rect(1, 9, 38.3, 111.5)
s.append("</g>")
for x in (7.5, 32.9):
    for y in (3, 125.5):
        rect(x - 3.2, y - 1.7, 6.4, 3.4, 1.7)
for x in (5, 35):
    for y in (14, 114):
        rect(x - 1.35, y - 1.35, 2.7, 2.7, 1.35)
txt(
    0,
    -8,
    "EPSILON-XMAS-1   /   B     FRONT     mm     +X right    +Y down    origin panel top left",
)
txt(0, -3, "|----- 40.30 -----|")
txt(-13, 64, "128.50")
rows = []
for f in b.GetFootprints():
    r = f.GetReference()
    if not r:
        continue
    a = f.GetPosition()
    x, y = round(a.x / 1e6 - 80, 3), round(a.y / 1e6 - 30, 3)
    rows.append(
        (r, x, y, "rear" if r == "J1" else "front", f.GetValue(), str(f.GetFPID().GetLibItemName()))
    )
rows.sort(key=lambda t: (t[0][0], int(t[0][1:])))
with open("Placement-B.csv", "w") as stream:
    w = csv.writer(stream, lineterminator="\n")
    w.writerow(["Ref", "Panel_X_mm", "Panel_Y_mm", "Body", "Value", "Land"])
    w.writerows(rows)
for r, x, y, side, value, k in rows:
    if k != "LED":
        continue
    rect(x - 2.15, y - 2.15, 4.3, 4.3, 2.15)
    txt(x - 1.4, y + 0.7, r[1:])
    i = int(r[1:]) - 1
    txt(49 + 34 * (i // 12), 11 + 4 * (i % 12), f"{r:4} {x:4.1f} {y:5.1f}")
for x in [49, 83]:
    txt(x, 5, "LED    X     Y")
for i, t in enumerate(
    [
        "23x Ø4.30 NPTH   /   LED schedule above",
        "4x Ø2.70 both boards   X5,35 × Y14,114",
        "4x 6.40 x 3.40 horizontal NPTH R1.70",
        "centres X7.50,32.90 × Y3,125.50",
        "pitch 25.40 horizontal / 122.50 vertical",
        "Dashed PCB 38.30 x 111.50 at (1,9)",
        "Stack from front, mm",
        "panel 1.60 | gap 12.00 | PCB 1.60",
        "LED apex +1.0 proud, K left",
        "Profile ±0.10   NPTH +0.10/-0.00",
        "hole centres ±0.10 per axis",
        "1:1 at 100%   verify scale below",
        "|-------- 20 mm --------|",
    ]
):
    txt(49, 65 + 5 * i, t)
rect(49, 127, 20, 0.25)
s.append("</g></svg>")
with open("Mechanical-B.svg", "w") as stream:
    stream.write("\n".join(s))
