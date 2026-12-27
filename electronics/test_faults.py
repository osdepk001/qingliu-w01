"""Negative regression cases on private in-memory copies of Rev D source records.

No board, editor, or network is accessed. No mutated file or report is written.
Run with python3 -B electronics/test_faults.py.
"""
import sys
import io
import json
import zipfile
from copy import deepcopy

import verify


def library_index(shapes, ref, kind):
    matches = [i for i, row in enumerate(shapes) if row.startswith("LIB~")
               and verify.reference(verify.split(row), kind) == ref]
    assert len(matches) == 1, (ref, kind)
    return matches[0]


def edit_library(shapes, ref, kind, old, new):
    i = library_index(shapes, ref, kind)
    assert old in shapes[i], old
    shapes[i] = shapes[i].replace(old, new)


def edit_field(shapes, ref, kind, tag, number, index, new):
    i = library_index(shapes, ref, kind)
    parts = verify.split(shapes[i])
    key = 8 if tag == "PAD" else 1
    found = [part for part in parts if part[0] == tag and part[key] == number]
    assert len(found) == 1, (ref, tag, number)
    found[0][index] = new
    shapes[i] = "#@$".join("~".join(fields) for fields in parts)


def pad_at(shapes, ref, number):
    lib = shapes[library_index(shapes, ref, "TEXT")]
    return next(" ".join(e[2:4]) for e in verify.split(lib)
                if e[0] == "PAD" and e[8] == number)


