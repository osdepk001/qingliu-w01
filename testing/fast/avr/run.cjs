// Execute the built F1 image with synthetic 10-bit inputs. No serial device.
// This uses the project's unmodified, local AVR8js 0.21.2.
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const {createHash} = require('node:crypto');
const avr = require('../../emulator/vendor/avr8js');
const hex = fs.readFileSync(path.join(__dirname, '../../../firmware/build/W01F.hex'),'utf8');
const digest = createHash('sha256').update(hex).digest('hex');
const program = new Uint16Array(16384);
let end = 0, eof = false;
for (const line of hex.trim().split(/\r?\n/)) {
  assert(!eof && /^:(?:[0-9a-fA-F]{2})+$/.test(line));
  const r = Buffer.from(line.slice(1), 'hex');
  assert.equal(r[0]+5, r.length);
  assert.equal(r.reduce((a,b) => a+b, 0)&255, 0);
  if (r[3] === 1) { assert.equal(line, ':00000001FF'); eof = true; continue; }
  assert.equal(r[3], 0);
  assert.equal(r.readUInt16BE(1), end);
  for (const b of r.subarray(4,-1)) {
    program[end >> 1] |= b << (end % 2 ? 8 : 0);
    ++end;
  }
}
assert(eof && end > 0 && end <= 30720);
const clock = 16_000_000, phaseCycles = 8000, groupCycles = 80 * phaseCycles;
const header = 'profile,seq,ms,ha,la,pa,dna,dxa,hb,lb,pb,dnb,dxb,flags,crc16';
const crc = str => {
  let c = 65535;
  for (const ch of str) {
    c ^= ch.charCodeAt(0) << 8;
    for (let b = 0; b < 8; ++b) c = (c << 1 ^ (c & 32768 ? 4129 : 0)) & 65535;
  }
  return c.toString(16).toUpperCase().padStart(4,'0');
};
assert.equal(crc('123456789'),'29B1');

function pattern(seq, k, c) {
  const pair = c ? [458,394] : [286,222];
  if (seq === 5 && k === 0) return c ? [449,424] : [286,166];
  if (seq === 6 && k === 39) return c ? [1023,0] : [0,1023];
  if (seq === 7) return c ? [579,553] : [579,460];
  if (seq === 8 && k === 7) return c ? [0,1] : [580,516];
  if (seq === 9 && k === 17) return c ? [580,516] : [335,580];
  if (seq === 10) return c ? [0,0] : [1023,1023];
  if (seq === 11) return c ? [1023,0] : [0,1023];
  if (seq === 12) return c ? [79,15] : [64,0];
  if (seq === 13) return c ? [625,432] : [704,591];
  if (seq === 14 && k % 2) return [pair[0] + 1, pair[1] + 1];
  return pair;
}

function expectLine(seq, extra) {
  const fields = ['F1',seq,seq*40];
  let flags = extra;
  for (let ch = 0; ch < 2; ++ch) {
    const pairs = Array.from({length:40},(_,k) => pattern(seq,k,ch));
    const avg = col => Math.round(pairs.reduce((s,p) => s+p[col],0)/40);
    const d = pairs.map(([h,l]) => h-l), max = Math.max(...pairs.flat());
    if (max >= 580) flags |= 1 << (2*ch);
    if (d.some(x => x <= 25 || x >= 120)) flags |= 2 << (2*ch);
    fields.push(avg(0), avg(1), max, Math.min(...d), Math.max(...d));
  }
  fields.push(flags);
  const text = fields.join(',');
  return text+','+crc(text);
}

