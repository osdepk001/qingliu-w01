"""Check local evidence and generate the self-contained W01 Rev B / Rev D report."""
from pathlib import Path
from itertools import product
from binascii import crc_hqx
import hashlib
import json
import math
import re
import sys

if not __debug__:
    raise SystemExit("Run without -O.")
base = Path(__file__).resolve().parent


def read(name):
    return json.loads((base / name).read_text(encoding='utf-8'))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def near(a, b, tolerance=1e-6):
    assert math.isfinite(a) and abs(a-b) <= tolerance, (a, b)


rev = read('../electronics/review.json')
rc = read('../electronics/analog.json')
spice = read('analog/result.json')
historical = read('emulator/revb-baseline.json')
dc, hum, spikes = [read('emulator/'+path+'.json') for path in ('result', 'hum', 'spikes')]
stress = read('firmware/result.json')
serial = read('serial/result.json')
loop = read('roundtrip.json')
mech = read('mech/result.json')

# Pin the archived Rev B record separately. Rev D is checked against the actual files.
assert historical['tag'] == 'w01-rev-b'
assert historical['sha256'] == 'daa69392538ab7d6e8084c109aeffe670b57a5c0e2bee54896d77167eaa2880b'
assert digest(base/'emulator/revb-baseline.json') == 'b4e15402d9b03bb5fb85dbc20f8c9bd79533aa15f9eeffa1118509a43a757785'
assert rc['revision'] == rev['revision'] == 'W01 Rev D' and mech['revision'] == 'W01 D'
for manifest in [rev['sha256'], mech['inputs_sha256']]:
    for f, expected in manifest.items():
        assert digest(base.parent/f) == expected, f
for f, expected in stress['sources_sha256'].items():
    folder = base.parent/'firmware/W01' if f.startswith('W01') else base/'firmware'
    assert digest(folder/f) == expected, f
assert spice['pcb_sha256'] == rev['sha256']['electronics/eda/PCB_W01.json']
assert dc['sha256'] == hum['sha256'] == spikes['sha256'] == rev['sha256']['firmware/build/W01.hex']
assert dc['sha256'] != historical['sha256']

# Re-read all CSV bytes. Check the wire format, each CRC, decoded rows, extremes and GPIO times.
header = 'seq,ms,a0,a1,flags,min0,max0,min1,max1,crc16'
keys = 'seq ms a b flags min0 max0 min1 max1'.split()
for run, suffix, count in ((dc, 'uart', 13), (hum, 'hum', 12), (spikes, 'spikes', 5)):
    lines = (base/('emulator/simulated_'+suffix+'.csv')).read_bytes().decode('ascii').split('\r\n')
    assert lines.pop() == '' and lines.pop(0) == header
    assert len(lines) == len(run['samples']) == count
    assert run['serial'] == dc['serial'] and run['cpuHz'] == 16_000_000
    assert run['adcConversions'] == 2*run['poisonedDiscardReads'] == count*64
    blue = [e for e in run['edges'] if e['pin'] == 3]
    assert [e['level'] for e in blue] == [1, 0]*count
    amber = [e for e in run['edges'] if e['pin'] == 2]
    for i, (row, s) in enumerate(zip(lines, run['samples'])):
        raw, crc = row.rsplit(',', 1)
        assert crc == '%04X' % crc_hqx(raw.encode('ascii'), 65535)
        assert raw == ','.join(str(s[k]) for k in keys)
        seq, ms, a, b, flags, lo, hi, lo1, hi1 = map(int, raw.split(','))
        assert seq == i and ms == 100*(i+1)
        assert 0 <= lo <= a <= hi <= 1023 and 0 <= lo1 <= b <= hi1 <= 1023
        assert flags == (lo<6) + 2*(hi>1017) + 4*(lo1<6) + 8*(hi1>1017)
        near(blue[i*2]['ms'] - s['startMs'], s['scanMs'], 2e-6)
        near(blue[i*2+1]['ms'] - blue[i*2]['ms'], s['blueMs'], 2e-6)
        assert 18 < s['blueMs'] < 22 and 94 < s['scanMs'] < 95
        assert bool(sum(e['level']*2-1 for e in amber if e['ms'] <= blue[i*2]['ms'])) == bool(flags)
for run, baud, divisor in [(historical, 115200, 16), (dc, 38400, 51)]:
    link = run['serial']
    assert (link['requested'], link['ubrr'], link['framing']) == (baud, divisor, '8N1')
    assert link['doubleSpeed'] and link['dashboardRoundTrip']
    rate = 16_000_000/(8*(divisor+1))
    near(link['modelBaud'], rate)
    near(link['differencePercent'], (rate/baud-1)*100)

