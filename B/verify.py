"""Audit board outputs directly. All drawing dimensions in mm from panel NW."""

import csv
import math
import re
import sys
from pathlib import Path

import pcbnew as p

out = Path(sys.argv[1])
b = p.LoadBoard("Noel.kicad_pcb")


def xy(v):
    return round(v.x / 1e6 - 80, 4), round(v.y / 1e6 - 30, 4)


def drill(name, kind):
    tools = {}
    hits = set()
    for line in (out / (name + "-B") / (name + "-" + kind + ".drl")).read_text().splitlines():
        if line.startswith("T"):
            k, _, d = line.partition("C")
            if d:
                tools[k] = float(d)
        if line.startswith("X"):
            pts = [
                (round(float(x) - 80, 3), round(-float(y) - 30, 3))
                for x, y in re.findall(r"X([.\d]+)Y(-[.\d]+)", line)
            ]
            hits.add((tools[k], *pts))
    return hits


mount = {(2.7, (x, y)) for x in (5, 35) for y in (14, 114)}
assert drill("Noel", "NPTH") == mount
assert not drill("Solstice", "PTH")
P = drill("Noel", "PTH")
E = {(0.3, xy(a.GetPosition())) for a in b.GetTracks() if isinstance(a, p.PCB_VIA)}
parts = {}
led = []
rect = []
bounds = {
    "SO8": (6.4, 5.1),
    "Film": (7.6, 5.5),
    "R": (2.2, 1.5),
    "C": (2.2, 1.5),
    "Bulk": (3.5, 2.8),
    "SMA": (5.6, 3),
    "FET": (2.7, 3.1),
    "IDC": (5.2, 12.8),
}
for f in b.GetFootprints():
    r = f.GetReference()
    if not r:
        continue
    k = str(f.GetFPID().GetLibItemName())
    parts[r] = (f.GetValue(), k)
    x, y = xy(f.GetPosition())
    if k == "LED":
        led.append((x, y))
    else:
        rect.append((r, x, y, *bounds[k]))
    for a in f.Pads():
        if a.GetDrillSize().x:
            E.add((a.GetDrillSize().x / 1e6, xy(a.GetPosition())))
assert E == P and len(P) == 110
assert len(led) == 23
assert drill("Solstice", "NPTH") == mount | {(4.3, a) for a in led} | {
    (3.4, (x, y), (x + 3, y)) for x in (6, 31.4) for y in (3, 125.5)
}
for n, w, h in [("Noel", 38.3, 111.5), ("Solstice", 40.3, 128.5)]:
    g = out / (n + "-B")
    paths = list(g.glob("*.gbr"))
    assert len(paths) == (10 if n == "Noel" else 7)
    assert all(f.read_text().strip().endswith("M02*") for f in paths)
    coords = re.findall(r"X(\d+)Y(-\d+)D0[12]", (g / (n + "-Edge_Cuts.gbr")).read_text())
    assert len(coords) == 5 and coords[0] == coords[-1]
    assert [(max(map(int, c)) - min(map(int, c))) / 1e6 for c in zip(*coords)] == [w, h]
    print(n, w, h, len(paths), "Gerbers")
print("Matched", len(P), "plated holes and all NPTH including four slots")
expected = {}
with open("BOM-B.csv") as stream:
    rows = list(csv.reader(stream))[1:]
for row in rows:
    refs = []
    for s in row[0].split():
        if "-" in s:
            a, z = s.split("-")
            refs.extend(a[0] + str(i) for i in range(int(a[1:]), int(z[1:]) + 1))
        else:
            refs.append(s)
    assert len(refs) == int(row[1])
    for r in refs:
        assert r not in expected
        expected[r] = tuple(row[2:4])
assert parts == expected and len(parts) == 68
print("BOM verified", len(parts))
gap = min(math.dist(a, c) for a in led for c in led if a != c)
assert gap > 5.3
print("LED pitch minimum", gap)
rect += [("post", x, y, 5.5, 5.5) for _, (x, y) in mount]
gaps = []
for i, (r, x, y, w, h) in enumerate(rect):
    assert 1 < x - w / 2 < x + w / 2 < 39.3 and 9 < y - h / 2 < y + h / 2 < 120.5
    for s, u, v, l, t in rect[:i]:
        gaps.append((max(abs(x - u) - (w + l) / 2, abs(y - v) - (h + t) / 2), r, s))
    for a, c in led:
        gaps.append(
            (math.hypot(max(0, abs(x - a) - w / 2), max(0, abs(y - c) - h / 2)) - 2, r, (a, c))
        )
print("Minimum body clearance", min(gaps))
assert min(gaps)[0] > 0.09
sim = (out / "simulation.txt").read_text()
for k, l, h in [
    ("period", 3.5, 3.6),
    ("high", 1.75, 1.85),
    ("onload", 0.045, 0.055),
    ("drop", 0.1, 0.25),
]:
    assert l < float(re.search(k + r"\s+=\s+(\S+)", sim)[1]) < h
print("Simulation in range")
