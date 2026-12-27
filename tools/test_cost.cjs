// 离线浏览器测试。需要本机 Playwright、Chrome 和 Python 3，测试不改项目文件。
"use strict";
const assert=require("node:assert/strict");
const {execFileSync}=require("node:child_process");
const {readFileSync}=require("node:fs");
const {join}=require("node:path");
const {pathToFileURL}=require("node:url");
const {chromium}=require("playwright");

const file=join(__dirname,"../docs/cost.html");
const original=readFileSync(file,"utf8");
const script=/<script id="bom" type="application\/json">([\s\S]*?)<\/script>/;
const rows=JSON.parse(original.match(script)[1]);
const cents=s=>Math.round(Number(s)*100);
const currency=c=>"¥"+(c/100).toFixed(2);
const groups=["共用主机","干测附件","水实验","辅助盒"];
const parseCSV=input=>JSON.parse(execFileSync("python3",["-B","-c",
  "import csv,sys,io,json; print(json.dumps(list(csv.reader(io.StringIO(sys.stdin.buffer.read().decode('utf-8-sig'))))))"
],{input,encoding:"utf8"}));
const slot=rows=>original.replace(script,()=>'<script id="bom" type="application/json">'+
  JSON.stringify(rows).replaceAll("<","\\u003c")+'</script>');

async function exercise(context,table,real){
  const [header,...items]=table;
  const p=await context.newPage();
  p.setDefaultTimeout(8000);
  const errors=[];
  p.on("pageerror",e=>errors.push(e.message));
  p.on("request",r=>{if(!r.url().startsWith("file://"))errors.push(r.url())});
  p.on("console",m=>{if(m.type()==="error")errors.push(m.text())});
  if(real)await p.goto(pathToFileURL(file).href);
  else await p.setContent(slot(table));
  const $=id=>p.locator("#"+id);
  const totals=()=>p.locator(".number").allTextContents();
  const prices=items.map(r=>cents(r[7]));
  const expected=(aux=true)=>{
    const sums=groups.map(()=>0);
    items.forEach((r,i)=>{sums[groups.indexOf(r[0])]+=prices[i]*Number(r[5])});
    const [common,dry,water,box]=sums;
    return [common+dry,common+water+(aux?box:0),common+dry+water+(aux?box:0)].map(currency);
  };
  assert.deepEqual(await totals(),expected());
  assert.equal(await p.locator("#list tr").count(),items.length);
  assert.equal(await p.locator('a[href="parts.html"]').count(),1);
  assert.equal(await p.locator('a[href^="http"]').count(),0);
  if(real){
    assert.deepEqual(expected(),['¥68.04','¥276.03','¥281.13']);
    assert.deepEqual(expected(false),['¥68.04','¥268.47','¥273.57']);
    for(const query of ['HB2','W3','HS1','water_lid']){
      await $("find").fill(query);
      assert.equal(await p.locator("#list tr:visible").count(),1);
    }
    await $("clearFind").click();
  }
  const index=items.findIndex(r=>r[1]==="F1 F2");
  if(index>=0){
    await $("find").fill("f1 f2");
    assert.equal(await p.locator("#list tr:visible").count(),1);
    if(items[index].slice(10).some(s=>s.trim())){
      const detail=p.locator("#list tr:visible details");
      await detail.locator("summary").click();
      for(const value of items[index].slice(10))if(value.trim())assert((await detail.textContent()).includes(value));
      if(items[index][12]){
        await $("find").fill(items[index][12]);
        assert(await p.locator("#list tr").nth(index).isVisible());
      }
    }
    if(!real)assert.equal(await p.locator("#list tr img").count(),0);
  }
  await $("find").fill("无匹配测试");
  assert(await $("empty").isVisible());
  await $("showAll").click();
  await p.locator("#filters button").nth(2).click();
  assert.equal(await p.locator("#list tr:visible").count(),items.filter(r=>r[0]==="干测附件").length);
  assert.deepEqual(await totals(),expected());
  await $("aux").uncheck();
  assert.deepEqual(await totals(),expected(false));
  await p.locator("#filters button").first().click();
  const j=index<0?0:index;
  const unit=p.locator("#list input").nth(j);
  for(const value of ["-2","0.001","","100000"]){
    await unit.fill(value);
    assert(await $("save").isDisabled());
    assert(await $("locate").isVisible());
  }
  await $("find").fill("无匹配测试");
  await $("locate").click();
  assert(await unit.isVisible());
  await unit.fill("2.31");prices[j]=231;
  assert.deepEqual(await totals(),expected(false));
  await $("find").fill(items[j][1]);
  const [download]=await Promise.all([p.waitForEvent("download"),$("save").click()]);
  const [cols,...out]=parseCSV(readFileSync(await download.path()));
  assert.equal(out.length,items.length);
  assert.equal(cols.length,header.length+3);
  assert.deepEqual(cols.slice(9,-3),header.slice(9));
  out.forEach((r,i)=>{
    assert.equal(r.length,cols.length);
    assert.deepEqual(r.slice(0,7),items[i].slice(0,7));
    assert.deepEqual(r.slice(9,-3),items[i].slice(9));
    assert.equal(cents(r[7]),prices[i]);
    assert.equal(cents(r[8]),prices[i]*Number(r[5]));
  });
  assert.deepEqual([3,2,1].map(offset=>currency(out.reduce((n,r)=>n+cents(r.at(-offset)),0))),expected(false));
  await $("reset").click();
  prices[j]=cents(items[j][7]);
  assert.deepEqual(await totals(),expected());
  await p.evaluate(()=>document.querySelectorAll("details").forEach(el=>el.open=true));
  for(const width of [320,390,720,768,1024,1366]){
    await p.setViewportSize({width,height:780});
    assert(await p.evaluate(()=>document.documentElement.scrollWidth===innerWidth));
  }
  assert.deepEqual(errors,[]);
  await p.close();
  console.log((real?"当前预算":"内存样例")+" "+items.length+" 项、"+header.length+" 列通过",expected().join(" / "));
}
(async()=>{
  const b=await chromium.launch({channel:"chrome",headless:true,args:["--disable-background-networking","--disable-sync","--no-first-run","--disable-component-update"]});
  try{
    const c=await b.newContext({offline:true,acceptDownloads:true});
    await exercise(c,rows,true);
    // 对两种列数做独立覆盖，故意调换组别顺序并含带引号、换行的资料文本。
    const extras=["制造商参考","参考型号","立创编号","来料检查","资料链接"];
    const demo=[rows[0].slice(0,10).concat(extras)];
    for(const g of [...groups].reverse())demo.push([g,g==="共用主机"?"F1 F2":g,"模拟物料","NA","合成规格","2","只","1.50","3.00","行一\n行二","仅测试",'型号"A",B',"C000000","</script><img>","本地合成资料"]);
    await exercise(c,demo,false);
    await exercise(c,demo.map(row=>row.slice(0,10)),false);
  }finally{await b.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
