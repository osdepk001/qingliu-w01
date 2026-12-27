"""Independent readback and negative controls for the W01 F recorder sources."""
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

# Isolated instance of the shared LCEDA Std graph reader. No design()
# constants are used to decide the accepted pinout, values or connectivity.
spec = spec_from_file_location("w01_f_reader", ROOT.parent/"verify.py")
v = module_from_spec(spec)
spec.loader.exec_module(v)
need = v.need
v.VALUES = {"U1": "Nano Classic 5V", "U2": "MCP6002-I/P", "U3": "MCP6562-E/SN",
            "W1": "MODULE A", "W2": "MODULE B", "F1": "PPTC 50mA", "F2": "PPTC 50mA",
            "R1": "22k", "R2": "22k", "R3": "330k", "R4": "330k",
            "R5": "330R", "R6": "470R", "R7": "1k", "R8": "1k",
            "D1": "1N4148", "D2": "1N4148",
            "C1": "100n", "C2": "100n", "C3": "100n", "C4": "100n"}
v.EXPECTED = {
    "V_A": "F1.2 W1.2 C1.1", "V_B": "F2.2 W2.2 C2.1",
    "GND": "U1.4 U1.29 U2.4 U3.4 C1.2 C2.2 C3.2 C4.2 R6.2 W1.1 W2.1",
    "V5": "U1.27 U2.8 U3.8 C3.1 C4.1 F1.1 F2.1 R5.1",
    "SIG_A": "W1.3 R1.1", "SIG_B": "W2.3 R2.1",
    "P_A": "R1.2 R3.1 D1.1 U2.3", "P_B": "R2.2 R4.1 D2.1 U2.5",
    "CLAMP": "R5.2 R6.1 U3.2 U3.6 D1.2 D2.2",
    "BIAS_A": "U1.8 R3.2", "BIAS_B": "U1.9 R4.2",
    "OUT_A": "U2.1 U2.2 R7.1 U3.3", "OUT_B": "U2.6 U2.7 R8.1 U3.5",
    "ADC_A": "U1.19 R7.2", "ADC_B": "U1.20 R8.2",
    "TRIP_A": "U3.1 U1.5", "TRIP_B": "U3.7 U1.6"}
v.REQUIRED = {pin: net for net, pins in v.EXPECTED.items() for pin in pins.split()}
for nc in (1, 2, 3, 7, 10, 11, 12, 13, 14, 15, 16, 17, 18, 21, 22, 23, 24, 25, 26, 28, 30):
    v.REQUIRED[f"U1.{nc}"] = ""
assert len(v.REQUIRED) == 84
v.FOOTPRINTS.update(W=("WIRE3-P5.00", 3, 5., 2.80, 1.20),
                    D=("DO-35-P10.16", 2, 10.16, 1.8, .9))
dip = {"U1": v.FOOTPRINTS["U"], "U2": ("DIP8-P2.54-W7.62", 8, 2.54, 1.80, 1.00),
       "U3": ("SOIC8-1TO1-DIP8-P2.54-W7.62", 8, 2.54, 1.80, 1.05)}
original_reader = v.component


def read_part(group, kind, packages):
    ref = v.reference(group, kind)
    if ref in dip:
        v.FOOTPRINTS["U"] = dip[ref]
    return original_reader(group, kind, packages)


v.component = read_part
v.PIN_NAMES.update(W="G + SIG", I="OUTA INA- INA+ VSS INB+ INB- OUTB VDD")
v.FUNCTIONS = {ref+"."+str(i): name for ref in v.VALUES for i, name in enumerate(
    v.PIN_NAMES["I" if ref in ("U2", "U3") else ref[0]].split(), 1)}
ORIGIN = {"W1": (97, 13), "W2": (97, 49), "U1": (40.64, 28.38),
          "U2": (58.62, 32), "U3": (26, 9),
          "F1": (74, 14), "F2": (74, 50), "D1": (66, 29), "D2": (66, 43),
          "C1": (87, 18), "C2": (87, 54), "C3": (63, 39.62), "C4": (40, 9),
          "R1": (88, 23), "R2": (88, 59), "R3": (55, 18), "R4": (55, 54),
          "R5": (65, 34), "R6": (75.16, 39), "R7": (25.16, 52), "R8": (25.16, 60)}
HOLES = [(5., 5., 1.8), (5., 67., 1.8), (99., 5., 1.8), (99., 67., 1.8)]
OUTLINE = [(0, 0), (104, 0), (104, 72), (0, 72), (0, 0)]
VIAS = {(35., 21.62): "OUT_B", (49., 35.6): "OUT_B", (32.32, 20.4): "OUT_A",
        (40., 17.): "GND", (19., 17.): "TRIP_B"}
