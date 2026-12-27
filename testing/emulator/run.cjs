// W01 Rev D / run the published Intel HEX on the local AVR8js 0.21.2 core.
// The bootloader and USB bridge are not present. No files are sent to a service.
'use strict';
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),avr=require('./vendor/avr8js');
const here=__dirname,root=path.resolve(here,'../..'),read=f=>fs.readFileSync(path.join(root,f),'utf8');
const water=process.argv.includes('--water');
const image=water?'firmware/build/W01E.hex':'firmware/build/W01.hex';
const hex=read(image), digest=createHash('sha256').update(hex).digest('hex');
assert.equal(digest,JSON.parse(read(water?'testing/water/review.json':'electronics/review.json')).sha256[image]);
const program=new Uint16Array(16384);
let end=0,ended=false;
for(const line of hex.trim().split(/\r?\n/)){
 assert(!ended&&/^:[0-9A-F]+$/i.test(line));
 const r=Buffer.from(line.slice(1),'hex');
 assert.equal(r[0]+5,r.length); assert.equal(r.reduce((a,v)=>a+v,0)&255,0);
 if(r[3]===1){assert.equal(line,':00000001FF');ended=true;continue}
 assert.equal(r[3],0);assert.equal(r.readUInt16BE(1),end);
 for(const byte of r.subarray(4,-1)){program[end>>1]|=byte<<(end%2?8:0);end++}
}
assert(ended&&end>0&&end<=30720);
assert.equal(end,water?3888:3886);
const per=64;
const spikes=process.argv.includes('--spikes');
const events=process.argv.includes('--events');
const quick=process.argv.includes('--quick');
const hum=process.argv.includes('--hum');
assert([quick,hum,spikes,events,water].filter(Boolean).length<=1);
const spice=quick?null:JSON.parse(read('testing/analog/result.json'));
const dc=water||quick||hum||spikes||events?[]:spice.drive;
const input=dc.map(({id,adc_v,vref})=>({id,v:adc_v,ref:vref,source:'ngspice'}));
if(hum){
 // Steady-state sinusoidal component at the ADC. Phase at ADC is arbitrary.
 const center=spice.drive.find(t=>t.id==='module_5V').adc_v[1];
 for(const hz of [50,60])for(const phase of [0,60,120,180,240,300]){
   input.push({id:hz+'Hz_'+phase+'deg',ref:5,hz,phase,center,
     amplitude:spice.gain_v_per_v[hz]*.1,source:'common interference'});
 }
}
// Solve the piecewise RC response continuously, including inter-window gaps.
// The Python check verifies each retained sample using a separate ngspice deck.
const gain=22000/26700, normal=2.3*gain, tau=4700*gain*4.7e-3;
const timeline=[
  [0,normal,tau], [1200,0,tau], [1700,normal,tau],
  [1950,0,tau], [2200,normal,tau], [3200,0,103.4],
  [6500,normal,tau], [7200,.0066,103.4], [11000,normal,tau]
];
// B fixture: remote 0 V output via 4.7k with 100k to VB. Include the
// cold PPTC and 3 mA load as a Thevenin source. C4 is verified in SPICE.
const feed=100000+9.2, zb=4700*feed/(4700+feed);
const steadyB=(5-.003*9.2)*4700/(feed+4700)*22000/(26700+zb);
const tauB=(4700+zb)*22000/(26700+zb)*.0047;
const remote=[[0,steadyB,tauB],[3200,.0066,103.4],[6500,steadyB,tauB]];
function eventVoltage(channel,t) {
 const stages=channel===1?remote:timeline;
 let v=stages[0][1];
 for(let j=0;j<stages.length;j++){
  const [start,asymptote,tc]=stages[j];
  if(t<=start)break;
  const stop=Math.min(t,stages[j+1]?.[0]??t);
  v=asymptote+(v-asymptote)*Math.exp(-(stop-start)/tc);
 }
 return v;
}
const voltage=(item,time,phase=item.phase)=>item.center+item.amplitude*Math.sin(2*Math.PI*(time*item.hz/1000+phase/360));
function signal(item,c,j,t,phase) {
 if(events)return eventVoltage(c,t);
 if(item.pattern)return (item.pattern[c][j]+.5)*item.ref/1024;
 return item.hz?voltage(item,t,phase):item.v[c];
}
function codes(item,c,j,t,phase) {
 if(item.pattern)return item.pattern[c][j];
 const v=signal(item,c,j,t,phase);
 return Math.min(1023,Math.max(0,Math.floor(v/item.ref*1024)));
}
function predict(i,phase,override){
 const item=override||input[i];
 return readTimes[i].map((times,c)=>{
  assert.equal(times.length,16);
  const values=times.map((t,j)=>codes(item,c,j,t,phase));
  return Math.round(values.reduce((s,v)=>s+v,0)/16);
 });
}
if(water){
 // Replay synthetic ADC codes. Independent circuit timings are ideal offsets,
 // while sample scheduling, LEDs, framing and the transmitter run on the CPU.
 const {scenarios}=JSON.parse(read('testing/water/steps.json'));
 assert.equal(scenarios.length,7);
 for(const [i,a] of scenarios.entries()){
   const b=scenarios[(i+2)%scenarios.length];
   assert.equal(a.frames.length,26);
   for(let j=0;j<26;j++){
     input.push({id:a.id+'/'+b.id+'@'+j,ref:5,source:'E RC fixture',pattern:[a.frames[j],b.frames[j]]});
   }
 }
 for(const [a,b] of [[121,559],[120,560],[719,720],[560,120],[0,1023],[346,346]]){
   const pattern=[Array(16).fill(346),Array(16).fill(346)];
   pattern[0][0]=a;pattern[1][15]=b;
   input.push({id:'edge_'+a+'_'+b,ref:5,source:'one retained sample',pattern});
 }
}else if(events){
 for(let j=1;j<=120;j++)input.push({id:'timeline_'+j,ref:5,source:'piecewise RC'});
}else if(spikes) {
 for(const [id,events] of [
  ['one_low',[[0,0,0]]],['one_high',[[1,15,1023]]],
  ['opposite',[[0,8,5],[1,7,1018]]],['all_bits',[[0,0,0],[0,15,1023],[1,9,5],[1,10,1018]]],
  ['clear',[[0,3,6],[1,8,1017]]]]){
  const pattern=[Array(16).fill(512),Array(16).fill(512)];
  for(const [c,k,v] of events)pattern[c][k]=v;
  input.push({id,pattern,source:'isolated ADC excursions',ref:5});
 }
}else if(!hum)for(const [id,a,b] of [['near_low_high',5,1018],['just_inside',6,1017],['extremes',1023,0],['both_middle',512,512]]){
 input.push({id,v:[a,b].map(code=>(code+.5)*5/1024),source:'ADC fixture',ref:5});
}
const readTimes=input.map(()=>[[],[]]);
const frequency=16000000;
const cpu=new avr.CPU(program,2048);
new avr.AVRTimer(cpu,avr.timer0Config);
new avr.AVRTimer(cpu,avr.timer1Config);
new avr.AVRTimer(cpu,avr.timer2Config);
const port=new avr.AVRIOPort(cpu,avr.portDConfig);
const adc=new avr.AVRADC(cpu,avr.adcConfig);
const uart=new avr.AVRUSART(cpu,avr.usart0Config,frequency);
const ms=()=>cpu.cycles/16000;
const edges=[],samples=[],lines=[];
let text='',n=0,tailConversions=0;
port.addListener((now,prev)=>{
 for(const pin of [2,3,4])if((now^prev)&(1<<pin))edges.push({pin,level:(now>>pin)&1,ms:ms()});
});
const normalRead=adc.onADCRead;
adc.onADCRead=sel=>{
 const i=Math.floor(n/per),channel=(n>>1)&1,discard=n%2===0;
 assert.equal(sel.channel,channel);
 assert.equal(sel.type,avr.ADCMuxInputType.SingleEnded);
 assert.equal(adc.referenceVoltageType,avr.ADCReference.AVCC);
 assert.equal(adc.prescaler,128);
 // The next window starts before the last UART line and LED pulse finish.
 // Drive its first few conversions, but count only complete windows below.
 if(i===input.length){
   assert.equal(channel,(tailConversions>>1)&1);
   adc.channelValues[channel]=2;normalRead(sel);tailConversions++;n++;return;
 }
 const item=input[i];
 assert(item);
 adc.avcc=item.ref;
 // Deliberately poison the first conversion after each mux change.
 const volts=signal(item,channel,(n%per)>>2,ms());
 if(!discard)readTimes[i][channel].push(ms());
 adc.channelValues[channel]=discard?(volts<item.ref/2?item.ref:0):volts;
 if(n%per===0)samples.push({id:item.id,startMs:ms(),source:item.source});
 if(n%per===2)samples[i].startBMs=ms();
 normalRead(sel);n++;
};
uart.onByteTransmit=byte=>{
 text+=String.fromCharCode(byte);
 if(byte===10)lines.push({time:ms(),portD:cpu.data[avr.portDConfig.PORT]});
};
const until=Math.round(frequency*(input.length*.1+.122));
let steps=0;
while(cpu.cycles<until){avr.avrInstruction(cpu);cpu.tick();steps++}
assert.equal(n-tailConversions,input.length*per);assert(tailConversions>=12 && tailConversions<=16);
assert.equal(cpu.data[avr.portDConfig.DDR]&28,28);
assert.equal(cpu.data[avr.portDConfig.PORT]&24,16);
assert.equal(uart.bitsPerChar,8);assert.equal(uart.stopBits,1);assert.equal(uart.parityEnabled,false);
assert(uart.txEnable&&uart.rxEnable);
const ubrr=cpu.data[avr.usart0Config.UBRRL]+256*cpu.data[avr.usart0Config.UBRRH];
const doubleSpeed=!!(cpu.data[avr.usart0Config.UCSRA]&2);
const lineRate=frequency/((doubleSpeed?8:16)*(1+ubrr));
assert.equal(uart.baudRate,Math.floor(lineRate));assert.equal(ubrr,51);assert(doubleSpeed);
const rows=text.split('\r\n');
assert.equal(rows.pop(),'');assert.equal(rows.shift(),'seq,ms,a0,a1,flags,min0,max0,min1,max1,crc16');
assert.equal(rows.length,input.length);
const blue=edges.filter(e=>e.pin===3),green=edges.filter(e=>e.pin===4);
assert.equal(blue.length,2*input.length);
assert(green.length===1&&green[0].level===1&&green[0].ms<samples[0].startMs);
let before=0;
rows.forEach((line,i)=>{
 const fields=line.split(',');assert.equal(fields.length,10);
 const check=fields.pop();
 let crc=65535;
 for(const byte of Buffer.from(fields.join(',')))for(let bit=7;bit>=0;bit--){
   const feedback=((crc>>15)^(byte>>bit))&1;
   crc=((crc<<1)^(feedback?0x1021:0))&65535;
 }
 assert.equal(check,crc.toString(16).padStart(4,'0').toUpperCase());
 const [seq,t,a,b,flags,min0,max0,min1,max1]=fields.map(Number);
 const extrema=readTimes[i].flatMap((ts,c)=>{
   const values=ts.map((at,j)=>codes(input[i],c,j,at));
   return [Math.min(...values),Math.max(...values)];
 });
 assert.deepEqual([min0,max0,min1,max1],extrema);
 const jitterUs=Math.max(...readTimes[i].flatMap(ts=>ts.slice(1).map((at,j)=>Math.abs((at-ts[j])*1000-6250))));
 assert(jitterUs<(i===0?125:50),jitterUs);
 const expected=predict(i);
 assert.equal(seq,i);assert.deepEqual([a,b],expected);
 assert(t-before===100);before=t;
 if(water){
   assert.equal(flags,16+(min0<=120?1:0)+(max0>=560?2:0)+(min1<=120?4:0)+(max1>=560?8:0));
 }else assert.equal(flags, (min0<6?1:0)+(max0>1017?2:0)+(min1<6?4:0)+(max1>1017?8:0));
 assert.equal(lines[i+1].portD&28,(flags&15)?28:24);
 const flash=blue[2*i+1].ms-blue[2*i].ms;
 assert(blue[2*i].level===1&&blue[2*i+1].level===0&&flash>18&&flash<22);
 const item=samples[i],delay=blue[2*i].ms-item.startMs;
 assert(delay>94&&delay<95&&item.startBMs>item.startMs);
 const means=readTimes[i].map(ch=>ch.reduce((x,y)=>x+y,0)/ch.length);
 Object.assign(item,{ms:t,seq,a,b,flags,min0,max0,min1,max1,jitterUs,centerSkewMs:Math.abs(means[1]-means[0]),blueMs:flash,scanMs:delay,skewMs:item.startBMs-item.startMs});
});
const model=read('dashboard/index.html').match(/<script id="data-model">([\s\S]*?)<\/script>/)[1];
const parsed=vm.runInNewContext(model+';(()=>{const x=fromCSV(text);return {csv:toCSV(x),lost:x.lost,delays:x.delays,count:x.samples.length,wires:x.wires,changes:x.samples.filter(r=>r.wireStart||r.wireClear).map(r=>[r.seq,r.wireMask,r.wireStart,r.wireClear])}})()',{text});
assert.equal(parsed.csv,text);assert.equal(parsed.lost,0);assert.equal(parsed.delays,0);assert.equal(parsed.count,samples.length);
const result={schedule:'Rev D 16 pairs @ 6250 us, two conversions per channel',mode:'AVR8js 0.21.2 / simulated ATmega328P / no physical hardware',sha256:digest,bytes:end,
 cpuHz:frequency,cycles:cpu.cycles,executedInstructions:steps,tailConversions,adcConversions:n-tailConversions,poisonedDiscardReads:(n-tailConversions)/2,
 serial:{requested:38400,ubrr,doubleSpeed,modelBaud:lineRate,differencePercent:(lineRate/38400-1)*100,framing:'8N1',dashboardRoundTrip:true},
 samples,edges};
