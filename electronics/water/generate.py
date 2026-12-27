"""W01 water adapter E. Write editable LCEDA Std files and offline SVG views.

Coordinates in the design block are mm on the top face, Y increasing down.
No main-board files, project databases or external package libraries are used.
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
SIZE = (48, 56)
MOUNTS = [(5, 5), (43, 5), (5, 51), (43, 51)]


@dataclass(frozen=True)
class Part:
    value: str
    package: str
    # Each pin is a tuple of function, net, X and Y. Pin 1 comes first.
    pins: tuple
    od: float
    hole: float


def design():
    parts, tracks = {}, []
    for i, ch in enumerate("AB", 1):
        y = 11 + (i - 1)*24
        g, v, a, sig = "G"+ch, "V"+ch, "IN_"+ch, "SIG_"+ch
        for ref, x, role, pin3, net in (
                (f"W{i}", 7, "HOST", "IN", a),
                (f"W{i+2}", 41, "MODULE", "SIG", sig)):
            parts[ref] = Part(role + " " + ch, "WIRE3-P5.00",
                              (("G", g, x, y), ("+", v, x, y+5),
                               (pin3, net, x, y+10)), 2.8, 1.2)
        for ref, value, net, row in (
                ("HB"+str(i), "10k", v, y+5),
                ("HS"+str(i), "4.7k", sig, y+10)):
            parts[ref] = Part(value, "AXIAL-P10.16",
                              (("1", a, 18.92, row), ("2", net, 29.08, row)), 1.8, .9)
        # Top-side G and V+. Bottom-side high-impedance lines.
        tracks.extend([
            (1, g, .64, [(7, y), (41, y)]),
            (1, v, .64, [(7, y+5), (11, y+5), (13.5, y+2.5), (26.58, y+2.5),
                         (29.08, y+5), (41, y+5)]),
            (2, a, .38, [(7, y+10), (18.92, y+10), (18.92, y+5)]),
            (2, sig, .38, [(29.08, y+10), (41, y+10)])])
    return dict(sorted(parts.items())), tracks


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
            "canvas": ("CA~1560~1080~#FFFFFF~yes~#D8D8D8~10~1560~1080~line~10~pixel~5~400~300"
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

    for i, (ref, part) in enumerate(parts.items(), 100):
        _, _, x, y = part.pins[0]
        legend = attrs("package", part.package, "name", part.value)
        items = [rec("LIB", *pos(x, y), legend, 0, "", "gge"+str(i), 1, "", 0, "", "", "", "")]
        for kind, text in [("P", ref), ("N", part.value)]:
            items.append(rec("TEXT", kind, *pos(x, y-2.5), u(.18), 0, "", 3, "",
                             u(1.25), text, "", "none", uid(), 0, "", ""))
        if ref.startswith("W"):
            # All four landing strips use the same physical pin order.
            inside = 1 if x < w/2 else -1
            items.extend(ink(x+inside*4, y-3.15, ref, 1.35))
            for name, _, _, row in part.pins:
                items.extend(ink(x+inside*3.8, row, name, 1.25))
            items.append(path(3, [(x-inside*2.25, y), (x-inside*3.35, y-.60),
                                  (x-inside*3.35, y+.60), (x-inside*2.25, y)]))
        else:
            items.append(path(3, [(20.5, y-1.35), (27.5, y-1.35), (27.5, y+1.35),
                                  (20.5, y+1.35), (20.5, y-1.35)]))
            # Keep ref and value readable with a resistor installed.
            items.extend(ink(15.45, y, ref))
            items.extend(ink(32.50, y, "10K" if ref.startswith("HB") else "4K7"))
        for no, (_, net, x1, y1) in enumerate(part.pins, 1):
            items.append(rec("PAD", "ELLIPSE", *pos(x1, y1), u(part.od), u(part.od), 11,
                             net, no, u(part.hole/2), "", 0, uid(), 0, "", "Y", 0, 0, .2, "", ""))
        shapes.append("#@$".join(items))
    for x, y, text, height in [(24, 3.9, "W01 / REV E", 1.8), (24, 8.3, "A", 2.2),
                               (24, 32.3, "B", 2.2), (9, 28, "HOST", 1.65),
                               (38.5, 28, "MODULE", 1.65), (24, 28, "WATER", 1.35),
                               (24, 51.4, "NO MEDICAL USE", 1.55)]:
        shapes.extend(ink(x, y, text, height))
    for y in (25.5, 30.5):
        shapes.append(path(3, [(3, y), (45, y)]))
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

    # Pro attaches an imported label to its anchor, ignoring the Standard
    # text offset. Give it its own point on the wire, clear of pin numbers.
    def labelled_wire(x1, x2, level, name):
        anchor = (x1+x2)//20*10
        wire((x1, level), (anchor, level))
        wire((anchor, level), (x2, level))
        label(anchor, level, name)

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

    out += [text(60, 55, "W01    /    E     +     DUAL CHANNEL WATER ADAPTER", 18, style="bold"),
            text(60, 87, "TEACHING ONLY     /     DRY ENCLOSURE     /     NO MEDICAL USE", 11, color=red),
            text(1110, 55, "48 x 56 mm      /      1 OF 1"), line([(60, 110), (1330, 110)], green)]
    for i, ch in enumerate("AB", 1):
        y = 220 + 380*(i-1)
        out.append(text(60, y-66, f"0{i}       CHANNEL  {ch}", 14, color=green, style="bold"))
        for right in (False, True):
            x, orient, ref = ((1040, 180, f"W{i+2}") if right else (360, 0, f"W{i}"))
            bx = x+20 if right else x-180
            body = [rec("R", bx, y-20, "", "", 160, 280, red, 1, 0, "#FFFDF6", uid(), 0)]
            for n, (name, *_rest) in enumerate(parts[ref].pins, 1):
                body.append(pin(x, y+(n-1)*120, orient, n, name, 1))
            lib(ref, x, y+120, bx+16, y+70, body, True)
        labelled_wire(360, 1040, y, "G"+ch)
        positive, signal = y+120, y+240
        for level, net in ((positive, "V"+ch), (signal, "IN_"+ch)):
            labelled_wire(360, 590, level, net)
            dot(590, level)
        wire((590, positive), (1040, positive))
        wire((590, positive), (590, positive+20))
        wire((590, signal-20), (590, signal))
        mx, my = 590, positive+60
        lib("HB"+str(i), mx, my, 610, my-4,
            [pin(mx, my-40, 90, 2, "2"), pin(mx, my+40, 270, 1, "1"),
             line([(mx, my-20), (mx, my-16), (mx-7, my-16), (mx-7, my+16),
                   (mx+7, my+16), (mx+7, my-16), (mx, my-16)]),
             line([(mx, my+16), (mx, my+20)])], True)
        wire((590, signal), (790, signal))
        labelled_wire(870, 1040, signal, "SIG_"+ch)
        mx, my = 830, signal
        lib("HS"+str(i), mx, my, mx-16, my-20,
            [pin(mx-40, my, 180, 1, "1"), pin(mx+40, my, 0, 2, "2"),
             line([(mx-20, my), (mx-16, my), (mx-16, my-7), (mx+16, my-7),
                   (mx+16, my+7), (mx-16, my+7), (mx-16, my)]),
             line([(mx+16, my), (mx+20, my)])])
        out.append(line([(60, y+282), (1330, y+282)], "#C6DCD9"))
    out += [text(60, 942, "W1 / W2    HOST     G  +  IN", 11, style="bold"),
            text(500, 942, "W3 / W4    MODULE     G  +  SIG", 11, style="bold"),
            text(970, 942, "AXIAL    1%    0.25 W    P10.16", 11, style="bold"),
            text(60, 983, "NO EXTRA POWER     /     KEEP VA AND VB SEPARATE     /     USE WITH W01 REV D HOST ONLY", 11, color=red)]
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
    for name, doc in [("SCH_W01E.json", sch), ("PCB_W01E.json", pcb)]:
        files["eda/"+name] = (json.dumps(doc, ensure_ascii=False, indent=2)+"\n").encode()
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as z:
        for path, data in files.items():
            z.writestr(zipfile.ZipInfo(path[4:]), data, compress_type=zipfile.ZIP_DEFLATED)
    files["W01E_LCEDA_Std.zip"] = archive.getvalue()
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
    view = [rect(0, 0, 1390, 1024, "#ffffff")]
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
            elif f[0] == "P":
                pin = entry.split("^^")
                d, color = pin[2].split("~")
                view.append(f'<path d="{d}" stroke="{color}" stroke-width="1.6" fill="none"/>')
                for field, size in zip(pin[3:5], (14, 11)):
                    group = field.split("~")
                    if group[0] == "1":
                        view.append(text(group[1], group[2], group[4], size, "#683F53", 400, group[5]))
    views["schematic.svg"] = svg("W01 E / 水样转接板原理图", 1390, 1024, view)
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
            elif f[0] == "HOLE":
                x, y = loc(*f[1:3])
                holes.extend([circle(x, y, 3.25, "none", "#80A9A0", .1), circle(x, y, mm(f[3]), "#F3F7F6")])
            elif f[0] == "PAD":
                x, y = loc(*f[2:4])
                markers.append((x, y))
                pads.extend([f'<g><title>{escape(f[7])} / {f[8]}</title>',
                             circle(x, y, mm(f[4])/2, "#F8CB78"), circle(x, y, mm(f[9]), "#0B282C"), "</g>"])
            elif f[:2] == ["TEXT", "N"]:
                value = f[10]
        if len(markers) == 2:
            x, y = markers[0]
            color = "#FAE1A5" if value == "10k" else "#90DCFA"
            bodies.extend([line(pts(markers), .42, "#B5C3CA"), rect(x+1.86, y-1.20, 6.44, 2.4, color, .52),
                           text(x+5.08, y+.42, value, 1.24, "#0E3743", 700, "middle")])
    for assembled in (False, True):
        kind = "assembly" if assembled else "pcb"
        heading = "水样转接板 · 顶面装配" if assembled else "水样转接板 · 双层走线"
        body = [rect(0, 0, 1136, 948, "#F3F7F6"), text(66, 54, "W01   /   E", 25, "#097E72", 700),
                text(245, 54, heading, 25, weight=700),
                text(1070, 52, "48 × 56 × 1.6 mm", 18, anchor="end"),
                '<g transform="translate(64,100) scale(14)">', rect(0, 0, *SIZE, "#103F41"),
                *([] if assembled else traces+shadows), *holes, *pads, *ink, *(bodies if assembled else []), "</g>"]
        body += [text(776, 130, "01    主板端 · 左侧", 22, weight=700),
                 text(776, 172, "W1 接 J1   /   W2 接 J2"),
                 text(776, 206, "由上到下   G   +   IN"),
                 text(776, 298, "02    模块端 · 右侧", 22, weight=700),
                 text(776, 340, "W3 接 A    /   W4 接 B"),
                 text(776, 374, "由上到下   G   +   SIG"),
                 text(776, 472, "03    上排 A · 下排 B", 22, weight=700)]
        legend = ([("#FAE1A5", "HB1、HB2     10 kΩ"), ("#90DCFA", "HS1、HS2      4.7 kΩ")]
                  if assembled else [("#FF9564", "顶层    G 与 V+   0.64 mm"), ("#56C3FB", "底层    IN 与 SIG   0.38 mm")])
        for j, (color, title) in enumerate(legend):
            body += [rect(776, 505+j*42, 24, 14, color, 3), text(816, 519+j*42, title)]
        body += [text(776, 653, "04    断电核对", 22, weight=700),
                 text(776, 695, "G 接本路地，+ 接本路正极"),
                 text(776, 730, "禁止并接 VA 和 VB"),
                 text(776, 765, "不可再串接旧偏置线"),
                 text(776, 849, "仅供清水教学 · 干区放置", 18, "#9E4347", 700),
                 text(776, 883, "示意图，禁止用于医疗", 18, "#9E4347", 700)]
        views[kind+".svg"] = svg("W01 E / "+heading, 1136, 948, body)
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
    print("PASS W01 E source regeneration" if args.check else "Wrote W01 E board files and three SVG views")
