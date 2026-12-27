"""W01 F. Editable two-channel water-lab electronics for offline study.

PCB coordinates are in mm, origin at upper left, positive Y points down.
Pin 1 designations and channel names apply to this standalone board only.
"""
from pathlib import Path
from dataclasses import dataclass
from html import escape
import argparse
import csv
import io
import itertools
import json
import zipfile

ROOT = Path(__file__).resolve().parent
SIZE = (104, 72)
MOUNTS = [(5, 5), (99, 5), (5, 67), (99, 67)]


@dataclass(frozen=True)
class Part:
    value: str
    package: str
    # Each pin is a tuple of function, net, X and Y. Pin 1 comes first.
    pins: tuple
    od: float
    hole: float


def design():
    parts = {}
    digital = "TX RX RST GND D2 D3 D4 D5 D6 D7 D8 D9 D10 D11 D12".split()
    analog = "D13 3V3 AREF A0 A1 A2 A3 A4 A5 A6 A7 5V RST GND VIN".split()
    active = {"GND": "GND", "5V": "V5", "A0": "ADC_A", "A1": "ADC_B",
              "D5": "BIAS_A", "D6": "BIAS_B", "D2": "TRIP_A", "D3": "TRIP_B"}
    parts["U1"] = Part("Nano Classic 5V", "NANO-2X15-P2.54-W15.24", tuple(
        (name, active.get(name, ""), round(5.08+2.54*(14-i if row == 0 else i), 2), y)
        for row, (names, y) in enumerate([(digital, 28.38), (analog, 43.62)])
        for i, name in enumerate(names)), 1.8, 1.05)
    # DIP notch on right. From pin 1 at the upper right, count counterclockwise.
    parts["U2"] = Part("MCP6002-I/P", "DIP8-P2.54-W7.62", (
        ("OUTA", "OUT_A", 58.62, 32), ("INA-", "OUT_A", 56.08, 32),
        ("INA+", "P_A", 53.54, 32), ("VSS", "GND", 51, 32),
        ("INB+", "P_B", 51, 39.62), ("INB-", "OUT_B", 53.54, 39.62),
        ("OUTB", "OUT_B", 56.08, 39.62), ("VDD", "V5", 58.62, 39.62)), 1.8, 1.)
    # U3 is a pin-for-pin SOIC8 breakout, not a native DIP part.
    parts["U3"] = Part("MCP6562-E/SN", "SOIC8-1TO1-DIP8-P2.54-W7.62", (
        ("OUTA", "TRIP_A", 26, 9), ("INA-", "CLAMP", 26, 11.54),
        ("INA+", "OUT_A", 26, 14.08), ("VSS", "GND", 26, 16.62),
        ("INB+", "OUT_B", 33.62, 16.62), ("INB-", "CLAMP", 33.62, 14.08),
        ("OUTB", "TRIP_B", 33.62, 11.54), ("VDD", "V5", 33.62, 9)), 1.8, 1.05)
    footprints = {"C": ("MLCC-P2.54", 1.75, 2.54), "F": ("PPTC-RADIAL-P5.08", 1.75, 5.08),
                  "D": ("DO-35-P10.16", 1.8, 10.16), "R": ("AXIAL-P10.16", 1.8, 10.16)}

    def pair(ref, value, n1, n2, x, y, dx=1, dy=0):
        package, od, pitch = footprints[ref[0]]
        a, b = ("A", "K") if ref[0] == "D" else ("1", "2")
        parts[ref] = Part(value, package, ((a, n1, x, y),
            (b, n2, round(x+dx*pitch, 2), round(y+dy*pitch, 2))), od, .90)

    for i, ch in enumerate("AB", 1):
        y = 13 if i == 1 else 49
        v, p, sig = "V_"+ch, "P_"+ch, "SIG_"+ch
        parts[f"W{i}"] = Part("MODULE "+ch, "WIRE3-P5.00",
                              (("G", "GND", 97, y), ("+", v, 97, y+5),
                               ("SIG", sig, 97, y+10)), 2.8, 1.2)
        pair(f"F{i}", "PPTC 50mA", "V5", v, 74, y+1)
        pair(f"C{i}", "100n", v, "GND", 87, y+5, 0, -1)
        pair(f"R{i}", "22k", sig, p, 88, y+10, -1)
        pair(f"R{i+2}", "330k", p, "BIAS_"+ch, 55, y+5, -1)
        pair(f"D{i}", "1N4148", p, "CLAMP", 66, 29 if i == 1 else 43)
        pair(f"R{i+6}", "1k", "OUT_"+ch, "ADC_"+ch, 25.16, 52 if i == 1 else 60, -1)
    pair("R5", "330R", "V5", "CLAMP", 65, 34)
    pair("R6", "470R", "CLAMP", "GND", 75.16, 39)
    pair("C3", "100n", "V5", "GND", 63, 39.62, 0, -1)

    pair("C4", "100n", "V5", "GND", 40, 9, 0, 1)

    tracks = []
    def path(net, layer, *seq):
        width = .64 if net in ("V_A", "V_B", "V5", "GND") else .38
        tracks.append((layer, net, width, seq))

    for ch, y in (("A", 13), ("B", 49)):
        path("GND", 1, (97, y), (89.46, y), (87, y+2.46))
        path("V_"+ch, 1, (97, y+5), (87, y+5), (83.08, y+5), (79.08, y+1))
        path("SIG_"+ch, 1, (97, y+10), (88, y+10))
    path("P_A", 1, (77.84, 23), (72, 23), (66, 29), (62, 29), (61, 28), (57.54, 28), (53.54, 32))
    path("P_A", 1, (55, 18), (62, 25), (62, 29))
    path("P_B", 1, (77.84, 59), (75, 59), (66, 50), (66, 43), (60, 43), (56, 47), (54, 47),
         (51, 44), (51, 39.62))
    path("P_B", 1, (55, 54), (55, 48), (56, 47))
    path("CLAMP", 1, (76.16, 29), (76.16, 33), (75.16, 34), (75.16, 39), (76.16, 40), (76.16, 43))
    path("V5", 1, (58.62, 39.62), (63, 39.62), (65, 37.62), (65, 34))
    path("GND", 2, (51, 32), (51, 34), (59.92, 34), (63, 37.08))
    path("GND", 2, (33.02, 28.38), (33.02, 38.54), (38.1, 43.62))
    path("GND", 1, (33.02, 28.38), (33.02, 25.5), (35.02, 23.5), (37.02, 23.5), (42.5, 23.5), (51, 32))
    path("GND", 2, (63, 37.08), (83.4, 37.08), (85.32, 39), (87, 40.68), (87, 51.46))
    path("GND", 2, (85.32, 39), (85.32, 17.14), (87, 15.46))
    path("V5", 2, (65, 34), (63, 32), (63, 25), (74, 14))
    path("V5", 2, (63, 39.62), (67.62, 39.62), (74, 46), (74, 50))
    path("V5", 2, (33.02, 43.62), (33.02, 46), (35.02, 48), (45, 48), (48, 45), (48, 39), (50.5, 36.5), (55.5, 36.5), (58.62, 39.62))
    path("BIAS_A", 2, (22.86, 28.38), (22.86, 22), (25.66, 19.2), (43.64, 19.2), (44.84, 18))
    path("BIAS_B", 1, (20.32, 28.38), (20.32, 33.32), (24, 37), (40, 37),
         (44.84, 41.84), (44.84, 54))
    path("OUT_A", 2, (58.62, 32), (56.08, 32))
    path("OUT_B", 2, (53.54, 39.62), (56.08, 39.62))
    path("ADC_A", 1, (12.7, 43.62), (12.7, 49.70), (15, 52))
    path("ADC_B", 1, (15.24, 43.62), (15.24, 47.24), (19, 51), (19, 56), (15, 60))
    path("V5", 1, (33.62, 9), (40, 9))
    path("CLAMP", 1, (26, 11.54), (31.08, 11.54), (33.62, 14.08))
    path("V5", 1, (40, 9), (69, 9), (74, 14))
    path("OUT_A", 1, (56.08, 32), (56.08, 34.1), (48, 34.1), (47, 35.1), (47, 55), (44, 58), (31.16, 58), (25.16, 52))
    path("OUT_B", 2, (53.54, 39.62), (53.54, 48.46), (42, 60), (25.16, 60))
    # Auxiliary taps and comparator outputs
    path("OUT_A", 2, (56.08, 32), (56.08, 26.08), (50.4, 20.4), (32.32, 20.4))
    path("OUT_A", 1, (32.32, 20.4), (26, 14.08))
    path("OUT_B", 1, (53.54, 39.62), (53.54, 37.54), (51.6, 35.6), (49, 35.6))
    path("OUT_B", 2, (49, 35.6), (48.5, 35.1), (48.5, 26), (44.12, 21.62), (35, 21.62))
    path("OUT_B", 1, (35, 21.62), (33.62, 20.24), (33.62, 16.62))
    path("TRIP_A", 1, (26, 9), (23, 9), (21, 11), (21, 18), (25, 22), (29, 22), (30.48, 23.48), (30.48, 28.38))
    path("TRIP_B", 2, (33.62, 11.54), (31.54, 11.54), (27, 7), (21, 7), (19, 9), (19, 17))
    path("TRIP_B", 1, (19, 17), (19, 18.5), (27.94, 27.44), (27.94, 28.38))
    path("GND", 2, (26, 16.62), (26, 18.2), (38.8, 18.2), (40, 17))
    path("GND", 1, (40, 11.54), (40, 17), (40, 20.52), (37.02, 23.5))
    path("CLAMP", 2, (33.62, 14.08), (63.92, 14.08), (67, 11), (74, 11), (76.16, 13.16), (76.16, 29))
    return dict(sorted(parts.items())), tracks


