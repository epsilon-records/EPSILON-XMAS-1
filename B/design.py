import itertools
import os
import uuid
from math import *

uid = lambda: str(uuid.uuid4())
parts = {}
# panel coordinates from front in mm
led = [
    (20, 25),
    (15, 37),
    (25, 37),
    (11, 51),
    (29, 51),
    (33, 78),
    (9, 64),
    (5, 90),
    (35, 90),
    (7, 78),
    (31, 64),
    (27, 88),
    (20, 32),
    (16, 49),
    (23, 44),
    (18, 62),
    (25, 60),
    (14, 74),
    (21, 71),
    (27, 77),
    (14, 82),
    (13, 89),
    (21, 83),
]
mount = [(x, y) for x in (5, 35) for y in (14, 114)]
slots = [(x, y) for x in (7.5, 32.9) for y in (3, 125.5)]
R = [(-1, 0, 1.1, 1.4), (1, 0, 1.1, 1.4)]


def pair(d, w, h, dr=0):
    return [(i * d / 2, 0, w, h) + ((dr,) if dr else ()) for i in (-1, 1)]


pads = {
    "R": R,
    "C": R,
    "LED": pair(2.54, 1.8, 1.8, 1),
    "Film": pair(5, 1.9, 1.9, 1),
    "SMA": pair(4.4, 2, 2),
    "Bulk": pair(3, 1.4, 2.1),
    "SO8": [(i * 2.7, i * j * 1.27 / 2, 1.6, 0.65) for i in (-1, 1) for j in (3, 1, -1, -3)],
    "FET": [(-1, -0.95, 1.25, 0.65), (-1, 0.95, 1.25, 0.65), (1, 0, 1.25, 0.65)],
    "IDC": [(i * 1.27, j * 2.54, 1.8, 1.8, 1.05) for j in (2, 1, 0, -1, -2) for i in (-1, 1)],
}
names = {
    "LED": "K A",
    "SMA": "K A",
    "SO8": "GND TR OUT RESET CV THR DIS VCC",
    "FET": "G S D",
    "IDC": "-12 -12 GND GND GND GND GND GND +12 +12",
}


def add(ref, val, k, x, y, nets, sx, sy, dx=0, dy=-2):
    parts[ref] = (val, k, x, y, nets, sx * 1.27, sy * 1.27, dx, dy, uid())


G, V = "GND", "VLED"
for i, (x, y) in enumerate(led, 1):
    a = "A" + str(i)
    b = "SNOW" if i <= 11 else "PINE"
    s = 199 if i <= 11 else 273
    t = 23 + 14 * ((i - 1) if i <= 11 else (i - 12))
    add("D" + str(i), "Red", "LED", x, y, [b, a], s, t, 0, -2)
    add(
        "R" + str(i if i < 23 else 31),
        "4k7",
        "R",
        x + 0.25,
        y + 3.75,
        [a, V],
        s + 32,
        t,
        *((3.3, -1.3) if i == 8 else (0, 1.65) if i in (10, 13, 17, 19, 23) else (3.3, 0)),
    )
