// Offline regression for the locally generated page, using a temporary browser profile.
const {chromium}=require('playwright'), assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url'),path=require('node:path');
const url=name=>pathToFileURL(path.join(__dirname,'..',name)).href;
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking','--disable-sync','--no-first-run','--disable-component-update']});
 try {
  const context=await browser.newContext({offline:true,viewport:{width:1280,height:880}});
  const p=await context.newPage(), errors=[];
  p.setDefaultTimeout(4000);
  p.on('pageerror', e=>errors.push(e.message));
  p.on('request',r=>{if(!r.url().startsWith('file:'))errors.push(r.url())});
  p.on('console',c=>{if(c.type()==='error')errors.push(c.text())});
  await p.goto(url('docs/parts.html'));
  const pad=p.locator('.pad,.watergrid button'),vis=p.locator('article:visible');
  assert.equal(await pad.count(),27);assert.equal(await vis.count(),52);
  assert.equal(await p.locator('.current').count(),2);
  assert(await p.locator('.pcb img').evaluate(e=>e.naturalWidth>0));
  if(process.env.W01_PREVIEW)await p.screenshot({path:path.join(process.env.W01_PREVIEW,'parts.png')});
  for(const width of [1280,320,390,680,768,950,960,1024,1440]){
   await p.setViewportSize({width,height:800});
   assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),width);
   if([1280,320].includes(width)) for(let i=0;i<27;i++){
    const b=pad.nth(i),ref=await b.getAttribute('data-ref');await b.click();
    assert((await p.locator('article.active .ref').innerText()).split(' ').includes(ref),ref);
    assert((await p.locator('#picked').innerText()).includes(ref));
   }
  }
  for(const [q,n] of [['F1',1],['J2',1],['C600221',1],['FG14X7R1E475KRT00',1],['扎带',3],['C19189484',1],['MF-R005-2',1],['R4 R6',1],['R42',0],['HS1',1],['HB2',1],['HB1 HB2',1],['w2',1],['W4',1],['C1364475',0],['HB-A',0],['water_case',1],['C1371435',2],['22 kΩ',2]]){
   await p.locator('#query').fill(q);assert.equal(await vis.count(),n,q)
  }
  await p.locator('#reset').click();
  await p.getByRole('button',{name:'主板位号'}).click();assert.equal(await vis.count(),11);
  await p.getByRole('button',{name:'E 板位号'}).click();assert.equal(await vis.count(),4);
  assert.deepEqual(await vis.locator('.ref').allTextContents(),['HS1 HS2','HB1 HB2','W1 W2','W3 W4']);
  await p.getByRole('button',{name:'未核对'}).click();
  await vis.first().locator('input').check();assert.equal(await vis.count(),51);
  await p.locator('#reset').click();assert.equal(await vis.count(),52);
  await p.locator('article .item').first().click();
  assert.equal(await p.locator('.detail:visible').count(),1);
  await p.emulateMedia({media:'print'});assert.equal(await p.locator('.detail:visible').count(),52);
  await p.emulateMedia({media:'screen'});
  await p.goto(url('guide.html')+'#qa');
  assert.equal(await p.locator('#qa input').count(),98);assert.equal(await p.locator('#qa select').count(),39);
  assert.equal(await p.locator('#qa select').evaluateAll(s=>s.filter(e=>e.selectedIndex!==0).length),0);
  for(const w of [320,390,768,1024,1440]){
   await p.setViewportSize({width:w,height:860});
   assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'guide '+w);
  }
  await p.emulateMedia({media:'print'});
  assert.equal(await p.locator('main > section:visible').count(),1);
  assert.equal(await p.locator('main > section:visible').getAttribute('id'),'qa');
  await p.emulateMedia({media:'screen'});
  assert.deepEqual(errors,[]);
  console.log('PASS offline browser: 19 host and 8 adapter targets at two widths, filters, checklist, 52 print rows, 137 QA fields, targeted QA print, 9 viewport widths, zero remote subrequests');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
