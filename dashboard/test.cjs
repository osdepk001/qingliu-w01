// Node 内置模块运行观察页实际的数据逻辑，不需要浏览器或设备。
"use strict";
const assert=require("node:assert/strict");
const {readFileSync}=require("node:fs");
const {join}=require("node:path");
const {runInNewContext}=require("node:vm");
const html=readFileSync(join(__dirname,"index.html"),"utf8");
const model=html.match(/<script id="data-model">([\s\S]+?)<\/script>/)[1];
const tests=String.raw`
assert.equal(crc16("123456789"),"29B1");
assert.equal(crc16(""),"FFFF");
const fixed=(seq,ms,a,b)=>frame([seq,ms,a,b,flagsFor(a,a,b,b),a,a,b,b]);
const csv=(...lines)=>[HEADER,...lines,""].join("\r\n");
const expectedLine="0,100,340,701,0,340,341,700,701,1C57";
assert.equal(parseRow(expectedLine).max0,341);
assert.equal(parseRow("0,100,480,544,9,0,512,512,1023,6A52").flags,9);
assert.equal(parseRow("0,100,512,512,15,0,1023,0,1023,748D").flags,15);
const all=[0,5,6,1017,1018,1023];
for(const a of all)for(const b of all){
  for(let f=0;f<=15;f++){
    const expected=(a<6?1:a>1017?2:0)+(b<6?4:b>1017?8:0);
    const row=frame([123,53100,a,b,f,a,a,b,b]);
    if(f===expected)assert.equal(parseRow(row).flags,f);
    else assert.throws(()=>parseRow(row),{code:"FLAGS"});
  }
}
for(const lo0 of all)for(const hi0 of all)for(const lo1 of all)for(const hi1 of all){
  if(lo0>hi0||lo1>hi1)continue;
  const a=Math.round((lo0+hi0)/2),b=Math.round((lo1+hi1)/2);
  const flags=Number(lo0<6)+2*Number(hi0>1017)+4*Number(lo1<6)+8*Number(hi1>1017);
  assert.equal(parseRow(frame([0,100,a,b,flags,lo0,hi0,lo1,hi1])).flags,flags);
}
// 全部双端点组合。至少出现一个下限和一个上限，极值只出现一次也是有效组。
for(let low=0;low<=1023;low++)for(let high=low;high<=1023;high++){
  const smallest=Math.round((15*low+high)/16), largest=Math.round((low+15*high)/16);
  assert(feasible(smallest,low,high)&&feasible(largest,low,high));
  assert(!feasible(smallest-1,low,high)&&!feasible(largest+1,low,high));
}
const original=frame([1,200,404,404,0,401,410,402,407]);
const corrupt=original.replace("404","405");
assert.equal([...original].filter((c,i)=>corrupt[i]!==c).length,1);
assert.throws(()=>parseRow(corrupt),{code:"CRC"});
assert.throws(()=>fromCSV(csv(corrupt)),{code:"CRC"});
for(const [i,ch] of [...original].entries()){
  if(ch===",")continue;
  const wrong=original.slice(0,i)+(ch==="9"?"8":"9")+original.slice(i+1);
  assert.throws(()=>parseRow(wrong));
}
for(const item of [
 frame([1,200,404,404,0,404,1023,402,407]),
 frame([1,200,404,404,0,404,403,402,407]),
 frame([1,200,404,404,0,403,403,402,407])
])assert.throws(()=>parseRow(item),{code:"STATS"});
const demo=demoData();
assert.equal(demo.samples.length,6001);
assert.equal(demo.samples.at(-1).t,600000);
assert.equal(demo.alerts.length,0);
assert.equal(toCSV(fromCSV(toCSV(demo))),toCSV(demo));
assert.equal(clock(3599999),"59:59");
assert.equal(clock(3600000),"01:00:00");
assert.equal(clock(86400000),"24:00:00");
assert.equal(firstAtOrAfter(demo.samples,542001),5421);
const wrap=fromCSV("\ufeff"+csv(fixed(4294967295,4294967200,5,1023),fixed(0,4,400,99),fixed(2,204,99,99),fixed(3,880,1,2)));
assert.deepEqual(wrap.samples.map(r=>r.t),[0,100,300,976]);
assert.equal(wrap.lost,1);assert.equal(wrap.delays,1);
assert.deepEqual(wrap.samples.map(r=>r.gap),[false,false,true,true]);
assert.equal(wrap.alerts.length,2);
assert.deepEqual(wrap.samples.map(r=>r.segment),[0,0,1,2]);
const mid=fromCSV(fixed(199,400000,8,8)+"\r\n"+fixed(200,480000,8,8)+"\r\n");
assert.equal(mid.lost,0);assert.equal(mid.delays,1);assert.equal(mid.samples[0].t,0);
for(const malformed of [
 HEADER,"","0,0,0,0,0","0,0,1,1,105","-1,1,1,1,5","1,1000,1,1",
 "0,1,1024,8,2","1,4294967296,2,2,5","4294967296,1,4,4,5","1,1,1,1,=5",
 fixed(0,1,1024,8),fixed(1,4294967296,2,2),fixed(4294967296,1,4,4),fixed("01",1000,10,10),
 fixed(-1,1,1,1),fixed(1,"+1",1,1),fixed(1,1,1.2,1),fixed(1,1,"=5",5),
 expectedLine.toLowerCase(),expectedLine+" ", " "+expectedLine,expectedLine+"\r", expectedLine+"\n",expectedLine+"\0",
 expectedLine.slice(0,-1),expectedLine.slice(0,-4)+"0X01",expectedLine.slice(0,-4)+"ＧＥ６２"
])assert.throws(()=>fromCSV(csv(malformed)));
for(const malformed of [
 expectedLine,expectedLine+"\n",expectedLine+"\r",expectedLine+"\r\n\r\n","",csv(),
 "seq,ms,a0,a1,flags\r\n0,100,404,404,0\r\n",
 csv(fixed(0,100,400,400),fixed(0,2000,400,400)),
 csv(fixed(0,2000,400,400),fixed(1,1000,400,400)),
 csv(fixed(5,1000,400,400),fixed(1,200,400,400)),
 csv(fixed(3,100,400,400),fixed(4,199,400,400)),
 csv(fixed(3,100,400,400),fixed(5,299,400,400)),
 csv(fixed(3000000000,4294967295,1,1),fixed(0,100,1,1)),
 csv(fixed(1,1000,400,400),HEADER)
])assert.throws(()=>fromCSV(malformed));
assert.equal(demo.samples[1].t,100);assert.equal(demo.delays,0);
assert.equal(clock(100,3),"00:00.100");assert.equal(clock(3600123,1),"01:00:00.1");
const check=blank();
function observe(i,ms,a,b){addRow(check,parseRow(fixed(i,ms,a,b)));return check.samples.at(-1)}
observe(0,100,5,6);observe(1,200,5,5);
assert.equal(observe(2,380,5,5).wireStart,1);
assert.equal(observe(3,480,6,5).wireMask,3);
assert.equal(observe(4,580,6,34).wireMask,3);
assert.equal(observe(5,680,6,34).wireClear,1);
assert.equal(observe(6,780,5,34).wireClear,2);
observe(7,880,5,34);
assert.equal(observe(8,1061,5,34).wireMask,0);
observe(9,1161,5,34);assert.equal(observe(11,1361,5,34).wireMask,0);
observe(12,1461,5,34);breakContinuity(check);
assert.equal(observe(13,1561,5,34).wireMask,0);
assert.equal(check.samples.at(-1).gap,true);
observe(14,1661,5,34);assert.equal(observe(15,1761,5,34).wireStart,1);
assert.deepEqual(check.wires.map(x=>x.count),[2,1]);
assert.throws(()=>observe(15,1761,5,34));assert.equal(check.wires[0].active,false);
const spikeOnly=fromCSV(csv(...[0,1,2].map(i=>frame([i,i*100,5,6,1,4,6,6,6]))));
assert.equal(spikeOnly.alerts.length,3);assert.equal(spikeOnly.wires[0].count,0);
const full=blank();
for(let i=0;i<LIMIT;i++)addRow(full,parseRow(fixed(i,i*100,i===2001?1023:i===2020?0:100,90)));
assert.throws(()=>addRow(full,parseRow(fixed(LIMIT,LIMIT*100,90,50))));
const pts=reducedIndices(full.samples,0,"a0",t=>t/10000);
assert.ok(pts.length<=4*Math.ceil(LIMIT/100));
assert.ok(pts.includes(2001)&&pts.includes(2020));
assert.deepEqual(reducedIndices(wrap.samples,0,"a0",()=>0),[0,1,2,3]);
for(const r of full.samples){r.gap=true;r.segment=r.seq}
assert.deepEqual(reducedIndices(full.samples,0,"a0",t=>t/10000),pts);
if(gaps!==null){
  const g=fromCSV(gaps);
  assert.deepEqual(g.samples.map(r=>r.seq),[4294967293,4294967294,1,2]);
  assert.deepEqual(g.samples.map(r=>r.t),[0,100,400,645]);
  assert.deepEqual(g.samples.map(r=>r.segment),[0,0,1,2]);
  assert.equal(g.lost,2);assert.equal(g.delays,1);assert.equal(g.alerts.length,0);
  assert.equal(toCSV(g),gaps);
}
if(input!==null){
  const d=fromCSV(input);
  assert.equal(d.samples.length,7);assert.equal(d.alerts.length,4);
  assert.equal(d.delays,1);assert.equal(d.lost,0);
  assert.equal(toCSV(d),input);
  assert.equal(input.split("\r\n")[1],expectedLine);
}
`;
const input=process.argv.includes("--firmware")?readFileSync(0,"utf8"):null;
const gaps=process.argv.includes("--gaps")?readFileSync(0,"utf8"):null;
runInNewContext(model+tests,{assert,input,gaps});
console.log("W01 Rev D 观察台 CRC、统计、时序及长序列通过"+(input!==null?"，含固件模拟输出往返校验":gaps!==null?"，含固件拥塞、回卷和间隔校验":""));
