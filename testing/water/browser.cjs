'use strict';
// File-only browser checks. No permission to access a physical serial device.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const path=require('node:path'),fs=require('node:fs'),{pathToFileURL}=require('node:url');
const file=n=>pathToFileURL(path.resolve(__dirname,n)).href;
const cases=require('./steps.json').scenarios;
const uart=fs.readFileSync(path.resolve(__dirname,'simulated_water.csv'),'ascii').split('\r\n');
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking','--disable-sync','--disable-component-update']});
 try{
  const ctx=await browser.newContext({offline:true,serviceWorkers:'block'});
  const p=await ctx.newPage(),errors=[];
  p.setDefaultTimeout(10000);
  p.on('request',r=>{if(!r.url().startsWith('file:'))errors.push(r.url())});
  p.on('pageerror',e=>errors.push(e.message));
  p.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
  const fits=()=>p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth);
  await p.goto(file('index.html'));
  for(const w of [320,375,540,768,1024,1400]){
   await p.setViewportSize({width:w,height:920});
   for(const [i,s] of cases.entries()){
    await p.locator('#choices button').nth(i).click();
    assert(await fits(),s.id+' '+w);
    assert.equal(await p.locator('#plot circle').count(),27);
    assert.equal(await p.innerText('#bounds'),require('./vectors.json').cases.find(x=>x.id===s.id).counts.join('–'));
    assert.equal(await p.innerText('#state'),'持续越界');
   }
   await p.locator('#cursor').press('End');
   assert.equal(await p.innerText('#state'),'本组未越界');
   await p.locator('#cursor').press('Home');
   for(let n=0;n<10;n++)await p.locator('#cursor').press('ArrowRight');
  }
  assert(await p.evaluate(()=>[...document.images].length===2&&[...document.images].every(x=>x.naturalWidth>0)));
  if(process.env.W01_PREVIEW)await p.screenshot({path:path.join(process.env.W01_PREVIEW,'water.png'),fullPage:true});
  await p.goto(file('../../dashboard/index.html'));
  const load=async rows=>{
   await p.locator('#file').setInputFiles({name:'simulated_water.csv',mimeType:'text/csv',
                                      buffer:Buffer.from([uart[0],...rows,''].join('\r\n'))});
   await p.waitForFunction(n=>document.getElementById('total').textContent===String(n),rows.length);
  };
  await load(uart.slice(1,6));
  assert.match(await p.innerText('#profile'),/E 水样/);
  assert.equal(await p.innerText('#range'),'范围提示 0 组');
  assert(!await p.locator('#latestFlag').isVisible());
  await load(uart.slice(1,14));
  assert.match(await p.innerText('#wireWarning'),/高端异常.*低端异常/);
  await load(uart.slice(1,26*5+14));
  assert.match(await p.innerText('#wireWarning'),/异常高值/);
  assert.match(await p.innerText('#latestFlag'),/异常高值/);
  for(const width of [320,414,990,1350]){
   await p.setViewportSize({width,height:900});assert(await fits(),'E dashboard '+width);
  }
  await load(uart.slice(1,-1));
  assert(!await p.locator('#wireWarning').isVisible());
  for(const id of ['#wireA','#wireB'])assert.match(await p.innerText(id),/7 次/);
  assert.deepEqual(errors,[]);
  console.log('PASS E offline explorer, 7 scenarios at 6 widths, dashboard profile, dual warnings, rail, restore and alert counts');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
