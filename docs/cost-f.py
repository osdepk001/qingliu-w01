"""Render a self-contained F estimate from the canonical 15-column BOM."""
import argparse, csv, json
from decimal import Decimal
from pathlib import Path

HERE=Path(__file__).resolve().parent
PAGE=r'''<!doctype html>
<html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'none'; base-uri 'none'; form-action 'none'">
<title>清流 W01 F · 备料与预算</title>
<style>
:root{--ink:#153344;--mid:#516c78;--accent:#007567;--line:#d6e4e7;--pale:#e6f5f1}
*{box-sizing:border-box}body{margin:0;background:#f2f7f7;color:var(--ink);font:14px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;font-variant-numeric:tabular-nums}
a{color:var(--accent);text-decoration:none;font-weight:600}a:hover{text-decoration:underline;text-underline-offset:4px}
button,input{font:inherit;color:inherit;border:1px solid #bfd2d5;border-radius:8px;background:white;padding:8px 13px}
input{min-width:0}button,summary,label{cursor:pointer}button:hover:enabled{border-color:var(--accent);color:var(--accent)}
button.primary{background:var(--accent);border-color:var(--accent);color:white}button.primary:hover:enabled{background:#025a51;color:white}
button:disabled{opacity:.45;cursor:default}:focus-visible{outline:3px solid #2789c9;outline-offset:2px}h1,h2,p{margin:0}
.wrapper{width:min(94%,1176px);margin:auto}.flex,nav,.actions,.legend,.row,.progress{display:flex;align-items:center;gap:10px;flex-wrap:wrap}.row{justify-content:space-between}
header{background:white;border-bottom:1px solid var(--line)}nav{min-height:66px;gap:20px;padding:10px 0}nav a{font-size:13px}nav a:first-child{font-size:20px;color:var(--ink);display:flex;align-items:center;gap:9px;margin-right:auto}
.logo{width:29px;height:29px}.brand{font-size:12px;font-weight:700;letter-spacing:1px;background:#e0f4ed;padding:4px 9px;border-radius:6px;color:var(--accent)}
main{padding:26px 0 40px}.kicker{font-size:12px;font-weight:650;letter-spacing:1px;color:var(--mid)}h1{font-size:29px;letter-spacing:-.5px}h2{font-size:19px}
.intro{font-size:13px;color:var(--mid);margin-top:6px}.summary{display:grid;grid-template-columns:1fr 1.26fr;border-radius:18px;overflow:hidden;border:1px solid var(--line);margin:18px 0 14px;background:white}
.stats,.share{padding:22px 24px;min-width:0}.stats{background:#12384a;color:white;display:grid;align-content:center;gap:8px}
.stats .kicker{color:#b7d6e2}.big{line-height:1.25;font-size:clamp(31px,4.3vw,47px);font-weight:700;letter-spacing:-1.4px;overflow-wrap:anywhere}
.subtotal{font-size:14px;color:#cae1e9}.subtotal strong{font-size:17px;color:#8fe6d5;overflow-wrap:anywhere}.share label{display:flex;align-items:center;gap:6px;font-weight:600}
input[type=checkbox]{width:18px;height:18px;accent-color:var(--accent);margin:0;flex:none;cursor:pointer}
#bar{display:flex;gap:2px;overflow:hidden;height:11px;border-radius:8px;background:#edf2f3;margin:18px 0}
#bar span{background:var(--tint);flex-basis:0}.legend{display:grid;grid-template-columns:1fr 1fr;gap:9px 24px}
.legend div{display:flex;align-items:center;gap:7px;color:var(--mid);font-size:13px;min-width:0}.legend b{margin-left:auto;overflow-wrap:anywhere;color:var(--ink)}
.legend div::before{content:"";background:var(--tint);width:9px;height:9px;border-radius:3px;flex:none}
.g0{--tint:#326690}.g1{--tint:#6b74bd}.g2{--tint:#008575}.g3{--tint:#ca8337}
.note{padding:2px 0 17px;color:var(--mid);font-size:13px}.note strong{color:#98521b}
.panel{background:white;border:1px solid var(--line);border-radius:16px;overflow:hidden}.pad{padding:19px 21px 12px}.progress{color:var(--mid);font-size:13px}
progress{width:102px;max-width:100%;height:8px;accent-color:var(--accent);border:0;border-radius:8px;overflow:hidden}
progress::-webkit-progress-bar{background:#dae9e8}progress::-webkit-progress-value{background:var(--accent)}
.filters{display:flex;flex-wrap:wrap;gap:7px;margin-top:14px;align-items:center}.filters button{font-size:13px;padding:7px 12px;background:#f3f7f8;color:#435e69;border-color:transparent}
.filters [aria-pressed=true]{color:white;background:#165369}.filters [aria-pressed=true]:hover:enabled{color:white}
.search{display:flex;gap:5px;margin-left:auto;flex:0 1 355px;max-width:100%}.search input{width:100%;font-size:14px}#clear{white-space:nowrap;background:white;border-color:var(--line)}
.status{margin:10px 0 0;color:var(--mid);font-size:12px}.error{color:#a22621;font-weight:600}
table{width:100%;table-layout:fixed;border-collapse:collapse}th,td{vertical-align:top;text-align:left;border-top:1px solid #e2ecee;padding:14px 11px;overflow-wrap:anywhere}
th{background:#f3f7f8;color:#546e79;font-weight:600;padding:10px 11px;font-size:13px}
th:first-child,td:first-child{text-align:center;width:6%}th:nth-child(2){width:24%}th:nth-child(3){width:34%}th:nth-child(4){width:9%}th:nth-child(5){width:13%}
td:last-child,th:last-child{padding-right:22px;text-align:right}td:last-child{font-size:16px;font-weight:650}tbody tr:hover{background:#f8fcfb}
td small,details{display:block;color:var(--mid);font-size:12px;margin-top:4px}.tag{font-size:12px;color:var(--accent);font-weight:600}
details p{margin:5px 0}summary{color:var(--accent)}.price{width:100%;text-align:right;padding:7px 9px}.price[aria-invalid=true]{border:2px solid #bc422d;background:#fff2ec}
tr.done td:nth-child(2){border-left:3px solid #1f9c88}tr.excluded{background:#f3f5f5;color:#607780}
#empty{padding:42px;text-align:center;color:var(--mid)}footer{padding:18px 0;color:var(--mid);font-size:13px}
.print,.mobile{display:none}[hidden]{display:none!important}
@media screen and (max-width:910px){.summary{grid-template-columns:1fr 1.4fr}.legend{gap:9px 14px}.search{margin-left:0;flex:1 1 100%}th:nth-child(5){width:15%}th:nth-child(3){width:30%}td:last-child,th:last-child{padding-right:14px}.share,.stats{padding:18px}td,th{padding:12px 8px}}
@media screen and (max-width:720px){
body{font-size:14px}.wrapper{width:calc(100% - 28px)}nav{gap:9px 16px}nav a:first-child{flex-basis:100%}nav a{font-size:12px}
main{padding-top:18px}h1{font-size:25px}.actions{gap:7px}.actions button{font-size:13px;padding:8px 11px}.summary{grid-template-columns:1fr;margin-top:15px}.stats,.share,.pad{padding:16px}
.legend{gap:8px 16px}.legend div{flex-wrap:wrap;font-size:12px;gap:4px}.progress{gap:6px}
.filters button{padding:7px 9px}.search input,.price{font-size:16px}table,tbody{display:block}thead{display:none}
tr{display:grid;grid-template-columns:1fr minmax(85px,1fr) 1fr;padding:13px 15px;gap:10px;border-top:1px solid var(--line);position:relative}
td{display:block;padding:0;border:0;min-width:0}td:first-child{position:absolute;top:18px;right:18px;width:20px}
td:nth-child(2),td:nth-child(3){grid-column:1/-1}td:nth-child(2){padding-right:30px}td:nth-child(2) b{font-size:16px}
td:nth-child(3){font-size:13px}tr.done td:nth-child(2){padding-left:8px}td:last-child{padding:0}.mobile{display:block;font-size:12px;color:var(--mid);margin-bottom:4px;font-weight:500}
td:nth-child(4),td:last-child{font-size:14px}.price{padding:5px}.search{flex-basis:100%}input[type=checkbox]{width:20px;height:20px}}
@media print{
@page{size:A4 portrait;margin:12mm}body{font-size:9pt;color:black;background:white}.wrapper{width:100%}main{padding:0}
header,.actions,.filters,.status,.price,.progress progress,.share label,#bar,summary,footer,#empty,.intro{display:none!important}
.summary{margin:6px 0;break-inside:avoid}.stats,.share{background:white;color:black;padding:9px}.big{font-size:23pt}.stats .kicker,.subtotal,.subtotal strong{color:black}
.legend{gap:3px 10px}.legend div{font-size:8pt}.note{padding:3px 0;font-size:8pt}.panel{border:0;overflow:visible}.pad{padding:6px 0}
h1{font-size:16pt}h2{font-size:12pt}.print{display:block}tr[hidden]:not(.excluded){display:table-row!important}tr.excluded{display:none!important}thead{display:table-header-group}tr{break-inside:avoid}
th,td,th:last-child,td:last-child{font-size:8pt;padding:5px 3px;text-align:left}td small,.tag{font-size:7.5pt}details{display:none}input[type=checkbox]{display:none}}
</style></head>
<body>
<header><nav class="wrapper" aria-label="项目导航">
<a href="../index.html"><svg class="logo" viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="9" fill="#0a6c65"/><path d="M6 10h9l4 5h7M6 21h7l4-5h9" fill="none" stroke="#d4fff5" stroke-width="2.2"/><circle cx="7" cy="10" r="2.4" fill="white"/><circle cx="25" cy="21" r="2.4" fill="white"/></svg>清流 <span class="brand">W01 F</span></a>
<a href="../testing/fast/index.html">仿真报告</a><a href="../mechanical/fast/assembly.svg">机盒装配图</a><a href="fast-parts.md">选件说明</a><a href="bom-f.csv" download>原始 CSV ↓</a>
</nav></header>
<main class="wrapper">
<div class="row"><div><p class="kicker">独立采集板　/　单套估算</p><h1>备料与预算</h1></div>
<div class="actions"><button id="reset">恢复默认</button><button id="print">打印</button><button class="primary" id="save">导出调整 CSV ↓</button></div></div>
<p class="intro">输入单价后自动重算，已有的工具可填 0。改动和勾选仅保存在当前页面，刷新前请导出。</p>
<section class="summary" aria-label="预算总览">
<div class="stats"><p class="kicker" id="scope">双杯配置 · 含辅助盒</p><p id="total" class="big" aria-live="polite"></p><p class="subtotal">其中无模块干测主机　<strong id="dry"></strong></p></div>
<div class="share"><div class="row"><h2>分组小计</h2><label><input id="aux" type="checkbox" checked>计入辅助盒</label></div>
<div id="bar" aria-hidden="true"></div><div id="legend" class="legend"></div></div>
</section>
<p class="note"><strong>未询价，未试装。</strong> 仅供清水和食盐水教学，禁止接入人体、血液或医疗设备。F 板独立使用，不叠加 D、E 物料。估算未计运费、起订量和人工。</p>
<section class="panel"><div class="pad"><div class="row"><h2>物料清单</h2><div class="progress"><span id="count"></span><progress id="meter" aria-label="已备物料项数"></progress></div></div>
<div class="filters" id="filters"><div class="search"><input type="search" autocomplete="off" id="find" placeholder="查位号、名称、规格或型号" aria-label="搜索物料"><button id="clear">清空</button></div></div>
<p class="status" id="status" role="status"></p><p id="invalid" role="alert" class="error" hidden></p></div>
<noscript>请启用本地 JavaScript 或下载原始物料表。</noscript>
<table><thead><tr><th>已备</th><th>位号与物料</th><th>封装与规格</th><th>数量</th><th>单价（元）</th><th>小计（元）</th></tr></thead><tbody id="items"></tbody></table>
<p hidden id="empty">没有符合条件的物料。可清空搜索或切换分组。</p></section>
<footer>打印与导出包含当前配置的全部物料，不受筛选影响。勾选仅记录备料进度，不扣减预算。装配前核对实物、规格与极性。</footer>
</main>
<script id="data" type="application/json">__BOM__</script>
<script>
"use strict";
const $=id=>document.getElementById(id);
const [header,...rows]=JSON.parse($("data").textContent);
const groups=["F 采集","F 机装","水实验","辅助盒"];
const yuan=c=>"¥"+(c/100).toFixed(2);
const amount=s=>{if(!/^\d{1,6}(?:\.\d{1,2})?$/.test(s))return null;
  const [whole,part=""]=s.split(".");return 100*Number(whole)+Number(part.padEnd(2,"0"));};
const add=(parent,node,text="",cls="")=>{const e=document.createElement(node);e.textContent=text;e.className=cls;parent.append(e);return e};
const totals=groups.map((g,i)=>{
  const mark=add($("bar"),"span","","g"+i);
  const entry=add($("legend"),"div",g,"g"+i);
  return {mark,value:add(entry,"b")};
});
let filter=-1;
const tabs=["全部",...groups].map((label,i)=>{
  const b=document.createElement("button");b.textContent=label;
  b.onclick=()=>{filter=i-1;refresh()};
  $("filters").insertBefore(b,$("filters").lastElementChild);return b;
});
const list=rows.map((r,i)=>{
  const [group,id,name,pack,spec,n,unit,cost,,note,company,model,stock,check]=r;
  const tr=add($("items"),"tr");tr.dataset.ref=id;
  const box=add(tr,"td"),ready=add(box,"input");ready.type="checkbox";ready.setAttribute("aria-label","已备 "+id);
  const tick=add(box,"span","","print");
  const desc=add(tr,"td");add(desc,"div",id+"　·　"+group,"tag");add(desc,"b",name);
  add(desc,"small",[company,model,stock].filter(Boolean).join(" · ")||"按规格选型");
  const col=add(tr,"td");add(col,"div",pack);add(col,"small",spec);
  const fold=add(col,"details");add(fold,"summary","来料核对");add(fold,"p",check);add(fold,"p",note);
  add(col,"small",check,"print");
  const qty=add(tr,"td");add(qty,"span","数量","mobile");add(qty,"b",n+" "+unit);
  const entry=add(tr,"td");add(entry,"span","单价（元）","mobile");
  const input=add(entry,"input","","price");
  input.value=cost;input.inputMode="decimal";input.autocomplete="off";
  input.setAttribute("aria-label",id+" 单价（元）");input.setAttribute("aria-describedby","invalid");
  const fixed=add(entry,"span","","print");
  const last=add(tr,"td");add(last,"span","小计（元）","mobile");const subtotal=add(last,"span");
  input.oninput=ready.onchange=refresh;
  input.onblur=()=>{const c=amount(input.value);if(c!==null)input.value=(c/100).toFixed(2)};
  return {r,tr,ready,tick,input,fixed,subtotal,fold,g:groups.indexOf(group),query:r.slice(0,14).join(" ").toLowerCase()};
});
function refresh(){
  const q=$("find").value.trim().toLowerCase(),aux=$("aux").checked;
  const sum=[0,0,0,0],errors=[],invalid=new Set();
  let count=0,included=0,visible=0;
  for(const item of list){
    const {r,tr,g,input,ready,subtotal,fixed,tick}=item,c=amount(input.value);
    item.use=aux||g!==3;
    tr.classList.toggle("excluded",!item.use);tr.classList.toggle("done",ready.checked&&item.use);
    tr.hidden=(filter>=0&&filter!==g)||!item.query.includes(q);
    if(!tr.hidden)visible++;
    input.disabled=ready.disabled=!item.use;
    const bad=item.use&&c===null;
    input.setAttribute("aria-invalid",String(bad));
    fixed.textContent=c===null?"无效":(c/100).toFixed(2);
    tick.textContent=ready.checked?"☑":"☐";
    if(!item.use){subtotal.textContent="未计入";continue}
    included++;if(ready.checked)count++;
    if(bad){errors.push(r[1]);invalid.add(g);subtotal.textContent="待修改";continue}
    const total=c*Number(r[5]);sum[g]+=total;subtotal.textContent=yuan(total);
  }
  tabs.forEach((b,i)=>b.setAttribute("aria-pressed",String(filter===i-1)));
  $("scope").textContent="双杯配置 · "+(aux?"含辅助盒":"不含辅助盒");
  $("total").textContent=errors.length?"待修改":yuan(sum.reduce((a,b)=>a+b,0));
  $("dry").textContent=invalid.has(0)||invalid.has(1)?"待修改":yuan(sum[0]+sum[1]);
  totals.forEach(({mark,value},i)=>{
    value.textContent=invalid.has(i)?"待修改":i===3&&!aux?"未计入":yuan(sum[i]);
    mark.hidden=errors.length>0||sum[i]===0;
    mark.style.flexGrow=String(sum[i]);
  });
  $("count").textContent="已备 "+count+" / "+included+" 项";$("meter").max=included;$("meter").value=count;
  $("status").textContent="显示 "+visible+" / "+list.length+" 项　·　已计入 "+included+" 项　·　单价最多两位小数";
  $("empty").hidden=!!visible;
  $("invalid").hidden=!errors.length;
  $("invalid").textContent=errors.length?"请检查 "+errors.join("、")+" 的单价，填写 0 至 999999.99。":"";
  $("save").disabled=$("print").disabled=!!errors.length;
}
$("find").oninput=$("aux").onchange=refresh;
$("clear").onclick=()=>{$("find").value="";refresh();$("find").focus()};
$("print").onclick=()=>window.print();
$("reset").onclick=()=>{
  for(const {r,input,ready,fold} of list){input.value=r[7];ready.checked=false;fold.open=false}
  filter=-1;$("find").value="";$("aux").checked=true;refresh();
};
$("save").onclick=()=>{
  refresh();if($("save").disabled)return;
  const records=[[...header,"已备"]];
  for(const {r,input,ready,use} of list){
    if(!use)continue;
    const copy=r.slice(),c=amount(input.value);
    copy[7]=(c/100).toFixed(2);copy[8]=(c*Number(r[5])/100).toFixed(2);
    records.push([...copy,ready.checked?"是":"否"]);
  }
  const quote=s=>'"'+s.replaceAll('"','""')+'"';
  const text=records.map(r=>r.map(quote).join(",")).join("\r\n")+"\r\n";
  const url=URL.createObjectURL(new Blob(["\ufeff",text],{type:"text/csv;charset=utf-8"}));
  const a=document.createElement("a");a.download="W01-F-预算.csv";a.href=url;document.body.append(a);a.click();a.remove();
  setTimeout(()=>URL.revokeObjectURL(url),1500);
};
refresh();
</script></body></html>
'''


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--check',action='store_true')
    args=ap.parse_args()
    with (HERE/'bom-f.csv').open(encoding='utf-8-sig',newline='') as f:
        header,*rows=csv.reader(f)
    if len(rows)!=40 or len(header)!=15 or any(len(r)!=15 or int(r[5])<=0 or
                Decimal(r[7])*int(r[5])!=Decimal(r[8]) for r in rows):
        raise ValueError('Review F BOM shape and subtotals')
    payload=json.dumps([header]+rows,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    page=PAGE.replace('__BOM__',payload)
    file=HERE/'cost-f.html'
    if args.check:
        if file.read_bytes()!=page.encode('utf-8'):
            raise SystemExit('cost-f.html differs from generator or BOM')
    else:
        file.write_text(page,encoding='utf-8')
    print('PASS W01 F estimates page matches 40 rows, 15 columns')


if __name__=='__main__':
    main()
