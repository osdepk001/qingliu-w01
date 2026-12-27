// Local-only W01 F budgeting regression, requires Playwright, Chrome and Python 3.
"use strict";
const assert=require("node:assert/strict");
const {execFileSync}=require("node:child_process");
const {readFileSync}=require("node:fs");
const {join}=require("node:path");
const {pathToFileURL}=require("node:url");
const {chromium}=require("playwright");
const csv=input=>JSON.parse(execFileSync("python3",["-B","-c",
  "import csv,sys,io,json; print(json.dumps(list(csv.reader(io.StringIO(sys.stdin.buffer.read().decode('utf-8-sig'))))))"
],{input,encoding:"utf8"}));
const source=csv(readFileSync(join(__dirname,"bom-f.csv")));
const file=pathToFileURL(join(__dirname,"cost-f.html")).href;
(async()=>{
  const browser=await chromium.launch({channel:"chrome",headless:true,
    args:["--disable-background-networking","--disable-component-update","--disable-sync","--no-first-run"]});
  try{
    const context=await browser.newContext({offline:true,acceptDownloads:true});
    const page=await context.newPage();
    page.setDefaultTimeout(30000);
    const errors=[];
    page.on("pageerror",e=>errors.push(e.message));
    page.on("console",m=>{if(m.type()==="error")errors.push(m.text())});
    page.on("request",r=>{if(!r.url().startsWith("file:"))errors.push(r.url())});
    await page.goto(file);
    const $=id=>page.locator("#"+id);
    const row=ref=>page.locator('tr[data-ref="'+ref+'"]');
    const price=ref=>row(ref).locator(".price");
    const visible=()=>page.locator("#items tr:visible").count();
    assert.deepEqual(JSON.parse(await $("data").textContent()),source);
    assert.equal(await visible(),40);
    assert.equal(await $("total").innerText(),"¥270.63");
    assert.equal(await $("dry").innerText(),"¥74.61");
    assert.equal(await page.locator('a[href^="http"]').count(),0);
    for(const [id,count] of [1,2,3,4,0].map(i=>[i,[40,21,5,11,3][i]])){
      await page.locator("#filters button").nth(id).click();
      assert.equal(await visible(),count);
    }
    for(const [needle,ref] of [["mcp6562","U3"],["MCP6002-I/P","U2"],["C600221","C1 C2 C3 C4"],
                               ["R3 R4","R3 R4"],["W1 W2","W1 W2"],["fast_lid","fast_lid"]]){
      await $("find").fill(needle);
      assert.equal(await visible(),1);
      assert(await row(ref).isVisible());
    }
    await $("find").fill("不存在的型号");
    assert(await $("empty").isVisible());
    await $("clear").click();
    await row("U3").locator("summary").click();
    assert((await row("U3").innerText()).includes("推挽型号"));
    await row("U3").locator("input[type=checkbox]").check();
    await price("U3").fill("7.34");
    assert.equal(await $("total").innerText(),"¥269.97");
    assert.equal(await $("dry").innerText(),"¥73.95");
    await price("S-A / B").fill("0");
    assert.equal(await $("total").innerText(),"¥109.97");
    for(const s of ["","-1","1e3","1.234","1000000","=A1"]){
      await price("R5").fill(s);
      assert(await $("save").isDisabled());
      assert(await $("print").isDisabled());
      assert.equal(await $("total").innerText(),"待修改");
      assert.equal(await price("R5").getAttribute("aria-invalid"),"true");
    }
    await price("R5").fill("0.05");
    await price("aux_lid").fill("bad");
    assert(await $("save").isDisabled());
    await $("aux").uncheck();
    assert(await $("save").isEnabled());
    assert(await price("aux_lid").isDisabled());
    assert.equal(await $("total").innerText(),"¥102.41");
    assert.equal(await $("count").innerText(),"已备 1 / 37 项");
    await $("find").fill("U3 排针");
    assert.equal(await visible(),1);
    const [download]=await Promise.all([page.waitForEvent("download"),$("save").click()]);
    assert.equal(download.suggestedFilename(),"W01-F-预算.csv");
    const exported=csv(readFileSync(await download.path()));
    const expected=source.filter(r=>r[0]!=="辅助盒").map((r,i)=>{
      const copy=r.slice();
      if(r[1]==="U3")copy[7]=copy[8]="7.34";
      if(r[1]==="S-A / B")copy[7]=copy[8]="0.00";
      return [...copy,!i?"已备":r[1]==="U3"?"是":"否"];
    });
    assert.deepEqual(exported,expected);
    await page.emulateMedia({media:"print"});
    assert.equal(await visible(),37);
    assert.equal(await page.locator("#items td input:visible").count(),0);
    await page.emulateMedia({media:"screen"});
    await $("reset").click();
    assert.equal(await visible(),40);
    assert.equal(await $("total").innerText(),"¥270.63");
    assert.equal(await $("count").innerText(),"已备 0 / 40 项");
    assert.equal(await price("U3").inputValue(),"8.00");
    assert(await $("aux").isChecked());
    await page.evaluate(()=>document.querySelectorAll("details").forEach(el=>el.open=true));
    for(const width of [320,390,480,720,721,768,910,1024,1366]){
      await page.setViewportSize({width,height:880});
      assert(await page.evaluate(()=>document.documentElement.scrollWidth===innerWidth),"width "+width);
    }
    assert.deepEqual(errors,[]);
    console.log("PASS F offline budget, 40 rows, 4 groups, 9 widths, invalid input, 37-item adjusted export and print, reset");
  }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