VIAS = {"OUT_A": [(32.32, 20.4)], "OUT_B": [(49, 35.6), (35, 21.62)], "TRIP_B": [(19, 17)], "GND": [(40, 17)]}


def fmt(n):
    return ("%.6f" % n).rstrip("0").rstrip(".") if isinstance(n, float) else str(n)


def rec(*values):
    return "~".join(map(fmt, values))


def pts(points):
    return " ".join(fmt(n) for point in points for n in point)


def attrs(*values):
    return chr(96).join((*values, ""))


def u(mm):
    return fmt(mm / .254)


def pos(x, y):
    return fmt(400+x/.254), fmt(300+y/.254)


def source(kind):
    return {"head": {"docType": str(kind), "editorVersion": "6.5.34", "newgId": True,
                     "c_para": {}, "x": 400, "y": 300},
            "canvas": ("CA~2020~1430~#FFFFFF~yes~#D8D8D8~10~2020~1430~line~10~pixel~5~400~300"
                       if kind == 1 else
                       "CA~2400~2400~#101820~yes~#505960~5~1200~1200~dot~1~mm~1~45~visible~0.5~400~300"),
            "shape": []}


def identifier():
    numbers = itertools.count(2000)
    return lambda: "gge"+str(next(numbers))


# Stroke lettering keeps the artwork local when moving between LCEDA editions.
# Each point is a hex index in a three-column, five-row grid.
FONT = {"0": "02ec0.2c", "1": "31d.ce", "2": "0286ce", "3": "02ec.68",
        "4": "068.2e", "7": "02d", "8": "02ec0.68", "9": "2086.2ec",
        "A": "c315e.68", "B": "c01576.7bdc", "C": "20ce", "D": "c015bdc",
        "E": "20ce.67", "G": "20ce87", "H": "0c.2e.68", "I": "02.1d.ce",
        "K": "0c.26e", "L": "0ce", "M": "c072e", "N": "c0e2", "O": "02ec0",
        "P": "c0286", "R": "c0286.7e", "S": "2068ec", "T": "02.1d",
        "U": "0ce2", "V": "09db2", "W": "0c7e2", "Y": "072.7d",
        "+": "68.4a", "-": "68", "/": "c2", " ": ""}