function trial(mode, groups) {
  const cpu = new avr.CPU(program.slice(), 2048);
  const d = new avr.AVRIOPort(cpu,avr.portDConfig);
  const b = new avr.AVRIOPort(cpu,avr.portBConfig);
  new avr.AVRTimer(cpu,avr.timer0Config);
  new avr.AVRTimer(cpu,avr.timer1Config);
  new avr.AVRTimer(cpu,avr.timer2Config);
  const adc = new avr.AVRADC(cpu,avr.adcConfig);
  const uart = new avr.AVRUSART(cpu,avr.usart0Config,clock);
  const U = avr.usart0Config;
  const edges = [], leds = [], adcStarts = [[],[]], adcDelays = [[],[]], sent = [];
  const calls = [0,0];
  const pulses = [];
  let origin, stream = '', warmup = 0, bad = false;
  // AVR8js's GPIO implementation tests EIMSK before setting EIFR. With
  // EIMSK = 0, a real latch is therefore missing from the unmodified model.
  // The explicit fixture below supplies only that behavior. The HEX still
  // configures edge mode, polls PIND/EIFR, clears W1C bits and emits the row.
  function change(c, high) {
    const pin = 2 + c, cfg = c ? avr.INT1 : avr.INT0;
    const port = cpu.data[avr.portDConfig.PIN];
    assert.equal((cpu.data[cfg.EICR] >>> cfg.iscOffset) & 3, 3);
    assert.equal(cpu.data[cfg.EIMSK],0);
    assert.equal(!!(port & (1 << pin)),!high);
    d.setPin(pin,high);
    if (high && mode !== 'bare') cpu.setInterruptFlag(d.externalInts[pin]);
    pulses.push([cpu.cycles-origin,c,Number(high)]);
  }
  function pulse(c,us,width) {
    cpu.addClockEvent(() => change(c,true),us*16);
    cpu.addClockEvent(() => change(c,false),(us+width)*16);
  }
  d.addListener((now,prev) => {
    if (!((now^prev)&96)) return;
    if (origin === undefined) {
      origin = cpu.cycles;
      if (mode === 'timing') {
        pulse(1,43_000,2);
      } else if (mode === 'late') {
        // Delay a phase edge by holding the global interrupt mask through
        // one compare match, after the preceding ISR has completed.
        cpu.addClockEvent(() => {
          assert(cpu.interruptsEnabled);
          cpu.data[95] &= 127;
          cpu.addClockEvent(() => { cpu.data[95] |= 128; }, 16*95);
        },16*43475);
        pulse(0,45200,2);
      } else if (mode === 'race') {
        pulse(0,42_252,2);
      } else if (mode === 'queue') {
        pulse(0,124_000,2);
      } else {
        pulse(0,42_252,2);
        pulse(1,84_201,2);
        pulse(1,84_205,2);
        pulse(0,125_000,73_000);
        pulse(1,125_000,73_000);
      }
    }
    const n = Math.round((cpu.cycles-origin)/phaseCycles);
    assert.equal(now&96,n%2 ? 0 : 96);
    edges.push(cpu.cycles-origin);
  });
  b.addListener((now,prev) => {
    if ((now^prev)&32) leds.push([cpu.cycles-origin,Number(!!(now&32))]);
  });
  const normal = adc.onADCRead;
  adc.onADCRead = sel => {
    const c = sel.channel;
    assert.equal(sel.type,avr.ADCMuxInputType.SingleEnded);
    assert.equal(adc.prescaler,128);
    assert.equal(adc.referenceVoltageType,avr.ADCReference.AVCC);
    if (origin === undefined) {
      ++warmup;
      assert.equal(c,0);
      adc.channelValues[0] = 5;
      normal(sel);
      return;
    }
    const at = cpu.cycles-origin, n = Math.floor(at/phaseCycles);
    const seq = Math.floor(n/80);
    assert.equal(c, calls[0] === calls[1] ? 0 : 1);
    ++calls[c];
    if (seq < groups) {
      adcStarts[c].push(at);
      adcDelays[c].push(at-edges.at(-1));
    }
    const code = pattern(seq,Math.floor(n%80/2),c)[n%2];
    if (mode === 'timing' && seq === 1 && c === 1 && !bad) {
      bad = true;
      // Delay a conversion beyond the firmware deadline.
      cpu.addClockEvent(() => adc.completeADCRead(code),16*180);
    } else {
      adc.channelValues[c] = (code+.5)*5/1024;
      normal(sel);
    }
  };
  if (mode === 'race') {
    const reg = avr.INT0.EIFR;
    const originalWrite = cpu.writeHooks[reg];
    cpu.writeHooks[reg] = (value,prev,addr,mask) => {
      if (origin !== undefined && value === 1 && !bad) {
        // B rises after the firmware loaded EIFR with only A set, and
        // before the W1C write. B must remain pending.
        bad = true;
        change(1,true);
        change(1,false);
        originalWrite(value,prev,addr,mask);
        assert.equal(cpu.data[reg]&3,2);
        return true;
      }
      return originalWrite(value,prev,addr,mask);
    };
  }
  if (mode === 'queue') {
    cpu.readHooks[U.UCSRA] = () => {
      const t = (cpu.cycles-origin)/16;
      return cpu.data[U.UCSRA] & (t>=35000 && t<206000 ? ~32 : 255);
    };
  }
  uart.onByteTransmit = v => {
    stream += String.fromCharCode(v);
    if (v === 10) sent.push(cpu.cycles-origin);
  };
  let instructions = 0;
  while (cpu.cycles < (groups+1)*groupCycles && sent.length <= groups) {
    avr.avrInstruction(cpu);
    cpu.tick();
    ++instructions;
  }
  assert.equal(warmup,1);
  assert.equal(cpu.data[avr.portDConfig.DDR]&108,96);
  assert.equal(cpu.data[avr.portBConfig.DDR]&32,32);
  assert.equal(uart.baudRate,38461);
  assert.equal(uart.bitsPerChar,8);
  assert.equal(uart.stopBits,1);
  assert.equal(uart.parityEnabled,false);
  assert(uart.txEnable && !uart.rxEnable);
  const lines = stream.trimEnd().split('\r\n');
  assert.equal(lines.shift(),header);
  const rows = lines.map(line => [Number(line.split(',')[1]),Number(line.split(',')[13])]);
  const ranges = adcDelays.map(span);
  assert.equal(sent.length, rows.length+1);
  if (mode === 'race' || mode === 'timing') assert(bad);
  if (mode === 'latch' || mode === 'bare' || mode === 'race') {
    assert.equal(rows.length, groups);
    assert.equal(stream, [header,...lines,''].join('\r\n'));
    for (let i = 0; i < groups; ++i) {
      const extra = mode === 'race' ? (i===1?192:0) :
                    (i===3||i===4) ? 192 : mode === 'bare' ? 0 :
                    i===1 ? 64 : i===2 ? 128 : 0;
      assert.equal(lines[i],expectLine(i,extra));
      assert(sent[i+1] > (i+1)*groupCycles && sent[i+1] < (i+2)*groupCycles);
    }
  } else {
    const expected = mode === 'queue' ? [[0,0],[1,0],[5,96],[6,0],[7,0]] :
                     [[0,0],[2,mode==='timing'?144:80],[3,0],[4,0],[5,0]];
    assert.deepEqual(lines,expected.map(([i,x])=>expectLine(i,x)));
  }
  for (const s of lines) assert(s.length + 2 <= 89);
  if (mode !== 'timing' && mode !== 'late') {
    for (let i=0; i<groups*80; ++i) assert(Math.abs(edges[i]-i*phaseCycles)<=5);
    for (const a of adcStarts) {
      assert.equal(a.length,groups*80);
      for (let i = 1; i<a.length; ++i) assert(Math.abs(a[i]-a[i-1]-phaseCycles)<=5);
    }
  }
  for (const [i,[lo,hi]] of ranges.entries()) {
    const t = i===0 ? 197 : 304;
    assert(lo>=16*(t-2) && hi<=16*(t+2));
  }
  return {rows,lines,stream,ranges,edges,adcStarts,leds,pulses,sent,instructions};
}