add("J1", "BUS", "IDC", 20, 16, ["NEG"] * 2 + [G] * 6 + ["RAW"] * 2, 36, 29, 5, 0)
add("D24", "S1M", "SMA", 12, 16, [V, "RAW"], 81, 28, 0, 2.3)
add("C7", "4u7", "Bulk", 12, 12, [V, G], 125, 28, 0, -1.7)
add("R32", "4k7", "R", 12, 21, [V, G], 125, 40, 0, 1.7)
for i, x in enumerate((10, 30)):
    t = 73 + i * 75
    a, d, o, c, g = [z + str(i + 1) for z in ["RC", "DIS", "OUT", "CV", "GATE"]]
    add("U" + str(i + 1), "7555", "SO8", x, 106, [G, a, o, V, c, a, d, V], 78, t, 0, 0)
    add(["R23", "R26"][i], "2M55", "R", x + 5, 109.75, [d, a], 120, t + 15, 0, 1.7)
    add(["R24", "R25"][i], "49k9", "R", x + 5, 101, [V, d], 120, t - 13, 0, -1.7)
    add(["C1", "C4"][i], "1u", "Film", x + (2 if not i else -2), 116, [a, G], 35, t + 20, 0, 3.8)
    add(["C2", "C3"][i], "10n", "C", x, 110, [c, G], 120, t + 28, 0, 1.6)
    add("C" + str(i + 5), "100n", "C", x, 102, [G, V], 78, t - 16, 0, -1.7)
    add("Q" + str(i + 1), "7002", "FET", x, 96, [g, G, ["SNOW", "PINE"][i]], 78, t + 35, 3.8, 0)
    add("R" + str(i + 27), "10k", "R", x - 5, 101, [o, g], 35, t - 14, 0, -1.7)
    add("R" + str(i + 29), "1M", "R", x - 5, 96, [G, g], 35, t, 0, 1.7)


def write(p, s):
    with open(p, "w") as stream:
        stream.write(s)


def fx(h=1):
    return f"(effects(font(size {h} {h})(thickness 0.15)))"


def prop(k, v, x, y, hide=""):
    return f'(property "{k}" "{v}" (at {x} {y} 0){hide}{fx()})'


lib = ""
sch = ""
root = uid()
for k, P in pads.items():
    n = len(P)
    m = n // 2 if n % 2 == 0 else 2
    pins = ""
    coords = []
    for j in range(n):
        l = j < m
        X = -10.16 if l else 10.16
        Y = round(((m - 1) / 2 - (j % m)) * 5.08, 3)
        name = names[k].split()[j] if k in names else str(j + 1)
        typ = (
            "output"
            if name == "OUT"
            else ("input" if name in ["RESET", "THR", "TR", "G"] else "passive")
        )
        pins += f'(pin {typ} line(at {X} {Y} {0 if l else 180})(length 3.81)(name "{name}" {fx()})(number "{j + 1}" {fx()}))'
    h = m * 2.54

    def draw(*points):
        return (
            "(polyline(pts"
            + "".join(f"(xy {x} {y})" for x, y in points)
            + ")(stroke(width 0.254)(type default))(fill(type none)))"
        )

    art = ""
    if k in ["C", "Bulk", "Film"]:
        for sign in (-1, 1):
            art += draw((sign * 3, 0), (sign * 0.5, 0)) + draw(
                (sign * 0.5, -1.5), (sign * 0.5, 1.5)
            )
    if k in ["LED", "SMA"]:
        art = (
            draw((-3, 0), (3, 0))
            + draw((-1, -1.3), (-1, 1.3))
            + draw((-1, 0), (1, 1.3), (1, -1.3), (-1, 0))
        )
    if k == "R":
        art = draw((-3, 0), (-2, 0), (-1.5, 1), (-0.5, -1), (0.5, 1), (1.5, -1), (2, 0), (3, 0))
    lib += f'(symbol "X:{k}" (pin_names(offset 0.5))(in_bom yes)(on_board yes){prop("Reference", "U", 0, h + 1.5)}{prop("Value", k, 0, -h - 1.5)}(symbol "{k}_0_1"(rectangle(start -6.35 {h})(end 6.35 {-h})(stroke(width 0.254)(type default))(fill(type background))){art})(symbol "{k}_1_1"{pins}))\n'
