<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none';script-src 'unsafe-inline';style-src 'unsafe-inline';base-uri 'none';form-action 'none'">
<title>清流 W01 Rev D · 信号与装配仿真报告</title>
<style>
:root{--ink:#12353a;--muted:#496569;--line:#d5e4e2;--green:#007569;--blue:#485bb7;--soft:#eef6f4;--amber:#84510b}
*{box-sizing:border-box}html{scroll-padding:18px}body{margin:0;background:#f3f7f6;color:var(--ink);font:15px/1.68 -apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif;font-variant-numeric:tabular-nums}
main,nav,footer{width:min(1180px,93%);margin:auto}
a{color:var(--green);text-underline-offset:4px}a:hover{text-decoration-thickness:2px}a:focus-visible,button:focus-visible,input:focus-visible,summary:focus-visible{outline:3px solid #1c84bc;outline-offset:3px}
nav,.links,.between,.key,.toggle,.details,.readout,.chartHead{display:flex;align-items:center;gap:10px 16px;flex-wrap:wrap}nav,.between,.chartHead,.readout{justify-content:space-between}
nav{padding:20px 0}nav a{text-decoration:none;font-weight:600}.links{font-size:14px}.brand{color:var(--ink);font-size:17px}h1,h2,h3,p{margin:0}h1,h2,h3{line-height:1.4}h1{font-size:clamp(26px,3.3vw,38px);margin:14px 0 8px;letter-spacing:-.035em}h2{font-size:22px;letter-spacing:-.02em}h3{font-size:16px}p,small{color:var(--muted)}p+p,h3+p,.links+p,h2+p,.chartHead+p{margin-top:7px}
header{background:linear-gradient(115deg,#12393f,#135750);color:white;padding:26px 32px 23px;border-radius:18px}
header p{color:#d9f0ea;max-width:875px;font-size:16px}
.overline{font:650 12px/1.5 ui-monospace,monospace;letter-spacing:.11em;color:#a1e5d7}
.tag{background:#fcebd0;color:#74470a;padding:4px 11px;border-radius:30px;font-weight:600;font-size:13px}
.metrics,.side,.pair,.four{display:grid;gap:18px;grid-template-columns:repeat(4,minmax(0,1fr))}
.metrics{margin-top:22px;border-top:1px solid #ffffff35;padding-top:17px}.metrics span{font-size:13px;color:#bee1db}.metrics b{font-size:25px;line-height:1.25;display:block}
.four{gap:12px;margin:15px 0 26px}.four a,.panel,section{min-width:0;border-radius:15px;background:white;border:1px solid var(--line);padding:22px}.four a{padding:13px 16px;text-decoration:none;color:var(--ink);font-weight:650}.four a:hover{border-color:var(--green);background:#fbfffe}.four small{display:block;font-weight:400;margin-top:3px}.num{color:var(--green);font:600 13px ui-monospace,monospace;letter-spacing:.05em;margin-right:8px}
.side{grid-template-columns:minmax(0,1.62fr) minmax(0,1fr)}.pair{grid-template-columns:repeat(2,minmax(0,1fr))}.pair>*{min-width:0}
section,section .links,.mt{margin-top:18px}.sectionIntro{max-width:940px}.line{border-top:1px solid var(--line);padding-top:14px;margin-top:14px}
.toggle{padding:4px;background:var(--soft);border-radius:10px;gap:3px}button{border:0;background:transparent;cursor:pointer;font:inherit;font-size:14px;font-weight:600;border-radius:7px;color:var(--ink);padding:5px 13px}button[aria-pressed=true]{background:var(--green);color:white}
.key{font-size:13px;margin-top:12px}.key span:before{content:"";display:inline-block;background:var(--blue);border-radius:3px;width:20px;height:4px;margin:0 6px 3px 0}.key span+span:before{background:var(--green)}
svg{width:100%;display:block;overflow:visible;margin:10px 0}svg text{fill:#50676c}#chart{touch-action:pan-y;cursor:crosshair}.fig,summary{font-size:14px}.readout{font-weight:600;gap:6px}.readout b{font-size:24px;margin-left:3px}.old{color:var(--blue)}.new{color:var(--green)}
input[type=range]{accent-color:var(--green);width:100%;margin:10px 0 14px;cursor:ew-resize}
.impact{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:15px 0}
.tile{background:var(--soft);border-radius:10px;padding:13px;font-size:14px}.tile b{display:block;font-size:25px;line-height:1.45;color:var(--green)}.tile b.old{color:var(--blue)}.tile em{font-style:normal;color:#7d9495;font-weight:400}
.note{color:#724c1d;background:#fff6e7;border-left:3px solid #d89636;padding:12px 15px;margin-top:13px;border-radius:0 8px 8px 0;font-size:14px}
.wide{overflow:auto;margin:10px 0}table{width:100%;border-collapse:collapse;font-size:14px;white-space:nowrap}th,td{text-align:right;padding:8px;border-bottom:1px solid #e1ebe9}td:first-child,th:first-child{text-align:left}th{font-weight:500;background:#f4f8f7;color:var(--muted)}td:last-child{font-weight:600}tbody tr:hover{background:#f2faf8}
details{margin-top:14px;padding:12px 14px;border-radius:10px;background:#f6f9f8}summary{cursor:pointer;color:var(--green);font-weight:600}details table{background:white}code{font-size:.92em;overflow-wrap:anywhere}
.gain{display:grid;grid-template-columns:100px minmax(0,1fr) 64px;gap:10px;align-items:center;font-size:14px;margin-top:11px}.gain>span:last-child{text-align:right;font-weight:600}.track{background:#e8efef;border-radius:4px;height:11px;overflow:hidden}.track i{height:100%;display:block;background:var(--green)}.gain:first-child i{background:var(--blue)}.gain:last-child i{background:#b67417}
footer{color:var(--muted);padding:20px 0 40px;font-size:14px}.mono{font:600 13px/1.6 ui-monospace,monospace}
@media(max-width:960px){.side,.pair{grid-template-columns:minmax(0,1fr)}.four,.metrics{grid-template-columns:1fr 1fr}.panel,section{padding:19px}.pair{gap:20px}.impact .tile{padding:13px 16px}}
@media(max-width:580px){main,nav,footer{width:calc(100% - 24px)}nav{gap:6px;padding:13px 0}.links{gap:6px 12px;font-size:13px}header,.panel,section{padding:15px;border-radius:13px}header p{font-size:15px}h1{font-size:25px}h2{font-size:19px}.metrics{gap:12px;margin-top:15px;padding-top:14px}.metrics b{font-size:21px}.metrics span{font-size:12px}.four{gap:8px;margin:10px 0 15px}.four a{padding:10px 9px;font-size:14px}.num{font-size:12px;margin-right:5px}.four small{font-size:12px;line-height:1.45}.side{gap:12px}.toggle{gap:1px}button{padding:6px 11px}.readout{font-size:13px}.readout b{font-size:20px}.key{gap:3px 10px}.tag{font-size:12px}.impact .tile{padding:10px}.tile b{font-size:21px}.tile{font-size:13px}.gain{gap:6px;grid-template-columns:91px minmax(0,1fr) 59px;font-size:13px}table{font-size:13px}td,th{padding:7px 6px}.wide{scrollbar-width:thin}details{padding:10px}.fig{font-size:13px}}
@media print{body{background:white;font-size:9pt}main,footer{width:100%}nav,.four,.toggle,input,.links{display:none}header,.panel,section{padding:10px}header,header p,.metrics span,.overline{color:#12353a;background:white}.metrics{grid-template-columns:repeat(4,1fr)}.side,.pair{display:block}article,aside,section,.pair>div{break-inside:avoid}table{font-size:9pt}td,th{padding:4px}svg{max-height:200px}.wide{overflow:visible}.impact{margin:7px 0}}

.four{grid-template-columns:repeat(3,minmax(0,1fr))}
.four a{padding:11px 15px;display:flex;align-items:baseline;gap:4px 8px;flex-wrap:wrap}.four small{margin:0 0 0 auto}
#windowDuration{font-size:24px;color:var(--green);font-weight:650}
.toggle{flex-wrap:wrap}
.compare{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin:18px 0}
.compare article{border:1px solid #dae6e4;border-radius:11px;padding:12px 15px;font-size:14px}
.compare span{display:block;color:var(--muted);font-size:13px}
.compare strong{display:flex;gap:14px;align-items:baseline;font-size:24px;margin:4px 0}
.compare em{font-size:17px;color:#93a5a5;font-style:normal}
#windowStats{display:grid;gap:13px}.eventrow{display:grid;gap:4px;font-size:13px}.eventrow h3{font-size:15px}
.eventrow .pairbar{display:grid;grid-template-columns:65px minmax(30px,1fr) 108px;align-items:center;gap:8px}
.eventrow b{text-align:right;white-space:nowrap}.pairbar:first-of-type .track i{background:var(--blue)}
.eventrow .track{height:9px}
#windowStats small{font-size:12px}
#probe{background:var(--soft);border-radius:12px;padding:14px}
#signalCounts{font-size:32px;color:var(--green);font-weight:650}
#signalPath{font-weight:600;color:var(--ink);margin:8px 0 5px}
#biasState .toggle{display:inline-flex}
#biasState .toggle:last-of-type{margin-top:8px}
#biasState button{font-size:13px;padding-inline:10px}
.timelines{display:grid;grid-template-columns:auto 1fr;gap:7px 11px;align-items:center;font-size:13px;font-weight:600;padding-top:10px}
#strips{display:grid;gap:9px;position:relative}
.band{display:grid;grid-template-columns:repeat(120,1fr);height:19px;background:#e8efee;border-radius:4px;overflow:hidden}
.band .triggered{background:var(--green)}.band+.band .triggered{background:var(--blue)}
#position{height:100%;position:absolute;width:3px;background:#dd8614;outline:1px solid white;top:0;transform:translateX(-50%)}
#eventRange{margin:2px 0 0;grid-column:2}
#eventCards{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:12px}
#eventCards b{font-size:21px}#eventCards .on{background:#fff2db;color:#74470a}
#eventCards .on b{color:#74470a}
#eventStamp{font-weight:620}
#eventButtons{display:flex;gap:4px;flex-wrap:wrap}
#eventButtons button{font-size:13px;background:var(--soft);padding:6px 9px}
#eventButtons button[aria-pressed=true]{background:var(--green)}
#timelineDetails .wide{max-height:365px;overflow:auto}
#timelineDetails thead{position:sticky;top:0}#timelineRows .on{color:#854205;background:#fff4df}
#timelineRows .selected{box-shadow:inset 3px 0 var(--green);background:#e1f1ee}
.unclipped{min-width:0}
@media(max-width:960px){.four{grid-template-columns:1fr 1fr}.compare{gap:8px}.compare article{padding:10px}.four small{display:none}}
@media(max-width:660px){
 .four a{padding:9px 10px;font-size:13px;gap:4px}
 .compare{grid-template-columns:1fr;gap:6px;margin:12px 0}
 .compare article{display:grid;grid-template-columns:1fr auto;gap:2px 8px;align-items:center;font-size:13px;padding:8px 11px}
 .compare strong{font-size:18px;grid-column:2;grid-row:1/3;gap:6px;margin:0}
 .compare span{font-size:12px}
 #eventCards .tile{padding:10px;font-size:12px}
 #biasState button{padding-inline:7px}
 .eventrow .pairbar{grid-template-columns:60px 1fr 99px;gap:6px}
 #eventStamp{font-size:14px}
 #windowDuration{font-size:21px}
 #probe{padding:12px}
 #signalCounts{font-size:27px}
}
@media print{.timelines,#eventButtons{display:none}.compare strong{font-size:18px}.compare article{padding:7px}}
</style></head>
<body>
<nav><a href="../index.html" class="brand">← 清流 W01</a><div class="links"><a href="README.md">复测说明</a><a href="session.txt">验证摘要</a><a href="../guide.html#qa">首件验收表</a></div></nav>
<main>
<header>
<div class="between"><span class="overline">W01　/　REV D　·　离线仿真报告</span><span class="tag">清水教学 · 实物未验证</span></div>
<h1>持续半秒的变化，还会漏掉吗？</h1>
<p class="note"><strong>D 版历史对照。</strong>本页保留原 100 kΩ 线束的测试。新附件采用 10 kΩ 转接板和独立 E 固件。<a href="water/index.html">查看 E 版七种故障回放与漏报边界 →</a></p>
<p>把 2.30 V 信号拉到零，保持 500 ms。按 8,000 个起始时刻复算，C.1 有 3,981 次没有读到低值，Rev D 每次都读到了。但把同样时长的变化换成信号线断开，仍然没有一次满足连续三组全低的条件。</p>
<div class="metrics"><div><b>100 ms</b><span>Rev D 目标组周期</span></div><div><b>36 万种</b><span>事件与起始时刻组合</span></div><div><b>40.96 万种</b><span>偏置线切换条件组合</span></div><div><b>480 万组</b><span>固件压力测试</span></div></div>
</header>
<div class="four" aria-label="报告导航">
<a href="#windows"><span class="num">01</span>短时变化<small>按时长查看漏检</small></a>
<a href="#bias"><span class="num">02</span>线束断开<small>哪一段能识别</small></a>
<a href="#noise"><span class="num">03</span>同源干扰<small>比较 B 和 D</small></a>
<a href="#extrema"><span class="num">04</span>组内尖峰<small>均值和极值</small></a>
<a href="#wire"><span class="num">05</span>串口传输<small>校验与丢行</small></a>
<a href="#assembly"><span class="num">06</span>装配余量<small>端子孔与倾斜</small></a>
</div>
<section id="windows">
<h2><span class="num">01</span>同一事件，改变起始时刻</h2>
<p class="sectionIntro">旧版 C.1 每 1 s 启动一组，A0 相邻有效读数最长间隔 906.7011 ms。Rev D 改成每 100 ms 启动一组，板上下拉由 100 kΩ 改为 22 kΩ。模拟记录中，A0 的最长间隔为 <b id="windowGap"></b>，A1 为 <b id="windowGapB"></b>。</p>
<h3 class="mt">未读到低值的次数　<span class="old">C.1</span> → <span class="new">D</span></h3>
<div id="misses" class="compare"></div>
<p class="fig">每张卡各用 8,000 个起点，仅比较低值标记。按两版各自的组周期复算后，又用 C.1 的整批起点对两版重放，得到相同的命中数。旧版没有连续三组判断。</p>
<div class="pair line">
<div>
<div class="between"><label for="durationChoice"><strong>Rev D · 持续时间</strong></label><output id="windowDuration" for="durationChoice"></output></div>
<input id="durationChoice" type="range" min="0" max="14" step="1" value="5">
<div class="toggle" aria-label="常用时长"><button id="pulse100">100 ms</button><button id="pulse500">500 ms</button><button id="pulse750">750 ms</button><button id="pulse2500">2.5 s</button></div>
<p class="fig mt"><strong class="old">读到低值</strong> 表示至少一个 A0 有效读数 ≤5。<strong class="new">三组全低</strong> 要求连续三组的最大值均 ≤5。图中时间表示从事件开始到满足条件的第三组采集完成，只统计达到条件的起点。</p>
<p class="note" id="windowText" aria-live="polite"></p>
</div>
<div id="windowStats" aria-live="polite"></div>
</div>
<details><summary>复算方法与适用边界</summary>
<p>直接在主板 IN 端施加理想低阻 2.30 V 信号，短时降到 0 V 或开路后恢复。第三种情况在开路期间另向 ADC 节点注入 0.30 µA。使用标称 RC 和 5 V 参考，按模拟器输出的连续八段组起点间隔，各等分为 1,000 份。15 种时长、3 个场景共 360,000 个起点组合。暂态结束后的残余低值也可能被采到。</p>
<p>这组计算没有包含远端偏置电阻、模块驱动限制、行丢失或电脑延时。网格命中比例无法预测真实设备的检出率。这里只复算信号，不在实物上带电短接。</p>
<div class="links"><a href="analog/windows.json">起点扫描数据</a><a href="analog/windows.py">复算脚本</a><a href="analog/matched.py">同起点重放</a><a href="firmware/schedule.md">采样排布</a></div>
</details>
</section>
<section id="bias">
<h2><span class="num">02</span>断开位置决定读数</h2>
<p class="sectionIntro">水样线在模块侧用 4.7 kΩ 的 HS 串接 SIG，再用 100 kΩ 的 HB 把串后节点接至本路正极。该节点沿线回到主板 IN。下面切换输入和断开位置，查看 512 组端点组合中的稳态范围。每次只分析一路，供电和地均正常。</p>
<div class="pair mt">
<div id="biasState">
<div class="toggle" aria-label="SIG 输出"><button id="sig0">零输出</button><button id="sig23">2.30 V 输出</button></div><br>
<div class="toggle" aria-label="线路状态"><button id="intact">接通</button><button id="openIN">回板线断开</button><button id="openSIG">SIG 端断开</button><button id="openHB">HB 断开</button></div>
<p class="fig" id="signalPath"></p><p class="fig" id="signalNote"></p>
</div>
<div id="probe" aria-live="polite">
<h3 id="probeLabel"></h3><div id="signalCounts"></div>
<p class="fig" id="probeExplain"></p>
</div>
</div>
<p class="note">若 SIG 到 HS 之间断开，HB 仍会供电，可能读到 <strong id="blindRange"></strong> 计数而漏报。反过来，HB 断开且 SIG 为零可能误报。回板线开路时，若额外漏电达 +1.5 µA，读数也可能停在 6–7。模块能否吸收和输出所需电流仍待验证。</p>
<p><strong>无提示不能排除异常。</strong> 在补充仿真中，SIG 断开前后可以同为 176 计数。IN 与本路正极等电位时只有 825–842 计数，无法触发 1018 高端标记。两路同为 2.30 V 时，元件容差与漏电能造成 6 个计数的差异。见<a href="analog/harness.md">模型条件与反例</a>。禁止实物短接。</p>
<details id="biasTiming"><summary>核对偏置线的断开和恢复时间</summary>
<div class="wide"><table><thead><tr><th>模块输出</th><th>断开后 · ms</th><th>恢复后 · ms</th></tr></thead><tbody id="biasRows"></tbody></table></div>
<p class="fig">切换前均已稳定。按电阻、负载、电容、供电与漏电的独立端点，每个方向 2,048 种组合，每种再取 100 个时刻。表中记录第三个整组最后一次 A0 有效取样距切换的时间，尚未加入 A1、程序处理、传输和显示延迟。短暂断开可能在满三组前结束。</p>
</details>
<div class="links"><a href="analog/harness.md">电路与偏置假设</a><a href="analog/harness.json">端点数据</a><a href="../electronics/harness.svg">偏置接线图</a><a href="../guide.html#hardware">核对接线</a></div>
<div class="line">
<div class="chartHead"><h3>沿 120 组模拟记录查看提示变化</h3><span class="mono" id="summaryCounts"></span></div>
<p>下方是另一组 12 秒输入。A0 直接接入模拟信号，A1 是带远端偏置的零输出。彩条表示观察软件的连续低值提示。连续三组全低才触发，连续三组最小值都大于 5 才解除。板上黄灯另按单组极值和采样异常判断。</p>
<div class="timelines"><div>A0<br>A1</div><div id="strips"><div id="band0" class="band"></div><div id="band1" class="band"></div><span id="position"></span></div>
<input id="eventRange" aria-label="查看模拟组序号" type="range" min="0" max="119" step="1" value="38"></div>
<div class="pair mt">
<div><div id="eventStamp"></div><div id="eventCards"></div></div>
<div><h3>跳至触发或解除时刻</h3><div id="eventButtons" class="mt"></div><p class="fig mt">按钮显示组序号。A0 在 1.20–1.70 s 和 1.95–2.20 s 两次降到零。前一次满足三组条件，后一次只有范围提示。两路在 3.20–6.50 s 同时开路。A0 在 7.20–11.00 s 再次开路。</p></div>
</div>
<details id="timelineDetails"><summary>查看全部 120 行模拟记录</summary>
<p class="fig">本次核对 3,840 个保留读数。A1 在同时开路段加入 0.30 µA 漏电，A0 在单独开路段加入同量漏电。板上时间是组起点，实际提示还需等待采集和传输。连续低值只有在偏置水样线的指定位置才有解释意义。干测零位、未偏置、对地短路或掉电也会触发。</p>
<div class="wide"><table><thead><tr><th>序号</th><th>板上 ms</th><th>A0 均值</th><th>A0 极值</th><th>A1 均值</th><th>A1 极值</th><th>连续低值</th><th>flags</th></tr></thead><tbody id="timelineRows"></tbody></table></div>
</details>
<div class="links"><a href="emulator/simulated_events.csv">120 组 CSV</a><a href="emulator/events.json">模拟记录</a><a href="../dashboard/index.html">打开观察台</a></div>
</div>
</section>
<div class="side" id="noise">
<article class="panel">
<div class="chartHead"><h2><span class="num">03</span>两路均值的绝对差</h2><div class="toggle" aria-label="干扰频率"><button id="f50" aria-pressed="true">50 Hz</button><button id="f60" aria-pressed="false">60 Hz</button></div></div>
<div class="key"><span>Rev B　连续分组读</span><span>Rev D　每 6.25 ms 读一对</span></div>
<svg id="chart" viewBox="0 0 600 242" role="img" aria-label="分相位展示两路绝对计数差，圆点为两版固件模拟输出"></svg>
<div class="readout" aria-live="polite"><label for="phase" id="phaseText"></label><span class="old">Rev B <b id="old"></b></span><span class="new">Rev D <b id="current"></b></span></div>
<input type="range" id="phase" min="0" max="359" value="120" step="1" aria-label="ADC 端相位，单位度">
<p class="fig">拖动滑杆或点图选相位。两路端子同接 1.00 V 直流叠加峰值 0.10 V 正弦，参考电压 5 V。相位定义在 ADC 端。曲线的每一度取该频率六组采样时刻复算的最大差。圆点来自六个相位逐条执行 HEX 的记录，因此可低于曲线。</p>
</article>
<aside class="panel">
<h2>差值变小，扫描变长</h2>
<div class="impact" id="peaks"></div>
<p>Rev B 先读 A 的 16 个样本，再读 B。Rev D 在约 94.2 ms 内分 16 次读两路，每路切换后舍弃首读。两路样本的平均时刻相差约 0.212 ms，旧版约 1.812 ms。</p>
<p class="line">每组转换由 34 次增至 64 次，扫描到蓝灯点亮从约 3.6–3.7 ms 延长至约 94.2 ms。Rev D 将组周期从 1 s 缩到 100 ms。两路同时偏移时，差值仍可能等于零。</p>
<div class="links line"><a href="emulator/revb-baseline.json">Rev B 存档</a><a href="emulator/hum.json">Rev D 时刻</a><a href="emulator/simulated_hum.csv">干扰 CSV</a><a href="emulator/README.md">复算方法</a></div>
</aside></div>
<section>
<div class="pair">
<div>
<div class="chartHead"><h2>有多少交流信号到达 ADC？</h2><div class="toggle"><button id="g50" aria-pressed="true">50 Hz</button><button id="g60" aria-pressed="false">60 Hz</button></div></div>
<p>下图给出端子至 ADC 的交流幅度比，尚未进行数字平均。使用理想低阻源，横条满幅为 100%。三行都用 Rev D 的 22 kΩ 下拉，第一行只更换电容。</p>
<div id="gain" class="mt" aria-live="polite"></div>
<p class="fig mt" id="span"></p>
<p class="note">2.35 µF 是标称容量减半的压力假设。实际容量还受偏压、温度与器件差异影响。</p>
</div>
<div>
<div class="chartHead"><h2>滤波增加了等待时间</h2><div class="toggle"><button id="up" aria-pressed="true">阶跃</button><button id="down" aria-pressed="false">断线</button></div></div>
<svg id="transient" viewBox="0 0 500 192" role="img" aria-label="Rev D 端子电压变化后的 ADC 节点电压，横轴为毫秒"></svg>
<p class="fig" id="response" aria-live="polite"></p>
</div></div>
<details id="offgrid" open><summary>频率偏离 1 Hz、容量减半时，差值还是 0 吗？</summary>
<p class="fig mt">每个频点用 Rev D 的 12 组时刻分别复算 360 个相位。前两行每格依次为两路最大差和单路相对无干扰时 168 计数的最大偏差。最后两行另用软件合成的强信号，显示单路最大偏差。所有结果均以 ADC 计数表示。</p>
<div class="wide"><table><thead id="nearHead"></thead><tbody id="near"></tbody></table></div>
<p class="fig">标称参数下，指定的弱干扰在两路的 16 次均值都舍入到 168，单次读数仍有波动。另将峰值 400 计数、中心 512 的正弦直接送入软件，绕过模拟滤波。若频率等于窗口内的 160 Hz 采样频率，连续采样可能总落在同一相位，平均后仍可偏 400。此例展示混叠风险。</p>
</details>
<div class="links"><a href="analog/README.md">电路假设</a><a href="analog/result.json">ngspice 结果</a><a href="firmware/result.json">强信号与时序扰动</a></div>
</section>
<section id="extrema">
<h2><span class="num">04</span>均值正常时，仍能标出采到的尖峰</h2>
<p class="sectionIntro">Rev B 只检查均值。Rev D 从每路 16 个保留值中提取最小值和最大值。低于 6 或高于 1017 会置位。下列软件输入除列出的个别样本外均为 512，五组均值都在范围内。</p>
<div class="wide"><table><thead><tr><th>注入样本</th><th>A 均值</th><th>B 均值</th><th>A 最小–最大</th><th>B 最小–最大</th><th>flags</th><th>范围提示</th></tr></thead><tbody id="spikeRows"></tbody></table></div>
<p class="fig">A 低、A 高、B 低、B 高的权重依次为 1、2、4、8，相加即为标记。最后一行恰好在范围边界，标记为 0。被舍弃的首读以及采样间隙内的尖峰不在此检查范围。</p>
<div class="links"><a href="emulator/simulated_spikes.csv">尖峰 CSV</a><a href="emulator/spikes.json">HEX 执行结果</a><a href="firmware/README.md">压力测试方法</a></div>
</section>
<section id="wire">
<h2><span class="num">05</span>合法数字被改动后，接收端能发现吗？</h2>
<div class="pair mt">
<div><h3>同一行里的 404 被改成 405</h3>
<p>旧版五列记录缺少校验，原测试中改值仍被接受。新版十列记录保留旧校验值，接收端拒收这行，记下 1 次 CRC 错误和 1 个缺失序号。</p>
<div class="impact"><div class="tile">伪终端自测<b>9 / 9</b>重启、截断、超时等</div><div class="tile">模拟串口回放<b>7 / 7</b>漏行、改值、极值等</div></div>
<p class="fig">CRC 用来发现传输差错，无法保证识别所有改动。回放只经过软件伪终端，未测 USB 串口桥、真实波形或现场丢包。</p></div>
<div>
<h3>16 MHz 虚拟时钟下的串口速率</h3>
<div class="wide"><table><thead><tr><th>版本</th><th>设定波特率</th><th>模型波特率</th><th>偏差</th></tr></thead><tbody id="rates"></tbody></table></div>
<p>当前连接参数为 <strong>38400 8N1</strong>。新版接收端拒绝五列旧记录。首组可等待 3.5 s。之后超过 450 ms 未收到有效数据即记静默。半行跨静默或拼接超过 450 ms 就丢至下一换行。坏行、缺样、连续序号间隔超过 180 ms、乱序和静默都会中断三组判断，历史次数保留。逐行校验可发现损坏，无法补回漏掉的数据。</p>
<p id="pressure" class="fig"></p>
</div></div>
<div class="links"><a href="serial/result.json">9 组自测</a><a href="roundtrip.json">7 组回放</a><a href="serial/README.md">伪终端步骤</a><a href="../dashboard/index.html">本地观察台</a></div>
</section>
<section id="assembly">
<h2><span class="num">06</span>把倾斜的端子脚算进去</h2>
<p class="sectionIntro">J1、J2 改用 Ø1.50 mm 镀后成品孔。按端子脚入口对中、倾斜 1.5° 的同一组假设，孔径低限从 Ø1.28 变为 Ø1.45 后，最小余量由负转正。负值表示几何干涉。</p>
<div class="impact"><div class="tile">C.1 低限 Ø1.28<b class="old">−0.00654 mm</b>引脚出口干涉</div><div class="tile">D 低限 Ø1.45<b>+0.07846 mm</b>本组条件下留有间隙</div></div>
<p>上面的 1.5° 算例限定了倾斜方向。计入三根引脚共同倾斜引起的节距投影变化后，按同一公差假设，1.5° 任意方向的余量下界为 +0.07240 mm。4° 已有 −0.00689 mm 的干涉反例。参见<a href="mech/README.md">17,280 组姿态检查</a>。</p>
<p class="fig">本例脚截面 1.02 × 0.52 mm，脚距多 0.01 mm，平面内偏转 0.15°，另计偏心 0.02 mm，板厚 1.6 mm。若脚距多 0.04 mm、偏转 1°、偏心 0.06 mm，即使用 Ø1.50，倾斜 1.5° 时仍可能干涉 0.01781 mm。</p>
<p class="note">新孔径偏离 1729131 的推荐 Ø1.30 mm。应先确认板厂成品孔公差、焊锡填充与机械支撑。先用端子样件同时试插三脚，不能强压就位。</p>
<h3 class="mt">另外核对名义孔径和四角安装孔</h3>
<div class="wide"><table><thead><tr><th>场景 · mm</th><th>旧名义孔径</th><th>旧余量</th><th>D 名义孔径</th><th>D 余量</th></tr></thead><tbody id="fitRows"></tbody></table></div>
<div class="pair">
<div><h3>四角安装孔</h3><p>假设柱距横向多 0.18 mm、纵向多 0.15 mm，M3 螺钉外径 3.00 mm，矩形四角对中。新孔径在本例中留有间隙，仍需核实实际打印收缩、柱轴和翘曲。</p></div>
<div><h3>三脚端子与过线台</h3><p>上表端子脚按 0.5 × 1.0 mm 居中、无倾斜计算。B 名义值与 D 的假设低限恰好相同。另有 34 条 STL 路径检查，19 条畅通、15 条预设阻挡。线束承力待测。</p></div></div>
<div class="links"><a href="mech/README.md">公差与反例</a><a href="mech/result.json">完整几何数据</a><a href="../mechanical/fit.html">按实测尺寸试算</a><a href="../mechanical/viewer.html">查看装配</a></div>
</section>
<section>
<h2>从模拟电压到串口输出</h2>
<p>将 ngspice 求出的 9 组节点电压送入 AVR8js，另加 4 组数值边界。表中列出前 9 组的均值、标记和蓝灯亮时。</p>
<div class="wide"><table><thead><tr><th>电路输入</th><th>A 均值</th><th>B 均值</th><th>flags</th><th>蓝灯 / ms</th></tr></thead><tbody id="rows"></tbody></table></div>
<p class="note">表中理想源直接接入主板，未加远端偏置。A 输入开路并持续流入 0.30 µA 时，模型的稳态读数为 1。黄灯只能提示范围或采样异常，无法确认接线完好。</p>
<details><summary>两份固件的 SHA-256 与证据来源</summary><p class="fig mt">Rev B 使用历史测试快照，Rev D 记录与本地 HEX、PCB 和 STL 文件逐项核对。未重新执行旧版固件。</p><div id="digests"></div></details>
<div class="links"><a href="emulator/simulated_uart.csv">13 组 CSV</a><a href="emulator/result.json">指令与灯态</a><a href="../electronics/review.json">设计文件摘要</a><a href="README.md">离线复测</a></div>
</section>
</main>
<footer>清流 W01 仅供清水、食盐水教学。以上均为软件记录和模型结果，尚未进行实物、浸液、人体或血液测试，不可用于诊疗。</footer>
<script>
'use strict';
const d=/*DATA*/;
const by=id=>document.getElementById(id), set=(id,v)=>by(id).textContent=v;
const green='#007569',blue='#485bb7';
const tr=(values,tag='td')=>'<tr>'+values.map(v=>'<'+tag+'>'+v+'</'+tag+'>').join('')+'</tr>';
const table=(id,rows)=>by(id).innerHTML=rows.map(r=>tr(r)).join('');
const pct=v=>(v*100).toFixed(2)+'%';
const txt=(x,y,t,anchor='middle')=>'<text x="'+x+'" y="'+y+'" text-anchor="'+anchor+'">'+t+'</text>';
const line=(x,y,u,v,color='#d7e4e2',style='')=>'<path d="M'+x+' '+y+' L'+u+' '+v+'" stroke="'+color+'" '+style+'/>';
const poly=(pts,color)=>'<polyline points="'+pts.join(' ')+'" stroke="'+color+'" stroke-width="2.6" fill="none" stroke-linejoin="round"/>';
const pressed=(ids,i)=>ids.forEach((id,j)=>by(id).setAttribute('aria-pressed',String(i===j)));
let freq=0,mode=0;
const x=i=>36+i/359*540,y=v=>202-v*12;
function phase(){
 const k=+by('phase').value;
 set('phaseText',(freq?60:50)+' Hz · '+k+'°');
 set('old',d.sweeps[0][freq].phases[k]);set('current',d.sweeps[1][freq].phases[k]);
 by('cursor').setAttribute('transform','translate('+x(k)+' 0)');
}
function plot(i){
 freq=i;pressed(['f50','f60'],i);
 const mini=by('chart').clientWidth<440;
 let s='';
 for(const k of [0,3,6,9,12,15])s+=line(36,y(k),576,y(k))+txt(28,y(k)+6,k,'end');
 for(const k of [0,90,180,270,359])s+=txt(x(k),234,k+'°');
 for(let j=0;j<2;j++){
  const c=j?green:blue, data=d.sweeps[j][i];
  s+=poly(data.phases.map((v,k)=>x(k)+','+y(v)),c);
  d.readings[j].slice(6*i,6*i+6).forEach((r,k)=>{
   s+='<circle cx="'+x(k*60)+'" cy="'+y(Math.abs(r.a-r.b))+'" r="5.2" stroke="white" stroke-width="1.8" fill="'+c+'"><title>Rev '+(j?'D':'B')+' · '+k*60+'° · '+r.a+' / '+r.b+'</title></circle>';
  });
 }
 by('chart').innerHTML='<g font-size="'+(mini?22:15)+'">'+s+'</g><g id="cursor">'+line(0,12,0,208,'#8b5615','stroke-width="1.6" stroke-dasharray="5 4"')+'<path d="M-5 9H5L0 16Z" fill="#8b5615"/></g>';
 phase();
}
by('phase').oninput=phase;
by('chart').onclick=e=>{
 const rect=by('chart').getBoundingClientRect();
 by('phase').value=Math.round(((e.clientX-rect.left)/rect.width*600-36)*359/540);phase();
};
by('peaks').innerHTML=d.sweeps[0].map((r,i)=>'<div class="tile">'+r.hz+' Hz 最大差<b><span class="old">'+r.maxDelta+'</span> <em>→</em> '+d.sweeps[1][i].maxDelta+'</b>ADC 计数</div>').join('');
function gain(i){
 pressed(['g50','g60'],i);
 const hz=i?'60':'50', data=[0,2,3].map(k=>d.sensitivity[k].gain_v_per_v[hz]);
 by('gain').innerHTML=data.map((r,k)=>'<div class="gain"><span>'+['对照 · 100 nF','D · 4.7 µF','D · 2.35 µF'][k]+'</span><span class="track"><i style="width:'+pct(r.center)+'"></i></span><span>'+pct(r.center)+'</span></div>').join('');
 set('span',hz+' Hz 下，Rev D 的 4.7 µF 模型取电容 ±10%、两只电阻各 ±1% 的中心值及端点，27 组幅度比为 '+pct(data[1].min)+'–'+pct(data[1].max)+'。');
}
function response(i){
 mode=i;pressed(['up','down'],i);
 const arr=i?d.release:d.step, limit=i?2500:200, cx=t=>40+436*t/limit,cy=v=>159-v*59;
 let s='';
 for(const k of [0,1,2])s+=line(40,cy(k),476,cy(k))+txt(30,cy(k)+6,k,'end');
 for(const k of (i?[0,500,1000,1500,2000,2500]:[0,50,100,150,200]))s+=txt(cx(k),185,k);
 const t=(i?d.decay:d.settle)+1;
 s+=txt(18,18,'V')+line(cx(t),16,cx(t),159,'#ac7228','stroke-dasharray="4 3"')+txt(cx(t)+(i?8:-8),i?45:80,'Δ '+(t-1).toFixed(1)+' ms',i?'start':'end');
 s+=poly(arr.map(([u,v])=>cx(u)+','+cy(v)),green);
 by('transient').innerHTML='<g font-size="'+(by('transient').clientWidth<400?20:14)+'">'+s+'</g>';
 set('response',i?'断开稳定的 2.3 V 信号后，模型中的连续计数约 '+(d.decay/1000).toFixed(3)+' s 后低于 6。横轴单位为毫秒，断开时刻为 1 ms。实际提示还受漏电和采样时刻影响。':'端子由 0 升至 2.3 V。时间常数约 '+d.tau.toFixed(1)+' ms，余差降至半个最低有效位以内约需 '+d.settle.toFixed(1)+' ms。横轴自仿真开始计时，虚线含 1 ms 激励前等待。');
}
for(let i=0;i<2;i++){
 by(i?'f60':'f50').onclick=()=>plot(i);
 by(i?'g60':'g50').onclick=()=>gain(i);
 by(i?'down':'up').onclick=()=>response(i);
}
plot(0);gain(0);response(0);
window.addEventListener('resize',()=>{plot(freq);response(mode)});
by('nearHead').innerHTML=tr(['模拟条件',...d.tones.map(t=>t.Hz+' Hz')],'th');
table('near',[...[1,.5].map(f=>[f===1?'4.7 µF · 差 / 偏差':'2.35 µF · 差 / 偏差',...d.nearby.filter(r=>r.retained===f).map(r=>r.peakDifference+' / '+r.peakError),'未算']),
 ['强信号 · 常规时序',...d.tones.map(t=>t.rev_d_peak_error)],['强信号 · 加入时序扰动',...d.tones.map(t=>t.jitter_peak_error)]]);
table('spikeRows',d.spikes.map((r,i)=>[['A 读到 0','B 读到 1023','A 读到 5，B 读到 1018','A 读到 0、1023，B 读到 5、1018','A 读到 6，B 读到 1017'][i],r.a,r.b,r.min0+'–'+r.max0,r.min1+'–'+r.max1,r.flags,['A 低','B 高','A 低、B 高','四项均有','无'][i]]));
const number=n=>n.toLocaleString('en-US');
const span=(v,n=0)=>v.map(x=>x.toFixed(n)).join('–');
const offsets=d.windows.offsets;
set('windowGap',d.windows.longest_A0_gap_ms+' ms');
set('windowGapB',d.windows.longest_A1_gap_ms+' ms');
const presets=['pulse100','pulse500','pulse750','pulse2500'], durations=[100,500,750,2500];
const results=d.windows.cases.map(c=>c.results);
const choice=by('durationChoice');
const eventNames=['低阻源拉到 0 V','IN 开路','开路 + 0.30 µA'];
const historyRows=[[500,4019],[2500,4515],[3050,0]];
by('misses').innerHTML=historyRows.map(([ms,oldHits],i)=>{
 const hit=results[i].find(r=>r.duration_ms===ms).hits;
 return '<article><div>'+eventNames[i]+'</div><strong><b class="old">'+number(offsets-oldHits)+'</b><em>→</em><b class="new">'+number(offsets-hit)+'</b></strong><span>'+number(ms)+' ms · 各 '+number(offsets)+' 个起点</span></article>';
}).join('');
function bars(label,count){
 return '<div class="pairbar"><span>'+label+'</span><span class="track"><i style="width:'+pct(count/offsets)+'"></i></span><b>'+number(count)+' / '+number(offsets)+'</b></div>';
}
function updateWindow(){
 const ix=Number(choice.value), sample=results.map(c=>c[ix]);
 const duration=sample[0].duration_ms;
 set('windowDuration',number(duration)+' ms');
 choice.setAttribute('aria-valuetext',duration+' 毫秒');
 pressed(presets,durations.indexOf(duration));
 by('windowStats').innerHTML=sample.map((r,i)=>'<div class="eventrow"><h3>'+eventNames[i]+'</h3>'+
   bars('读到低值',r.hits)+bars('三组全低',r.suspects)+
   '<small>'+(r.suspect_ms?'第三组完成于 '+span(r.suspect_ms,1)+' ms':'未达到三组条件')+'</small></div>').join('');
 const o=sample[1];
 set('windowText','IN 开路持续 '+number(duration)+' ms 时，'+
   (!o.hits?'全部起点都没有读到低值。':number(o.hits)+' 个起点读到过低值，其中 '+number(o.suspects)+' 个满足三组全低。')+
   (o.group_finish_ms?'首个含低值的组在事件开始后 '+span(o.group_finish_ms,1)+' ms 完成。':'')+
   (sample[0].hits?'':'同样时长直接拉低输入也没有触发。'));
}
choice.oninput=updateWindow;
presets.forEach((id,j)=>by(id).onclick=()=>{choice.value=results[0].findIndex(r=>r.duration_ms===durations[j]);updateWindow()});
updateWindow();

const bias=d.harness, sigs=['sig0','sig23'],states=['intact','openIN','openSIG','openHB'];
const leakage=bias.sustained_open_leakage.filter(r=>Math.abs(r.uA)<=.3).flatMap(r=>r.count);
const openCounts=[Math.min(...leakage),Math.max(...leakage)];
let sig=0,fault=0;
function probe(){
 const dc=bias.scenarios[sig].dc;
 const counts=[dc.count,openCounts,dc.missing_sig_count,dc.missing_hb_count][fault];
 pressed(sigs,sig);pressed(states,fault);
 set('signalPath',['偏置节点与主板 IN 连通','偏置节点到 IN 之间断开','模块 SIG 到 HS 之间断开','通往正极的 HB 支路断开'][fault]);
 set('signalNote',['HS 串入输出，HB 由本路正极供电。','主板仅剩 22 kΩ 下拉、电容和漏电。','HB 继续把节点拉向本路正极。','SIG 仍经 HS 驱动信号线，偏置供电消失。'][fault]);
 set('probeLabel',by(sigs[sig]).textContent+' · '+by(states[fault]).textContent);
 set('signalCounts',(counts[0]===counts[1]?counts[0]:span(counts))+' 计数');
 set('probeExplain',[
   sig?'模块按理想源计算。高端读数受参考电压和分压影响。':'正常零输出的标称值约为 32，高于低端提示阈值 5。',
   '假设节点漏电在 ±0.30 µA 内。若持续足够久，模型中会触发连续低值提示。',
   '读数看似处在中间范围。即使导线已经断开，低值规则也无法识别。',
   sig?'读数仍高于阈值，不能依此确认 HB 是否接通。':'即使回板线仍然接通，也可能触发疑似断线提示。'
 ][fault]);
}
sigs.forEach((id,i)=>by(id).onclick=()=>{sig=i;probe()});
states.forEach((id,i)=>by(id).onclick=()=>{fault=i;probe()});
set('blindRange',span(bias.scenarios[0].dc.missing_sig_count));
table('biasRows',bias.scenarios.map(r=>[r.signal_V.toFixed(2)+' V',span(r.sustained_open.third_group_last_A0_ms,2),span(r.restore_after_settling.third_group_last_A0_ms,2)]));
probe();

const masks=new Map(d.transitions.map(([n,m])=>[n,m])),slider=by('eventRange');
const namesFor=mask=>['—','A0','A1','A0、A1'][mask];
let mask=0;
const bits=d.events.map(r=>{mask=masks.get(r.seq)??mask;return mask});
const marks=d.transitions.map(([n])=>'event'+n);
const counts=[1,2].map(bit=>d.transitions.filter(v=>v[2]&bit).length);
set('summaryCounts','A0 触发 '+counts[0]+' 次 · A1 触发 '+counts[1]+' 次');
for(let i=0;i<2;i++)by('band'+i).innerHTML=bits.map(m=>'<span'+(m&(1<<i)?' class="triggered"':'')+'></span>').join('');
by('eventButtons').innerHTML=d.transitions.map(([n,m,start,end],j)=>'<button id="'+marks[j]+'">'+n+' · '+namesFor(start||end)+(start?' 触发':' 解除')+'</button>').join('');
const rangeOf=(r,i)=>r['min'+i]+'–'+r['max'+i];
table('timelineRows',d.events.map((r,i)=>[r.seq,r.ms,r.a,rangeOf(r,0),r.b,rangeOf(r,1),namesFor(bits[i]),r.flags]));
const timeline=by('timelineRows').rows;
for(let i=0;i<bits.length;i++)timeline[i].classList.toggle('on',!!bits[i]);
let selected=null;
function showEvent(){
 const i=Number(slider.value), r=d.events[i];
 if(selected!==null)timeline[selected].classList.remove('selected');
 selected=i;timeline[i].classList.add('selected');
 if(by('timelineDetails').open){
   const box=timeline[i].closest('.wide');
   box.scrollTop=timeline[i].offsetTop-timeline[0].offsetTop-box.clientHeight/2;
 }
 by('position').style.left=((i+.5)/bits.length*100)+'%';
 set('eventStamp','序号 '+r.seq+'　·　'+number(r.ms)+' ms　·　flags '+r.flags);
 slider.setAttribute('aria-valuetext','序号 '+r.seq+'，'+r.ms+' 毫秒');
 pressed(marks,marks.indexOf('event'+r.seq));
 by('eventCards').innerHTML=[r.a,r.b].map((v,j)=>{
   const on=bits[i]&(1<<j);
   return '<div class="tile'+(on?' on':'')+'">A'+j+' · '+(on?'提示中':'无提示')+'<b>'+v+'</b>极值 '+rangeOf(r,j)+'</div>';
 }).join('');
}
marks.forEach((id,j)=>by(id).onclick=()=>{slider.value=d.transitions[j][0];showEvent()});
slider.oninput=showEvent;by('timelineDetails').ontoggle=showEvent;
showEvent();
table('rates',d.uart.map((r,i)=>[i?'Rev D':'Rev B',r.requested,r.modelBaud.toFixed(1),'+'+r.differencePercent.toFixed(2)+'%']));
set('pressure','软件压力测试中有 '+d.totals.skipped_tx_full.toLocaleString('en-US')+' 组因发送队列空间不足而整组跳过。故障为刻意注入，次数不能推算现场丢包率。');
const terminalGap=k=>'+'+d.terminal[k].corner_gap.toFixed(3);
table('fitRows',[['四柱对中 · B → D','3.20',d.mount.rev_b_gap.toFixed(3),'3.60','+'+d.mount.radial_margin.toFixed(3)],
 ['端子居中 · B → D','1.45',terminalGap('1.45'),'1.50',terminalGap('1.50')],
 ['端子居中 · C.1 → D','1.30',terminalGap('1.30'),'1.50',terminalGap('1.50')]]);
const names=['双路悬空','同源分压','仅 A 接入','仅 B 接入','两只电位器','5 V 参考','4.5 V 参考','A 断线且假设漏电','A 输入等于参考电压'];
table('rows',names.map((name,i)=>{const r=d.dc[i];return [name,r.a,r.b,r.flags,r.blueMs.toFixed(2)]}));
by('digests').innerHTML=d.hashes.map((v,i)=>'<p>Rev '+(i?'D':'B')+'　<code>'+v+'</code></p>').join('');
</script></body></html>