def cases():
    """Yield a reason-specific test. A generic parse exception must never pass."""
    def cut_trace(sch, pcb, rows):
        pcb.remove(next(s for s in pcb if s.startswith("TRACK~") and s.split("~")[3] == "IN_A"))
    yield "remove input A trace", "OPEN", cut_trace

    def short(sch, pcb, rows):
        # Simulated overlap only: an extra top-layer segment touches two nets.
        a, b = (pad_at(pcb, "J1", n) for n in ("1", "2"))
        pcb.append(f"TRACK~2.519685~1~VA~{a} {b}~fault~0")
    yield "overlap VA and ground copper", "SHORT", short

    def remove_wire(sch, pcb, rows):
        sch.remove(next(s for s in sch if s.startswith("W~130 780 180 780~")))
    yield "remove schematic wire", "SCH_OPEN", remove_wire

    def tie_labels(sch, pcb, rows):
        sch.append("W~130 780 130 860~#08796C~1.8~0~none~fault~0")
    yield "tie schematic READY to SAMPLE", "SCH_SHORT", tie_labels

    def coordinated_value(sch, pcb, rows):
        edit_library(sch, "R4", "T", "4.7k", "47k")
        edit_library(pcb, "R4", "TEXT", "4.7k", "47k")
        for row in rows:
            if row["reference"] == "R4":
                row["part"] = "47k"
    yield "same wrong R4 value in all exports", "VALUE", coordinated_value

    def schematic_value(sch, pcb, rows):
        edit_library(sch, "R5", "T", "Value`22k`", "Value`1k`")
    yield "wrong R5 Value attribute alone", "VALUE", schematic_value

    def display_only(sch, pcb, rows):
        edit_library(sch, "R7", "T", "~22k~1~start~", "~10k~1~start~")
    yield "wrong R7 visible legend alone", "LEGEND", display_only

    def board_value(sch, pcb, rows):
        edit_field(pcb, "F2", "TEXT", "TEXT", "N", 10, "PPTC 500mA")
    yield "wrong F2 PCB value alone", "VALUE", board_value

    def wrong_part(sch, pcb, rows):
        edit_library(pcb, "R1", "TEXT", "AXIAL-P10.16", "AXIAL-P7.62")
    yield "wrong PCB package", "PACKAGE", wrong_part

    def wrong_symbol(sch, pcb, rows):
        edit_library(sch, "C3", "T", "MLCC-P2.54", "MLCC-P5.08")
    yield "wrong schematic package", "PACKAGE", wrong_symbol

    def wrong_drill(sch, pcb, rows):
        edit_field(pcb, "J1", "TEXT", "PAD", "1", 9, "2.854331")
    yield "wrong J1 hole despite correct package name", "PAD_SIZE", wrong_drill

    def old_c1(sch, pcb, rows):
        edit_library(sch, "C1", "T", "4.7u", "100n")
        edit_library(pcb, "C1", "TEXT", "4.7u", "100n")
        for row in rows:
            if row["reference"] == "C1": row["part"] = "100n"
    yield "obsolete Rev B filter in every export", "VALUE", old_c1

    def old_mount(sch, pcb, rows):
        i = next(i for i, shape in enumerate(pcb) if shape.startswith("HOLE~"))
        fields = pcb[i].split("~")
        fields[3] = "6.299213"
        pcb[i] = "~".join(fields)
    yield "undersized mounting hole", "MOUNT", old_mount

    def old_board(sch, pcb, rows):
        for ref in ("R5", "R7"):
            edit_library(sch, ref, "T", "22k", "100k")
            edit_library(pcb, ref, "TEXT", "22k", "100k")
        for row in rows:
            if row["reference"] in ("R5","R7"):row["part"]="100k"
    yield "old 100k pulldowns across exports", "VALUE", old_board

    def old_bore(sch, pcb, rows):
        for ref in ("J1","J2"):
            for pin in "123":
                edit_field(pcb, ref, "TEXT", "PAD", pin, 9, "2.559055")
        for row in rows:
            if row["reference"] in ("J1","J2"):row["finished_hole_mm"]="1.30"
    yield "old 1.30 mm terminal holes in PCB and CSV", "PAD_SIZE", old_bore

    def missing(sch, pcb, rows):
        pcb.pop(library_index(pcb, "F1", "TEXT"))
    yield "missing F1 on PCB", "COMPONENT", missing

    def missing_symbol(sch, pcb, rows):
        sch.pop(library_index(sch, "D2", "T"))
    yield "missing D2 on schematic", "COMPONENT", missing_symbol

    def connector_swap(sch, pcb, rows):
        edit_field(pcb, "J2", "TEXT", "PAD", "2", 7, "VA")
    yield "J2 rail changed from VB to VA", "NET", connector_swap

    def swap_channels(sch, pcb, rows):
        def swap(s):
            return s.replace("ADC_A", "@temp@").replace("ADC_B", "ADC_A").replace("@temp@", "ADC_B")
        for shapes in (sch, pcb):
            shapes[:] = [swap(s) for s in shapes]
        for row in rows:
            row["net"] = swap(row["net"])
    yield "exchange ADC networks in all exports", "NET", swap_channels

    def wrong_csv(sch, pcb, rows):
        next(r for r in rows if r["reference"] == "R2")["part"] = "10k"
    yield "wrong value only in CSV", "CSV_VALUE", wrong_csv

    def wrong_csv_geometry(sch, pcb, rows):
        next(r for r in rows if r["reference"] == "F2")["x_mm"] = "47"
    yield "wrong F2 coordinate only in CSV", "CSV_GEOMETRY", wrong_csv_geometry


    def rename(sch, pcb, rows):
        edit_library(sch, 'U1', 'T', '~D12~end', '~D10~end')
        next(r for r in rows if r['function']=='D12')['function']='D10'
    yield 'coordinated pin name error in symbol and CSV', 'PIN_NAME', rename

    def nc_twice(sch, pcb, rows):
        sch.append(next(s for s in sch if s.startswith('O~')))
    yield 'duplicate no-connect symbol', 'NC', nc_twice

    def no_dot(sch, pcb, rows):
        sch.remove(next(s for s in sch if s.startswith('J~')))
    yield 'missing three-way junction dot', 'JUNCTION', no_dot

    def extra_dot(sch, pcb, rows):
        sch.append('J~123~345~3~#08796C~test~0')
    yield 'junction in blank space', 'JUNCTION', extra_dot

    def orphan(sch, pcb, rows):
        sch.extend(['W~100 110 200 110~#08796C~1.8~0~none~q~0',
                    'N~100~110~0~#103F59~GND~w~end~0~0~Arial~10pt~0',
                    'N~200~110~0~#103F59~GND~e~end~0~0~Arial~10pt~0'])
    yield 'wire with labels and no actual pin', 'SCH_ORPHAN', orphan

    def ghost_cross(sch, pcb, rows):
        sch.append('W~155 760 155 800~#08796C~1.8~0~none~test~0')
    yield 'mid-segment schematic crossing', 'SCH_CROSS', ghost_cross

    def duplicate_wire(sch, pcb, rows):
        sch.append(next(s for s in sch if s.startswith('W~')))
    yield 'duplicated schematic wire', 'SCH_SEGMENT', duplicate_wire

    def thin(sch, pcb, rows):
        pcb[:]=[s.replace('2.519685~1~V5','1.496063~1~V5') for s in pcb]
    yield 'narrow 0.38 mm supply track', 'TRACE_WIDTH', thin

    def stub(sch, pcb, rows):
        origin=pad_at(pcb,'J1','2')
        x,y=origin.split()
        pcb.append(f'TRACK~2.519685~1~VA~{origin} {float(x)+10} {y}~test~0')
    yield 'open-ended branch on connected supply', 'STUB', stub

    def point(sch, pcb, rows):
        a=pad_at(pcb,'J1','2')
        pcb.append(f'TRACK~2.519685~1~VA~{a} {a}~test~0')
    yield 'zero-length track segment', 'SEGMENT', point

    def repeated(sch, pcb, rows):
        pcb.append(next(s for s in pcb if s.startswith('TRACK~') and s.split('~')[3]=='VA'))
    yield 'superimposed duplicate copper', 'SEGMENT', repeated

    def offset(sch, pcb, rows):
        i=next(i for i,s in enumerate(pcb) if s.startswith('TRACK~') and s.split('~')[3]=='VA')
        e=pcb[i].split('~')
        vals=e[4].split()
        vals[-2]=str(float(vals[-2])-1)
        e[4]=' '.join(vals);pcb[i]='~'.join(e)
    yield 'track touching pad without reaching center', 'STUB', offset

    def disconnected_loop(sch, pcb, rows):
        # Copper overlaps the VA pad, but none of this loop's vertices join the centerline.
        x,y=map(float,pad_at(pcb,'J1','2').split())
        coords=' '.join(f'{x+a} {y+b}' for a,b in ((2,0),(4,0),(4,2),(2,2),(2,0)))
        pcb.append(f'TRACK~2.519685~1~VA~{coords}~loop~0')
    yield 'loop joined by copper overlap only', 'CENTERLINE', disconnected_loop

    def missing_ink(sch, pcb, rows):
        pcb.remove(next(s for s in pcb if s.startswith('TRACK~') and s.split('~')[2]=='3'))
    yield 'lost printed stroke with unchanged hidden metadata', 'SILK_CONTENT', missing_ink

    def unplated(sch, pcb, rows):
        edit_field(pcb,'U1','TEXT','PAD','27',15,'N')
    yield 'nonplated supply pad', 'PAD_TYPE', unplated

    def slotted(sch, pcb, rows):
        edit_field(pcb,'C1','TEXT','PAD','1',13,'1')
    yield 'unexpected slot on capacitor pad', 'PAD_TYPE', slotted