for ref, (v, k, x, y, N, X, Y, dx, dy, u) in parts.items():
    m = (len(N) + 1) // 2
    h = m * 2.54
    sch += (
        f'(symbol(lib_id "X:{k}")(at {X:.3f} {Y:.3f} 0)(unit 1)(in_bom yes)(on_board yes)(uuid {u})'
        + prop("Reference", ref, X, Y - h - 1.6)
        + prop("Value", v, X, Y + h + 1.6)
        + prop("Footprint", "X:" + k, X, Y, "(hide yes)")
        + f'(instances(project "Noel"(path "/{root}"(reference "{ref}")(unit 1)))))\n'
    )
    for j, a in enumerate(N):
        l = j < m
        xx = X + (-10.16 if l else 10.16)
        yy = Y - ((m - 1) / 2 - j % m) * 5.08
        if a.startswith("A"):
            if l:
                continue
            sch += f"(wire(pts(xy {xx:.3f} {yy:.3f})(xy {xx + 20.32:.3f} {yy:.3f}))(stroke(width 0)(type default)))"
            xx += 10.16
        sch += f'(label "{a}" (at {xx:.3f} {yy:.3f} {180 if l else 0})(effects(font(size 1 1))(justify {"right" if l else "left"} bottom)))\n'
for x, y, s in [
    (95, 17, "EPSILON-XMAS-1     B     •     POWER"),
    (273, 17, "01    SNOW     /     11"),
    (367, 17, "02    PINE     /     12"),
    (95, 62, "01    SNOW    •    0.28 Hz"),
    (95, 155, "02    PINE    •    0.28 Hz"),
    (48, 55, "J1    1+2  RED STRIPE    /    NEG isolated"),
    (98, 255, "D1-D11    SNOW     •     D12-D23    PINE     •     K to switched return"),
    (98, 262, "Fit J1 on rear.    Front view    K left    •    A right."),
    (98, 269, "R31 feeds D23.    R32 bleeds VLED.    RAW is +12 V."),
]:
    sch += f'(text "{s}" (at {x} {y} 0){fx(1.7)})'
write(
    "X.kicad_sym",
    '(kicad_symbol_lib(version 20241209)(generator "kicad_symbol_editor")'
    + lib.replace('"X:', '"')
    + ")",
)
for n, path in [("sym", "X.kicad_sym"), ("fp", "X.pretty")]:
    write(
        n + "-lib-table",
        "("
        + n
        + '_lib_table(version 7)(lib(name "X")(type "KiCad")(uri "${KIPRJMOD}/'
        + path
        + '")(options "")(descr "")))',
    )
write(
    "Noel.kicad_sch",
    f'(kicad_sch(version 20250114)(generator "eeschema")(uuid {root})(paper "A3")(title_block(title "EPSILON-XMAS-1")(rev "B"))(lib_symbols {lib}){sch}(sheet_instances(path "/"(page "1"))))',
)
import pcbnew as p

mm = p.FromMM


def pt(x, y):
    return p.VECTOR2I(mm(80 + x), mm(30 + y))


F, B = p.F_Cu, p.B_Cu


def new(panel=False):
    global board
    board = p.BOARD()
    title = p.TITLE_BLOCK()
    title.SetTitle("EPSILON-XMAS-1 / " + ("Solstice" if panel else "Noel"))
    title.SetRevision("B")
    board.SetTitleBlock(title)
    if not panel:
        board.SetCopperLayerCount(4)
    a, b, c, d = (0, 0, 40.3, 128.5) if panel else (1, 9, 39.3, 120.5)
    s = p.PCB_SHAPE(board)
    s.SetShape(p.SHAPE_T_RECT)
    s.SetStart(pt(a, b))
    s.SetEnd(pt(c, d))
    s.SetWidth(mm(0.05))
    s.SetLayer(p.Edge_Cuts)
    board.Add(s)


def line(a, b, w=0.2, L=p.F_SilkS):
    s = p.PCB_SHAPE(board)
    s.SetShape(p.SHAPE_T_SEGMENT)
    s.SetStart(pt(*a))
    s.SetEnd(pt(*b))
    s.SetWidth(mm(w))
    s.SetLayer(L)
    board.Add(s)


