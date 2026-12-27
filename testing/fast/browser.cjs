// Fully offline tests. Only synthetic data leaves the test generator, via a memory file.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),url=require('node:url');
const {chromium}=require('playwright');
(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true,args:['--disable-sync','--disable-background-networking','--disable-component-update','--no-first-run']});
 try{
  const ctx=await b.newContext({offline:true}),p=await ctx.newPage(),errors=[];
  p.setDefaultTimeout(30000);
  p.on('request',r=>{if(!r.url().startsWith('file:'))errors.push(r.url())});
  p.on('pageerror',e=>errors.push(e.message));p.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
  await p.goto(url.pathToFileURL(path.join(__dirname,'index.html')).href);
  const t=id=>p.locator('#'+id).textContent();
  assert.deepEqual(errors,[]);
  assert.match(await t('filemsg'),/41 组 · 11 组提示/);
  for(const width of [320,375,390,600,780,781,980,1280]){
    await p.setViewportSize({width,height:900});
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth && document.getElementById('chart').width>220));
    if(width===1280&&process.env.W01_PREVIEW)await p.screenshot({path:path.join(process.env.W01_PREVIEW,'fast.png')});
  }
  const grid=JSON.parse(fs.readFileSync(path.join(__dirname,'pulse.json'))).results;
  const samples=await p.evaluate(()=>{
    const el=id=>document.getElementById(id),r=[];
    for(let caseName of el('scene').options)for(const side of ['A','B'])for(const cap of ['150','1000']){
      el('scene').value=caseName.value;el('side').value=side;el('cap').value=cap;
      for(let i=0;i<14;i++){el('width').value=i;el('width').dispatchEvent(new Event('input'));
        r.push([caseName.value,side+cap,parseInt(el('duration').textContent),...['adc','cmp','either'].map(k=>+el(k).textContent)])}
    }
    return r;
  });
  assert.equal(samples.length,504);
  for(const [name,key,w,...counts] of samples)assert.deepEqual(counts,grid[name][key][w]);
  const file=async str=>p.setInputFiles('#file',{name:'fixture.csv',mimeType:'text/csv',buffer:Buffer.from(str)});
  await p.check('#only');await p.click('#next');assert.equal(await p.locator('#frames tr').count(),3);
  await file('seq,ms,a0,a1\n0,1,2,3\n');await p.waitForFunction(()=>document.querySelector('#invalid').textContent.includes('未替换'));
  assert.match(await t('filemsg'),/41 组/);
  const [head,row,next]=fs.readFileSync(path.join(__dirname,'avr/simulated_f.csv'),'ascii').split(/\r?\n/);
  await file([head,row,'<script>alert(1)</script>',next].join('\n'));
  await p.waitForFunction(()=>document.querySelector('#filemsg').textContent.includes('本地导入'));
  assert.match(await t('filemsg'),/2 组 · 1 组提示 · 1 处中断 · 1 项错误/);
  assert.match(await t('frames'),/比较器/);assert((await t('invalid')).length>0);
  await p.click('#reset');assert.equal(await t('invalid'),'');assert.match(await t('filemsg'),/AVR8js/);
  assert.deepEqual(errors,[]);
  console.log('PASS W01 F offline explorer, 8 widths, 504 combinations, emulator data, F1 import, interrupted rows, wrong profile, pagination');
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
