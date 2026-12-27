// Offline smoke test for this repository's self-contained canvas viewer. Node only.
'use strict';
const fs=require('node:fs');
const assert=require('node:assert');
const vm=require('node:vm');
const path=require('node:path');
const html=fs.readFileSync(path.join(__dirname,'viewer.html'),'utf8');
assert(!/(https?:\/\/|\bfetch\s*\(|\bWebSocket\s*\(|localStorage|sessionStorage)/i.test(html));
const code=html.split('<script>')[1].split('</script>')[0];
const elem={};
let pixels;
const ctx={createImageData:(w,h)=>({data:new Uint8ClampedArray(4*w*h)}),putImageData:im=>{pixels=im.data}};
const document={
  getElementById:id=>elem[id]||(elem[id]={value:76,checked:true,replaceChildren(){}}),
  querySelector:()=>({getContext:()=>ctx,clientWidth:820,clientHeight:600}),
  createElement:()=>({}),querySelectorAll:()=>[]
};
const api={document,requestAnimationFrame:()=>1,devicePixelRatio:1,window:{addEventListener(){}}};
vm.createContext(api);
vm.runInContext(code,api);
for(let k=0;k<4;k++){
  for(let gap of [0,76]){
    elem.gap.value=gap;
    vm.runInContext('choose('+k+');render()',api);
    assert(pixels.filter((q,i)=>i%4===3&&q).length>10000,'empty mesh '+k);
  }
  console.log('PASS',elem.name.textContent);
}
elem.raised.checked=false;
vm.runInContext('choose(0);render()',api);
const low=pixels.slice();
elem.raised.checked=true;
vm.runInContext('render()',api);
assert(low.some((v,i)=>v!==pixels[i]),'LED option did not affect rendering');
vm.runInContext('$("cable").onclick();render()',api);
assert.strictEqual(elem.gap.value,0);
assert(vm.runInContext('geometry.some(row=>row[1]===6)',api));
// Verify the embedded preview itself, not the input constants in the generator.
const wires=vm.runInContext('geometry.filter(row=>row[1]===6)',api);
for(const [lead,color] of [0x273c50,0xd45d47,0xecb345].entries()){
 const points=wires.find(row=>row[2]===color)[3];
 const axes=new Map();
 for(let j=0;j<points.length;j+=3){
  const [x,y,z]=points.slice(j,j+3);
  const centre=(y<30?12:37)+lead*5.08;
  assert(Math.abs(y-centre)<=1.0001 && z>=13.6);
  const key=x+'-'+centre;
  if(!axes.has(key))axes.set(key,[]);
  axes.get(key).push(y-centre);
 }
 assert.strictEqual(axes.size,22);
 for(const group of axes.values()){
  assert(Math.abs(Math.max(...group)-1)<.0001 && Math.abs(Math.min(...group)+1)<.0001);
 }
}
const pads=vm.runInContext('geometry.find(row=>row[2]===0x147469)[3]',api);
for(const y of [12,17.08,22.16,37,42.08,47.16]){
 let rim=0;
 for(let i=0;i<pads.length;i+=3)
  if(Math.abs(Math.hypot(pads[i]-82,pads[i+1]-y)-.75)<.0002)rim++;
 assert.strictEqual(rim,48,'Rev D terminal hole missing from viewer');
}
console.log('PASS low and raised LEDs, six Rev D plated apertures and six 5.08-pitch parallel wire paths');
const fit=fs.readFileSync(path.join(__dirname,'fit.html'),'utf8');
assert(!/(https?:\/\/|\bfetch\s*\(|\bWebSocket\s*\(|localStorage|sessionStorage)/i.test(fit));
const fitEls={};
const context={document:{createElement:()=>({}),getElementById:id=>fitEls[id]||(fitEls[id]={value:'',append(){}})}};
vm.createContext(context);
vm.runInContext(fit.split('<script>')[1].split('</script>')[0],context);
const run=s=>vm.runInContext(s,context);
run('fill(true)');
assert(!fitEls.demo.hidden);
assert(fitEls.r1.innerHTML.includes('-0.020 mm'));
assert(fitEls.r5.innerHTML.includes('2.500 mm'));
run('const val=Object.fromEntries(fields.map(([k,,v])=>[k,v]))');
assert(Math.abs(run('calc(0,val)[1][1]')-((1-Math.hypot(.64,.64))/2-.03))<1e-10);
assert(Math.abs(run('calc(3,val)[0][1]')-1.21)<1e-10);
assert(run("calc(4,{...val,leg:8})[1][1]")<0);
// A circle of radius 4.5 would incorrectly pass the second offset. Use
// the nearest flat on the STL's 48-sided aperture for both outputs.
assert(run("calc(4,{...val,shift:1.99})[3][1]")>0);
assert(Math.abs(run("calc(4,{...val,shift:1.995})[3][1]")+.00464)<1e-10);
assert(Math.abs(run("calc(4,{...val,shift:0})[4][1]")-31.25)<.005);
assert.strictEqual(run("calc(4,{...val,shift:4.495})[4][1]"),0);
assert.strictEqual(run("calc(4,{...val,height:31})[4][1]"),null);
assert(run("calc(2,{...val,plugw:30})[3][1]")<0);
assert(run("calc(2,{...val,plugz:24})[4][1]")<0);
assert(run("calc(5,{...val,bTop:85})[2][1]")<0);
assert(Math.abs(run("calc(6,val)[1][1]")-.62)<1e-10);
assert(run("calc(6,{...val,fshift:.9})[1][1]")<0);
assert(run("calc(7,{...val,pin:4})[2][1]")<0);
assert(Math.abs(run("calc(8,val)[1][1]")-.07845826)<1e-7);
assert(Math.abs(run("calc(8,val)[2][1]")-.1161438)<1e-7);
assert(Math.abs(run("calc(8,{...val,bore:1.28})[1][1]")+.00654174)<1e-7);
assert(run("calc(8,{...val,tilt:2.5})[1][1]")>.052);
assert(run("calc(8,{...val,tilt:5})[1][1]")<0);
assert(run("calc(8,{...val,tilt:11})[0][2]")===true);
// Independent 3D corner sweeps in testing/mech/assembly.py. With 4° of
// tilt at 65° and yaw -0.15°, a rigid outer pin intersects by 0.00689.
for(const [tilt,expected] of [[0,.11614377],[1.5,.07240404],[2.5,.04116629],
                              [3.7,.00145102],[4,-.00886251]]){
  const row=run('calc(8,{...val,tilt:'+tilt+'})');
  assert(Math.abs(row[3][1]-expected)<1e-7);
  assert(row[3][1]<=row[1][1]+1e-12);
  assert.strictEqual(row[3][1],run('calc(8,{...val,wx:1.02,wy:.52,tilt:'+tilt+'})[3][1]'));
}
assert(run('calc(8,{...val,tilt:4})[1][1]')>0);
assert(run('calc(8,{...val,tilt:4})[3][1]')<-.00688967);
run('$("tilt").value=4;$("shift").value=1.995;refresh()');
assert(fitEls.r8.innerHTML.includes('class="problem">-0.009 mm'));
assert(fitEls.r4.innerHTML.includes('class="problem">-0.005 mm'));
run('fill(true)');
assert(Math.abs(run("calc(9,val)[2][1]")-2.42)<1e-7);
assert(run("calc(3,{...val,wirez:2.5})[4][1]")<0);
assert(run("calc(8,{...val,drift:.12})[1][1]")<0);
assert(run("calc(9,{...val,sw:2.4})[0][1]")<0);
assert(run("calc(9,val)[1][1]")>1);
for(let k=0;k<10;k++){
  assert(run('calc('+k+',{})[0][2]')===true);
  assert(run('calc('+k+',{...val,[cards['+k+'][3][0][0]]:-1})[0][2]')===true);
}
run('fill(false)');
assert(fitEls.demo.hidden);
assert(fitEls.r0.innerHTML.includes('还需填写'));
console.log('PASS ten fit calculations, invalid dimensions, simulated interferences, reset');
