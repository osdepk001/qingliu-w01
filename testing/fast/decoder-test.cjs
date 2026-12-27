// Standalone classic-script/Node decoder vs the independent Python receiver.
// No HEX, browser, network, disk writes or connected devices required.
"use strict";
const assert = require("node:assert/strict");
const {execFileSync} = require("node:child_process");
const {readFileSync} = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const reader = require("./decoder.js");
const source = readFileSync(path.join(__dirname,"decoder.js"),"utf8");
const csv = readFileSync(path.join(__dirname,"avr/simulated_f.csv"),"utf8");
const scope = {window:{}};
vm.runInNewContext(source,scope);
const browser = scope.window.W01F;
const head = reader.HEADER;
const demo = reader.parse(csv);
assert.equal(head,csv.split("\r\n")[0]);
assert.deepEqual(demo.stats,{segments:1,accepted:41,errors:0,gaps:0,warnings:11});
assert.deepEqual(JSON.parse(JSON.stringify(browser.parse(csv))),demo);

function python(code, data) {
  return JSON.parse(execFileSync("python3",["-B","-c",code],{
    cwd:__dirname, encoding:"utf8", input:JSON.stringify(data), maxBuffer:16*1024*1024
  }));
}

// Independent bit-at-a-time writer to construct CRC-valid counterexamples.
function crc(body) {
  let reg=0xffff;
  for (const x of Buffer.from(body)) {
    reg ^= x << 8;
    for (let i=0; i<8; ++i)
      reg = ((reg << 1) ^ ((reg & 32768) ? 0x1021 : 0)) & 65535;
  }
  return reg.toString(16).toUpperCase().padStart(4,"0");
}
assert.equal(crc("123456789"),"29B1");
function seal(body) {return body+","+crc(body);}
const A=[286,222,286,64,64], B=[458,394,458,64,64];
function status([h,l,p,dn,dx]) {
  return (p>579 ? 1 : 0) | ((dn<26 || dx>119) ? 2 : 0);
}
function frame(seq,a=A,b=B,extra=0) {
  return seal(["F1",seq,(seq*40)>>>0,...a,...b,status(a)+4*status(b)+extra].join(","));
}
function replace(line,index,token) {
  const values=line.split(",").slice(0,-1);
  values[index]=token;
  return seal(values.join(","));
}
const first = frame(0);
assert.equal(first,csv.split("\r\n")[1]);
const cases = [], oracle = [];
function add(line,expected) {
  cases.push(line);
  oracle.push(expected);
}
for(const row of csv.trim().split("\r\n").slice(1)) {
  add(row,true);
  for(let i=0;i<row.length;++i) {
    for(let bit=0;bit<7;++bit)
      add(row.slice(0,i)+String.fromCharCode(row.charCodeAt(i)^(1<<bit))+row.slice(i+1),false);
    add(row.slice(0,i)+row.slice(i+1),false);
    add(row.slice(0,i),false);
  }
}
for(const [idx,token] of [[0,"E"],[0,"F2"],[1,"000"],[1,"4294967296"],[1,"-0"],
  [2,"40"],[2,"+0"],[3,"２８６"],[3,"0286"],[4,"222 "],[5,"1024"],[5,"278"],
  [6,"-1024"],[7,"63"],[9,"-1"],[11,"65"],[13,"256"],[13,"-1"],[13,"2"]])
  add(replace(first,idx,token),false);
for(const x of [first.toLowerCase(),first+"\n",first+"\r",first+",",first.slice(0,-4)+"1234",
    "","F1",head,frame(0,[0,0,579,0,0]),frame(1,A,[287,222,286,64,64])]) add(x,false);
for(const input of [null,undefined,[],0,{},false]) assert.throws(()=>reader.decode(input));

const levels=[[579,460,579,119,119],[580,554,580,26,26],
              [286,261,286,25,25],[1023,0,1023,1023,1023]];
for(let m=0;m<256;++m) {
  const x=frame(0xffffffff,levels[m&3],levels[(m>>2)&3],m&240);
  add(x,true);
  assert.equal(reader.decode(x).flags,m);
}
for(const seq of [0,1,107374182,107374183,0x7fffffff,0x80000000,0xfffffffe,0xffffffff]) {
  const edge=[0,1023,1023,-1023,-1023];
  add(frame(seq,edge,edge,240),true);
}
for(const x of [0,1,25,26,119,120,579,580,1023]) {
  for(let y=0;y<=1023;++y) {
    const pair=[x,y,Math.max(x,y),x-y,x-y];
    const mirror=[y,x,pair[2],y-x,y-x];
    add(frame(y,pair,mirror),true);
  }
}

