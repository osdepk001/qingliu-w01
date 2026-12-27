<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src 'self' file:">
<title>清流 W01 · E 转接板故障回放</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#102e39;background:#f0f5f4;font:15px/1.65 -apple-system,BlinkMacSystemFont,"PingFang SC",sans-serif;font-variant-numeric:tabular-nums}
main{width:min(1110px,94%);margin:auto;padding-bottom:32px}nav,.row,.controls,.metrics,.foot{display:flex;align-items:center;gap:12px;flex-wrap:wrap}nav,.row,.foot{justify-content:space-between}a{color:#00685f;text-underline-offset:4px;font-weight:600}nav{padding:19px 0}nav a{text-decoration:none}header{background:#0d3441;color:#edfbfa;padding:clamp(20px,4vw,40px);border-radius:21px}small,.sub{font-size:13px}.kicker{color:#91e4cf;font-weight:650;letter-spacing:.13em}h1{font-size:clamp(24px,4vw,37px);line-height:1.28;margin:10px 0}p{margin:6px 0}header p{color:#d3e9eb;max-width:820px}h2{font-size:19px;line-height:1.5;margin:0}
section,article{background:white;border:1px solid #d8e5e3;border-radius:18px;padding:clamp(14px,2.5vw,26px);min-width:0}section,.cards{margin-top:16px}
.controls{gap:7px;margin:17px 0}button{font:inherit;font-size:14px;border-radius:9px;padding:8px 12px;background:#edf4f3;color:#24484b;border:1px solid transparent;cursor:pointer;min-height:40px}button[aria-pressed=true]{color:white;background:#08746b}button:hover{border-color:#08746b}button:focus-visible,input:focus-visible{outline:3px solid #d58c29;outline-offset:3px}
.metrics{display:grid;grid-template-columns:repeat(3,1fr)}.metric{background:#f1f7f6;border-radius:12px;padding:13px 16px}.metric strong{display:block;color:#066c60;font-size:clamp(18px,2.1vw,25px)}.metric span,.sub,.foot,small{color:#52686d}
#plot{display:block;width:100%;height:clamp(240px,27vw,310px);margin-top:10px;cursor:crosshair}
text{fill:#556d74;font:12px -apple-system,sans-serif}#cursor{accent-color:#007367;cursor:pointer;margin:3px 0 12px;width:100%}.tag{color:#03685a;background:#dcf3ed;padding:5px 10px;border-radius:7px;font-weight:600}.tag.on{color:#973d13;background:#ffeadc}.explain{margin-top:14px;padding:12px 15px;background:#faf6e9;border-left:3px solid #e7b453;color:#6b4b16;border-radius:6px}.cards{display:grid;grid-template-columns:1fr 1fr;gap:16px}img{display:block;width:100%;height:220px;object-fit:contain;margin:12px auto}.foot{font-size:14px;margin-top:18px}
@media(max-width:700px){.cards{grid-template-columns:1fr}.metric{padding:9px 6px}.metric span{font-size:12px}.metrics{gap:5px}.metric strong{font-size:16px}.controls button{flex:auto;padding:7px}.sub{font-size:12px}main{width:95%}.foot{gap:8px}}
@media print{body{background:white}header{background:white;color:#102e39;border:1px solid #bbb}header p,.kicker{color:#102e39}.controls button[aria-pressed=false],#cursor{display:none}.cards{break-before:page}}
</style></head><body>
<main><nav><a href="../../index.html">← 清流 W01</a><div class="controls" style="margin:0"><a href="../index.html">D 版对照</a><a href="../../dashboard/index.html">观察台</a></div></nav>
<header><div class="kicker">水样附件 E　/　离线模拟</div><h1>断线以后，读数会落在哪里？</h1>
<p>在旧线束的特定工作点，断线前后都读到 176。改用 10 kΩ 偏置后，同一信号由 346 变为 610。切换故障，拖动时间轴，查看一组越界和持续提示之间的差别。</p></header>
<section>
<div class="row"><h2>七种输入变化</h2><span class="sub">A0 通道　·　每组 16 个保留样本</span></div>
<div class="controls" id="choices" aria-label="选择模拟条件"></div>
<div class="metrics">
<div class="metric"><span>故障稳态包络</span><strong id="bounds"></strong></div>
<div class="metric"><span>首次越界组</span><strong id="first"></strong></div>
<div class="metric"><span>持续提示组</span><strong id="confirm"></strong></div></div>
<svg id="plot" role="img" aria-label="模拟组均值和最小值至最大值，横轴为组起点对应的时间，纵轴为 ADC 计数"></svg>
<div class="row sub"><span>实线为均值，竖线为极值范围</span><span>浅橙底为故障时段，虚线为门限</span></div>
<input id="cursor" type="range" min="0" max="25" value="10" aria-label="定位到采样组">
<div class="row" aria-live="polite"><strong id="point"></strong><span id="state" class="tag"></span></div>
<div id="why" class="explain"></div>
<p class="sub">时间以本段第一组起点为零，故障在 0.5 秒出现，1.7 秒恢复。提示组的时间显示组起点，黄灯与串口在完成采样后才更新。包络包含容差和误差，折线只展示一条名义轨迹。</p>
</section>
<div class="cards">
<article><h2>电路　·　两路分别偏置</h2><a href="../../electronics/water/assembly.svg"><img src="../../electronics/water/assembly.svg" alt="E 转接板四组三芯焊线与电阻位置"></a>
<p>W1、W2 接主板。W3、W4 接模块。原 D 主板保留，E 板代替旧水样线上的偏置接头。</p>
<div class="foot"><a href="../../electronics/water/pcb.svg">PCB</a><a href="../../electronics/water/schematic.svg">原理图</a><a href="../../electronics/water/W01E_LCEDA_Std.zip">嘉立创联合包</a></div></article>
<article><h2>装配　·　独立干区盒</h2><a href="../../mechanical/water/assembly.svg"><img src="../../mechanical/water/assembly.svg" alt="E 转接板独立盒尺寸与走线"></a>
<p>盒体与盖板单独打印，四束线独立固定。模型未进行实物试装，外壳不防水。</p>
<div class="foot"><a href="../../mechanical/water/water_case.stl">盒体 STL</a><a href="../../mechanical/water/water_lid.stl">盒盖 STL</a><a href="../../docs/parts.html">物料表</a></div></article>
</div>
<section><h2>仍可能漏报的情况</h2>
<p>回板线断开后，68 kΩ 的寄生通路可使稳态读数停在 236。短暂故障可能在达到门限前消失。未核实传感器输出驱动能力前，保留无模块干测。读数不能证明电路完好。</p>
<p class="sub">仅限清水、食盐水教学。全部数据为模拟值。禁止实物短接、异常加压或接入人体、动物、血液、医疗设备。</p>
<div class="foot"><a href="../../guide.html#waterE">模型条件与反例</a><a href="simulated_water.csv" download>188 组合成 CSV</a><a href="emulation.json">模拟器记录</a></div></section>
</main>
<script>
'use strict';
const data=@@DATA@@;
const descriptions={
 sig_open:['SIG 断开','偏置仍由本路正极供电，断开后电压上升，触发高端提示。相近读数也可能来自输出源阻过高。'],
 return_open:['回板线断开','输入电容通过主板下拉电阻放电。读数降低需要时间，短暂断开仍可能漏检。'],
 return_4700k:['寄生 4.7 MΩ','额外导电通路可以把残余读数抬到 6。旧门限是 5，E 版把低端门限上移至 120。'],
 return_4000k:['寄生 4 MΩ','漏电使开路后的电压无法完全回到零，模型中仍能触发低端提示。'],
 return_220k:['寄生 220 kΩ','本例已接近低端门限。寄生电阻继续减小时，故障读数可能进入窗口。'],
 rail:['IN 接近正极','板上分压让读数达不到 1018。E 版超过 559 即标高端，达到 720 时另提示异常高值。此功能不能保护输入免受过压。'],
 ground:['输入为零','读数也可能来自供电异常或接地问题，不能单凭低端提示定位断点。']
};
const by=id=>document.getElementById(id);
let active=0,at=10,left=40,width=0;
function render(){
 const d=data[active],v=d.rows[at];
 const stamp=i=>(i/10).toFixed(1)+' 秒';
 by('bounds').textContent=d.limits.join('–');
 by('first').textContent=stamp(d.rows.findIndex(r=>r[4]));
 by('confirm').textContent=stamp(d.start);
 by('point').textContent='第 '+v[0]+' 号组 · '+stamp(at)+' · 均值 '+v[2]+'（'+v[1]+'–'+v[3]+'）';
 const ongoing=at>=d.start&&at<d.end;
 const status=ongoing?(v[4]?'持续越界':'等待连续三组恢复'):v[4]?'本组越界':at===d.end?'连续三组回窗':'本组未越界';
 by('state').textContent=status;
 by('state').classList.toggle('on',!!v[4]||ongoing);
 by('why').textContent=descriptions[d.id][1];
 const svg=by('plot'),w=svg.clientWidth,h=svg.clientHeight;
 width=w-left-18;
 const x=i=>left+width*i/25,y=v=>h-30-(h-52)*v/1023;
 let s='<rect x="'+x(5)+'" y="22" width="'+(x(17)-x(5))+'" height="'+(h-52)+'" fill="#fff2e5"/>';
 for(const v of [0,120,560,720,1023]){
  s+='<path d="M'+left+' '+y(v)+'H'+(w-18)+'" stroke="'+(v%1023?'#bca893':'#d0dddb')+'" stroke-dasharray="4 4"/><text text-anchor="end" x="34" y="'+(y(v)+4)+'">'+v+'</text>';
 }
 for(let i=0;i<=25;i+=5)s+='<text text-anchor="middle" x="'+x(i)+'" y="'+(h-9)+'">'+(i/10).toFixed(1)+'</text>';
 s+='<path fill="none" stroke="#076d65" stroke-width="2.6" d="'+d.rows.map((r,i)=>(i?'L':'M')+x(i)+' '+y(r[2])).join(' ')+'"/>';
 d.rows.forEach((r,i)=>{const c=r[4]?'#c95318':'#076d65';s+='<path d="M'+x(i)+' '+y(r[1])+'V'+y(r[3])+'" stroke="'+c+'" stroke-width="3"/><circle cx="'+x(i)+'" cy="'+y(r[2])+'" r="3" fill="'+c+'"/>'});
 svg.innerHTML=s+'<path d="M'+x(at)+' 12V'+(h-30)+'" stroke="#29435a" stroke-width="1.3"/><circle cx="'+x(at)+'" cy="'+y(v[2])+'" r="6" fill="white" stroke="#0d3441" stroke-width="3"/>';
}
data.forEach((d,i)=>{
 const b=document.createElement('button');b.textContent=descriptions[d.id][0];b.setAttribute('aria-pressed',String(!i));
 b.onclick=()=>{active=i;[...by('choices').children].forEach((btn,j)=>btn.setAttribute('aria-pressed',String(i===j)));render()};
 by('choices').append(b);
});
by('cursor').oninput=e=>{at=Number(e.target.value);render()};
by('plot').onclick=e=>{at=Math.max(0,Math.min(25,Math.round((e.clientX-by('plot').getBoundingClientRect().left-left)*25/width)));by('cursor').value=at;render()};
window.addEventListener('resize',render);render();
</script></body></html>
