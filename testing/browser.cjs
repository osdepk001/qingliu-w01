'use strict';
const {chromium}=require('playwright'), assert=require('node:assert/strict');
const path=require('node:path'), {pathToFileURL}=require('node:url');
const evidence=[require('./emulator/revb-baseline.json'),require('./emulator/hum.json')];
const frequencies=[50,60];
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking','--disable-sync','--no-first-run','--disable-component-update']});
 try{
  const ctx=await browser.newContext({offline:true,serviceWorkers:'block'});
  const page=await ctx.newPage();page.setDefaultTimeout(12000);
  const errors=[];
  page.on('request',r=>{if(!r.url().startsWith('file:'))errors.push(r.url())});
  page.on('pageerror',e=>errors.push(e.message));
  page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
  for(const file of ['../index.html','index.html']){
   await page.goto(pathToFileURL(path.resolve(__dirname,file)).href);
   for(const w of [320,375,420,580,730,860,960,961,1100,1280,1460]){
    await page.setViewportSize({width:w,height:880});
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),file+' '+w);
    if(file==='index.html'){
     const checks=await page.evaluate(()=>[...document.querySelectorAll('svg')].map(svg=>{
      const rect=svg.getBoundingClientRect();
      return rect.width>215 && rect.height>85 && rect.left>=0 && rect.right<=innerWidth;
     }));
     assert.deepEqual(checks,[true,true]);
     if(w===1280&&process.env.W01_PREVIEW)
      await page.screenshot({path:path.join(process.env.W01_PREVIEW,'test-local.png')});
    }
   }
  }
  assert.deepEqual(errors,[]);
  for(const [id,n] of Object.entries({rows:9,spikeRows:5,fitRows:3,near:4,rates:2,biasRows:2,timelineRows:120})){
   assert.equal(await page.locator('#'+id+' tr').count(),n);
  }
  assert.deepEqual(await page.locator('#spikeRows td:nth-child(6)').allTextContents(),['1','8','9','15','0']);
  assert.deepEqual(await page.locator('#fitRows td:last-child').allTextContents(),['+0.183','+0.191','+0.191']);
  assert.deepEqual(await page.locator('#near td:last-child').allTextContents(),['未算','未算','400','400']);
  assert.deepEqual(await page.locator('#rates td:last-child').allTextContents(),['+2.12%','+0.16%']);
  assert.deepEqual(await page.locator('#fitRows td:nth-child(3)').allTextContents(),['-0.017','+0.166','+0.091']);
  assert.match(await page.innerText('#assembly'),/−0.00654 mm/);
  assert.match(await page.innerText('#assembly'),/\+0.07846 mm/);
  assert.doesNotMatch(await page.innerText('main'),/Rev C(?!\.1)|482 被改成|1000 ms|906 ms|0.0065 mm|Rev D.*4\.5 秒/);
  const staticData=require('./emulator/result.json');
  assert.deepEqual(await page.locator('#rows tr').evaluateAll(rows=>rows.map(r=>[...r.cells].slice(1).map(td=>td.textContent))),
    staticData.samples.slice(0,9).map(r=>[String(r.a),String(r.b),String(r.flags),r.blueMs.toFixed(2)]));
  const tones=require('./firmware/result.json').tone_sweep;
  assert.deepEqual(await page.locator('#near tr:nth-child(3) td:not(:first-child)').allTextContents(),
    tones.map(r=>String(r.rev_d_peak_error)));
  for(const i of [1,0]){
   const hz=frequencies[i];
   await page.click('#f'+hz);
   assert.equal(await page.getAttribute('#f'+hz,'aria-pressed'),'true');
   assert.equal(await page.locator('#chart circle').count(),12);
   const values=await page.evaluate(()=>{
    const slider=document.querySelector('#phase'), v=[[],[]];
    for(let k=0;k<360;k++){
     slider.value=k;slider.dispatchEvent(new Event('input'));
     for(const [i,id] of ['old','current'].entries())v[i].push(Number(document.getElementById(id).textContent));
    }
    return v;
   });
   assert.deepEqual(values,evidence.map(item=>item.sweep[i].phases));
   await page.click('#g'+hz);
   assert.equal(await page.getAttribute('#g'+hz,'aria-pressed'),'true');
   assert.deepEqual(await page.locator('#gain .gain span:last-child').allTextContents(),
     i?['81.53%','11.88%','23.06%']:['81.79%','14.19%','27.20%']);
  }
  await page.click('#down');assert.match(await page.innerText('#response'),/0\.431 s/);
  await page.click('#up');assert.match(await page.innerText('#response'),/121\.1 ms/);
  await page.setViewportSize({width:375,height:800});
  await page.click('#chart');assert(Math.abs(Number(await page.inputValue('#phase'))-176)<4);
  await page.locator('#phase').press('Home');assert.equal(await page.inputValue('#phase'),'0');
  await page.locator('#phase').press('ArrowRight');assert.equal(await page.inputValue('#phase'),'1');
  await page.click('#offgrid summary');assert.equal(await page.locator('#near').isVisible(),false);
  await page.click('#offgrid summary');assert.equal(await page.locator('#near').isVisible(),true);
  const sweep=require('./analog/windows.json');
  assert.equal(await page.innerText('#windowGap'),sweep.longest_A0_gap_ms+' ms');
  assert.equal(await page.innerText('#windowGapB'),sweep.longest_A1_gap_ms+' ms');
  assert.deepEqual(await page.locator('#misses b.old').allTextContents(),['3,981','3,485','8,000']);
  assert.deepEqual(await page.locator('#misses b.new').allTextContents(),['0','0','0']);
  const hits=await page.evaluate(()=>{
   const slider=document.getElementById('durationChoice');
   return Array.from({length:15},(_,i)=>{
    slider.value=i;
    slider.dispatchEvent(new Event('input'));
    return [...document.querySelectorAll('#windowStats .eventrow')].map(row=>[
     ...[...row.querySelectorAll('b')].map(x=>Number(x.textContent.split(' / ')[0].replace(/,/g,''))),
     row.querySelector('small').textContent
    ]);
   });
  });
  assert.deepEqual(hits,sweep.cases[0].results.map((row,i)=>sweep.cases.map(c=>{
    const {hits,suspects,suspect_ms:times}=c.results[i];
    return [hits,suspects,times?'第三组完成于 '+times.map(t=>t.toFixed(1)).join('–')+' ms':'未达到三组条件'];
  })));
  for(const [k,t] of [['pulse2500','2,500 ms'],['pulse100','100 ms'],['pulse750','750 ms'],['pulse500','500 ms']]){
    await page.click('#'+k);
    assert.equal(await page.innerText('#windowDuration'),t);
    assert.equal(await page.getAttribute('#'+k,'aria-pressed'),'true');
  }
  assert.match(await page.innerText('#windowText'),/其中 0 个满足三组全低/);
  const harness=require('./analog/harness.json');
  for(const [n,id] of ['sig0','sig23'].entries()){
   await page.click('#'+id);
   assert.equal(await page.getAttribute('#'+id,'aria-pressed'),'true');
   const dc=harness.scenarios[n].dc;
   for(const [j,name] of ['intact','openIN','openSIG','openHB'].entries()){
    await page.click('#'+name);
    const [lo,hi]=[dc.count,[0,1],dc.missing_sig_count,dc.missing_hb_count][j];
    assert.equal(await page.innerText('#signalCounts'),(lo===hi?lo:lo+'–'+hi)+' 计数');
    assert.equal(await page.getAttribute('#'+name,'aria-pressed'),'true');
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
   }
  }
  assert.equal(await page.innerText('#blindRange'),'171–181');
  await page.click('#biasTiming summary');
  assert.deepEqual(await page.locator('#biasRows td:nth-child(2)').allTextContents(),
    harness.scenarios.map(s=>s.sustained_open.third_group_last_A0_ms.map(t=>t.toFixed(2)).join('–')));
  const ev=require('./emulator/events.json');
  const eventMasks=await page.evaluate(()=>{
   const slider=document.getElementById('eventRange');
   return Array.from({length:120},(_,i)=>{
    slider.value=i;slider.dispatchEvent(new Event('input'));
    const cards=[...document.querySelectorAll('#eventCards .tile')];
    return [cards.reduce((m,el,i)=>m|(el.classList.contains('on')?1<<i:0),0),
      ...cards.map(el=>Number(el.querySelector('b').textContent))];
   });
  });
  let mask=0;
  assert.deepEqual(eventMasks,ev.samples.map(r=>{
    const item=ev.transitions.find(t=>r.seq===t[0]);
    if(item)mask=item[1];
    return [mask,r.a,r.b];
  }));
  for(const [k] of ev.transitions){
   await page.click('#event'+k);
   assert.equal(await page.inputValue('#eventRange'),String(k));
   assert.equal(await page.getAttribute('#event'+k,'aria-pressed'),'true');
   assert.equal(await page.locator('#timelineRows .selected td:first-child').textContent(),String(k));
  }
  assert.match(await page.innerText('#summaryCounts'),/A0 触发 3 次 · A1 触发 1 次/);
  await page.click('#timelineDetails summary');
  assert.equal(await page.locator('#timelineRows tr:visible').count(),120);
  assert.deepEqual(await page.locator('#timelineRows tr td:last-child').allTextContents(),sweep.replay.map(r=>String(r[4])));
  await page.click('#event38');
  assert.equal(await page.locator('#eventCards .on').count(),2);
  assert(await page.evaluate(()=>{
    const row=document.querySelector('#timelineRows .selected').getBoundingClientRect();
    const box=document.querySelector('#timelineDetails .wide').getBoundingClientRect();
    return row.top>box.top&&row.bottom<box.bottom;
  }));
  for(const w of [320,375,420,580,660,730,860,960,961,1100,1280,1460]){
   await page.setViewportSize({width:w,height:880});
   assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'expanded report '+w);
  }
  if(process.env.W01_PREVIEW){
    await page.setViewportSize({width:1280,height:980});
    await page.locator('#windows').screenshot({path:path.join(process.env.W01_PREVIEW,'window.png')});
  }
  for(const section of ['windows','bias','noise','extrema','wire','assembly']){
   await page.click('a[href="#'+section+'"]');
   assert.equal(new URL(page.url()).hash,'#'+section);
  }
  const invalidLinks=await page.evaluate(()=>[...document.links].filter(a=>!a.href.startsWith('file:')).map(a=>a.href));
  assert.deepEqual(invalidLinks,[]);
  assert.deepEqual(errors,[]);
  console.log('PASS offline home and Rev B / C.1 / D evidence, 12 report widths, 720 paired phase selections, 15 durations, 90 hit and low-streak counts, 8 bias states, 120 event groups, 6 anchors, no external requests');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
