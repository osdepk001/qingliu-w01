// Optional build step. Generated guide.html is independent of Node.js.
const fs = require('node:fs'), path = require('node:path');
const {marked} = require('marked');
const root = path.resolve(__dirname,'..');
const items = [
 ['testing/fast/README.md','F 边界与回放','fast'],
 ['electronics/fast/README.md','F 采集板','fastPCB'],
 ['firmware/fast/README.md','F 独立固件','fastFW'],
 ['mechanical/fast/README.md','F 机盒','fastBox'],
 ['docs/fast-parts.md','F 备料','fastParts'],
 ['electronics/README.md','嘉立创工程','eda'],
 ['electronics/water/README.md','E 转接板','adapter'],
 ['testing/water/README.md','E 读数边界','waterE'],
 ['mechanical/water/README.md','E 独立盒','waterCase'],
 ['docs/sourcing.md','选件依据','sourcing'],
 ['docs/electronics.md','接线与干测','hardware'],
 ['docs/analog.md','电气核算','analog'],
 ['testing/analog/harness.md','D 旧线束对照','harness'],
 ['firmware/README.md','采集固件','firmware'],
 ['dashboard/README.md','观察与导出','display'],
 ['mechanical/README.md','打印与装配','case'],
 ['docs/qa.md','首件验收','qa'],
 ['docs/water-lab.md','双杯实验','water'],
 ['docs/roadmap.md','成本研究','study']
];
const nav=items.map(([f,n,id],i)=>'<a href="#'+id+'">'+String(i+1).padStart(2,'0')+'　'+n+'</a>').join('');
const sheets=items.map(([f,n,id])=>{
 const body=marked.parse(fs.readFileSync(path.join(root,f),'utf8'),{walkTokens(t){
  if(!['link','image'].includes(t.type))return;
  if(/^https:/.test(t.href))return;
  const file=path.posix.join(path.posix.dirname(f),t.href);
  const other=items.find(i=>i[0]===file);
  t.href=other?'#'+other[2]:file;
 }});
 return '<section id="'+id+'">'+body.replace(/<table>/g,'<div class="table"><table>').replace(/<\/table>/g,'</table></div>')+'</section>';
}).join('');
const prefix=`<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src 'self' file:"><title>清流 W01 · 工程手册</title><style>
*{box-sizing:border-box}html{scroll-padding:24px}body{margin:auto;max-width:1250px;padding:24px 3vw;color:#14343f;background:#f6f9f9;font:16px/1.84 -apple-system,BlinkMacSystemFont,'PingFang SC',sans-serif;display:grid;grid-template-columns:190px minmax(0,1fr);gap:34px}
a{color:#006e69;text-underline-offset:4px}nav{position:sticky;top:16px;align-self:start;display:grid;gap:8px;max-height:calc(100vh - 32px);overflow:auto}nav a{font-size:15px;text-decoration:none}nav a:first-child{font-weight:bold;font-size:19px;margin-bottom:12px}section{margin:0 auto 28px;padding:32px 4%;background:white;border:1px solid #dce7e7;border-radius:18px}h1{line-height:1.4;margin-top:0;font-size:27px}h2{font-size:21px;margin-top:34px}h3{font-size:17px}img{width:100%;height:auto}.table,pre{overflow:auto}table{border-collapse:collapse;font-size:15px;width:100%}th,td{border-bottom:1px solid #dce7e7;vertical-align:top;text-align:left;min-width:110px;padding:10px 9px;overflow-wrap:anywhere}th,code,pre{background:#eff5f4}pre{font-size:14px;padding:14px;border-radius:9px;line-height:1.55}li{margin-top:6px}ol,ul{padding-left:1.5em}
input,select{min-width:0;max-width:100%;border:1px solid #a1bfb9;border-radius:6px;font:inherit;padding:4px 6px;color:#123841;background:#f5faf9}input:focus,select:focus{outline:2px solid #007973}#qa td:has(input){min-width:140px}#qa td:has(select){min-width:105px}#qa input{width:100%}a,code,h1,h2,h3,p{overflow-wrap:anywhere}pre code{overflow-wrap:normal}@media(max-width:840px){body{display:block;font-size:15px}nav{position:static;max-height:none;display:flex;flex-wrap:wrap;gap:6px 16px;margin-bottom:22px}nav a:first-child{width:100%}h1{font-size:22px}section{padding-top:18px}}
@media print{main:has(#qa:target) section:not(#qa){display:none}#qa:target{break-before:auto}body{display:block;padding:0;background:white;font-size:10pt}nav{display:none}section{border:none;break-before:page;padding:0}section:first-child{break-before:auto}.table{overflow:visible}table{font-size:9pt;table-layout:fixed}th,td,#qa td:has(input),#qa td:has(select){min-width:0;padding:4px}#qa table{table-layout:auto}#qa input,#qa select{font-size:8pt;min-width:0;padding:0}input{font-family:monospace}tr,pre,h1,h2,h3{break-inside:avoid}pre{white-space:pre-wrap}h1,h2,h3{break-after:avoid}}
</style></head><body><nav><a href="index.html">← 清流 W01</a>`;
fs.writeFileSync(path.join(root,'guide.html'),prefix+nav+'</nav><main>'+sheets+'</main></body></html>');
