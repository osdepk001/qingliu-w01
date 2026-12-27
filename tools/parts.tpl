<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src 'self' file:; form-action 'none'; base-uri 'none'">
<title>选件与备料 · 清流 W01 主板 D + 转接板 E</title>
<style>
*{box-sizing:border-box}
:root{--ink:#133841;--grey:#526d72;--mint:#00776b;--line:#d8e5e4;--paper:#f2f7f6}
body{max-width:1480px;margin:auto;padding:0 3.6vw 58px;color:var(--ink);background:var(--paper);font:15px/1.6 -apple-system,BlinkMacSystemFont,"PingFang SC",sans-serif}
h1,h2,p{margin:0}h1{font-size:clamp(26px,3vw,38px);letter-spacing:-.04em;line-height:1.35;margin:10px 0}
h2{font-size:17px;margin-bottom:8px}
a{color:var(--mint);text-underline-offset:4px}nav a{text-decoration:none}
nav,.links,.bar,.line,.hero,.mhead,.smallnav{display:flex;align-items:center;justify-content:space-between;gap:10px}
nav{border-bottom:1px solid var(--line);min-height:72px;padding:12px 0;flex-wrap:wrap}
.links,.bar,.smallnav{flex-wrap:wrap;justify-content:flex-start}
.links{gap:12px 20px}.home{font-weight:700;color:var(--ink);font-size:17px}
.hero{margin:26px 0 24px;gap:14px;align-items:flex-end}.hero p,.muted,small{color:var(--grey)}.eyebrow{font:700 12px ui-monospace,monospace;color:var(--mint);letter-spacing:.09em}
.mark{min-width:150px;font-size:14px;display:grid;gap:7px;color:var(--grey)}progress{accent-color:var(--mint);width:100%;height:9px}
main{display:grid;grid-template-columns:minmax(0,.96fr) minmax(0,1.22fr);gap:clamp(16px,2vw,36px);align-items:start}
aside{position:sticky;top:18px;display:grid;gap:14px}.box,section{background:white;border-radius:18px;border:1px solid var(--line);padding:20px;min-width:0}
button,input{font:inherit;color:inherit}button{background:none;padding:0;border:none;cursor:pointer}button:focus-visible,input:focus-visible,a:focus-visible{outline:3px solid #e49330;outline-offset:2px}
.mhead{font-size:13px;color:var(--grey)}.mhead b{color:var(--ink);font-size:16px}
.pcb{position:relative;aspect-ratio:3/2;overflow:hidden;background:#0b4145;border-radius:5px;margin:15px 0}
.pcb img{display:block;position:absolute;width:111.111111%;height:125%;left:-5.555556%;top:-13.055556%}
.pad{position:absolute;border-radius:4px}
.pad:focus-visible,.pad:hover,.pad.current{background:#ffc15e3d;box-shadow:0 0 0 2px #ffce47,0 0 0 4px #12313480;outline:none}
#picked{font-weight:650;font-size:15px;color:var(--mint);min-height:25px}
.smallnav{margin-top:10px;gap:12px;font-size:14px}
.waternav{border-top:1px solid var(--line);padding-top:12px;margin-top:12px}
.watergrid{display:grid;grid-template-columns:20px repeat(4,minmax(0,1fr));gap:5px;margin:9px 0 4px;align-items:center;text-align:center;font-size:13px;color:var(--grey)}
.watergrid button{background:#f2f7f6;color:#08645c;border:1px solid var(--line);padding:6px 0;border-radius:7px;font-weight:600}
.watergrid button.current,.watergrid button:hover{border-color:#0a635c;background:#0a635c;color:white}
.alert{background:#fff7e7;border-color:#eeddbc;color:#70450e;font-size:14px}
.alert p+p{margin-top:8px}
.filters{background:white;position:sticky;top:0;padding:6px 0 12px;z-index:1;border-bottom:1px solid var(--line)}
.search{display:flex;align-items:center;gap:8px;margin-bottom:12px}
input[type=search]{min-width:0;flex:1;border:1px solid #c5d7d6;background:#f9fbfb;border-radius:10px;padding:10px 13px;font-size:16px}
.search button,.bar button{color:#3d5e64;font-size:14px;border:1px solid var(--line);border-radius:9px;padding:7px 10px}.bar{gap:6px}
.bar button[aria-pressed=true]{color:#fff;background:var(--mint);border-color:var(--mint)}
#status{color:var(--grey);font-size:13px;display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;margin-top:10px}
article{border-bottom:1px solid var(--line);scroll-margin-top:180px}
article.active{background:#eef8f5;border-radius:10px}article:hover{background:#f6faf9}
article.done .ref:before{content:'✓ ';color:var(--mint)}
label{width:25px;display:grid;place-items:center;cursor:pointer}
input[type=checkbox]{width:18px;height:18px;accent-color:var(--mint);cursor:pointer}
.item{flex:1;min-width:0;display:grid;align-items:center;grid-template-columns:22% minmax(0,1fr) auto 20px;gap:10px;padding:13px 4px;text-align:left}
.ref{font-weight:600;color:#09665d;overflow-wrap:anywhere;font-size:14px}
.desc{display:grid;gap:3px;overflow-wrap:anywhere}.qty{white-space:nowrap;font-size:14px}.car{color:#47716f}.active .car{transform:rotate(45deg)}
small{font-size:13px}.detail{padding:0 18px 17px 38px;color:#314f55;font-size:14px;overflow-wrap:anywhere}.detail span{color:var(--mint);font-size:13px}
.detail p{margin:6px 0}.detail b{color:var(--ink)}
.js article:not(.active) .detail{display:none}
footer{padding:16px 0;color:var(--grey);font-size:13px}
@media(max-width:950px){main{grid-template-columns:1fr}aside{position:static;grid-template-columns:1.3fr 1fr}.hero{align-items:start}.filters{position:static}article{scroll-margin-top:10px}.mark{min-width:120px}}
@media(max-width:660px){body{padding:0 12px 40px;font-size:14px}nav{gap:6px}.links{gap:6px 14px;font-size:13px}.hero,aside{display:grid;grid-template-columns:1fr}.hero{margin:17px 0}.box,section{padding:14px}.mark{display:flex;align-items:center;white-space:nowrap}.mark progress{max-width:140px}.item{grid-template-columns:1fr auto 17px;gap:4px 8px}.ref{grid-column:1/4}.detail{padding:0 9px 16px 30px}.line{gap:4px}.bar button{padding:6px 8px;font-size:13px}.mhead{font-size:12px}.mhead b{font-size:15px}.search button{padding:9px 8px}.alert{font-size:13px}}
@media print{body{background:white;padding:0;font-size:10pt}main,aside,.hero{display:block}aside{position:static}.box,section{border:none;padding:0}.pcb{max-width:105mm}nav,.smallnav,.filters,.web,.car,progress{display:none}.js article:not(.active) .detail{display:block}article,.box{break-inside:avoid}.item,.detail,small,.ref,.qty,.detail span{font-size:9pt}.item{padding:6px 0}.detail{padding-bottom:6px}.hero{margin:8px 0}article[hidden]{display:none}}
</style></head>
<body>
<nav><a class="home" href="../index.html">← 清流 W01　·　D + E</a>
<div class="links"><a href="bom.csv" download>物料表 CSV</a><a href="placement.csv" download>主板手装表</a><a href="cost.html">调整预算</a><a href="../guide.html#qa">首件验收</a></div></nav>
<header class="hero"><div><span class="eyebrow">W01　/　02　·　ASSEMBLY</span><h1>选件与备料</h1><p>点板上元件看规格，点清单查位置。只用于清水与食盐水教学，禁止用于人体或血液。</p></div>
<div class="mark"><span id="count">本次核对 0 / 52 行</span><progress id="meter" max="52" value="0"></progress></div></header>
<main><aside>
<div class="box"><div class="mhead"><b>主板顶视图</b><span>USB 朝左　·　90 × 60 mm</span></div>
<div class="pcb"><img src="../electronics/assembly.svg" alt="主板装配示意，右上 J1，右下 J2，灯排在上"><!--pads--></div>
<div id="picked" aria-live="polite">主板 19 个位号　·　E 板 8 个位号</div>
<div class="smallnav"><a href="../mechanical/template.svg">实寸纸模</a><a href="../mechanical/fit.html">试装测算</a><a href="../electronics/pins.csv">逐脚表</a><a href="../guide.html#sourcing">选型依据</a></div>
<div class="waternav"><div class="mhead"><b>E 水样转接板</b><span>48 × 56 mm</span></div>
<div class="watergrid"><span></span><span>主板侧</span><span>偏置</span><span>串联</span><span>模块侧</span><!--water-pads--></div>
<div class="smallnav"><a href="../electronics/water/assembly.svg">E 板装配图</a><a href="../electronics/water/pins.csv">E 板逐脚表</a><a href="../mechanical/water/assembly.svg">干区盒装配图</a></div></div></div>
<div class="box alert"><h2>下单前先核对</h2>
<p><b>J1 / J2 暂缓定型。</b> 候选推荐孔径 1.30 mm，板孔 1.50 mm。核实样件与焊点支撑。水样组需安装 E 板，HB 用 10 kΩ，HS 用 4.7 kΩ，切勿叠装旧偏置线。</p>
<p><b>合并同料。</b> 1 kΩ 电阻板上 3 只，干测另用 2 只。C1/C2 用 4.7 µF，C3/C4 用 100 nF，各 2 只。兼容板需另核对 USB、排母与针序。</p>
<p>所有型号只供选型。未询价或试装。编号不代表库存。资料链接点开才联网，勾选只在本页有效。</p></div>
</aside>
<section aria-label="物料清单"><div class="filters">
<div class="search"><input type="search" id="query" aria-label="搜索物料" placeholder="搜位号、型号、立创编号或名称"><button id="reset">清除筛选</button></div>
<div class="bar" id="filters"><button aria-pressed="true">全部</button><button aria-pressed="false">主板位号</button><button aria-pressed="false">E 板位号</button><button aria-pressed="false">共用主机</button><button aria-pressed="false">干测附件</button><button aria-pressed="false">水实验</button><button aria-pressed="false">辅助盒</button><button aria-pressed="false">未核对</button></div>
<div id="status"><span id="hits" role="status">52 行物料</span><span>印刷时展开筛选结果　·　勾选不代表通过实测</span></div></div>
<noscript>页面已展开全部资料。启用本地 JavaScript 可按位号查找。</noscript>
<div id="entries"><!--entries--></div>
<footer>型号与数量按一套教学样机列出。LED 隔套和辅助盒可按实际配置选配。价格及自备项请在预算页单独调整。</footer></section></main>
<script>
'use strict';
const $=s=>document.querySelector(s),list=s=>Array.from(document.querySelectorAll(s));
const rows=list('article'),pads=list('.pad,.watergrid button'),bar=list('.bar button'),q=$('#query');
let group='全部',active=null;
function select(row,clicked=''){
  active=row;
  for(const r of rows){r.classList.toggle('active',r===row);r.querySelector('.item').setAttribute('aria-expanded',r===row)}
  for(const b of pads)b.classList.toggle('current',row!==null&&b.dataset.index===row.dataset.index);
  $('#picked').textContent=row?(clicked?clicked+'　/　':'')+row.querySelector('.ref').textContent+'　·　'+row.querySelector('b').textContent+(row.dataset.board==='0'?'　·　无独立位号':''):'主板 19 个位号　·　E 板 8 个位号';
}
function filter(){
  const term=q.value.trim().toUpperCase(),refs=term.split(/[\s、,，]+/),exact=refs.every(t=>/^(?:[UCRDJFW]|H[BS])\d{1,2}$/.test(t));
  let n=0,completed=0;
  for(const r of rows){
    const done=r.querySelector('input').checked;
    completed+=Number(done);r.classList.toggle('done',done);
    const matches=group==='全部'||group===r.dataset.group||(group==='未核对'&&!done)||(group==='主板位号'&&r.dataset.board==='1')||(group==='E 板位号'&&r.dataset.board==='2');
    const rs=r.querySelector('.ref').textContent.split(' ');
    const found=exact?r.dataset.board!=='0'&&refs.every(s=>rs.includes(s)):r.textContent.toUpperCase().includes(term);
    r.hidden=!(matches&&found);if(!r.hidden)n++;
  }
  if(active&&active.hidden)select(null);
  if(term&&n===1)select(rows.find(r=>!r.hidden));
  $('#hits').textContent=n?'显示 '+n+' / '+rows.length+' 行':'无匹配项，请清除筛选';
  $('#meter').value=completed;$('#count').textContent='本次核对 '+completed+' / '+rows.length+' 行';
  for(const b of bar)b.setAttribute('aria-pressed',b.textContent===group);
}
function clearFilter(){q.value='';group='全部';filter()}
for(const b of bar)b.onclick=()=>{group=b.textContent;filter()};
q.oninput=filter;$('#reset').onclick=()=>{clearFilter();select(null)};
for(const r of rows){
  r.querySelector('input').onchange=filter;
  r.querySelector('.item').onclick=()=>select(active===r?null:r);
}
for(const b of pads)b.onclick=()=>{
  clearFilter();const r=rows[Number(b.dataset.index)];select(r,b.dataset.ref);
  r.querySelector('.item').focus({preventScroll:true});r.scrollIntoView({block:'center'});
};
document.documentElement.classList.add('js');filter();select(rows.find(x=>x.querySelector('.ref').textContent==='J1 J2'));
</script></body></html>
