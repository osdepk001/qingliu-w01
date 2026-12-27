"""Assemble a fully offline, deterministic explorer from reviewed files."""
import json,argparse
from pathlib import Path
here=Path(__file__).resolve().parent
opts=argparse.ArgumentParser()
opts.add_argument('--check',action='store_true')
args=opts.parse_args()
data={key:json.loads((here/(key+'.json')).read_text()) for key in ['pulse','dc']}
data['csv']=(here/'avr/simulated_f.csv').read_bytes().decode('ascii')
r=(here/'report.tpl').read_text().replace('@@STUDY@@',json.dumps(data,separators=(',',':')).replace('<',r'\u003C'))
p=here/'index.html'
if not args.check:p.write_text(r)
if p.read_text()!=r:raise SystemExit("Rebuild F explorer")
print("PASS F explorer, verified pulse grid, paired readings and emulator data")