// Probe the narrow boundary where means almost agree with the extrema.
// In both directions these are CRC-valid tuples, some impossible.
let seed=0xf10a;
function draw(n) {
  seed=(Math.imul(1664525,seed)+1013904223)>>>0;
  return Math.floor((seed/4294967296)*n);
}
for(let i=0;i<3500;++i) {
  const cap=1+draw(1023);
  let sh=0,sl=0,p=0,dn=1023,dx=-1023;
  const range=1+draw(cap);
  for(let j=0;j<40;++j) {
    const h=draw(cap+1),l=Math.max(0,Math.min(cap,h+draw(range*2+1)-range));
    sh+=h;
    sl+=l;
    p=Math.max(p,h,l);
    dn=Math.min(dn,h-l);
    dx=Math.max(dx,h-l);
  }
  const tuple=[Math.round(sh/40),Math.round(sl/40),p,dn,dx];
  add(frame(i,tuple,tuple),true);
  for(let j=0;j<5;++j) {
    const t=tuple.slice();
    t[j]+=draw(2) ? 1+draw(20) : -1-draw(20);
    add(frame(i,t,tuple));
  }
}
const verdicts=python(`
import json,sys
from receive import decode
def verdict(s):
    try: decode(s)
    except ValueError: return False
    return True
print(json.dumps([verdict(s) for s in json.load(sys.stdin)]))
`,cases);
assert.equal(verdicts.length,cases.length);
let good=0;
for(let i=0;i<cases.length;i++) {
  let ok=true;
  try {reader.decode(cases[i]);}
  catch (e) {assert(e instanceof Error); ok=false;}
  assert.equal(ok,verdicts[i],"Python mismatch at "+i+" "+JSON.stringify(cases[i]));
  if (oracle[i]!==undefined) assert.equal(ok,oracle[i],"fixture "+i);
  if(ok) ++good;
}
assert(good>13000 && cases.length-good>20000);

const streams=[
  csv,csv.replaceAll("\r\n","\n"),csv.trimEnd(),
  [head,first,frame(3,A,B,144),frame(3),frame(4),frame(1),frame(5,A,B,208)].join("\n"),
  [head,frame(0xffffffff),first,frame(1),head,first,frame(1),head].join("\r\n"),
  [head,first,frame(0x80000000),frame(0x7fffffff),frame(0x80000000)].join("\n"),
  [head,frame(107374182),frame(107374183),frame(107374185)].join("\n"),
  [head,head,first,"invalid",frame(1),first,head,frame(9),head,head].join("\n"),
  [head,first,"ff\u0000","F1,1","X".repeat(32*1024),"坏数据","\r",frame(2,A,B,240)].join("\n"),
  [head,first,"",frame(1,A,B,48),frame(2,A,B,192),"wrong header",frame(3)].join("\r\n"),
  [first,first,head,first,frame(1),"\ufeff"+head,"早退",frame(2),""].join("\n"),
  head+"\n"+first+"\n"+"?\n".repeat(2000)+frame(1),
  csv+"\n"+frame(41)+"\r",
  "",head,first,head+"\n"+first.slice(0,-1),head+"\n"+first+"\r","只含损坏数据"
];
const refs=python(`
import io,json,sys
from receive import receive
def replay(text):
    out,err=io.StringIO(),io.StringIO()
    stats=receive(io.BytesIO(text.encode()),out,err)
    errors=[x.replace("拒收并中断连续性 · ","") for x in err.getvalue().splitlines()
            if "拒收并中断连续性" in x][:20]
    return dict(stats=stats,rows=list(map(json.loads,out.getvalue().splitlines())),errors=errors)
print(json.dumps([replay(s) for s in json.load(sys.stdin)]))
`,streams);
for(let i=0; i<streams.length; ++i) {
  if (!refs[i].stats.accepted) {
    assert.throws(()=>reader.parse(streams[i]),/没有有效的 F1 数据/);
    continue;
  }
  const res=reader.parse(streams[i]);
  assert.deepEqual(res,refs[i],"stream "+i);
  assert(res.errors.length<=20);
}
const lines=[head];
for(let i=0;i<99999;++i) lines.push(frame(i));
const big=lines.join("\n")+"\n";
const full=reader.parse(big);
assert.equal(full.rows.length,99999);
assert.equal(full.rows.at(-1).line,100000);
assert.equal(full.stats.errors+full.stats.gaps+full.stats.warnings,0);
assert.throws(()=>reader.parse(big+"x"),/100000/);
assert.throws(()=>reader.parse(big+"\n"),/100000/);
const mini=head+"\n"+first+"\n";
const limit=8*1024*1024;
const exact=mini+"x".repeat(limit-mini.length-7)+"超🌊";
assert.equal(Buffer.byteLength(exact),limit);
assert.equal(reader.parse(exact).stats.errors,1);
assert.throws(()=>reader.parse(exact+"X"),/8 MiB/);
assert.throws(()=>reader.parse("X".repeat(limit+1)),/8 MiB/);
console.log("PASS F1 browser/Node vs Python,",cases.length,"rows,",good,
            "accepted,",streams.length,"streams, 100000 lines, 8 MiB, wrap, loss and rejection limits");
