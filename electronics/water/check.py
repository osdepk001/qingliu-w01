"""Independent readback and negative controls for the W01 E adapter sources."""
import argparse
import copy
import csv
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import itertools
import json
import math
from pathlib import Path
from xml.etree import ElementTree
import zipfile

import generate

ROOT = Path(__file__).resolve().parent
if not __debug__:
    raise SystemExit("Run without -O or PYTHONOPTIMIZE.")

# A private copy of the main board's LCEDA reader. Share geometry and the
# wire-graph implementation, but use this board's independent acceptance data.
spec = spec_from_file_location("w01_eda_reader", ROOT.parent/"verify.py")
v = module_from_spec(spec)
spec.loader.exec_module(v)
v.VALUES = {"W1": "HOST A", "W2": "HOST B", "W3": "MODULE A", "W4": "MODULE B",
            "HB1": "10k", "HB2": "10k", "HS1": "4.7k", "HS2": "4.7k"}
v.EXPECTED = {
    "GA": "W1.1 W3.1", "GB": "W2.1 W4.1",
    "VA": "W1.2 W3.2 HB1.2", "VB": "W2.2 W4.2 HB2.2",
    "SIG_A": "W3.3 HS1.2", "SIG_B": "W4.3 HS2.2",
    "IN_A": "W1.3 HB1.1 HS1.1", "IN_B": "W2.3 HB2.1 HS2.1"}
v.REQUIRED = {pin: net for net, pins in v.EXPECTED.items() for pin in pins.split()}
v.FOOTPRINTS = {"W": ("WIRE3-P5.00", 3, 5., 2.80, 1.20), "H": ("AXIAL-P10.16", 2, 10.16, 1.80, .90)}
v.FUNCTIONS = {ref+"."+str(i): fn for ref in v.VALUES for i, fn in enumerate(
    (["1", "2"] if ref.startswith("H") else ["G", "+", "IN" if ref in ("W1", "W2") else "SIG"]), 1)}
ORIGIN = {"W1": (7, 11), "W2": (7, 35), "W3": (41, 11), "W4": (41, 35),
          "HB1": (18.92, 16), "HB2": (18.92, 40), "HS1": (18.92, 21), "HS2": (18.92, 45)}
HOLES = [(5., 5., 1.8), (5., 51., 1.8), (43., 5., 1.8), (43., 51., 1.8)]
OUTLINE = [(0, 0), (48, 0), (48, 56), (0, 56), (0, 0)]
SILK_HASH = "1199d725da89ca28f1139095e1780f8026bbb7ed27aabb0072da1227269c3453"
need = v.need


def read():
    with zipfile.ZipFile(ROOT/"W01E_LCEDA_Std.zip") as archive:
        names = ["SCH_W01E.json", "PCB_W01E.json"]
        need(archive.namelist() == names and archive.testzip() is None, "ARCHIVE", names)
        docs = []
        for name, kind in zip(names, ("1", "3")):
            data = archive.read(name)
            need(data == (ROOT/"eda"/name).read_bytes(), "SOURCE", name)
            doc = json.loads(data)
            need(doc["head"]["docType"] == kind, "KIND", name)
            docs.append(doc)
    with (ROOT/"pins.csv").open(newline="", encoding="utf-8-sig") as stream:
        pins = list(csv.DictReader(stream))
    return (*docs, pins)