def text(x, y, msg, h=0.8, back=False):
    s = p.PCB_TEXT(board)
    s.SetText(msg)
    s.SetPosition(pt(x, y))
    s.SetTextSize(p.VECTOR2I(mm(h), mm(h)))
    s.SetTextThickness(mm(h * 0.17))
    s.SetLayer(p.B_SilkS if back else p.F_SilkS)
    s.SetMirrored(back)
    board.Add(s)


def footprint(k, P):
    S = (
        '(footprint "'
        + k
        + '"(version 20241229)(generator "pcbnew")(layer "F.Cu")(attr '
        + ("through_hole" if len(P[0]) == 5 else "smd")
        + ")"
    )
    for j, (x, y, w, h, *dr) in enumerate(P):
        typ = "thru_hole" if dr else "smd"
        shape = "circle" if dr and j else "rect"
        drill = (
            f'(drill {dr[0]})(layers "*.Cu" "*.Mask")'
            if dr
            else '(layers "F.Cu" "F.Paste" "F.Mask")'
        )
        S += f'(pad "{j + 1}" {typ} {shape}(at {x} {y})(size {w} {h}){drill})'
    write("X.pretty/" + k + ".kicad_mod", S + ")")


for k, P in pads.items():
    footprint(k, P)


def hole(x, y, w, h):
    f = p.FOOTPRINT(board)
    f.SetPosition(pt(x, y))
    f.SetAttributes(p.FP_BOARD_ONLY | p.FP_EXCLUDE_FROM_BOM | p.FP_EXCLUDE_FROM_POS_FILES)
    f.Reference().SetVisible(False)
    f.Value().SetVisible(False)
    a = p.PAD(f)
    a.SetAttribute(p.PAD_ATTRIB_NPTH)
    a.SetShape(p.PAD_SHAPE_OVAL if w != h else p.PAD_SHAPE_CIRCLE)
    a.SetDrillShape(p.PAD_DRILL_SHAPE_OBLONG if w != h else p.PAD_DRILL_SHAPE_CIRCLE)
    z = p.VECTOR2I(mm(w), mm(h))
    a.SetSize(z)
    a.SetDrillSize(z)
    a.SetLayerSet(p.PAD.UnplatedHoleMask())
    a.SetPosition(pt(x, y))
    f.Add(a)
    board.Add(f)


new()
nets = {}
for a in sorted({net for r in parts.values() for net in r[4]}):
    nets[a] = p.NETINFO_ITEM(board, "/" + a)
    board.Add(nets[a])
for x, y in mount:
    hole(x, y, 2.7, 2.7)
for ref, (v, k, x, y, N, X, Y, dx, dy, u) in parts.items():
    f = p.FootprintLoad(os.path.abspath("X.pretty"), k)
    f.SetFPID(p.LIB_ID("X", k))
    f.SetReference(ref)
    f.SetValue(v)
    f.SetPosition(pt(x, y))
    f.Value().SetVisible(False)
    f.SetPath(p.KIID_PATH("/" + root + "/" + u))
    r = f.Reference()
    r.SetPosition(pt(x + dx, y + dy))
    r.SetTextSize(p.VECTOR2I(mm(0.8), mm(0.8)))
    r.SetTextThickness(mm(0.14))
    r.SetLayer(p.F_SilkS)
    for j, a in enumerate(N):
        f.FindPadByNumber(str(j + 1)).SetNet(nets[a])
    board.Add(f)
    if k == "LED":
        line((x - 2.55, y - 1), (x - 2.55, y + 1))
    if k in ["SO8", "FET", "SMA"]:
        line(
            (x + pads[k][0][0] - 0.3, y + pads[k][0][1] - (1.4 if k == "SMA" else 0.75)),
            (x + pads[k][0][0] + 0.3, y + pads[k][0][1] - (1.4 if k == "SMA" else 0.75)),
            0.3,
        )
text(20, 28, "RED STRIPE   -12", 1, True)
line((14, 22.7), (26, 22.7), 0.6, p.B_SilkS)
text(16, 21, "1", 1, True)
text(26, 11, "+12", 1, True)
text(20, 55, "EPSILON-XMAS-1   /   B", 1, True)
from collections import defaultdict
from heapq import heappop, heappush

