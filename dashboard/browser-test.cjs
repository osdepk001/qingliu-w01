"use strict";
const assert = require("node:assert/strict");
// 可选的离线端到端回归测试，需要本机已有 Playwright 和 Chrome。
const {chromium}=require("playwright");
const {execFileSync}=require("node:child_process");
const {readFileSync}=require("node:fs");
const {pathToFileURL}=require("node:url");
const {join}=require("node:path");
const sample=execFileSync("sh",[join(__dirname,"../firmware/test.sh"),"--example"],{encoding:"utf8"});
const gaps=execFileSync("sh",[join(__dirname,"../firmware/test.sh"),"--gaps"],{encoding:"utf8"});
const {runInNewContext}=require("node:vm");
const model=readFileSync(join(__dirname,"index.html"),"utf8").match(/<script id="data-model">([\s\S]+?)<\/script>/)[1];
const {frame,HEADER}=runInNewContext(model+";({frame,HEADER})");
const line=(seq,ms,a,b)=>frame([seq,ms,a,b,0,a,a,b,b])+"\r\n";
const both="0,100,512,512,15,0,1023,0,1023,748D\r\n";
const original=frame([1,200,404,404,0,401,410,402,407])+"\r\n";
const changed=original.replace("404","405");
const old="seq,ms,a0,a1,flags\r\n0,100,404,404,0\r\n";
(async()=>{
 const browser=await chromium.launch({channel:"chrome",headless:true,args:["--disable-background-networking","--disable-sync","--no-first-run","--disable-component-update"]});
 try{
 const context=await browser.newContext({offline:true,acceptDownloads:true});
 const p=await context.newPage();
 const errors=[];
 p.on("pageerror",err=>errors.push(err.message));
 p.on("console",msg=>{if(["error","warning"].includes(msg.type()))errors.push(msg.text())});
 p.on("request",request=>{if(!request.url().startsWith("file://"))errors.push("unexpected request "+request.url())});
 p.setDefaultTimeout(12000);
 await p.setViewportSize({width:1360,height:900});
 await p.goto(pathToFileURL(join(__dirname,"index.html")).href);
 if(process.argv.includes("--preview"))await p.screenshot({path:join(__dirname,"preview.png"),fullPage:true});
 const $=id=>p.locator("#"+id);
 const text=id=>$(id).innerText();
 const click=id=>$(id).click();
 const file=(name,s)=>$("file").setInputFiles({name,mimeType:"text/csv",buffer:Buffer.from(s)});
 assert.equal(await text("source"),"合成演示");
 assert.equal(await text("total"),"6,001");
 await click("openHelp");await p.locator("dialog button").click();
 assert.equal(await $("instructions").isVisible(),false);
 await click("showB");assert.equal(await $("showB").getAttribute("aria-pressed"),"false");
 await click("recent");assert.equal(await $("recent").getAttribute("aria-pressed"),"true");
 await $("plot").focus();await p.keyboard.press("ArrowLeft");assert.equal(await $("tip").isVisible(),true);
 await p.keyboard.press("Escape");assert.equal(await $("tip").isVisible(),false);
 await click("next");assert.equal(await text("pages"),"2 / 1001");
 await click("prev");assert.equal(await text("pages"),"1 / 1001");
 const [download]=await Promise.all([p.waitForEvent("download"),click("save")]);
 assert.match(download.suggestedFilename(),/^W01-DEMO-/);
 await file(download.suggestedFilename(),readFileSync(await download.path()));
 await p.waitForFunction(()=>document.getElementById("source").textContent==="合成 CSV");
 await file("renamed.csv",readFileSync(await download.path()));
 await p.waitForFunction(()=>document.getElementById("notice").textContent.includes("renamed.csv"));
 assert.equal(await text("source"),"合成 CSV");
 await file("double-bom.csv","\ufeff\ufeff"+sample);
 await p.waitForFunction(()=>document.getElementById("notice").textContent.startsWith("导入失败"));
 assert.equal(await text("source"),"合成 CSV");
 assert.equal(await text("total"),"6,001");
 await file("single-bom.csv","\ufeff"+readFileSync(await download.path(),"utf8"));
 await p.waitForFunction(()=>document.getElementById("notice").textContent.includes("single-bom.csv"));
 assert.equal(await text("source"),"合成 CSV");
 await file("bad.csv",old);
 await p.waitForFunction(()=>document.getElementById("notice").textContent.startsWith("导入失败"));
 assert.equal(await text("total"),"6,001");
 assert.match(await text("notice"),/旧版五列/);
 await file("damaged.csv",changed);
 await p.waitForFunction(()=>document.getElementById("notice").textContent.includes("CRC 校验失败"));
 assert.equal(await text("total"),"6,001");
 await file("both.csv",both);
 await p.waitForFunction(()=>document.getElementById("total").textContent==="1");
 assert.equal(await text("a0"),"512");assert.equal(await text("a1"),"512");
 assert.equal(await text("span0"),"组内范围 0–1023");
 assert.match(await text("latestFlag"),/A0 低 · A0 高 · A1 低 · A1 高/);
 assert.match(await text("crcStatus"),/748D/);
 assert.equal(await p.locator("#chart .trigger").count(),1);
 await file("W01-DEMO-misleading.csv",sample);
 await p.waitForFunction(()=>document.getElementById("total").textContent==="7");
 assert.equal(await text("source"),"CSV · 来源待核");
 assert.equal(await text("range"),"范围提示 4 组");
 assert.equal(await text("delay"),"长间隔 1 次");
 await $("onlyFlags").check();
 assert.equal(await p.locator("#rows tr").count(),4);
 for(const width of [320,375,390,768,968,1200,1366]){
   await p.setViewportSize({width,height:844});
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth===innerWidth),true);
 }
 await click("clear");assert.equal(await text("total"),"0");
 await p.evaluate(()=>{
   Object.defineProperty(navigator,"serial",{value:{
     async requestPort(){
       return {
         async open(opts){window.serialOptions=opts;window.closedOK=false},
         readable:new ReadableStream({start(control){
           window.emit=s=>control.enqueue(new TextEncoder().encode(s));
           window.unplug=()=>control.error(new Error("USB 已断开"));
           window.overrun=()=>control.error(new DOMException("","BufferOverrunError"));
         },async cancel(){if(window.delayCancel)await window.delayCancel()}}),
         get writable(){throw Error("unexpected write")},
         async close(){if(window.delayClose)await window.delayClose();window.closedOK=true}
       }
     }
   }});
 });
 await click("connect"); assert.equal(await text("source"),"串口采集中");
 assert(await $("save").isDisabled());
 assert.deepEqual(await p.evaluate(()=>window.serialOptions),{baudRate:38400,dataBits:8,parity:"none",stopBits:1,flowControl:"none"});
 await p.evaluate(sample=>{
   emit(sample.slice(0,7));emit(sample.slice(7,49));emit(sample.slice(49));
   emit("bad,frame\nignored\r\n"+frame([9,1580,15,20,0,15,15,20,20])+"\r\n");
 },sample);
 await p.waitForFunction(()=>document.getElementById("total").textContent==="8");
 assert.equal(await text("skipped"),"丢弃 2 行");assert.equal(await text("lost"),"缺样 2 组");
 await click("connect");await p.waitForFunction(()=>window.closedOK);
 assert.equal(await text("source"),"串口已断开");
 p.once("dialog",d=>d.dismiss());await click("demo");assert.equal(await text("source"),"串口已断开");
 p.once("dialog",d=>d.accept());await click("connect");
 await p.evaluate(sample=>emit(sample+sample),sample);
 await p.waitForFunction(()=>window.closedOK);
 assert.equal(await text("source"),"串口已断开");
 assert.equal(await text("total"),"7");
 assert.match(await text("notice"),/复位/);
 // 模拟取消下载。仅发起下载不会撤掉未保存确认。
 async function exportText(button,tag="SERIAL"){
   const [d]=await Promise.all([p.waitForEvent("download"),click(button)]);
   assert(d.suggestedFilename().startsWith("W01-"+tag+"-"),d.suggestedFilename());
   return readFileSync(await d.path(),"utf8");
 }
 const untilCount=n=>p.waitForFunction(n=>document.getElementById("total").textContent===n,n);
 const closed=()=>p.waitForFunction(()=>window.closedOK&&document.getElementById("source").textContent==="串口已断开");
 assert.equal(await exportText("save"),sample);
 p.once("dialog",d=>d.dismiss());await click("clear");
 assert.equal(await text("total"),"7");
 await click("checkSave");
 await click("clear");
 assert.equal(await text("total"),"0");
 // 阅读历史记录时，实时采集不能改变该页对应的序号。筛选只限制显示。
 const tableSeq=()=>p.locator("#rows tr").evaluateAll(rows=>rows.map(tr=>Number(tr.cells[1].firstChild.data)));
 const stream=Array.from({length:26},(_,n)=>n<12||n>=18&&n<24?
   frame([n,(n+1)*100,0,32,1,0,0,32,32])+"\r\n":line(n,(n+1)*100,32,32));
 await click("connect");
 await p.evaluate(s=>emit(s),stream.slice(0,12).join(""));await untilCount("12");
 await click("next");
 assert.deepEqual(await tableSeq(),[5,4,3,2,1,0]);
 await p.evaluate(s=>emit(s),stream.slice(12,18).join(""));await untilCount("18");
 assert.deepEqual(await tableSeq(),[5,4,3,2,1,0]);
 assert.match(await text("historyText"),/6 组新数据/);
 await $("onlyFlags").check();await click("next");
 await p.evaluate(s=>emit(s),stream.slice(18,25).join(""));await untilCount("25");
 assert.deepEqual(await tableSeq(),[5,4,3,2,1,0]);
 assert.match(await text("historyText"),/6 组新提示/);
 await p.setViewportSize({width:320,height:844});
 assert(await p.evaluate(()=>document.documentElement.scrollWidth===innerWidth));
 await click("latest");
 assert.deepEqual(await tableSeq(),[23,22,21,20,19,18]);
 assert(!(await $("history").isVisible()));
 await p.setViewportSize({width:1360,height:900});
 // 下载链接异常不能创建或扩大核对凭据，不能残留链接，也不能抹掉其他告警。
 async function failDownload(button,failBlob=false){
   await p.evaluate(({button,failBlob})=>{
     const target=failBlob?URL:HTMLAnchorElement.prototype;
     const key=failBlob?"createObjectURL":"click", original=target[key];
     try{
       target[key]=()=>{throw Error("模拟下载被拒绝")};
       document.getElementById(button).click();
     }finally{target[key]=original}
   },{button,failBlob});
   assert.equal(await p.locator("a[download]").count(),0);
   assert.match(await text("exportError"),/下载请求失败/);
 }
 await failDownload("save");
 assert(!(await $("checkSave").isVisible()));
 assert.equal(await exportText("save"),HEADER+"\r\n"+stream.slice(0,25).join(""));
 assert(!(await $("exportError").isVisible()));
 await p.evaluate(s=>emit(s),stream[25]);await untilCount("26");
 await failDownload("save",true);
 await click("checkSave");
 assert.match(await text("receiptText"),/另有 1 组/);
 // read() 返回 done 并不代表底层 cancel 已完成。两次延迟都不能妨碍导出。
 await p.evaluate(()=>{
   window.delayCancel=()=>new Promise(resolve=>window.releaseCancel=resolve);
   window.delayClose=()=>new Promise(resolve=>window.releaseClose=resolve);
 });
 await click("connect");await p.waitForFunction(()=>!!window.releaseCancel);
 assert.equal(await text("source"),"串口关闭中");
 assert(await $("connect").isDisabled());
 assert(await $("save").isEnabled());
 assert.equal(await exportText("save"),HEADER+"\r\n"+stream.join(""));
 assert(!(await p.evaluate(()=>!!window.releaseClose)));
 await p.evaluate(()=>window.releaseCancel());await p.waitForFunction(()=>!!window.releaseClose);
 assert(await $("save").isEnabled());
 assert(await $("clear").isDisabled());
 await p.evaluate(()=>{window.releaseClose();window.delayCancel=null;window.releaseClose=null});
 await closed();await click("checkSave");await click("clear");
 // 异常退出时也应锁住连接入口并显示错误，等待 close 期间保留导出。
 await click("connect");
 await p.evaluate(s=>{emit(s);unplug()},stream[0]);
 await p.waitForFunction(()=>!!window.releaseClose);
 assert.match(await text("notice"),/USB 已断开/);
 assert(await $("connect").isDisabled());
 assert.equal(await exportText("save"),HEADER+"\r\n"+stream[0]);
 await p.evaluate(()=>{window.releaseClose();window.delayClose=null});
 await closed();await click("checkSave");await click("clear");
 // 旧缓存只导出一部分后出现新表头。不得允许核对整段或导出空白主记录。
 await click("connect");
 const first=line(20,2100,10,11), second=line(21,2200,12,13);
 await p.evaluate(s=>emit(s),first);await untilCount("1");
 assert.equal(await exportText("save"),HEADER+"\r\n"+first);
 await p.evaluate(s=>emit(s),second+HEADER+"\r\n");await untilCount("0");
 assert(await $("fragment").isVisible());
 assert(await $("save").isDisabled());
 assert(!(await $("checkSave").isVisible()));
 assert(!(await $("checkFragment").isVisible()));
 await p.evaluate(()=>unplug());await closed();
 assert(await $("clear").isEnabled());
 p.once("dialog",d=>d.dismiss());await click("clear");
 assert(await $("fragment").isVisible());
 await failDownload("saveFragment");
 assert(!(await $("checkFragment").isVisible()));
 assert.match(await text("notice"),/USB 已断开/);
 const startup=await exportText("saveFragment","STARTUP");
 assert.equal(startup,HEADER+"\r\n"+first+second);
 await click("checkFragment");await click("clear");
 await file("W01-STARTUP.csv",startup);await untilCount("2");
 assert.equal(await text("source"),"CSV · 来源待核");
 assert.equal(await exportText("save","IMPORT"),startup);
 await click("clear");
 // 无表头时，重复零号不能误判为从旧缓存切换至新序列。复位后的半行不能影响前段。
 const zero=line(0,100,10,11);
 for(const [bytes,reason] of [
   [zero+zero+line(1,200,12,13),/重复记录/],
   [HEADER+"\r\n"+zero+HEADER+"\r\n"+"0,1",/再次收到表头/]
 ]){
   await click("connect");await p.evaluate(s=>emit(s),bytes);await closed();
   assert.match(await text("notice"),reason);
   assert.equal(await text("total"),"1");
   assert(!(await $("fragment").isVisible()));
   assert(!(await $("skipped").isVisible()));
   assert(!(await $("streamAlert").isVisible()));
   assert.equal(await exportText("save"),HEADER+"\r\n"+zero);
   await click("checkSave");await click("clear");
 }
 // 真实退回零号且时钟也回退，可分离无表头旧片段。模拟驱动溢出时两段都应保留。
 await click("connect");await p.evaluate(s=>emit(s),first+zero+"1,20");
 await untilCount("1");await p.evaluate(()=>overrun());await closed();
 assert.match(await text("notice"),/缓冲区溢出/);
 assert.match(await text("quality"),/未收完 1 行/);
 assert.equal(await exportText("saveFragment","STARTUP"),HEADER+"\r\n"+first);
 await click("checkFragment");
 const serialCSV=await exportText("save");
 assert.equal(serialCSV,HEADER+"\r\n"+zero);await click("checkSave");
 await file("W01-SERIAL.csv",serialCSV);
 await p.waitForFunction(()=>document.getElementById("source").textContent==="CSV · 来源待核");
 assert.equal(await exportText("save","IMPORT"),serialCSV);
 await click("clear");
 // 字节级分包、拥塞丢帧、序号及时间双回卷、无效标记、超长行、断线半行。
 await click("connect");
 await p.evaluate(gaps=>{
   window.renderCalls=0;
   const original=draw;
   draw=()=>{window.renderCalls++;original()};
   for(const ch of gaps)emit(ch);
   emit(frame([3,544,0,1023,0,0,0,1023,1023])+"\r\n");
   emit("0".repeat(120));emit("0".repeat(200));emit("\r\n4,644,");
 },gaps);
 await untilCount("4");
 await p.evaluate(()=>window.unplug());
 await closed();
 assert.equal(await text("lost"),"缺样 2 组");
 assert.equal(await text("delay"),"长间隔 1 次");
 assert.equal(await text("skipped"),"丢弃 3 行");
 assert.match(await text("quality"),/标记与读数不符 1 行/);
 assert.match(await text("quality"),/记录过长 1 行/);
 assert.match(await text("quality"),/未收完 1 行/);
 assert.match(await text("notice"),/USB 已断开/);
 assert((await p.evaluate(()=>window.renderCalls))<10);
 assert.equal(await exportText("save"),gaps);
 await click("checkSave");
 // 接错口时，上一轮数据应恢复。
 await click("connect");
 await p.evaluate(()=>emit("non-w01\n"));
 await click("connect");await closed();
 assert.equal(await text("total"),"4");
 assert.match(await text("notice"),/恢复上次记录/);
 // 开端口后旧缓存紧接上电表头，旧片段与新实验分别导出。
 await click("connect");
 await p.evaluate(data=>emit(data),line(50,5100,60,509)+sample);
 await untilCount("7");
 assert.equal(await $("fragment").isVisible(),true);
 assert.equal(await exportText("saveFragment","STARTUP"),HEADER+"\r\n"+line(50,5100,60,509));
 await click("checkFragment");
 assert.equal(await exportText("save"),sample);
 await p.evaluate(data=>emit(data),line(7,1380,510,521));
 await untilCount("8");
 await click("checkSave");
 assert.match(await text("receiptText"),/另有 1 组/);
 // 失联状态不会因导出而消失，恢复有效样本后不再显示旧读数警告。
 await p.waitForFunction(()=>document.getElementById("source").textContent==="串口暂无更新",null,{timeout:7500});
 await exportText("save");assert.match(await text("notice"),/没有收到有效采样/);
 await p.evaluate(data=>emit(data),line(8,1480,511,521));
 await untilCount("9");assert.equal(await text("source"),"串口采集中");
 assert.match(await text("quality"),/接收端静默 [1-9]/);
 assert(!(await $("notice").isVisible()));
 await click("connect");await closed();
 assert.match(await text("quality"),/接收端静默 [1-9]/);
 p.once("dialog",d=>d.dismiss());await click("demo");assert.equal(await text("total"),"9");
 p.once("dialog",d=>d.accept());await click("connect");
 // Rev D 不能回退到五列。旧数据、合法范围内的单字符篡改、无 CR、统计矛盾均拒绝。
 await p.evaluate(bytes=>emit(bytes),old+changed+original.replace("\r","")+
   frame([1,200,404,404,0,404,1023,402,407])+"\r\n"+
   frame(["01",200,404,404,0,404,404,404,404])+"\r\n");
 await p.waitForFunction(()=>document.getElementById("skipped").textContent==="丢弃 6 行");
 assert.equal(await text("total"),"0");
 assert.match(await text("quality"),/旧版五列数据 2 行/);
 assert.match(await text("quality"),/CRC 校验失败 1 行/);
 assert.match(await text("quality"),/均值与极值不符 1 行/);
 assert.match(await text("quality"),/格式或数值错误 2 行/);
 assert(await $("save").isDisabled());
 assert(await $("streamAlert").isVisible());
 await p.evaluate(bytes=>emit(bytes),changed);
 await p.waitForFunction(()=>document.getElementById("streamAlert").textContent.includes("CRC 校验失败"));
 // 接入首行截断后不再有可信 CRC，直接拒绝。其后合法记录仍能采集。
 await p.evaluate(bytes=>emit(bytes),HEADER+"\r\n"+line(123,12400,110,120).slice(2)+
   line(124,12500,11,12)+line(125,12600,12,13));
 await untilCount("2");assert.equal(await $("fragment").isVisible(),false);
 assert.match(await text("quality"),/CRC 校验失败 3 行/);
 assert.equal(await $("streamAlert").isVisible(),false);
 assert.equal(await text("lost"),"缺样 0 组");
 await p.evaluate(bytes=>emit(bytes),line(0,100,101,113));await closed();assert.equal(await text("total"),"2");
 p.once("dialog",d=>d.accept());await click("clear");
 // 两路偏置水样线的低值、解除、缺样和接收静默。先检验整段仿真文件，再逐组检查。
 const events=readFileSync(join(__dirname,"../testing/emulator/simulated_events.csv"),"utf8");
 await file("simulated_events.csv",events);await untilCount("120");
 assert.equal(await text("source"),"CSV · 来源待核");
 assert.match(await text("wireA"),/3 次/);assert.match(await text("wireB"),/1 次/);
 assert(!(await $("wireWarning").isVisible()));
 assert.equal(await exportText("save","IMPORT"),events);
 await click("clear");await click("connect");
 const pairs=(from,to,a,b)=>Array.from({length:to-from},(_,i)=>{
    const n=from+i;
    return frame([n,(n+1)*100,a,b,(a<=5?1:0)|(b<=5?4:0),a,a,b,b])+"\r\n";
 }).join("");
 const send=async (s,n)=>{await p.evaluate(s=>emit(s),s);await untilCount(String(n))};
 await send(pairs(0,2,5,34),2);
 assert(!(await $("wireWarning").isVisible()));
 assert.equal(await text("duration"),"00:00.1");
 assert.equal(await p.locator("#rows tr:first-child td:first-child").innerText(),"00:00.100");
 await send(pairs(2,3,5,34),3);assert.match(await text("wireWarning"),/A0.*疑似断线或对地短路/);
 await send(pairs(3,6,5,5),6);assert.match(await text("wireWarning"),/A0、A1/);
 await send(pairs(6,8,34,5),8);assert.match(await text("wireWarning"),/解除观察 2/);
 await send(pairs(8,9,34,5),9);
 assert.match(await text("wireWarning"),/^A1/);
 await p.waitForFunction(()=>document.getElementById("source").textContent==="串口暂无更新");
 assert(!(await $("wireWarning").isVisible()));
 assert.match(await text("wireB"),/1 次/);
 await send(pairs(9,11,5,5),11);
 assert(!(await $("wireWarning").isVisible()));
 await send(pairs(12,13,5,5),12);
 assert(!(await $("wireWarning").isVisible()));
 assert.equal(await text("lost"),"缺样 1 组");
 await send(pairs(13,15,5,5),14);assert.match(await text("wireWarning"),/A0、A1/);
 assert.match(await text("wireA"),/2 次/);assert.match(await text("wireB"),/2 次/);
 await click("connect");await closed();
 p.once("dialog",d=>d.accept());await click("clear");
 // 即使有效行序号连续，中间多出的 CRC 错行也必须中断连续低值计数。
 await click("connect");
 const low0=pairs(0,2,5,32),low2=pairs(2,3,5,32),low3=pairs(3,5,5,32);
 const badLow=low2.replace(",5,32,",",4,32,");
 const delayed=pairs(5,6,5,32),afterDelay=pairs(6,7,32,32);
 await send(low0+badLow+low2,3);
 assert.match(await text("quality"),/CRC 校验失败 1 行/);
 assert.equal(await text("lost"),"缺样 0 组");
 assert(!(await $("wireWarning").isVisible()));
 assert.match(await text("wireA"),/0 次/);
 await send(low3+delayed.slice(0,-1),5);
 assert.match(await text("wireWarning"),/A0.*疑似断线或对地短路/);
 assert.match(await text("wireA"),/1 次/);
 // 第 5 号帧只缺 LF。静默后到达的 LF 不得将它拼回有效记录。
 await p.waitForTimeout(600);
 await p.waitForFunction(()=>document.getElementById("source").textContent==="串口暂无更新");
 await p.evaluate(s=>emit("\n"+s),afterDelay);
 await p.waitForFunction(()=>data.samples.at(-1).seq===6);
 await untilCount("6");
 assert.equal(await p.evaluate(()=>data.staleFrames),1);
 assert.equal(await text("lost"),"缺样 1 组");
 assert.equal(await text("skipped"),"丢弃 2 行");
 assert.deepEqual(await tableSeq(),[6,4,3,2,1,0]);
 assert(!(await $("wireWarning").isVisible()));
 await click("connect");await closed();
 assert.equal(await exportText("save"),HEADER+"\r\n"+low0+low2+low3+afterDelay);
 await click("checkSave");await click("clear");
 const big=Array.from({length:86400},(_,i)=>{
   if(i===43201)return frame([i*2,i*200,510,512,15,0,1023,0,1023])+"\r\n";
   return line(i*2,i*200,100+i%500,180+i%10);
 }).join("");
 await file("all-gaps.csv",big);
 await untilCount("86,400");
 assert.equal(await text("lost"),"缺样 86,399 组");
 assert.equal(await text("duration"),"04:47:59.8");
 assert.equal(await text("range"),"范围提示 1 组");
 assert.equal(await p.locator("#chart .trigger").count(),1);
 // Every row except the single deliberate spike has identical min and max.
 // All 86,399 transitions are missing a sample, even within the same pixel.
 assert.deepEqual(await p.locator('#chart path[stroke-opacity=".27"]').evaluateAll(
   els=>els.map(el=>(el.getAttribute('d').match(/V/g)||[]).length)),[1,1],
   "缺样两侧的恒定读数不能合成为组内极值线");
 assert.equal(await exportText("save","IMPORT"),HEADER+"\r\n"+big);
 const svgSize=await $("chart").evaluate(svg=>svg.innerHTML.length);
 assert(svgSize<500000,"长记录渲染节点数量失控");
 assert.equal(await p.locator('#chart path[stroke-width="2.2"]').count(),0,"不得跨越缺样连线");
 await click("recent");await click("all");
 for(const width of [320,390,768,1366]){
   await p.setViewportSize({width,height:844});
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth===innerWidth),true);
 }
 await file("excess.csv",big+line(172800,17280000,12,12));
 await p.waitForFunction(()=>document.getElementById("notice").textContent.startsWith("导入失败"));
 assert.equal(await text("total"),"86,400");
 // 每段仅一组。A0 交替出现两个极短范围，A1 每段覆盖全量程。
 // 同列重复点线可以去重，但不能把 A0 两段拼成一条贯穿全量程的线。
 const repeated=Array.from({length:86400},(_,i)=>frame(i%2?
   [i*2,i*200,1,512,13,0,2,0,1023]:[i*2,i*200,1022,512,14,1021,1023,0,1023])+"\r\n").join("");
 await file("repeated.csv",repeated);
 await p.waitForFunction(()=>document.getElementById("notice").textContent.startsWith("已载入 repeated.csv"));
 assert.equal(await text("range"),"范围提示 86,400 组");
 const repeatedSize=await $("chart").evaluate(svg=>svg.innerHTML.length);
 assert(repeatedSize<500000,"同一像素重复绘制相同极值或端点");
 const heights=await p.locator('#chart path[stroke-opacity=".27"]').evaluateAll(els=>els.map(el=>
   Math.max(...Array.from(el.getAttribute("d").matchAll(/M\d+ ([\d.]+)V([\d.]+)/g),m=>Number(m[1])-Number(m[2])))));
 assert(heights[0]>0&&heights[0]<2&&heights[1]>100,"同一像素不应跨缺口合并不同的极值线");
 assert.equal(await exportText("save","IMPORT"),HEADER+"\r\n"+repeated);
 // 处理与超限行在同一包的末组时必须保留整组，不能多记下一帧的开头。
 await click("connect");await p.evaluate(s=>emit(s),big+"172800,");await closed();
 assert.match(await text("notice"),/86,400 组上限/);
 assert.equal(await text("total"),"86,400");
 assert(!(await $("skipped").isVisible()));
 assert.equal(await exportText("save"),HEADER+"\r\n"+big);
 await click("checkSave");
 assert.deepEqual(errors,[]);
 console.log("W01 离线 Chrome、CSV、模拟串口故障和 86,400 组缺样数据回归通过。普通与重复触发趋势图 SVG 长度",svgSize,repeatedSize);
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