function span(xs) { return [Math.min(...xs),Math.max(...xs)]; }
const full = trial('latch',41);
const bare = trial('bare',6);
const timing = trial('timing',6);
const queue = trial('queue',8);
const late = trial('late',6);
const race = trial('race',4);
assert.equal(full.leds.length,2);
assert.deepEqual(full.leds.map(x=>x[1]),[1,0]);
assert(full.leds[0][0] >= full.pulses[0][0] &&
       full.leds[0][0]-full.pulses[0][0] < phaseCycles);
assert(full.leds[1][0] >= full.adcStarts[1][14*80-1] + clock);
assert(full.leds[1][0] < 14*groupCycles + clock + 2*phaseCycles);
assert(bare.leds[0][0] > 3*groupCycles);
assert.equal(full.pulses[1][0]-full.pulses[0][0],32);
const diffs = samples => span(samples.slice(1).map((x,i) => x-samples[i]));
const timingReport = {
  scope: 'W01F AVR8js synthetic CPU test. Not a physical measurement. Time unit = CPU cycle.',
  sha256:digest, bytes:end, clock_hz:clock, baud_config:38400,
  frames:full.rows.length, conversions_retained:full.rows.length*160,
  warmup_discarded:1, instructions:full.instructions,
  origin:'First rising edge of D5 and D6. ADC times denote conversion starts, not sample/hold apertures.',
  edge_spacing:diffs(full.edges.slice(0,full.rows.length*80)),
  edge_to_adc:full.ranges, adc_spacing:full.adcStarts.map(diffs),
  first_group:full.edges.slice(0,80).map((edge,i)=>[edge,full.adcStarts[0][i],full.adcStarts[1][i]]),
  first_group_fields:['edge','start_a','start_b'],
  fixture:'Masked INT0/INT1 edge latches supplied separately. Unmodified AVR8js misses masked rising edges.',
  trip_inputs:full.pulses, trip_fields:['cycle','channel','level'],
  d13:full.leds,
  rows_seq_flags:{
    bare:bare.rows,
    augmented:full.rows.slice(0,6),
    late_adc:timing.rows,late_isr:late.rows,tx_stall:queue.rows,other_channel_during_clear:race.rows
  }
};
for(const [file,data] of [['simulated_f.csv',full.stream],['timing.json',JSON.stringify(timingReport,null,2)+'\n']]) {
  const dest = path.join(__dirname,file);
  if(process.argv.includes('--report')) fs.writeFileSync(dest,data);
  else assert.equal(fs.readFileSync(dest,'utf8'),data,file);
}
console.log('PASS W01F HEX', digest.slice(0,12), end, 'bytes, 41 frames, 6560 retained conversions, timings',
            full.ranges, 'cycles. Tested bare and augmented INT flags, ADC late, ISR late, W1C and TX stall.');