drive_ids = ['open', 'shared_mid', 'only_A', 'only_B', 'pots', 'module_5V', 'module_4V5',
             'open_leakage', 'input_at_supply']
assert [s['id'] for s in spice['drive']] == drive_ids
for row, signal in zip(dc['samples'], spice['drive']):
    assert row['id'] == signal['id'] and row['source'] == 'ngspice'
    for j, v in enumerate(signal['adc_v']):
        near(signal['counts'][j], 1024*v/signal['vref'])
    assert [row['a'], row['b']] == [math.floor(n) for n in signal['counts']]
assert dc['samples'][7]['a'] == 1 and dc['samples'][7]['flags'] == 1
assert [(r['a'], r['b']) for r in dc['samples'][9:]] == [(5,1018), (6,1017), (1023,0), (512,512)]
assert [s['id'] for s in spikes['samples']] == ['one_low','one_high','opposite','all_bits','clear']
for s, pair in zip(spikes['samples'], [([0],[]), ([],[1023]), ([5],[1018]), ([0,1023],[5,1018]), ([6],[1017])]):
    for j, special in enumerate(pair):
        raw = special + [512]*(16-len(special))
        assert (min(raw), max(raw), (sum(raw)+8)//16) == (s['min'+str(j)], s['max'+str(j)], s['ab'[j]])
assert loop['spike_flags'] == [s['flags'] for s in spikes['samples']] == [1,8,9,15,0]

# Check that the displayed ngspice sweeps agree with a separately calculated low-Z RC model.
sens = spice['sensitivity']
assert spice['corner_runs'] == 128 and spice['ac_points'] == 2000
assert (sens['cases'],sens['ac_points']) == (108,216)
assert [(s['nominal_nF'],s['effective_fraction']) for s in sens['scenarios']] == [(100,1),(100,.5),(4700,1),(4700,.5)]
for scenario in sens['scenarios']:
    capacitance = scenario['nominal_nF']*scenario['effective_fraction']
    near(capacitance, scenario['effective_nF'])
    for hz in [50,60]:
        gains = [1/math.hypot(1+rs/rd, math.tau*hz*rs*f*capacitance*1e-9)
                 for rs, rd, f in product([4653,4700,4747], [21780,22000,22220], [.9,1,1.1])]
        group = scenario['gain_v_per_v'][str(hz)]
        for tag, value in [('center',gains[13]), ('min',min(gains)), ('max',max(gains))]:
            near(group[tag], value, 1e-8)
        if capacitance == 4700:
            near(group['center'], spice['gain_v_per_v'][str(hz)], 1e-8)
for name, duration, direction in [('step_trace',200,1),('open_trace',2500,-1)]:
    points = spice[name]
    assert len(points) > 100 and points[0][0] == 0 and points[-1][0] == duration
    assert all(t<u and (b-a)*direction >= -1e-7 for (t,a),(u,b) in zip(points,points[1:]))
near(spice['step_half_lsb_ms'], 121.124, .001)
near(spice['open_to_below_6_ms'], 431.169, .001)
near(spice['step_tau_ms'], 18.204, .001)

# Model comparison. Only Rev D includes raw retained conversion timestamps.
for run, peaks in [(historical, [11,13]), (hum,[0,0])]:
    assert [s['hz'] for s in run['sweep']] == [50,60] and len(run['samples']) == 12
    for idx, sweep in enumerate(run['sweep']):
        assert sweep['peakInputV'] == .1 and sweep['offsetInputV'] == 1
        assert len(sweep['phases']) == 360 and min(sweep['phases']) >= 0
        measured = []
        for i in range(6):
            s = run['samples'][6*idx+i]
            assert s['id'] == '%dHz_%ddeg'%(sweep['hz'], i*60)
            assert s['seq'] == 6*idx+i and s['flags'] == 0
            measured.append(abs(s['a']-s['b']))
            assert measured[-1] <= sweep['phases'][i*60]
        assert sweep['maxDelta'] == max(sweep['phases']) == peaks[idx]
        assert sweep['observed'] == max(measured) == peaks[idx]

center = spice['drive'][5]['adc_v'][1]
ideal = math.floor(center*1024/5)
pole = rc['source_cases'][0]['pole_Hz']
assert ideal == 168
# Restore exact simulated clock ticks from six-decimal timestamps, avoiding floor-boundary noise.
times = [[[round(t*16000)/16000 for t in ch] for ch in group] for group in hum['readTimes']]
assert len(times) == 12
for s, group in zip(hum['samples'], times):
    assert len(group) == 2 and all(len(ch)==16 for ch in group)
    near((sum(group[1])-sum(group[0]))/16, s['centerSkewMs'])
    near(s['centerSkewMs'], .2125, .001)


def replay(group, hz, amplitude, phase):
    return [[math.floor((center+amplitude*math.sin(math.tau*(t*hz/1000+phase/360)))*1024/5)
             for t in ch] for ch in group]


def means(pair):
    return [(sum(ch)+8)//16 for ch in pair]


for idx, hz in enumerate([50,60]):
    amplitude = spice['gain_v_per_v'][str(hz)]*.1
    sel = times[idx*6:idx*6+6]
    for j, group in enumerate(sel):
        pair = replay(group, hz, amplitude, j*60)
        s = hum['samples'][idx*6+j]
        assert means(pair) == [s['a'],s['b']]
        assert [val for ch in pair for val in (min(ch),max(ch))] == [s[k] for k in keys[5:]]
    for deg in range(360):
        pairs = (means(replay(g,hz,amplitude,deg)) for g in sel)
        assert hum['sweep'][idx]['phases'][deg] == max(abs(a-b) for a,b in pairs)

freqs = [49,50,51,59,60,61]
assert [(r['retained'],r['hz']) for r in hum['nearby']] == list(product([1,.5], freqs))
for row in hum['nearby']:
    hz = row['hz']
    amp = .1*center/math.hypot(1, hz*row['retained']/pole)
    delta = err = 0
    for group, phase in product(times, range(360)):
        a, b = means(replay(group, hz, amp, phase))
        delta, err = max(delta, abs(a-b)), max(err, abs(a-ideal), abs(b-ideal))
    assert (delta, err) == (row['peakDifference'],row['peakError'])

assert stress['status'] == 'PASS' and stress['totals']['cycles'] == 4800000
for key, val in stress['totals'].items():
    assert val == sum(r[key] for r in stress['runs']), key
assert stress['boundaries']['transient_flags'] == 9 and stress['boundaries']['transient_means'] == [480,544]
assert stress['boundaries']['invalid_api_dropped']
assert [t['Hz'] for t in stress['tone_sweep']] == freqs+[160]
assert [t['rev_d_peak_error'] for t in stress['tone_sweep']] == [10,0,9,9,0,8,400]
assert [t['jitter_peak_error'] for t in stress['tone_sweep']] == [10,1,10,9,1,9,400]

for suite, count in [(serial,9),(loop,7)]:
    assert suite['passed'] and not suite['physical_device_tested'] and suite['profile'] == '38400 8N1'
    assert len(suite['tests']) == len(set(r['name'] for r in suite['tests'])) == count
    for test in suite['tests']:
        assert test['passed'] and test['checks']
        assert all(test['observed'][k] == v for k,v in test['checks'].items()), test['name']
assert not serial['actual_uart_timing_tested'] and serial['crc_check'] == '29B1'
assert loop['silent_change_detected'] and loop['after'] == loop['before'].replace(',404,', ',405,',1)
assert loop['before'] == (base/'emulator/simulated_uart.csv').read_text().splitlines()[2]
for key, suffix in [('sha256','uart'),('spikes_sha256','spikes')]:
    assert loop[key] == digest(base/('emulator/simulated_'+suffix+'.csv'))
observed = {r['name']:r['observed'] for r in loop['tests']}
assert observed['valid_digit_change_rejected']['crc_errors'] == observed['one_record_removed']['missing'] == 1
assert observed['clean']['valid'] == 13 and observed['spikes_with_in_range_means']['flagged'] == 4

mount, term, cable = [mech[k] for k in ('mounting','terminal','cable_paths')]
witness = mount['rev_b_to_c_witness']
assert witness['span_error_xy'] == [.18,.15]
near(witness['radial_margin'], .3-math.hypot(.18,.15)/2)
near(witness['rev_b_gap'], .1-math.hypot(.18,.15)/2)
near(mount['max_uniform_scale_error_percent'], .636, 1e-5)
assert len(mount['rigid_rectangular_hypotheses']) == 24
assert len(term['hypotheses']) == 10 and term['current_revision_bore'] == 1.5 and term['rev_c_bore']==1.30 and term['rev_b_bore'] == 1.45
for bore in ('1.30','1.45','1.50'):
    near(term['bore_comparison'][bore]['corner_gap'], (float(bore)-math.hypot(.5,1))/2)
assert all((r['triangle_hits'] == 0) == r['expected_clear'] for r in cable['checks'])
assert cable['positive_gauges'] == cable['negative_gauges'] == 6 and len(cable['checks']) == 12

# Cross-check the extra transient stream independently of the offline solver.
windows=read('analog/windows.json')
for f,h in windows['sha256'].items():
    assert digest(base.parent/f)==h,f
ev=read('emulator/events.json')
assert ev['sha256']==dc['sha256'] and len(ev['samples'])==len(windows['replay'])==120
assert windows['replay']==[[r[k] for k in ('ms','a','min0','max0','flags')] for r in ev['samples']]
evlines=(base/'emulator/simulated_events.csv').read_bytes().split(b'\r\n')
assert evlines.pop()==b'' and evlines.pop(0)==header.encode() and len(evlines)==120
for raw,r in zip(evlines,ev['samples']):
    fields,crc=raw.rsplit(b',',1)
    assert fields.decode()==','.join(str(r[k]) for k in keys)
    assert crc==b'%04X'%crc_hqx(fields,0xffff)
assert ev['transitions']==[[14,1,1,0],[18,0,0,1],[35,2,2,0],[38,3,1,0],[66,2,0,1],[67,0,0,2],[78,1,1,0],[111,0,0,1]]
assert [r['ms'] for r in ev['samples']]==list(range(100,12001,100))
assert ev['adcConversions']==7680 and ev['poisonedDiscardReads']==3840
for i in (0,1):
    ticks=[t for group in ev['readTimes'] for t in group[i]]
    assert len(ticks)==1920 and all(6.12 < b-a < 6.45 for a,b in zip(ticks,ticks[1:]))
    near(max(b-a for a,b in zip(ticks,ticks[1:])),windows['longest_A%d_gap_ms'%i],.0001)
assert windows['total']==360000 and windows['offsets']==8000
assert [case['mode'] for case in windows['cases']]==['zero','open','leakage']
for case in windows['cases']:
    assert len(case['results'])==15
    hits=[r['hits'] for r in case['results']]
    assert hits==sorted(hits) and 0<=hits[0]<=hits[-1]<=windows['offsets']
    assert all(0<=r['suspects']<=r['hits'] for r in case['results'])
    assert [r['suspects'] for r in case['results']]==sorted(r['suspects'] for r in case['results'])
    assert case['results'][5]['duration_ms']==500 and case['results'][5]['hits']==8000
    assert case['results'][12]['suspects']==case['results'][-1]['suspects']==8000
assert [c['results'][5]['suspects'] for c in windows['cases']]==[8000,0,0]
harness=read('analog/harness.json')
assert harness['dc_cases']==512 and harness['event_phases_tested']==409600
assert [s['dc']['count'] for s in harness['scenarios']]==[[30,33],[346,387]]
assert harness['scenarios'][0]['dc']['missing_sig_count']==[171,181]
assert harness['scenarios'][1]['sustained_open']['third_group_last_A0_ms']==[649.75,904.75]
tilt=mech['assembly']['tilted_pins']
assert tilt['finished_min_bore']==1.45
pin,=[p for p in tilt['models'] if p['section_xy']==[1.02,.52] and p['alignment']=='entry']
near(pin['signed_gaps']['1.5'],.0784583)
assert pin['signed_gaps']['5.0']<0 and pin['signed_gaps']['2.5']>0
routes=mech['assembly']['connectors']
assert routes['passing']==13 and routes['blocked']==9
assert all((r['triangle_hits']==0)==r['expected_clear'] for r in routes['wall_probes'])
assert len(routes['wall_probes'])==22
assert all(t['observed']['silences']==0 for suite in (serial,loop) for t in suite['tests'])

view = dict(windows=windows, harness=harness, events=ev['samples'], transitions=ev['transitions'], sweeps=[historical['sweep'],hum['sweep']], readings=[historical['samples'],hum['samples']],
            dc=dc['samples'], spikes=spikes['samples'], step=spice['step_trace'], release=spice['open_trace'],
            sensitivity=sens['scenarios'], nearby=hum['nearby'], tones=stress['tone_sweep'],
            mount=witness, terminal=term['bore_comparison'], uart=[historical['serial'],dc['serial']],
            totals=stress['totals'], tau=spice['step_tau_ms'], settle=spice['step_half_lsb_ms'],
            decay=spice['open_to_below_6_ms'], hashes=[historical['sha256'], dc['sha256']])
template = (base/'report.tpl').read_text(encoding='utf-8')
assert template.count('/*DATA*/') == 1
html = template.replace('/*DATA*/', json.dumps(view,ensure_ascii=False,allow_nan=False,separators=(',',':')).replace('<','\\u003c'))
for href in re.findall(r'href="([^"]+)"', html):
    local = href.split('#')[0]
    assert not local or (base/local).is_file(), href
target = base/'index.html'
if '--check' in sys.argv:
    assert target.read_text(encoding='utf-8') == html, 'Run python3 -B testing/report.py to regenerate'
else:
    target.write_text(html, encoding='utf-8')
print('PASS Rev B archive, Rev D manifests and 150 CRC rows, phase replay, 12 nearby models, 360000 offset cases, 409600 harness phases, 9+7 PTYs and 34 STL probes')