FONT.update({"3": "02ec.68", "5": "2068ec", "6": "20ce86", "H": "0c.2e.68",
             "M": "c042e", "Z": "02ce", "F": "20c.68"})


def board(parts, tracks, uid):
    pcb = source(3)
    layers = ("TopLayer BottomLayer TopSilkLayer BottomSilkLayer TopPasterLayer "
              "BottomPasterLayer TopSolderLayer BottomSolderLayer Ratlines "
              "BoardOutline Multi-Layer Document").split()
    colors = "FF3333 3880FF FFFFA0 99AAAB 808080 800000 800080 AA00FF 6464FF FF00FF C0C0C0 FFFFFF".split()
    pcb["layers"] = [rec(i, name, "#"+color, str(i not in (5, 6, 7, 8)).lower(),
                         str(i == 1).lower(), "true")
                     for i, (name, color) in enumerate(zip(layers, colors), 1)]
    pcb.update(objects=[], preference={"hideFootprints": "", "hideNets": ""})
    pcb["DRCRULE"] = {k: float(u(v)) for k, v in dict(trackWidth=.3, track2Track=.25,
                      pad2Pad=.25, track2Pad=.25, hole2Hole=.4, holeSize=.4).items()}
    shapes = pcb["shape"]

    def path(layer, line, width=.18, net=""):
        return rec("TRACK", u(width), layer, net, pts(pos(*p) for p in line), uid(), 0)

    def ink(x, y, text, height=1.25):
        # Coordinates specify the centre of the complete string.
        out = []
        for j, char in enumerate(text):
            for stroke in FONT[char].split("."):
                if not stroke:
                    continue
                line = []
                for digit in stroke:
                    k = int(digit, 16)
                    cx = x+height*((j-(len(text)-1)/2)*.94+.30*((k % 3)-1))
                    line.append((cx, y+height*(k//3-2)*.25))
                out.append(path(3, line, .18 if height < 2 else .30))
        return out

    w, h = SIZE
    shapes.append(path(10, [(0, 0), (w, 0), (w, h), (0, h), (0, 0)], .10))
    for x, y in MOUNTS:
        shapes.append(rec("HOLE", *pos(x, y), u(1.8), uid(), 0))
    for layer, net, width, points in tracks:
        shapes.append(path(layer, points, width, net))

    for net, sites in VIAS.items():
        for x, y in sites:
            shapes.append(rec("VIA", *pos(x, y), u(1.20), net, u(.25), uid(), 0))

    for i, (ref, part) in enumerate(parts.items(), 100):
        _, _, x, y = part.pins[0]
        legend = attrs("package", part.package, "name", part.value)
        items = [rec("LIB", *pos(x, y), legend, 0, "", "gge"+str(i), 1, "", 0, "", "", "", "")]
        for kind, text in [("P", ref), ("N", part.value)]:
            items.append(rec("TEXT", kind, *pos(x, y-2.5), u(.18), 0, "", 3, "",
                             u(1.25), text, "", "none", uid(), 0, "", ""))
        def outline(x0, y0, x1, y1):
            items.append(path(3, [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]))

        if ref.startswith("W"):
            items.extend(ink(92.4, y-3.4, ref, 1.35))
            for name, _, _, row in part.pins:
                items.extend(ink(92.8, row, name, 1.16))
            items.append(path(3, [(99.25, y), (100.35, y-.60), (100.35, y+.60), (99.25, y)]))
        elif ref == "U1":
            outline(1.0, 26.45, 45, 45.55)
            items.extend(ink(23, 34, "U1  NANO", 1.9))
            items.extend(ink(23, 38, "5V  16 MHZ", 1.45))
            items.extend(ink(7, 36, "USB", 1.3))
            items.append(path(3, [(4, 35), (3, 36), (4, 37)]))
            items.extend(ink(40.5, 30.8, "1"))
        elif ref == "U2":
            items.append(path(3, [(60.45, 34.31), (60.45, 30.05), (49.2, 30.05), (49.2, 34.3)]))
            items.append(path(3, [(49.2, 37), (49.2, 41.57),
                                  (60.45, 41.57), (60.45, 37.31), (59.45, 36.31),
                                  (59.45, 35.31), (60.45, 34.31)]))
            items.extend(ink(54.8, 27.8, ref, 1.55))
            items.extend(ink(59.6, 28.3, "1"))
        elif ref == "U3":
            items.append(path(3, [(30.9, 20.52), (22.7, 20.52), (22.7, 5.1),
                                  (36.92, 5.1), (36.92, 20.52), (33.7, 20.52)]))
            items.extend(ink(29.8, 3.25, "U3  1 TO 1", 1.32))
            items.extend(ink(26, 6.8, "1", 1.10))
            items.append(path(3, [(22.14, 9), (21.03, 8.3), (21.03, 9.7), (22.14, 9)]))
        else:
            mx, my = [(e+f)/2 for e, f in zip(part.pins[0][2:], part.pins[1][2:])]
            if ref.startswith("C"):
                outline(mx-1.68, my-2.9, mx+1.68, my+2.9)
                items.extend(ink(mx, my-4.52 if ref != "C3" else my+4.64, ref))
            elif ref.startswith("F"):
                outline(mx-4.2, my-1.74, mx+4.2, my+1.74)
                items.extend(ink(mx, my-3.3, ref))
            elif ref.startswith("D"):
                outline(mx-2.45, my-1.25, mx+2.45, my+1.25)
                for offset in (1.4, 1.7):
                    items.append(path(3, [(mx+offset, my-1.25), (mx+offset, my+1.25)], .28))
                items.extend(ink(mx-1, my-2.7, ref))
                items.extend(ink(mx+7.6, my, "K"))
            else:
                outline(mx-3.48, my-1.35, mx+3.48, my+1.35)
                above = ref in ("R3", "R7", "R8", "R5")
                items.extend(ink({"R5": 65.8, "R6": 82.5}.get(ref, mx), my+(-2.97 if above else 2.97), ref))
        for no, (_, net, x1, y1) in enumerate(part.pins, 1):
            items.append(rec("PAD", "ELLIPSE", *pos(x1, y1), u(part.od), u(part.od), 11,
                             net, no, u(part.hole/2), "", 0, uid(), 0, "", "Y", 0, 0, .2, "", ""))
        shapes.append("#@$".join(items))
    for x, y, title, height in [(66, 4.45, "W01   /   REV F", 2.04),
                                (11, 14, "USB", 1.7), (11, 17.6, "ONLY", 1.35),
                                (85.6, 30, "A", 2.4), (85.6, 44, "B", 2.4),
                                (53.6, 65, "WATER LAB   /   DRY ZONE", 1.55),
                                (53.6, 68.6, "NO MEDICAL USE", 1.27)]:
        shapes.extend(ink(x, y, title, height))
    shapes.append(path(3, [(90.5, 36), (102, 36)]))
    return pcb


def schematic(parts, uid):
    sch = source(1)
    out = sch["shape"]
    blue, red, green = "#173D50", "#9E4347", "#077769"

    def text(x, y, s, size=11, kind="L", color=blue, style="", visible=1):
        return rec("T", kind, x, y, 0, color, "Arial", str(size)+"pt", style, "normal",
                   "", "comment", s, visible, "start", uid(), 0)

    def line(points, color=red):
        return rec("PL", pts(points), color, 1.8, 0, "none", uid(), 0)

    def wire(a, b):
        out.append(rec("W", pts((a, b)), green, 1.8, 0, "none", uid(), 0))

    def label(x, y, name):
        out.append(rec("N", x, y, 0, blue, name, uid(), "start", x+14, y-7, "Arial", "10pt", 0))

    def dot(x, y):
        out.append(rec("J", x, y, 3, green, uid(), 0))

    def pin(x, y, angle, number, name, show=0):
        dx, dy = {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}[angle]
        a, b = x+20*dx, y+20*dy
        stroke = f"M {x} {y} "+(f"h {dx*20}" if dx else f"v {dy*20}")
        return "^^".join([rec("P", "show", 0, number, x, y, angle, uid(), 0), rec(x, y),
            rec(stroke, red), rec(show, a+dx*12, b+4, 0, name, "end" if dx < 0 else "start",
                                 "Arial", "10pt"),
            rec(show, x+dx*4, y-5, 0, number, "start" if dx < 0 else "end", "Arial", "8pt"),
            rec(0, a, b), rec(0, f"M {a} {b}")])

    def lib(ref, x, y, tx, ty, items, vertical=False):
        part = parts[ref]
        fields = attrs("package", part.package, "name", part.value, "nameAlias", "Value",
                       "Value", part.value, "pre", ref)
        key = "gge"+str(list(parts).index(ref)+100)
        for kind, dy, label_text, color in (("P", 0, ref, blue), ("N", 20 if vertical else 45, part.value, green)):
            for shown in (0, 1):
                items.append(text(tx, ty+dy, label_text, 11, "L" if shown else kind, color, "bold", shown))
        out.append("#@$".join([rec("LIB", x, y, fields, 0, 0, key, 0, "", "", "", 0, "", "yes", "yes"), *items]))

    def passive(ref, x, y, reverse=False):
        n, m = (2, 1) if reverse else (1, 2)
        pins = parts[ref].pins
        body = [pin(x-40, y, 180, n, pins[n-1][0]), pin(x+40, y, 0, m, pins[m-1][0])]

        def graph(*points):
            body.append(line([(x+a, y+b) for a, b in points]))

        if ref[0] == "R":
            graph((-20, 0), (-16, 0), (-16, -7), (16, -7), (16, 7), (-16, 7), (-16, 0))
            graph((16, 0), (20, 0))
        elif ref[0] == "C":
            for d in (-1, 1):
                graph((d*20, 0), (d*4, 0))
                graph((d*4, -12), (d*4, 12))
        elif ref[0] == "D":
            graph((-20, 0), (-10, 0), (-10, -10), (9, 0), (-10, 10), (-10, 0))
            graph((9, -10), (9, 10))
            graph((9, 0), (20, 0))
        else:
            graph((-20, 0), (20, 0))
            graph((-15, -7), (-15, 7), (15, 7), (15, -7), (-15, -7))
            graph((-16, 14), (-11, 14), (11, -14))
        lib(ref, x, y, x-20, y-21, body)

    def block(x, y, w, h):
        return rec("R", x, y, "", "", w, h, red, 1, 0, "#FFFDF6", uid(), 0)

    def heading(x, y, title):
        out.append(text(x, y, title, 13, color=green, style="bold"))

    def inline(ref, cx, y, left, right):
        passive(ref, cx, y)
        wire((cx-160, y), (cx-40, y))
        wire((cx+40, y), (cx+120, y))
        label(cx-160, y, left)
        label(cx+120, y, right)

    out += [text(60, 60, "QINGLIU    /    W01 F      +      WATER LAB     /     DUAL INPUT RECORDER", 19, style="bold"),
            text(60, 95, "USB POWER ONLY     /     DRY ENCLOSURE     /     NO MEDICAL USE", 11, color=red),
            text(1640, 60, "104 x 72 mm       /       1 OF 1"),
            line([(60, 120), (1900, 120)], green)]
    for x in (560, 1380):
        out.append(line([(x, 157), (x, 1295)], "#CEDBDB"))

    # USB up in this symbol, corresponding to USB left on the physical board.
    heading(60, 177, "01    NANO CLASSIC     /     USB UP")
    body = [block(210, 250, 180, 470), block(270, 250, 60, 14)]
    for i, (name, net, _, _) in enumerate(parts["U1"].pins, 1):
        x = 410 if i <= 15 else 190
        y = 280+30*(15-i if i <= 15 else i-16)
        body.append(pin(x, y, 0 if i <= 15 else 180, i, name, 1))
        if net:
            tx = 460 if i <= 15 else 70
            wire((x, y), (tx, y))
            label(tx, y, net)
        else:
            out.append(rec("O", x, y, uid(), f"M{x-4},{y-4} L{x+4},{y+4} M{x-4},{y+4} L{x+4},{y-4}", red, 0))
    lib("U1", 300, 480, 218, 216, body, True)

    heading(60, 810, "02    SHARED CLAMP    /    LOCAL BYPASS")
    wire((80, 930), (140, 930))
    label(80, 930, "V5")
    passive("R5", 180, 930)
    wire((220, 930), (260, 930))
    label(260, 930, "CLAMP")
    wire((260, 930), (360, 930))
    passive("R6", 400, 930)
    wire((440, 930), (470, 930))
    label(470, 930, "GND")
    for y, r, obj in ((1080, "C3", "U2"), (1210, "C4", "U3")):
        inline(r, 240, y, "V5", "GND")
        out.append(text(445, y+5, "BY "+obj, 10, color=green))

    for i, ch in enumerate("AB", 1):
        top = 177+590*(i-1)
        y = 430+590*(i-1)
        heading(610, top, "0"+str(i+2)+"    CHANNEL "+ch+"     /     POWER, BIAS AND POSITIVE LIMIT")
        ref = f"W{i}"
        body = [block(630, y-140, 130, 160)]
        for j, (name, net, _, _) in enumerate(parts[ref].pins, 1):
            py = y+(j-3)*60
            body.append(pin(780, py, 0, j, name, 1))
        lib(ref, 690, y-60, 640, y-180, body, True)
        wire((780, y-120), (840, y-120))
        label(840, y-120, "GND")
        wire((780, y-60), (930, y-60))
        label(930, y-60, "V_"+ch)
        wire((930, y-60), (1040, y-60))
        passive(f"F{i}", 1080, y-60, True)
        wire((1120, y-60), (1270, y-60))
        label(1270, y-60, "V5")
        inline(f"C{i}", 1150, y-170, "V_"+ch, "GND")
        wire((780, y), (830, y))
        label(830, y, "SIG_"+ch)
        wire((830, y), (940, y))
        passive(f"R{i}", 980, y)
        wire((1020, y), (1080, y))
        dot(1080, y)
        label(1080, y, "P_"+ch)
        wire((1080, y), (1150, y))
        passive(f"D{i}", 1190, y)
        wire((1230, y), (1270, y))
        label(1270, y, "CLAMP")
        wire((1080, y), (1080, y+100))
        wire((1080, y+100), (1150, y+100))
        passive(f"R{i+2}", 1190, y+100)
        wire((1230, y+100), (1270, y+100))
        label(1270, y+100, "BIAS_"+ch)
        out.append(text(630, y+105, "D5" if i == 1 else "D6", 13, color=green, style="bold"))
        out.append(text(700, y+105, "SWITCHED BIAS", 11))
        inline(f"R{i+6}", 980, y+215, "OUT_"+ch, "ADC_"+ch)
        out.append(text(630, y+220, "ADC INPUT", 11, color=green, style="bold"))

    for i, subtitle in enumerate(("UNITY BUFFER", "DUAL TRIP"), 2):
        ref = f"U{i}"
        top = 177+(i-2)*590
        heading(1420, top, f"0{i+3}    {subtitle}")
        y = 330+(i-2)*590
        body = [block(1550, y-35, 200, 250), block(1630, y-35, 40, 14)]
        for j, (name, net, _, _) in enumerate(parts[ref].pins, 1):
            x, tx = (1530, 1420) if j <= 4 else (1770, 1820)
            py = y+60*(j-1 if j <= 4 else 8-j)
            body.append(pin(x, py, 180 if j <= 4 else 0, j, name, 1))
            wire((x, py), (tx, py))
            label(tx, py, net)
        lib(ref, 1650, y+90, 1555, y-75, body, True)
        out.append(text(1420, y+300, "DIP8   /   PCB NOTCH RIGHT" if i == 2
                        else "SOIC8    /    1 TO 1 CARRIER ONLY", 11, color=green))
        out.append(text(1420, y+340, "OUTA TO INA-     /     OUTB TO INB-" if i == 2
                        else "PUSH-PULL    /    TRIP A TO D2    /    TRIP B TO D3", 11))
    out += [line([(60, 1320), (1900, 1320)], green),
            text(60, 1358, "TOP VIEW    /    USB LEFT ON PCB    /    NO EXTERNAL SUPPLY    /    KEEP V_A AND V_B SEPARATE", 11),
            text(1440, 1358, "W01 F     /     SOFTWARE STUDY ONLY", 11, color=red)]
    # Match footprint order as well as document-local IDs. This also
    # protects workflows that enumerate components in document order.
    out.sort(key=lambda s: int(s.split("~")[6][3:]) if s.startswith("LIB~") else -1)
    return sch


def export():
    parts, tracks = design()
    uid = identifier()
    pcb = board(parts, tracks, uid)
    sch = schematic(parts, uid)
    files = {}
    for name, doc in [("SCH_W01F.json", sch), ("PCB_W01F.json", pcb)]:
        files["eda/"+name] = (json.dumps(doc, ensure_ascii=False, indent=2)+"\n").encode()
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as z:
        for path, data in files.items():
            z.writestr(zipfile.ZipInfo(path[4:]), data, compress_type=zipfile.ZIP_DEFLATED)
    files["W01F_LCEDA_Std.zip"] = archive.getvalue()
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(["reference", "part", "package", "pad", "function", "net", "x_mm", "y_mm",
                     "copper_d_mm", "finished_hole_mm"])
    for ref, part in parts.items():
        for n, (name, net, x, y) in enumerate(part.pins, 1):
            writer.writerow([ref, part.value, part.package, n, name, net, x, y, part.od, part.hole])
    files["pins.csv"] = stream.getvalue().encode()
    files.update(render(pcb, sch))
    return files


def render(pcb, sch):
    """Create vector views directly from the serialized layer geometry."""
    def svg(title, width, height, body):
        return ("\n".join([
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
            f'width="{width}" height="{height}" stroke-linecap="round" stroke-linejoin="round" '
            f'font-family="Arial, sans-serif"><title>{title}</title>',
            *body, "</svg>"])+"\n").encode()

    def rect(x, y, w, h, fill, r=0, stroke="none"):
        return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}"/>'

    def text(x, y, s, size=18, color="#143C42", weight=400, anchor="start"):
        return (f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
                f'fill="{color}" text-anchor="{anchor}">{escape(s)}</text>')

    def circle(x, y, r, fill, stroke="none", width=0):
        return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>'

    def line(points, width, color):
        return f'<polyline points="{points}" stroke="{color}" stroke-width="{width}" fill="none"/>'

    def loc(x, y):
        return round((float(x)-400)*.254, 5), round((float(y)-300)*.254, 5)

    def mm(value):
        return round(float(value)*.254, 5)

    views = {}
    view = [rect(0, 0, 1960, 1390, "#ffffff")]
    for obj in sch["shape"]:
        for entry in obj.split("#@$"):
            f = entry.split("~")
            if f[0] == "T" and f[13] == "1":
                view.append(text(f[2], f[3], f[12], int(f[7][:-2])*1.32, f[5], f[8] or 400))
            elif f[0] == "R":
                view.append(rect(f[1], f[2], f[5], f[6], f[10], 0, f[7]))
            elif f[0] in ("PL", "W"):
                view.append(line(f[1], f[3], f[2]))
            elif f[0] == "J":
                view.append(circle(*f[1:5]))
            elif f[0] == "N":
                view.append(text(f[8], f[9], f[5], 13, f[4], 700))
            elif f[0] == "O":
                x, y = map(int, f[1:3])
                for d in (-1, 1):
                    view.append(line(pts([(x-4, y-4*d), (x+4, y+4*d)]), 1.6, f[5]))
            elif f[0] == "P":
                pin = entry.split("^^")
                d, color = pin[2].split("~")
                view.append(f'<path d="{d}" stroke="{color}" stroke-width="1.6" fill="none"/>')
                for field, size in zip(pin[3:5], (14, 11)):
                    group = field.split("~")
                    if group[0] == "1":
                        view.append(text(group[1], group[2], group[4], size, "#683F53", 400, group[5]))
    views["schematic.svg"] = svg("W01 F / 独立采集板原理图", 1960, 1390, view)
    traces, holes, ink, pads, bodies, shadows = [], [], [], [], [], []
    for obj in pcb["shape"]:
        markers = []
        for entry in obj.split("#@$"):
            f = entry.split("~")
            if f[0] == "TRACK" and f[2] in ("1", "2", "3"):
                seq = f[4].split()
                path = pts(loc(x, y) for x, y in zip(seq[::2], seq[1::2]))
                color = {"1": "#FF9564", "2": "#56C3FB", "3": "#F7FFF4"}[f[2]]
                (ink if f[2] == "3" else traces).append(line(path, mm(f[1]), color))
                if f[2] == "3":
                    shadows.append(line(path, mm(f[1])+.22, "#143F41"))
            elif f[0] == "VIA":
                x, y = loc(*f[1:3])
                pads.extend([circle(x, y, mm(f[3])/2, "#EDB763"), circle(x, y, mm(f[5]), "#0B282C")])
            elif f[0] == "HOLE":
                x, y = loc(*f[1:3])
                holes.extend([circle(x, y, 3.25, "none", "#80A9A0", .1), circle(x, y, mm(f[3]), "#F3F7F6")])
            elif f[0] == "PAD":
                x, y = loc(*f[2:4])
                markers.append((x, y))
                pads.extend([f'<g><title>{escape(f[7])} / {f[8]}</title>',
                             circle(x, y, mm(f[4])/2, "#F8CB78"), circle(x, y, mm(f[9]), "#0B282C"), "</g>"])
            elif f[:2] == ["TEXT", "P"]:
                ref = f[10]
            elif f[:2] == ["TEXT", "N"]:
                value = f[10]
        if not markers:
            continue
        xs, ys = zip(*markers)
        x, y = sum(xs)/len(xs), sum(ys)/len(ys)
        white, dark = "#FFFDF4", "#0D3644"
        if ref == "U1":
            bodies += [rect(1.1, 26.55, 43.8, 18.9, "#147D98", .45), rect(.1, 32.1, 6.4, 7.8, "#B6D0D3", .45),
                       text(22.9, 35.55, "U1    NANO   /   5 V", 2.05, white, 700, "middle"),
                       text(22.9, 39.05, "USB    <    LEFT", 1.56, "#C2EAF7", 700, "middle")]
            for i, (px, py) in enumerate(markers):
                bodies.append(circle(px, py, .69, "#FDE0A2" if i == 0 else "#93CFDD"))
        elif ref in ("U2", "U3"):
            wide = ref == "U3"
            w, h = (14, 15) if wide else (10.3, 7)
            bodies += [rect(x-w/2, y-h/2, w, h, "#146F78" if wide else "#252E3A", .48),
                       text(x, y+.43, "6562" if wide else "6002", 1.38, white, 700, "middle")]
            if wide:
                for px, py in markers:
                    bodies.append(circle(px, py, .61, "#7FC1B2"))
            bodies.append(circle(x-w/2+1.3 if wide else x+w/2-1.18, y-h/2+1.15, .52, "#F8CB78"))
        elif ref[0] in "RD":
            bodies.append(line(pts(markers), .40, "#C5CECE"))
            if ref[0] == "R":
                bodies += [rect(x-3.35, y-1.20, 6.7, 2.4, "#FAE1A5", .50),
                           text(x, y+.44, value, 1.23, dark, 700, "middle")]
            else:
                bodies += [rect(x-2.1, y-1.08, 4.2, 2.16, "#F88456", .4),
                           rect(x+1.01, y-1.08, .58, 2.16, "#24333D")]
        elif ref[0] in "CF":
            width, height = (3.12, 5.24) if ref[0] == "C" else (7.7, 3.10)
            bodies.append(rect(x-width/2, y-height/2, width, height, "#7ADBC3" if ref[0] == "C" else "#FFD362", .6))
            if ref[0] == "F":
                bodies.append(text(x, y+.42, "50mA", 1.26, dark, 700, "middle"))
    for assembled in (False, True):
        kind = "assembly" if assembled else "pcb"
        heading = "独立采集板 · 顶面装配" if assembled else "独立采集板 · 双层走线"
        body = [rect(0, 0, 1460, 897, "#F1F6F5"), text(54, 56, "W01   /   F", 24, "#097E72", 700),
                text(229, 56, heading, 24, weight=700),
                text(1094, 55, "104 × 72 × 1.6 mm", 18, anchor="end"),
                '<g transform="translate(54,100) scale(10)">', rect(0, 0, *SIZE, "#103F41"),
                *([] if assembled else traces+shadows), *holes, *pads, *ink, *(bodies if assembled else []), "</g>"]
        body += [text(1135, 135, "01    模块端 · 向右", 21, weight=700),
                 text(1135, 178, "W1 接 A    /    W2 接 B"),
                 text(1135, 212, "由上到下   G   +   SIG"),
                 text(1135, 246, "仅 USB 供电，禁止并接 +"),
                 text(1135, 327, "02    方向与极性", 21, weight=700),
                 text(1135, 370, "U1 接口朝左，U2 缺口朝右"),
                 text(1135, 404, "U3 载板 1 脚在左上"),
                 text(1135, 438, "D1、D2 条带端均朝右"),
                 text(1135, 520, "03    图例", 21, weight=700)]
        legend = ([("#FAE1A5", "卧装电阻"), ("#7ADBC3", "100 nF 电容"), ("#FFD362", "自恢复保险丝")]
                  if assembled else [("#FF9564", "顶层"), ("#56C3FB", "底层"), ("#F8CB78", "焊盘及过孔")])
        for j, (color, title) in enumerate(legend):
            body += [rect(1135, 554+j*42, 24, 14, color, 3), text(1175, 568+j*42, title)]
        body += [text(1135, 755, "清水教学 · 仅置干区", 18, "#9E4347", 700),
                 text(1135, 790, "未试装，禁止用于医疗", 18, "#9E4347", 700),
                 text(54, 861, "板顶视图     /     三角标记指向第 1 孔     /     安装前逐脚核对接线和 1:1 转接载板", 16)]
        views[kind+".svg"] = svg("W01 F / "+heading, 1460, 897, body)
    return views


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare in memory without overwriting files")
    args = parser.parse_args()
    for name, data in export().items():
        dst = ROOT/name
        if args.check:
            if dst.read_bytes() != data:
                raise SystemExit("Generated file differs: "+name)
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(data)
    print("PASS W01 F source regeneration" if args.check else "Wrote W01 F board files and three SVG views")
