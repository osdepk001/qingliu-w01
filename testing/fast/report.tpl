<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'self' file: 'unsafe-inline'; img-src 'self' file:; base-uri 'none'; form-action 'none'">
<title>清流 W01 F · 双路故障实验室</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#173947;background:#f2f6f6;font:15px/1.65 system-ui,"PingFang SC",sans-serif;--blue:#2965b6;--teal:#017b72;--line:#dae5e6;font-variant-numeric:tabular-nums}
main,nav,footer{max-width:1200px;padding:0 4%;margin:auto}header{background:#102e3b;color:#f6ffff}
nav,.row,.legend,.right{display:flex;align-items:center;flex-wrap:wrap;gap:14px}nav,.row{justify-content:space-between}nav{min-height:66px;padding-block:14px}
nav a{color:white;text-decoration:none}.brand{font-weight:700;font-size:18px}.brand b{color:#76ded0;font:600 14px monospace;letter-spacing:2px}
a{color:#006e69;text-underline-offset:4px}h1,h2,h3,p{margin:0}h1{font-size:clamp(27px,4vw,43px);letter-spacing:-.04em;line-height:1.3;margin:9px 0 13px}
h2{font-size:21px}h3{font-size:16px}p{color:#4d6570}small,.meta{color:#56717a;font-size:13px}.kicker{font:650 12px ui-monospace,monospace;letter-spacing:2px;color:var(--teal)}
.intro{margin:30px 0 23px}.grid{display:grid;grid-template-columns:minmax(226px,27%) minmax(0,1fr);gap:18px}
.card,aside{padding:24px;background:white;border:1px solid var(--line);border-radius:17px;min-width:0}.stack{margin-top:18px}
label{display:block;font-weight:600;margin:19px 0 6px}select,button,.file{color:#173947;background:white;border-radius:9px;border:1px solid #c6d7d9;padding:10px 12px;font:inherit;cursor:pointer;max-width:100%;margin:0}
select{width:100%;font-size:14px}button:hover,.file:hover{background:#e7f4f3}button:focus-visible,select:focus-visible,input:focus-visible,.file:focus-within{outline:3px solid #ffb445}
.file{position:relative;overflow:hidden}.file input{position:absolute;inset:0;opacity:0;cursor:pointer;width:100%}
input[type=range]{width:100%;margin:10px 0;accent-color:var(--teal)}output{font-size:19px;font-weight:700;color:var(--teal)}
.note{padding:14px;background:#fcf4e3;color:#744513;border-radius:10px;font-size:14px;margin-top:19px}.num{font:700 40px/1.25 system-ui;color:var(--teal)}
#readout{margin-top:12px;font-size:14px}.legend{margin:8px 0;justify-content:space-between;font-size:13px}.legend strong{font-size:19px;margin-left:6px}
.legend span:before{content:'';display:inline-block;width:9px;height:9px;border-radius:2px;background:currentColor;margin-right:6px}.axis{font-size:12px;fill:#59737c}
canvas{display:block;width:100%;height:250px;margin-top:10px}.summary{background:#e8f5f1;border-radius:10px;padding:12px;color:#144f48;margin-top:12px}
.summary.warn{background:#fff0df;color:#8a490f}.metrics{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
.metrics article{padding:18px 21px;background:#e4eeee;border-radius:13px}.metrics b{font-size:22px;display:block;margin:5px 0}.metrics p{font-size:14px}
#filemsg{font-weight:650;margin:10px 0;overflow-wrap:anywhere}.list{overflow:auto}table{border-collapse:collapse;width:100%;text-align:left;font-size:14px;white-space:nowrap}
td,th{border-bottom:1px solid var(--line);padding:9px}td:last-child{white-space:normal;min-width:160px}th{color:#496976;background:#f5f9fa}
tr.flag td:last-child,#invalid{color:#963b12}#invalid{white-space:pre-wrap;overflow-wrap:anywhere;max-height:158px;overflow:auto}#counter{font-size:14px}
.files{display:flex;flex-wrap:wrap;gap:12px 23px;margin-top:10px}footer{padding-block:26px 42px;color:#496370;font-size:14px}
@media(max-width:780px){.grid,.metrics{grid-template-columns:1fr}.card,aside{padding:17px}aside{display:grid;grid-template-columns:1fr 1fr;gap:0 12px}aside>*{min-width:0}aside h2,aside .wide{grid-column:1/-1}nav,.right{gap:12px}.right{font-size:14px}.legend{gap:6px 12px}canvas{height:225px}.num{font-size:32px}.intro{margin:22px 0}.legend strong{font-size:16px}h2{font-size:19px}}
@media(max-width:380px){main,nav,footer{padding-inline:11px}.card,aside{padding:12px}select{padding:8px 3px}.right{font-size:13px}}
</style></head>
<body><header><nav><a class="brand" href="../../index.html">清流　<b>W01 / F</b></a>
<div class="right"><a href="#capture">F1 帧回放</a><a href="../../docs/cost-f.html">物料预算</a><a href="#files">工程图纸</a></div></nav></header>
<main><section class="intro"><div class="kicker">01　/　PULSE RESPONSE</div><h1>多短的故障会被看见？</h1>
<p>将同一个事件放在 1 毫秒内的 1,000 个起点。改变脉宽，比较 ADC 采样和独立比较器分别能发现多少次。</p>
<div class="note">仅限清水、食盐水教学仿真。未做实物验证。禁止使用实物制造过压、短路或带电接线，严禁接入人体、体液或医疗设备。</div></section>
<div class="grid"><aside><h2>输入条件</h2><div class="wide"><label for="scene">事件</label><select id="scene">
<option value="rail">高值脉冲 · 5 V</option><option value="over">正向过压模型 · 12 V</option>
<option value="open">信号线开路</option><option value="up68">断线 · 68 kΩ 通正极</option>
<option value="mid68">断线 · 68 kΩ 通 1.1 V</option><option value="down68">断线 · 68 kΩ 通地</option>
<option value="mid10">反例 · 10 kΩ 通 1.1 V</option><option value="step">误报对照 · 正常信号阶跃</option><option value="control">稳态对照 · 1.1 V</option></select></div>
<div><label for="side">通道</label><select id="side"><option value="A">A · 先采</option><option value="B">B · 后采</option></select></div>
<div><label for="cap">线缆电容</label><select id="cap"><option value="150">150 pF</option><option value="1000">1 nF</option></select></div>
<div class="wide"><label class="row" for="width">脉宽 <output id="duration"></output></label><input id="width" type="range" min="0" max="13" value="4" step="1">
<div class="row meta"><span>1 µs</span><span>2 ms</span></div></div><p class="wide" id="readout"></p></aside>
<section class="card"><div class="row"><h2>两种判断合并</h2><div aria-live="polite"><span class="num" id="either"></span> / 1,000</div></div>
<div class="legend"><span style="color:#275cab">仅看 ADC<strong id="adc"></strong></span><span style="color:#007669">仅看比较器<strong id="cmp"></strong></span><span style="color:#a15215">均未命中<strong id="miss"></strong></span></div>
<canvas id="chart" role="img" aria-label="14 档脉宽下，两种方法各自命中的起点数"></canvas>
<div class="meta">横轴按 14 档脉宽排列，刻度间隔不等值。纵轴为命中起点数。两条曲线可能重合，不能相加。</div>
<div id="message" class="summary"></div></section></div>
<section class="metrics stack">
<article><h3>激励差值 · ADC 计数</h3><b id="delta"></b><p>该输入的稳态端点，不含额外 ±8 计数。任一对差值 ≤25 或 ≥120 即提示。</p></article>
<article><h3>两路同时正向过压</h3><b id="clamp"></b><p>供电 4.5 V 时保护节点的条件上界。仅对模型中的正向输入成立。</p></article>
<article><h3>正常模块稳态负载</h3><b>吸收约 15.1 µA</b><p>最大输出约 6.63 µA。两者都不含线缆充放电，实际驱动能力待测。</p></article></section>
<section class="card stack" id="capture"><div class="kicker">02　/　F1 RECORDS</div>
<div class="row"><h2>独立固件帧回放</h2><div class="right"><button id="reset">恢复仿真</button><label class="file">导入 F1 文件<input id="file" type="file" accept=".csv,.txt" aria-label="导入 F1 文件"></label></div></div>
<p>下表来自单独的固件测试，与上方扫相图独立。每组 40 对样本。时标由组号计算，比较器位只能表示发生过事件。仅本地读取，最多 8 MiB、10 万行。</p>
<div id="filemsg" role="status"></div><div id="invalid"></div>
<div class="list"><table><thead><tr><th>段 / 组</th><th>时标 ms</th><th>A 峰值</th><th>A 差值</th><th>B 峰值</th><th>B 差值</th><th>提示</th></tr></thead><tbody id="frames"></tbody></table></div>
<div class="row stack"><label style="margin:0"><input id="only" type="checkbox"> 只看有提示的组</label><div class="right"><button id="prev">上一页</button><span id="counter"></span><button id="next">下一页</button></div></div></section>
<section class="card stack" id="files"><h2>F 独立板与机盒</h2><p>F 使用独立电路、固件与记录格式，不能与 D 主板、E 转接板混接。下列图纸可单独打开。</p>
<div class="files"><a href="../../electronics/fast/W01F_LCEDA_Std.zip">嘉立创标准版联合包</a><a href="../../electronics/fast/schematic.svg">原理图</a><a href="../../electronics/fast/pcb.svg">布线图</a><a href="../../electronics/fast/assembly.svg">PCB 装配</a><a href="../../mechanical/fast/assembly.svg">机盒装配</a><a href="../../docs/bom-f.csv">完整物料表</a><a href="avr/simulated_f.csv">仿真 CSV</a><a href="../../guide.html#fast">假设和漏检边界</a></div></section></main>
<footer>清流 W01 F　/　离线仿真 · 不监测真实设备 · 不能依据未触发提示判断线路完整。</footer>
<script src="decoder.js"></script>
<script id="dataset" type="application/json">@@STUDY@@</script>
<script>
'use strict';
const get=id=>document.getElementById(id), data=JSON.parse(get('dataset').textContent);
const notes={
  control:'正常对照。保持 1.1 V、1 kΩ 的输入源。',open:'移除信号源，保留线缆和输入电容。',rail:'将信号源替换为 5 V、100 Ω。',over:'12 V、100 Ω 的纯仿真故障源。严禁在实物重现。',
  mid68:'断线后，68 kΩ 通向与原信号相同的电压。',up68:'断线后，68 kΩ 通向 5 V。',down68:'断线后，68 kΩ 通向地。',mid10:'寄生通路很强，可能呈现完整线路的响应。',step:'1.1 V 变成 2.3 V 后复原，全程没有断线。'
};
function refresh(){
 const name=get('scene').value,key=get('side').value+get('cap').value,i=+get('width').value;
 const series=data.pulse.results[name][key], widths=Object.keys(series), w=widths[i];
 const [a,b,c]=series[w],contrast=['step','control'].includes(name);
 get('duration').textContent=w+' µs';get('width').setAttribute('aria-valuetext',w+' 微秒');
 get('readout').textContent=notes[name];get('adc').textContent=a;get('cmp').textContent=b;
 get('either').textContent=c;get('miss').textContent=contrast?'—':1000-c;
 const target=get('message');target.classList.toggle('warn',contrast?c>0:c<1000);
 target.textContent=contrast?'对照组有 '+c+' 个起点出现提示。快速变化可能被当作异常。':
  (c===1000?'这一组起点全部命中。其它波形和实物可能不同。':'有 '+(1000-c)+' 个起点漏检。')+' 比较器额外覆盖 '+(c-a)+' 个起点。';
 const dc=data.dc.cases[name]||data.dc.cases.normal;
 get('delta').textContent=dc.delta.join(' – ');
 get('clamp').textContent='≤ '+data.dc.positive_bound[0].peak_p_V.toFixed(3)+' V';
 const canvas=get('chart'),ctx=canvas.getContext('2d'),W=canvas.clientWidth,H=canvas.clientHeight,dpr=window.devicePixelRatio||1;
 canvas.width=Math.round(W*dpr);canvas.height=Math.round(H*dpr);ctx.scale(dpr,dpr);
 const x=j=>37+j*(W-59)/13,y=v=>H-32-v*(H-53)/1000;
 ctx.font='12px system-ui';ctx.textAlign='right';ctx.fillStyle='#506973';
 for(let v of [0,250,500,750,1000]){
   ctx.fillText(v,32,y(v)+4);ctx.strokeStyle='#dfebeb';ctx.beginPath();ctx.moveTo(37,y(v));ctx.lineTo(W-15,y(v));ctx.stroke()
 }
 ctx.textAlign='center';ctx.fillStyle='#506973';
 widths.forEach((s,k)=>{if(W>570||[0,3,6,9,13].includes(k))ctx.fillText(s,x(k),H-7)});
 ctx.strokeStyle='#a7b89c';ctx.lineWidth=1.5;ctx.setLineDash([4,3]);ctx.beginPath();ctx.moveTo(x(i),y(0));ctx.lineTo(x(i),y(1000));ctx.stroke();
 [0,1].forEach(ch=>{
   ctx.strokeStyle=ch?'#007669':'#275cab';ctx.lineWidth=ch?2.5:3;ctx.setLineDash(ch?[6,3]:[]);ctx.beginPath();
   widths.forEach((s,k)=>ctx.lineTo(x(k),y(series[s][ch])));ctx.stroke();
   ctx.setLineDash([]);widths.forEach((s,k)=>{ctx.beginPath();ctx.arc(x(k),y(series[s][ch]),i===k?5:2.6,0,Math.PI*2);ctx.fillStyle='white';ctx.fill();ctx.stroke()})
 });
}
for(const id of ['scene','cap','side','width'])get(id).addEventListener('input',refresh);
window.addEventListener('resize',refresh);refresh();
let records=[],page=0,version=0;
function render(){
 const rows=get('only').checked?records.filter(r=>r.warnings.length):records;
 const total=Math.max(1,Math.ceil(rows.length/8));page=Math.max(0,Math.min(page,total-1));
 get('prev').disabled=page===0;get('next').disabled=page===total-1;
 get('counter').textContent=(page+1)+' / '+total;get('frames').replaceChildren();
 for(const r of rows.slice(page*8,page*8+8)){
   const tr=document.createElement('tr');if(r.warnings.length)tr.className='flag';
   for(const v of [r.segment+' / '+r.seq,r.ms,r.pa,r.dna+' … '+r.dxa,r.pb,r.dnb+' … '+r.dxb,r.warnings.join(' · ')||'—']){
     const cell=document.createElement('td');cell.textContent=v;tr.append(cell)}
   get('frames').append(tr)
 }
}
function load(text,source){
 const {rows,stats,errors}=W01F.parse(text);
 records=rows;page=0;get('only').checked=false;render();
 get('filemsg').textContent=source+'　'+stats.segments+' 段 · '+stats.accepted+' 组 · '+stats.warnings+' 组提示 · '+stats.gaps+' 处中断 · '+stats.errors+' 项错误';
 get('invalid').textContent=errors.join('\n')
}
get('only').onchange=()=>{page=0;render()};get('next').onclick=()=>{page++;render()};get('prev').onclick=()=>{page--;render()};
get('reset').onclick=()=>{version++;load(data.csv,'AVR8js 合成数据')};
get('file').onchange=async e=>{
 const f=e.target.files[0];if(!f)return;
 const id=++version;e.target.value='';
 try{if(f.size>8388608)throw Error('超过 8 MiB');
    const bytes=new Uint8Array(await f.arrayBuffer());if(id!==version)return;
    if(bytes.some(v=>v>127))throw Error('仅接收 ASCII 的 F1 文件');
    load(new TextDecoder().decode(bytes),'本地导入 · 来源待核')
 }catch(err){if(id===version)get('invalid').textContent='未替换现有数据。'+err.message}
};
get('reset').click();
</script></body></html>