# quarter-mm routing grid
obs = defaultdict(set)
viaobs = defaultdict(set)
points = defaultdict(list)


def block(x, y, w, h, zs, a, roundpad=False):
    for i in range(floor((x - w / 2 - 1) * 4), ceil((x + w / 2 + 1) * 4) + 1):
        for j in range(floor((y - h / 2 - 1) * 4), ceil((y + h / 2 + 1) * 4) + 1):
            d = (
                hypot(i / 4 - x, j / 4 - y) - w / 2
                if roundpad
                else hypot(max(abs(i / 4 - x) - w / 2, 0), max(abs(j / 4 - y) - h / 2, 0))
            )
            if d < 0.55:
                viaobs[i, j].add(a)
            if d < 0.36:
                for z in zs:
                    obs[i, j, z].add(a)


for x, y in mount:
    block(x, y, 5.6, 5.6, [0, 1], "hole", True)
for ref, (v, k, x, y, N, *_) in parts.items():
    for (dx, dy, w, h, *dr), a in zip(pads[k], N):
        block(x + dx, y + dy, w, h, [0, 1] if dr else [0], a)
        points[a].append((round((x + dx) * 4), round((y + dy) * 4), 0))


def via(a, i, j):
    s = p.PCB_VIA(board)
    s.SetPosition(pt(i / 4, j / 4))
    s.SetFrontWidth(mm(0.7))
    s.SetDrill(mm(0.3))
    s.SetNet(nets[a])
    board.Add(s)
    block(i / 4, j / 4, 0.7, 0.7, [0, 1], a, True)
    viaobs[i, j].add("via")


def route(a, start, end=None):
    q = []
    prev = {start: None}
    cost = {start: 0}
    heappush(q, (0, 0, start))
    while q:
        _, c, r = heappop(q)
        if c != cost[r]:
            continue
        i, j, z = r
        free = not viaobs.get((i, j))
        if (end and r == end) or (not end and free):
            break
        for di, dj in [
            (1, 0),
            (-1, 0),
            (0, 1),
            (0, -1),
            (1, 1),
            (1, -1),
            (-1, 1),
            (-1, -1),
            (0, 0),
        ]:
            if not (di or dj) and not free:
                continue
            u, v, l = i + di, j + dj, z if di or dj else 1 - z
            t = u, v, l
            if not (7 <= u <= 154 and 39 <= v <= 479) or obs.get(t, set()) - {a}:
                continue
            b = c + (14 if di * dj else 10 if di or dj else 260)
            if prev[r] and prev[r] != (i - di, j - dj, z):
                b += 6
            if b >= cost.get(t, 1e9):
                continue
            cost[t] = b
            prev[t] = r
            heappush(q, (b + (10 * hypot(u - end[0], v - end[1]) if end else 0), b, t))
    else:
        print("FAILED", a, start, end)
        return
    if not end:
        via(a, i, j)
    while prev[r]:
        i, j, z = r
        u, v, l = prev[r]
        if z != l:
            via(a, i, j)
            r = prev[r]
            continue
        di, dj = u - i, v - j
        while True:
            block(r[0] / 4, r[1] / 4, 0.25, 0.25, [z], a, True)
            if prev[r] != (r[0] + di, r[1] + dj, z):
                break
            r = prev[r]
        s = p.PCB_TRACK(board)
        s.SetLayer([F, B][z])
        s.SetWidth(mm(0.25))
        s.SetStart(pt(i / 4, j / 4))
        s.SetEnd(pt(r[0] / 4, r[1] / 4))
        s.SetNet(nets[a])
        board.Add(s)


