"""Exercise both Rev D decoders on the same in-memory UART faults. No device access."""
import json
import subprocess
from pathlib import Path
import run as serial_reader

if not __debug__:
    raise SystemExit('Run without -O')
base = Path(__file__).resolve().parents[1]
rows = []
for series in ('uart', 'hum', 'spikes'):
    data = (base/'emulator'/('simulated_'+series+'.csv')).read_bytes()
    head, *items, tail = data.split(b'\r\n')
    assert head == serial_reader.HEADER and not tail
    rows.extend(items)
assert len(rows) == 30
classification = {None:'OK', 'legacy_errors':'LEGACY', 'crc_errors':'CRC', 'format_errors':'FORMAT'}
cases = []
counts = dict(valid=0, single_bit=0, decimal=0, truncated=0)


def test(row, kind):
    err, _ = serial_reader.parse(row)
    assert (err is None) == (kind == 'valid'), (kind, row)
    cases.append([row.decode('latin1'), classification[err]])
    counts[kind] += 1


for row in rows:
    test(row, 'valid')
    for i, byte in enumerate(row):
        # A row has already been split from its CRLF terminator.
        for bit in range(8):
            test(row[:i] + bytes([byte ^ (1 << bit)]) + row[i+1:], 'single_bit')
        if 48 <= byte <= 57:
            for new in range(48,58):
                if new != byte:
                    test(row[:i]+bytes([new])+row[i+1:], 'decimal')
        test(row[:i], 'truncated')

# A plausible changed mean, still consistent with the observed extrema, needs CRC.
real = rows[13]
changed = real.replace(b',168,168,', b',169,168,', 1)
assert changed != real and serial_reader.parse(changed)[0] == 'crc_errors'
prefix = changed.rsplit(b',', 1)[0]
test(prefix + b',' + serial_reader.crc16(prefix), 'valid')
js = r"""
const fs=require('node:fs'), vm=require('node:vm'), assert=require('node:assert/strict');
const html=fs.readFileSync('dashboard/index.html','utf8');
const model=html.match(/<script id="data-model">([\s\S]*?)<\/script>/)[1];
const parse=vm.runInNewContext(model+';parseRow');
for (const [row,expected] of JSON.parse(fs.readFileSync(0,'utf8'))) {
 let actual='OK';
 try {parse(row)} catch(e){actual=e.code}
 assert.equal(actual,expected,JSON.stringify(row));
}
"""
subprocess.run(['node','-e',js],input=json.dumps(cases),cwd=base.parent,text=True,check=True,timeout=60)
print('PASS Python and dashboard decoders agree on 30 emulator frames, single-bit flips, digit substitutions, truncated prefixes and recomputed-CRC control', counts)