def verify(sch, pcb, rows):
    netlist, symbols = v.schematic(sch["shape"])
    # Imported network text starts at the wire anchor in Pro. Keep it
    # away from the adjacent pin numbers even if text offsets are ignored.
    for shape in sch["shape"]:
        if shape.startswith("N~"):
            fields = shape.split("~")
            x, name = int(fields[1]), fields[5]
            left, right = ((870, 1040) if name.startswith("SIG_") else
                           (360, 1040) if name.startswith("G") else (360, 590))
            need(x-left >= 60 and right-x >= 80, "LABEL_GAP", name)
    layers = ("TopLayer BottomLayer TopSilkLayer BottomSilkLayer TopPasterLayer BottomPasterLayer "
              "TopSolderLayer BottomSolderLayer Ratlines BoardOutline Multi-Layer Document").split()
    need([entry.split("~")[:2] for entry in pcb["layers"]] ==
         [[str(i), name] for i, name in enumerate(layers, 1)], "LAYERS", "map")
    need({k: v.mm(num) for k, num in pcb["DRCRULE"].items()} == v.RULES_MM, "RULES", "PCB")
    packages, pads, geometry = {}, {}, {}
    holes, drills, copper, edges, ink, strokes = [], [], [], [], [], []
    for obj in pcb["shape"]:
        group = v.split(obj)
        ref = None
        if group[0][0] == "LIB":
            ref = v.component(group, "TEXT", packages)
            need(v.loc(*group[0][1:3]) == ORIGIN[ref] and group[0][7] == "1", "ORIGIN", ref)
            group.pop(0)
        for f in group:
            if f[0] == "HOLE":
                holes.append((*v.loc(*f[1:3]), v.mm(f[3])))
            elif f[0] == "TEXT":
                need(ref and f[1] in ("N", "P") and not f[11] and f[12] == "none", "TEXT", f[10])
            elif f[0] == "PAD":
                need(ref and f[1] == "ELLIPSE" and f[4] == f[5] and f[6] == "11" and
                     f[13:16] == ["0", "", "Y"], "PTH", ref)
                key = ref+"."+f[8]
                need(key in v.REQUIRED and key not in pads, "PAD", key)
                pos = v.loc(*f[2:4])
                dia, bore = v.mm(f[4]), v.mm(float(f[9])*2)
                _, _, pitch, od, hole = v.FOOTPRINTS[ref[0]]
                need((dia, bore) == (od, hole) and (dia-bore)/2 >= .44, "DIAMETER", key)
                x, y = ORIGIN[ref]
                offset = pitch*(int(f[8])-1)
                target = (x, y+offset) if ref.startswith("W") else (round(x+offset, 2), y)
                need(pos == target, "COORD", key)
                pads[key] = f[7]
                geometry[key] = (*pos, dia, bore)
                drills.append((pos, bore/2))
                copper.append((pos, pos, dia/2, "11", f[7], key))
            elif f[0] == "TRACK":
                width, layer, net = v.mm(f[1]), f[2], f[3]
                path = [v.loc(*p) for p in v.xy(f[4])]
                if layer == "10":
                    edges.append(path)
                elif layer == "3":
                    ink.append(f[:5])
                    strokes.extend((a, b, width/2) for a, b in zip(path, path[1:]))
                else:
                    need(net in v.EXPECTED, "TRACE_NET", net)
                    power = net in ("GA", "GB", "VA", "VB")
                    need(width == (.64 if power else .38), "WIDTH", net)
                    need(layer == ("1" if power else "2"), "SIDE", net)
                    for a, b in zip(path, path[1:]):
                        dx, dy = abs(a[0]-b[0]), abs(a[1]-b[1])
                        need(dx == 0 or dy == 0 or abs(dx-dy) < 1e-5, "ANGLE", net)
                        copper.append((a, b, width/2, layer, net, ""))
            else:
                raise v.Violation("PRIMITIVE", f[0])
    need(sorted(holes) == HOLES and edges == [OUTLINE], "MECHANICAL", (holes, edges))
    v.check_components(packages, "PCB")
    v.check_nets(pads, "PCB")
    need(netlist == pads and symbols == packages, "MATCH", "PCB vs SCH")
    need(len(rows) == len(pads), "COUNT", len(rows))
    seen = set()
    for row in rows:
        ref = row["reference"]
        key = ref+"."+row["pad"]
        need(key in pads and key not in seen, "CSV", key)
        seen.add(key)
        need((row["part"], row["package"], row["function"], row["net"]) ==
             (v.VALUES[ref], packages[ref][1], v.FUNCTIONS[key], pads[key]), "CSV", key)
        need(tuple(float(row[name]) for name in ["x_mm", "y_mm", "copper_d_mm",
             "finished_hole_mm"]) == geometry[key], "CSV", key)
    for x, y, radius in holes:
        drills.append(((x, y), radius))

    def edge(p):
        x, y = p
        return min(x, y, 48-x, 56-y)

    # Edge-to-edge distances in mm. A PTH includes both copper layers.
    distance = {
        "copper_to_edge": min(min(edge(a), edge(b))-r for a, b, r, *_ in copper),
        "different_net": min(v.gap(a, b, c, d)-r-s
                              for (a, b, r, l, n, _), (c, d, s, m, o, _) in itertools.combinations(copper, 2)
                              if n != o and (l == m or "11" in (l, m))),
        "copper_to_mount": min(v.dist(a, b, (x, y))-r-h for a, b, r, *_ in copper for x, y, h in holes),
        "copper_to_washer": min(v.dist(a, b, (x, y))-r-3.25 for a, b, r, *_ in copper for x, y, _ in holes),
        "drill_to_drill": min(math.dist(a, b)-r-s for (a, r), (b, s) in itertools.combinations(drills, 2)),
        "silk_to_pad": min(v.dist(a, b, p)-r-s for a, b, r in strokes for p, _, s, _, _, key in copper if key),
        "silk_to_edge": min(min(edge(a), edge(b))-r for a, b, r in strokes),
        "silk_to_washer": min(v.dist(a, b, (x, y))-r-3.25 for a, b, r in strokes for x, y, _ in holes),
    }
    for what, limit in {"copper_to_edge": .50, "different_net": .25, "copper_to_mount": .50,
                        "copper_to_washer": .50, "drill_to_drill": .40, "silk_to_pad": .25,
                        "silk_to_edge": .50, "silk_to_washer": .20}.items():
        need(distance[what] >= limit, "CLEARANCE", (what, distance[what]))
    segments = v.trace_graph(copper)
    actual = sha256(json.dumps(ink).encode()).hexdigest()
    need(actual == SILK_HASH, "SILK", actual)
    return dict(source="W01 E adapter. LCEDA Std readback only, no native DRC or physical tests.",
                devices=len(packages), plated_pads=len(pads), mounting_holes=len(holes),
                nets=len(v.EXPECTED), trace_segments=segments, silk_objects=len(ink),
                minimum_mm={k: round(value, 5) for k, value in distance.items()},
                pin_groups=v.EXPECTED, values=v.VALUES)