def archive_faults():
    # Exercise the container and document metadata independently of the shapes.
    with zipfile.ZipFile(verify.D/'W01_LCEDA_Std.zip') as z:
        source={name:z.read(name) for name in z.namelist()}
    for reason in ('ZIP_MEMBERS','ZIP_SOURCE','DOC_TYPE','RULES','LAYER_MAP'):
        payload=source.copy()
        pcb=json.loads(payload['PCB_W01.json'])
        if reason=='ZIP_MEMBERS':
            payload['other.txt']=b'unintended export'
        elif reason=='ZIP_SOURCE':
            payload['SCH_W01.json']+=b' '
        else:
            if reason=='DOC_TYPE': pcb['head']['docType']='1'
            if reason=='RULES': pcb['DRCRULE']['track2Pad']=0
            if reason=='LAYER_MAP': pcb['layers'][0]=pcb['layers'][1]
            payload['PCB_W01.json']=json.dumps(pcb).encode()
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,'w') as z:
            for name,data in payload.items():
                z.writestr(name,data)
        try:
            verify.readzip(buf)
        except verify.Violation as exc:
            assert exc.code==reason, (reason,str(exc))
        else:
            raise AssertionError('undetected archive fault '+reason)
        print(f'REJECT {reason:13s} in-memory joint ZIP')
        yield reason


def main():
    if not __debug__:
        sys.exit("Run without -O or PYTHONOPTIMIZE.")
    baseline = (*verify.readzip(), verify.readpins())
    normal = verify.validate(*baseline)
    assert normal["status"] == "PASS"
    count = 0
    for name, expected, inject in cases():
        modified = deepcopy(baseline)
        inject(*modified)
        assert modified != baseline, f"ineffective mutation: {name}"
        try:
            verify.validate(*modified)
        except verify.Violation as error:
            assert error.code == expected, f"{name}: expected {expected}, got {error}"
        else:
            raise AssertionError(f"undetected fault: {name}")
        print(f"REJECT {expected:13s} {name}")
        count += 1
    count += len(list(archive_faults()))
    assert verify.validate(*baseline) == normal
    print(f"PASS: {count} in-memory faults rejected, unchanged Rev D passed before and after")


if __name__ == "__main__":
    main()