if(hum){
 result.readTimes=readTimes;
 result.sweep=[50,60].map(hz=>{
   // Counterfactual phase variations at observed conversion times, no second CPU run.
   let maxDelta=0,observed=0;
   const phases=Array(360).fill(0);
   input.forEach((item,i)=>{
     if(item.hz!==hz)return;
     observed=Math.max(observed,Math.abs(samples[i].a-samples[i].b));
     for(let deg=0;deg<360;deg++){
       const [a,b]=predict(i,deg);
       phases[deg]=Math.max(phases[deg],Math.abs(a-b));
     }
   });
   maxDelta=Math.max(...phases);
   return {hz,peakInputV:.1,offsetInputV:1,observed,maxDelta,phases};
 });
 console.log('Same-source interference',result.sweep.map(({hz,observed,maxDelta})=>({hz,observed,maxDelta})));
}
if(water){
 result.schedule='E adapter, 16 pairs @ 6250 us, two conversions per channel';
 result.transitions=parsed.changes;
 assert.deepEqual(Array.from(parsed.wires,w=>w.count),[7,7]);
 assert(parsed.wires.every(w=>!w.active));
 assert.deepEqual(samples.slice(-6).map(t=>t.flags),[16,25,26,22,25,16]);
}
const reportName=water?'../water/emulation.json':events?'events.json':hum?'hum.json':spikes?'spikes.json':'result.json';
const csvName=water?'../water/simulated_water.csv':events?'simulated_events.csv':hum?'simulated_hum.csv':spikes?'simulated_spikes.csv':'simulated_uart.csv';
if(events) {
 result.readTimes=readTimes;
 result.volts=readTimes.map(pair=>pair.map((ts,c)=>ts.map(t=>eventVoltage(c,t))));
 result.transitions=parsed.changes;
 console.log("wire state",parsed.wires,parsed.changes);
 assert(samples[0].b>25 && samples[119].b===samples[0].b);
 assert(samples.some(s=>s.flags===5) && samples.some(s=>s.flags===1) && samples[119].flags===0);
 assert(parsed.wires[0].count===3 && parsed.wires[1].count===1 && parsed.wires.every(w=>!w.active));
}
if(spikes)assert.deepEqual(samples.map(t=>t.flags),[1,8,9,15,0]);
if(hum) {
 const fc=JSON.parse(read('electronics/analog.json')).source_cases[0].pole_Hz;
 result.nearby=[];
 for(const retained of [1,.5])for(const hz of [49,50,51,59,60,61]){
   const center=input[0].center,amp=.1*center/Math.hypot(1,hz*retained/fc);
   let peakDifference=0,peakError=0;
   for(let i=0;i<input.length;i++)for(let phase=0;phase<360;phase++){
    const [a,b]=predict(i,phase,{hz,ref:5,center,amplitude:amp});
    const ideal=Math.floor(center*1024/5);
    peakDifference=Math.max(peakDifference,Math.abs(a-b));
    peakError=Math.max(peakError,Math.abs(a-ideal),Math.abs(b-ideal));
   }
   assert(peakError<=2 && peakDifference<=2);
   result.nearby.push({retained,hz,peakDifference,peakError});
 }
 console.log('Replay offset frequencies',result.nearby);
}
console.log('PASS HEX',digest.slice(0,12),'instructions',steps,'ADC',n-tailConversions,'UART',lineRate,water?'E groups '+input.length:'\n'+text);
if(!quick&&!process.argv.includes('--report')){
 const previous=JSON.parse(fs.readFileSync(path.join(here,reportName),'utf8'));
 assert.equal(previous.sha256,result.sha256);
 assert.equal(previous.executedInstructions,steps);
 assert.equal(fs.readFileSync(path.join(here,csvName),'utf8'),text);
 assert.deepEqual(JSON.parse(JSON.stringify(result,(k,v)=>typeof v==='number'?Number(v.toFixed(6)):v)),previous);
}
if(!quick&&process.argv.includes('--report')){
 fs.writeFileSync(path.join(here,reportName),JSON.stringify(result,(k,v)=>typeof v==='number'?Number(v.toFixed(6)):v,2)+'\n');
 fs.writeFileSync(path.join(here,csvName),text);
}