def negative_tests(data):
    """Each mutation is applied to a fresh in-memory copy and must fail for its own reason."""
    trials = []

    def trial(tag, category, change):
        docs = copy.deepcopy(data)
        change(*docs)
        try:
            verify(*docs)
        except v.Violation as error:
            if error.code != category:
                raise AssertionError((tag, error)) from error
        else:
            raise AssertionError(tag+" was accepted")
        trials.append(tag)

    def find(doc, prefix, contains=""):
        return next(i for i, s in enumerate(doc["shape"]) if s.startswith(prefix) and contains in s)

    def edit(doc, index, field, value, part=0):
        group = v.split(doc["shape"][index])
        group[part][field] = value
        doc["shape"][index] = "#@$".join("~".join(x) for x in group)

    def pad(doc, ref, field, value):
        i = find(doc, "LIB~", "~"+ref+"~")
        group = v.split(doc["shape"][i])
        j = next(i for i, f in enumerate(group) if f[0] == "PAD" and f[8] == "3")
        edit(doc, i, field, value, j)

    def route(doc, net):
        return find(doc, "TRACK~", "~"+net+"~")

    def route_to(doc, net, points):
        path = " ".join(f"{400+x/.254:.6f} {300+y/.254:.6f}" for x, y in points)
        edit(doc, route(doc, net), 4, path)

    def replace_value(sch, pcb, rows):
        for doc in (sch, pcb):
            doc["shape"] = [shape.replace("10k", "100k") for shape in doc["shape"]]
        for row in rows:
            if row["part"] == "10k":
                row["part"] = "100k"

    trial("old HB in both drawings and CSV", "VALUE", replace_value)
    trial("swapped schematic bias rail", "NET",
          lambda s, p, r: edit(s, find(s, "N~", "~VA~"), 5, "VB"))
    trial("label on host pin", "LABEL_GAP",
          lambda s, p, r: edit(s, find(s, "N~", "~IN_A~"), 1, "360"))
    trial("missing junction", "JUNCTION", lambda s, p, r: s["shape"].pop(find(s, "J~")))
    trial("missing module signal wire", "SCH_OPEN",
          lambda s, p, r: s["shape"].pop(find(s, "W~870 460 ")))
    trial("short across schematic rails", "SCH_CROSS",
          lambda s, p, r: s["shape"].append("W~590 220 590 340~#007766~1.8~0~none~fault~0"))
    trial("split supply", "CENTERLINE", lambda s, p, r: p["shape"].pop(route(p, "VA")))
    trial("signal bypass of HS", "CLEARANCE",
          lambda s, p, r: route_to(p, "SIG_A", [(18.92, 21), (41, 21)]))
    trial("G and V short", "CLEARANCE",
          lambda s, p, r: route_to(p, "GA", [(7, 11), (7, 16), (41, 16), (41, 11)]))
    trial("clearance only 0.16 mm", "CLEARANCE",
          lambda s, p, r: route_to(p, "GA", [(7, 11), (19, 11), (20.7, 12.7),
                                                    (24, 12.7), (25.7, 11), (41, 11)]))
    trial("copper under washer", "CLEARANCE",
          lambda s, p, r: route_to(p, "GA", [(7, 11), (7, 7.5), (41, 7.5), (41, 11)]))
    trial("trace reaches board edge", "CLEARANCE",
          lambda s, p, r: route_to(p, "GA", [(7, 11), (13, 11), (13, .5), (33, .5), (33, 11), (41, 11)]))
    trial("layer error", "SIDE", lambda s, p, r: edit(p, route(p, "IN_B"), 2, "1"))
    trial("supply too thin", "WIDTH", lambda s, p, r: edit(p, route(p, "GB"), 1, "1.2"))
    trial("sliver rather than centre", "STUB",
          lambda s, p, r: route_to(p, "SIG_B", [(29.08, 45), (40.6, 45)]))
    trial("duplicate route", "SEGMENT",
          lambda s, p, r: p["shape"].append(p["shape"][route(p, "GA")]))
    trial("wire to other channel", "NET", lambda s, p, r: pad(p, "W3", 7, "SIG_B"))
    trial("lost plating", "PTH", lambda s, p, r: pad(p, "W1", 15, "N"))
    trial("wrong finished bore", "DIAMETER", lambda s, p, r: pad(p, "W2", 9, "1.9"))
    trial("wire exit shifted", "COORD", lambda s, p, r: pad(p, "W4", 3, "470"))
    trial("mounting hole moved", "MECHANICAL", lambda s, p, r: edit(p, find(p, "HOLE~"), 2, "328"))
    trial("weak design rules", "RULES", lambda s, p, r: p["DRCRULE"].update(track2Pad=.1))
    trial("missing stroke", "SILK", lambda s, p, r: p["shape"].pop(find(p, "TRACK~", "~3~~")))
    trial("incorrect pin table", "CSV", lambda s, p, r: r[-1].update(function="IN"))
    return trials


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", action="store_true", help="refresh checks.json after review")
    args = parser.parse_args()
    docs = read()
    report = verify(*docs)
    report["injected_faults_rejected"] = negative_tests(docs)
    need(verify(*read()) == {k: value for k, value in report.items() if k != "injected_faults_rejected"},
         "BASELINE", "post-test")
    hashes = {}
    for name, data in generate.export().items():
        saved = (ROOT/name).read_bytes()
        if name.endswith(".svg"):
            ElementTree.fromstring(saved)
        # Deflate encoding may differ between zlib versions. read() compares
        # both uncompressed members of the archived board with the EDA sources.
        if not name.endswith(".zip"):
            need(saved == data, "REBUILD", name)
        hashes[name] = sha256(saved).hexdigest()
    report["sha256"] = hashes
    out = ROOT/"checks.json"
    text = json.dumps(report, indent=2)+"\n"
    if args.report:
        out.write_text(text, encoding="utf-8")
    else:
        need(out.read_text(encoding="utf-8") == text, "REPORT", "stale checks.json")
    print("PASS W01 E LCEDA Std readback, 8 components, 20 pads, 8 nets, 18 segments,",
          len(report["injected_faults_rejected"]), "negative controls,", report["minimum_mm"])


if __name__ == "__main__":
    main()