for a in [G, V]:
    for r in points[a]:
        if r[0] in (75, 85) and r[1] < 90 or r[1] == 464:
            continue
        route(a, r)
    zone = p.ZONE(board)
    zone.SetLayer(p.In1_Cu if a == G else p.In2_Cu)
    zone.SetNet(nets[a])
    zone.SetLocalClearance(mm(0.25))
    zone.SetPadConnection(p.ZONE_CONNECTION_FULL)
    zone.Outline().NewOutline()
    for x, y in [(1, 9), (39.3, 9), (39.3, 120.5), (1, 120.5)]:
        zone.Outline().Append(pt(x, y))
    board.Add(zone)
for a, P in sorted(points.items(), key=lambda z: len(z[1])):
    if a in [G, V]:
        continue
    done = [P[0]]
    while len(done) < len(P):
        _, s, t = min((dist(s, t), s, t) for s in done for t in P if t not in done)
        route(a, s, t)
        done.append(t)
p.SaveBoard("Noel.kicad_pcb", board)
board = p.LoadBoard("Noel.kicad_pcb")
p.ZONE_FILLER(board).Fill(board.Zones())
p.SaveBoard("Noel.kicad_pcb", board)
new(True)
for x, y in mount:
    hole(x, y, 2.7, 2.7)
for x, y in slots:
    hole(x, y, 6.4, 3.4)
for x, y in led:
    hole(x, y, 4.3, 4.3)


def path(*P, w=0.25):
    for a, b in itertools.pairwise(P):
        line(a, b, w)


def ring(x, y, r, w=0.2):
    s = p.PCB_SHAPE(board)
    s.SetShape(p.SHAPE_T_CIRCLE)
    s.SetCenter(pt(x, y))
    s.SetEnd(pt(x + r, y))
    s.SetWidth(mm(w))
    s.SetLayer(p.F_SilkS)
    board.Add(s)


def star(x, y, r):
    path(
        *[
            (
                x + cos(i * pi / 4) * r * (0.32 if i % 2 else 1),
                y + sin(i * pi / 4) * r * (0.32 if i % 2 else 1),
            )
            for i in range(9)
        ]
    )


for x, y in mount:
    ring(x, y, 3)
for i, (x, y) in enumerate(led):
    ring(x, y, 2.65, 0.38 if i < 11 else 0.18)
for sign in [1, -1]:

    def branch(*P, w=0.28, sign=sign):
        path(*[(20 + sign * x, y) for x, y in P], w=w)

    branch(
        (1, 21),
        (3.8, 25),
        (3.6, 29),
        (10, 40),
        (6, 40),
        (13.5, 54.5),
        (10, 54.5),
        (16, 67.5),
        (12, 67.5),
        (18, 81.5),
        (15, 81.5),
        (19, 93.8),
        (2.3, 93.8),
        (2.3, 98),
        (0, 98),
        w=0.45,
    )
    branch((3, 39), (0, 40))
    branch((9, 54), (1, 57))
    branch((11, 67), (5, 69))
    for x, y, r in [
        (8, 29, 1.4),
        (15, 38, 2),
        (16, 48, 1),
        (16, 59, 1.6),
        (10, 23, 1),
        (14, 99, 1.8),
        (6, 96, 0.8),
    ]:
        star(20 + sign * x, y, r)
    if sign == 1:
        for i in range(4):
            branch((0, 18 - i * 1.35), (0, 17.4 - i * 1.35))
    branch((4, 117), (10, 117), (11, 118), (15, 118))
for i in range(8):
    t = i * pi / 4
    line((20 + 3.3 * cos(t), 25 + 3.3 * sin(t)), (20 + 4.4 * cos(t), 25 + 4.4 * sin(t)), 0.3)
text(20, 10, "E P S I L O N", 1.85)
text(20, 106, "X M A S", 4)
text(20, 113, "S N O W   /   P I N E", 1)
star(20, 117, 1.6)
text(20, 121, "EPSILON   /   B", 1, True)
p.SaveBoard("Solstice.kicad_pcb", board)