SILK_HASH = "ef27c62627cff8b3b784857d039ed1ea912e35fb86e4cb66e4501368e6b507c0"


def position(ref, n, pitch):
    x, y = ORIGIN[ref]
    if ref == "U1":
        return (round(43.18-2.54*n, 2), 28.38) if n < 16 else (round(5.08+(n-16)*2.54, 2), 43.62)
    if ref == "U2":
        return round(51+2.54*(4-n if n < 5 else n-5), 2), (32 if n < 5 else 39.62)
    if ref == "U3":
        return (26 if n < 5 else 33.62), round(9+2.54*(n-1 if n < 5 else 8-n), 2)
    d = pitch*(n-1)
    if ref[0] in "WC":
        return x, round(y+(d if ref in ("W1", "W2", "C4") else -d), 2)
    return round(x+(-d if ref in ("R1", "R2", "R3", "R4", "R7", "R8") else d), 2), y


def read():
    with zipfile.ZipFile(ROOT/"W01F_LCEDA_Std.zip") as archive:
        names = ["SCH_W01F.json", "PCB_W01F.json"]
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
    vias = {}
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
            elif f[0] == "VIA":
                pos = v.loc(*f[1:3])
                need(ref is None and pos not in vias and VIAS.get(pos) == f[4] and
                     v.mm(f[3]) == 1.20 and v.mm(f[5]) == .25, "VIA", pos)
                vias[pos] = f[4]
                drills.append((pos, .25))
                copper.append((pos, pos, .60, "11", f[4], "via"))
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
                need((dia, bore) == (od, hole) and (dia-bore)/2 >= .37, "DIAMETER", key)
                target = position(ref, int(f[8]), pitch)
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
                    power = net in ("GND", "V_A", "V_B", "V5")
                    need(width == (.64 if power else .38), "WIDTH", net)
                    need(layer in ("1", "2"), "SIDE", net)
                    for a, b in zip(path, path[1:]):
                        dx, dy = abs(a[0]-b[0]), abs(a[1]-b[1])
                        need(dx == 0 or dy == 0 or abs(dx-dy) < 1e-5, "ANGLE", net)
                        copper.append((a, b, width/2, layer, net, ""))
            else:
                raise v.Violation("PRIMITIVE", f[0])
    need(vias == VIAS, "VIA_SET", vias)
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
        return min(x, y, 104-x, 72-y)

    # Edge-to-edge distances in mm. A PTH includes both copper layers.
    distance = {
        "copper_to_edge": min(min(edge(a), edge(b))-r for a, b, r, *_ in copper),
        "different_net": min(v.gap(a, b, c, d)-r-s
                              for (a, b, r, l, n, _), (c, d, s, m, o, _) in itertools.combinations(copper, 2)
                              if (n != o or not n) and (l == m or "11" in (l, m))),
        "copper_to_mount": min(v.dist(a, b, (x, y))-r-h for a, b, r, *_ in copper for x, y, h in holes),
        "copper_to_washer": min(v.dist(a, b, (x, y))-r-3.25 for a, b, r, *_ in copper for x, y, _ in holes),
        "drill_to_drill": min(math.dist(a, b)-r-s for (a, r), (b, s) in itertools.combinations(drills, 2)),
        "silk_to_pad": min(v.dist(a, b, p)-r-s for a, b, r in strokes for p, _, s, _, _, key in copper if key and key != "via"),
        "silk_to_via": min(v.dist(a, b, p)-r-.60 for a, b, r in strokes for p in vias),
        "silk_to_edge": min(min(edge(a), edge(b))-r for a, b, r in strokes),
        "silk_to_washer": min(v.dist(a, b, (x, y))-r-3.25 for a, b, r in strokes for x, y, _ in holes),
    }
    for what, limit in {"copper_to_edge": .50, "different_net": .25, "copper_to_mount": .50,
                        "copper_to_washer": .50, "drill_to_drill": .40, "silk_to_pad": .25,
                        "silk_to_via": .25, "silk_to_edge": .50, "silk_to_washer": .20}.items():
        need(distance[what] >= limit, "CLEARANCE", (what, distance[what]))
    # Unconnected Nano pads are separate conductors. Exclude these only
    # after clearance tests. A via must touch centre lines on both layers.
    for site, net in vias.items():
        touched = {layer for a, b, _, layer, name, ref in copper
                   if not ref and site in (a, b) and name == net}
        need(touched == {"1", "2"}, "VIA_LINK", site)
    segments = v.trace_graph([t for t in copper if t[4]])
    actual = sha256(json.dumps(ink).encode()).hexdigest()
    need(actual == SILK_HASH, "SILK", actual)
    return dict(source="W01 F recorder. LCEDA Std readback only. Editor checks documented separately. No physical tests.",
                devices=len(packages), plated_pads=len(pads), mounting_holes=len(holes),
                vias=len(vias), unused_pads=sum(not net for net in pads.values()),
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

    def pad(doc, ref, n, field, value):
        i = find(doc, "LIB~", "~"+ref+"~")
        group = v.split(doc["shape"][i])
        j = next(i for i, f in enumerate(group) if f[0] == "PAD" and f[8] == str(n))
        edit(doc, i, field, value, j)

    def route(doc, net):
        return find(doc, "TRACK~", "~"+net+"~")

    def substitute(old, new):
        def change(s, p, r):
            for doc in (s, p):
                doc["shape"] = [shape.replace(old, new) for shape in doc["shape"]]
            for row in r:
                row["part"] = row["part"].replace(old, new)
        return change

    for old, new in [("MCP6562", "MCP6567"), ("MCP6002", "MCP6001"), ("330k", "33k"),
                     ("22k", "220k"), ("330R", "330k"), ("470R", "47R"),
                     ("1N4148", "1N4007"), ("100n", "100u"), ("50mA", "500mA")]:
        trial("both sheets + CSV " + old + " to " + new, "VALUE", substitute(old, new))
    trial("bias A sent to B", "NET",
          lambda s, p, r: edit(s, find(s, "N~", "~BIAS_A~"), 5, "BIAS_B"))
    trial("deleted T junction", "JUNCTION", lambda s, p, r: s["shape"].pop(find(s, "J~")))
    trial("lost NC", "NC", lambda s, p, r: s["shape"].pop(find(s, "O~")))
    trial("cut clamp lead", "SCH_OPEN", lambda s, p, r: s["shape"].pop(find(s, "W~1230 430 ")))
    trial("wrong carrier footprint", "PACKAGE", substitute("SOIC8-1TO1", "NATIVE"))
    for ref, n, net in (("U3", 1, "TRIP_B"), ("U3", 3, "CLAMP"), ("U3", 6, "OUT_B"),
                        ("U2", 2, "P_A"), ("U2", 4, "V5"), ("U1", 5, "TRIP_B"),
                        ("D1", 2, "P_A"), ("D2", 1, "CLAMP"), ("W2", 2, "V_A")):
        trial(f"wrong {ref}.{n} to {net}", "NET", lambda s, p, r: pad(p, ref, n, 7, net))
    trial("lost via", "VIA_SET", lambda s, p, r: p["shape"].pop(find(p, "VIA~")))
    trial("via swapped to V5", "VIA", lambda s, p, r: edit(p, find(p, "VIA~"), 4, "V5"))
    trial("wrong via drill", "VIA", lambda s, p, r: edit(p, find(p, "VIA~"), 5, "2"))
    trial("signal line cut", "CENTERLINE", lambda s, p, r: p["shape"].pop(route(p, "SIG_A")))
    trial("lost plating", "PTH", lambda s, p, r: pad(p, "U3", 7, 15, "N"))
    trial("wrong header bore", "DIAMETER", lambda s, p, r: pad(p, "U3", 3, 9, "1.4"))
    trial("reversed outlet", "COORD", lambda s, p, r: pad(p, "W1", 3, 3, "325"))
    trial("misplaced mounting hole", "MECHANICAL", lambda s, p, r: edit(p, find(p, "HOLE~"), 2, "328"))
    trial("weak design rules", "RULES", lambda s, p, r: p["DRCRULE"].update(track2Pad=.1))
    trial("thin power line", "WIDTH", lambda s, p, r: edit(p, route(p, "V_A"), 1, "1.2"))
    trial("route bridging signal and supply", "CLEARANCE",
          lambda s, p, r: edit(p, route(p, "SIG_A"), 4, "781.889764 390.551181 781.889764 370.866142"))
    trial("duplicate route", "SEGMENT", lambda s, p, r: p["shape"].append(p["shape"][route(p, "ADC_A")]))
    trial("missing stroke", "SILK", lambda s, p, r: p["shape"].pop(find(p, "TRACK~", "~3~~")))
    trial("wrong pin list", "CSV", lambda s, p, r: r[-1].update(function="IN"))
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
    assert tuple(report[k] for k in ("devices", "plated_pads", "vias", "nets",
                                      "trace_segments", "unused_pads")) == (21, 84, 5, 17, 139, 21)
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
    print("PASS W01 F LCEDA Std readback, 21 parts, 84 pads, 5 vias, 17 nets, 139 segments,",
          len(report["injected_faults_rejected"]), "negative controls,", report["minimum_mm"])


if __name__ == "__main__":
    main()
