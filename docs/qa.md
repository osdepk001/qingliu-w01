# 清流 W01 D 主板与 E 水样附件 · 首件验收记录

**仅限清水教学。** 主板沿用 D 版。干测使用 W01，水样使用独立 E 转接板和 W01E，不能把旧 100 kΩ 接头串入 E 板。先在无液体、无模块条件下完成主机干测。未确认 SIG 输出负载能力、针序、供电、试装和绝缘之前，不进行模块接入和水样试验。

**模板交付时未实测。** 每份记录只对应一台清水教学样机，本轮状态见第 7 节。不能用于人体、动物、血液、体液、医疗管路或临床设备。软件测试、仿真和图纸检查不能代替下列实物记录。

在本地工程手册中填写，或打印后手写。从目录点击“首件验收”后再打印，支持 `:has` 选择器的浏览器只会打印本章。每台板、每轮返修分别记录。表单没有提交和自动保存功能。刷新或关闭前请打印或另存到未开启云同步的本地目录，并在打印预览中核对内容是否完整。长备注可填写本地附件编号。

**先断电再换线或换测点。严禁带电短路、用导线跨接 VA 和 VB、绕过保险丝或给端子反向供电。** 发现异常发热、异味、进水、反复复位或供电异常时，立即从干燥安全的 USB 供电端断电，停止该轮检查。前序问题未查明前不进入下一阶段。

## 1　标识与条件

| 记录项 | 填写 | 记录项 | 填写 |
| --- | --- | --- | --- |
| 板号和批次 | <input size="14" aria-label="板号和批次" autocomplete="off"> | 日期和测试编号 | <input size="14" aria-label="日期和测试编号" autocomplete="off"> |
| 操作人代号 | <input size="14" aria-label="操作人代号" autocomplete="off"> | 复核人代号 | <input size="14" aria-label="复核人代号" autocomplete="off"> |
| Nano 型号 | <input size="14" aria-label="Nano 型号" autocomplete="off"> | 固件构建标识 | <input size="14" aria-label="固件构建标识" autocomplete="off"> |
| 万用表编号 | <input size="14" aria-label="万用表编号" autocomplete="off"> | 环境温度 °C | <input size="14" aria-label="环境温度 °C" autocomplete="off"> |
| USB 电源和线缆 | <input size="14" aria-label="USB 电源和线缆" autocomplete="off"> | 串口设备标识 | <input size="14" aria-label="串口设备标识" autocomplete="off"> |
| F1、F2 料号与批次 | <input size="14" aria-label="F1、F2 料号与批次" autocomplete="off"> | 端子实际料号 | <input size="14" aria-label="端子实际料号" autocomplete="off"> |
| 外壳材料与批次 | <input size="14" aria-label="外壳材料与批次" autocomplete="off"> | 原始记录目录编号 | <input size="14" aria-label="原始记录目录编号" autocomplete="off"> |

每项记录实际数值或简短观察。根据[接线指南](electronics.md)、器件实物规格和本次测试目标选择结论。“符合”只表示本次检查现象与设计预期一致。读数例值均来自[电气模型](analog.md)，不能单独作为实板合格限值。未测项目保留“未测”，选配件未装可选“不适用”并记录原因。

## 2　来料与空装

先断电试排。检查[实寸纸模](../mechanical/template.svg)、[装配图](../electronics/assembly.svg)与实物。记录关键尺寸时使用毫米。

| 项目 | 操作与参考 | 实测或记录 | 结论 |
| --- | --- | --- | --- |
| A1 主板 | Rev D，90 × 60 × 1.6，四个 Ø3.60 非金属化孔可同时自由穿入 M3 螺钉 | <input size="14" aria-label="A1 主板" autocomplete="off"> | <select aria-label="A1结论" autocomplete="off"><option>未测</option><option>符合</option><option>复查</option><option>不适用</option></select> |
| A2 排母与方向 | 两条 1×15，排距 15.24。USB 左，四角为左上 D12、左下 D13、右上 TX、右下 VIN | <input size="14" aria-label="A2 排母与方向" autocomplete="off"> | <select aria-label="A2结论" autocomplete="off"><option>未测</option><option>符合</option><option>复查</option><option>不适用</option></select> |
| A3 端子试配 | 3 位，脚距 5.08，朝右。镀后成品孔 Ø1.50，偏离 1729131 推荐 Ø1.30。量最小孔径和脚截面，三脚垂直试插 | <input size="14" aria-label="A3 端子试配" autocomplete="off"> | <select aria-label="A3结论" autocomplete="off"><option>未测</option><option>符合</option><option>复查</option><option>不适用</option></select> |
| A4 PPTC | F1 和 F2 各一只，均未被旁路。记录与 R3、C3、Nano 板尾的最小实物间隙 | <input size="14" aria-label="A4 PPTC" autocomplete="off"> | <select aria-label="A4结论" autocomplete="off"><option>未测</option><option>符合</option><option>复查</option><option>不适用</option></select> |
| A5 三灯 | 从左至右绿、蓝、琥珀，阳极在右。记录三只灯顶高度。高装参考 22–24，每脚独立绝缘 | <input size="14" aria-label="A5 三灯" autocomplete="off"> | <select aria-label="A5结论" autocomplete="off"><option>未测</option><option>符合</option><option>复查</option><option>不适用</option></select> |
| A6 机壳 | 板下 8、板上 28。两座 17 宽过线台，R2.4 圆角，穿带净空 4.4 × 3.0。检查焊尾、USB 插拔、工具和盖舌，合盖不压线或碰灯 | <input size="14" aria-label="A6 机壳" autocomplete="off"> | <select aria-label="A6结论" autocomplete="off"><option>未测</option><option>符合</option><option>复查</option><option>不适用</option></select> |
| A7 紧固 | 主板 4 颗、主盖 4 颗 M3 × 8。板上绝缘垫片 4 片，厚 0.5，外径 ≤6.5。无顶穿、翘板或滑牙 | <input size="14" aria-label="A7 紧固" autocomplete="off"> | <select aria-label="A7结论" autocomplete="off"><option>未测</option><option>符合</option><option>复查</option><option>不适用</option></select> |
| A8 焊接 | R4、R6 各 4.7 kΩ，R5、R7 各 22 kΩ。C1、C2 为 4.7 µF，C3、C4 为 100 nF，均 X7R、±10%。无焊桥、虚焊、散丝、金属屑或过长焊尾 | <input size="14" aria-label="A8 焊接" autocomplete="off"> | <select aria-label="A8结论" autocomplete="off"><option>未测</option><option>符合</option><option>复查</option><option>不适用</option></select> |
| A9 端子试焊 | 按板厂成品孔差、实际脚形和样板焊接工艺，记录六处孔壁填充、铜盘、塑壳落座及机械支撑。Ø1.45 仅为计算低限假设 | <input size="14" aria-label="A9 端子试焊" autocomplete="off"> | <select aria-label="A9结论" autocomplete="off"><option>未测</option><option>符合</option><option>复查</option><option>不适用</option></select> |

## 3　断电电阻检查

拔下 USB，取下 Nano，拆掉所有外部信号线和模块。先确认电容已放电再用电阻挡。输入对地有 4.7 µF，读数可能缓慢变化，稳定后再记。低阻项目扣除表笔电阻。初始 PPTC 电阻受温度、焊接和恢复历史影响。测量记录优先于蜂鸣提示。

| 记录项 | 填写 | 记录项 | 填写 |
| --- | --- | --- | --- |
| 表笔电阻 Ω | <input size="14" aria-label="表笔电阻 Ω" autocomplete="off"> | PPTC 冷却时间或历史 | <input size="14" aria-label="PPTC 冷却时间或历史" autocomplete="off"> |

| 项目 | 操作与参考 | 实测或记录 | 结论 |
| --- | --- | --- | --- |
| B1 公共地 | J1.1、J2.1 与 U1.4、U1.29 互通，记最大电阻 Ω | <input size="14" aria-label="B1 公共地" autocomplete="off"> | <select aria-label="B1结论" autocomplete="off"><option>未测</option><option>符合</option><option>复查</option><option>不适用</option></select> |
| B2 电源对地 | V5、VA、VB 分别对 GND，无持续低阻短路，记录三项或附件号 | <input size="14" aria-label="B2 电源对地" autocomplete="off"> | <select aria-label="B2结论" autocomplete="off"><option>未测</option><option>符合</option><option>复查</option><option>不适用</option></select> |
| B3 F1 | U1.27 到 J1.2，初始约 7.3–11.1 Ω | <input size="14" aria-label="B3 F1" autocomplete="off"> | <select aria-label="B3结论" autocomplete="off"><option>未测</option><option>符合</option><option>复查</option><option>不适用</option></select> |
| B4 F2 | U1.27 到 J2.2，初始约 7.3–11.1 Ω | <input size="14" aria-label="B4 F2" autocomplete="off"> | <select aria-label="B4结论" autocomplete="off"><option>未测</option><option>符合</option><option>复查</option><option>不适用</option></select> |
| B5 两正极间 | 仅用断电电阻挡测 J1.2 到 J2.2，约等于 B3 与 B4 之和，记录 Ω | <input size="14" aria-label="B5 两正极间" autocomplete="off"> | <select aria-label="B5结论" autocomplete="off"><option>未测</option><option>符合</option><option>复查</option><option>不适用</option></select> |
| B6 输入串联 | J1.3 到 U1.19 和 J2.3 到 U1.20，各约 4.7 kΩ，依次记 A、B | <input size="14" aria-label="B6 输入串联" autocomplete="off"> | <select aria-label="B6结论" autocomplete="off"><option>未测</option><option>符合</option><option>复查</option><option>不适用</option></select> |
| B7 节点下拉 | U1.19、U1.20 各自对地约 22 kΩ，依次记 A、B | <input size="14" aria-label="B7 节点下拉" autocomplete="off"> | <select aria-label="B7结论" autocomplete="off"><option>未测</option><option>符合</option><option>复查</option><option>不适用</option></select> |
| B8 输入总阻 | J1.3、J2.3 各自对地约 26.7 kΩ，依次记 A、B | <input size="14" aria-label="B8 输入总阻" autocomplete="off"> | <select aria-label="B8结论" autocomplete="off"><option>未测</option><option>符合</option><option>复查</option><option>不适用</option></select> |

## 4　首次上电与无液体自检

给 Nano 写入[采集固件](../firmware/README.md)，断电核对方向后插入排母。每个电压测点均在断电状态预夹绝缘测试线，确认表笔在 COM 和电压插孔，选择直流电压挡，再通 USB。禁止把电流挡跨接在电源两端。记录相对 GND 的电压。

| 记录项 | 填写 | 记录项 | 填写 |
| --- | --- | --- | --- |
| 空载 V5 / V | <input size="14" aria-label="空载 V5 / V" autocomplete="off"> | 空载 VA、VB / V | <input size="14" aria-label="空载 VA、VB / V" autocomplete="off"> |
| 同源上、下臂实测 Ω | <input size="14" aria-label="同源上、下臂实测 Ω" autocomplete="off"> | 双路、单路中点电压 V | <input size="14" aria-label="双路、单路中点电压 V" autocomplete="off"> |

| 项目 | 操作与参考 | 实测或记录 | 结论 |
| --- | --- | --- | --- |
| C1 空载供电 | VA、VB 均应接近 V5。记录偏差及温升观察 | <input size="14" aria-label="C1 空载供电" autocomplete="off"> | <select aria-label="C1结论" autocomplete="off"><option>未测</option><option>符合</option><option>复查</option><option>不适用</option></select> |
| C2 启动状态 | 绿灯常亮，完整组蓝灯亮约 20 ms，目标每秒 10 次。避免近距离直视。空载稳定后若任一路最低读数 ≤5，黄灯亮 | <input size="14" aria-label="C2 启动状态" autocomplete="off"> | <select aria-label="C2结论" autocomplete="off"><option>未测</option><option>符合</option><option>复查</option><option>不适用</option></select> |
| C3 串口来源 | 只开一个 38400 8N1 接收程序，核对十列和 CRC。确认来自本板，排除演示、模拟串口及接入片段 | <input size="14" aria-label="C3 串口来源" autocomplete="off"> | <select aria-label="C3结论" autocomplete="off"><option>未测</option><option>符合</option><option>复查</option><option>不适用</option></select> |

每次换线先拔 USB。D1 全空载，不接分压器。D2–D4 用两只额外的 1 kΩ、±1% 电阻串接于 J1.2 和 J1.1 之间。J2.2 留空。只按表将相应 IN 接到分压中点，不接传感器或电位器。每次上电后建议先留 5 s，确认连续新数据稳定，再记典型值、flags 与灯光。板上电容经 22 kΩ 下拉放电，标称时间常数 103.4 ms。漏电可能使空载计数高于 5。以下示例用模拟 ADC 每次向下取整。不同接法分别保存。

| 接法与预计 A0 / A1 | 实测 A0 | 实测 A1 | flags / 黄灯 | 结论 |
| --- | --- | --- | --- | --- |
| D1 全空载，近 0 / 近 0，常见 5 | <input size="6" aria-label="D1 A0" autocomplete="off"> | <input size="6" aria-label="D1 A1" autocomplete="off"> | <input size="8" aria-label="D1 flags 与黄灯" autocomplete="off"> | <select aria-label="D1结论" autocomplete="off"><option>未测</option><option>符合</option><option>复查</option><option>不适用</option></select> |
| D2 两 IN 接中点，404 / 404，常见 0 | <input size="6" aria-label="D2 A0" autocomplete="off"> | <input size="6" aria-label="D2 A1" autocomplete="off"> | <input size="8" aria-label="D2 flags 与黄灯" autocomplete="off"> | <select aria-label="D2结论" autocomplete="off"><option>未测</option><option>符合</option><option>复查</option><option>不适用</option></select> |
| D3 仅 J2.3 接中点，近 0 / 412，常见 1 | <input size="6" aria-label="D3 A0" autocomplete="off"> | <input size="6" aria-label="D3 A1" autocomplete="off"> | <input size="8" aria-label="D3 flags 与黄灯" autocomplete="off"> | <select aria-label="D3结论" autocomplete="off"><option>未测</option><option>符合</option><option>复查</option><option>不适用</option></select> |
| D4 仅 J1.3 接中点，412 / 近 0，常见 4 | <input size="6" aria-label="D4 A0" autocomplete="off"> | <input size="6" aria-label="D4 A1" autocomplete="off"> | <input size="8" aria-label="D4 flags 与黄灯" autocomplete="off"> | <select aria-label="D4结论" autocomplete="off"><option>未测</option><option>符合</option><option>复查</option><option>不适用</option></select> |

断电拆掉分压器，再给两路各接一个 B10k 电位器。两固定端接本路 + 和 G，滑端接本路 IN。仅调绝缘旋钮。各记录低端、电气中点和高端的计数，参考约 0、385、842。另一通道保持不动，记录它的实际变化。

| 调节通道 | 低 / 中 / 高 | 另一通道变化 | 结论 |
| --- | --- | --- | --- |
| D5 只调 A | <input size="15" aria-label="D5 只调 A 三点读数" autocomplete="off"> | <input size="12" aria-label="D5 只调 A 另一通道变化" autocomplete="off"> | <select aria-label="D5 只调 A结论" autocomplete="off"><option>未测</option><option>符合</option><option>复查</option><option>不适用</option></select> |
| D6 只调 B | <input size="15" aria-label="D6 只调 B 三点读数" autocomplete="off"> | <input size="12" aria-label="D6 只调 B 另一通道变化" autocomplete="off"> | <select aria-label="D6 只调 B结论" autocomplete="off"><option>未测</option><option>符合</option><option>复查</option><option>不适用</option></select> |

## 5　连续采样与本地文件

固定两个输入，记下计划记录时长，启动连续采集。接收格式为 `seq,ms,a0,a1,flags,min0,max0,min1,max1,crc16`，每行含 CRLF。用[观察台](../dashboard/index.html)核对校验、均值、极值和标记，确认串口确有新数据。蓝灯只表示采完一组，不能证明电脑收到。

- 组起点目标间隔 100 ms，每组 16 对，目标间隔 6.25 ms，共约 94 ms。两个通道各保留 16 个读数。A0 低、A0 高、A1 低、A1 高分别计 1、2、4、8。最低值 ≤5 计低，最高值 ≥1018 计高，同一路可同时计入两项。均值处于中间也可能亮黄灯。不要主动施加异常电压。
- 采样计时或 ADC 返回值异常会丢组，亮黄灯、不闪蓝灯。发送缓冲余量不足时也会跳过整行，灯仍按完整组更新。仅凭缺样不能确定原因。若需记录灯态与串口差异，使用第 7 节附件号。
- 序号连续但板上组起点相隔超过 180 ms 时观察页计为长间隔。缺样和丢弃可能重合，分别记录。开串口首组等待超过 3.5 s 或采集中超过 450 ms 无有效更新时，另记静默次数及恢复情况。每组仅覆盖约 94 ms，范围提示不能用于证明信号持续正常。记录跨静默或拼接超过 450 ms 的残行次数。导出文件不含提示与异常统计，接入片段需另存。
- 逐路记录连续低值。3 组各自最大值均 ≤5 触发，3 组各自最小值均 >5 解除。坏行、缺样、长间隔、静默、乱序或复位会中断判断。干测空载或旋钮零位触发不证明断线。详见[观察台说明](../dashboard/README.md)。

| 记录项 | 填写 | 记录项 | 填写 |
| --- | --- | --- | --- |
| 计划时长 / s | <input size="14" aria-label="计划时长 / s" autocomplete="off"> | 实录时长 / s | <input size="14" aria-label="实录时长 / s" autocomplete="off"> |
| 首序号 / 末序号 | <input size="14" aria-label="首序号 / 末序号" autocomplete="off"> | 首 ms / 末 ms | <input size="14" aria-label="首 ms / 末 ms" autocomplete="off"> |
| 有效样本数 | <input size="14" aria-label="有效样本数" autocomplete="off"> | 缺样数 | <input size="14" aria-label="缺样数" autocomplete="off"> |
| 长间隔次数 | <input size="14" aria-label="长间隔次数" autocomplete="off"> | 丢弃行数 | <input size="14" aria-label="丢弃行数" autocomplete="off"> |
| 范围提示组数 | <input size="14" aria-label="范围提示组数" autocomplete="off"> | 接入片段行数 | <input size="14" aria-label="接入片段行数" autocomplete="off"> |
| A0 连续低值段数 | <input size="14" aria-label="A0 连续低值段数" autocomplete="off"> | A1 连续低值段数 | <input size="14" aria-label="A1 连续低值段数" autocomplete="off"> |
| 静默次数 | <input size="14" aria-label="静默次数" autocomplete="off"> | 恢复或中断记录号 | <input size="14" aria-label="恢复或中断记录号" autocomplete="off"> |
| 接入片段文件号 | <input size="14" aria-label="接入片段文件号" autocomplete="off"> | 串口来源佐证编号 | <input size="14" aria-label="串口来源佐证编号" autocomplete="off"> |
| CSV 文件编号 | <input size="14" aria-label="CSV 文件编号" autocomplete="off"> | 复测文件编号 | <input size="14" aria-label="复测文件编号" autocomplete="off"> |

| 项目 | 操作与参考 | 实测或记录 | 结论 |
| --- | --- | --- | --- |
| E1 连续性 | 检查序号和板上时间，记录缺样、长间隔、错行或复位现象。原因不明时注明待查，不得填零补行 | <input size="14" aria-label="E1 连续性" autocomplete="off"> | <select aria-label="E1结论" autocomplete="off"><option>未测</option><option>符合</option><option>复查</option><option>不适用</option></select> |
| E2 文件回读 | 断开串口并手动导出至未同步目录。核对表头、行数、首末序号和抽样数值，核对后再点“已核对文件”。重新导入核对 CRC，来源通常变成“CSV · 来源待核” | <input size="14" aria-label="E2 文件回读" autocomplete="off"> | <select aria-label="E2结论" autocomplete="off"><option>未测</option><option>符合</option><option>复查</option><option>不适用</option></select> |
| E3 重连 | 重开串口另建记录，核对复位和启动片段处理，前后两轮数据不混合 | <input size="14" aria-label="E3 重连" autocomplete="off"> | <select aria-label="E3结论" autocomplete="off"><option>未测</option><option>符合</option><option>复查</option><option>不适用</option></select> |
| E4 低值判断 | 核对 A0、A1 全低段的起止序号、解除或中断情况。保留原始记录，关闭范围筛选查看解除行。未观察到事件时如实记录 | <input size="14" aria-label="E4 低值判断" autocomplete="off"> | <select aria-label="E4结论" autocomplete="off"><option>未测</option><option>符合</option><option>复查</option><option>不适用</option></select> |

## 6　可选模块及双杯准备

只有前面的供电、接线和采集异常全部排除后才进行本阶段。断电移除干测附件，按[双杯实验](water-lab.md)检查两套 SEN0244。先核对[偏置线图](../electronics/water/assembly.svg)和[模块双向驱动要求](../testing/water/README.md)。模块输出负载未确认前不接入。下表 F1–F8 为验收项目编号。先完成 F5–F8 的断电与资料核对，再在无液体环境验证模块供电，再断电移除测试线并合盖。PPTC 压降算例不能替代实际电压测量。

| 记录项 | 填写 | 记录项 | 填写 |
| --- | --- | --- | --- |
| 模块及探头 A 编号 | <input size="14" aria-label="模块及探头 A 编号" autocomplete="off"> | 模块及探头 B 编号 | <input size="14" aria-label="模块及探头 B 编号" autocomplete="off"> |
| 带载 V5 / V | <input size="14" aria-label="带载 V5 / V" autocomplete="off"> | 环境温度复测 °C | <input size="14" aria-label="环境温度复测 °C" autocomplete="off"> |
| 带载 VA / V | <input size="14" aria-label="带载 VA / V" autocomplete="off"> | 带载 VB / V | <input size="14" aria-label="带载 VB / V" autocomplete="off"> |

| 项目 | 操作与参考 | 实测或记录 | 结论 |
| --- | --- | --- | --- |
| F1 模块极性 | 1 负接 G，2 正接本路 +，3 模拟经 HS 到偏置结点，结点回 IN。探头仅接匹配转接板 | <input size="14" aria-label="F1 模块极性" autocomplete="off"> | <select aria-label="F1结论" autocomplete="off"><option>未测</option><option>符合</option><option>复查</option><option>不适用</option></select> |
| F2 模块供电 | 分别核对两路带载电压。SEN0244 标称供电 3.3–5.5 V。检查接头松动、异常压降和发热 | <input size="14" aria-label="F2 模块供电" autocomplete="off"> | <select aria-label="F2结论" autocomplete="off"><option>未测</option><option>符合</option><option>复查</option><option>不适用</option></select> |
| F3 线束与合盖 | 干区绝缘固定，每路三线平铺，一条 2.5 宽扎带，扣头留在通道外，无压痕或夹线。线缆下弯，辅助盒另用 4 颗 M3 × 8 | <input size="14" aria-label="F3 线束与合盖" autocomplete="off"> | <select aria-label="F3结论" autocomplete="off"><option>未测</option><option>符合</option><option>复查</option><option>不适用</option></select> |
| F4 干湿分区 | 杯托另置接水盘，A 一条凸线接 J1，B 两条凸线接 J2。仅允许探头指定部分浸液，两杯不连通 | <input size="14" aria-label="F4 干湿分区" autocomplete="off"> | <select aria-label="F4结论" autocomplete="off"><option>未测</option><option>符合</option><option>复查</option><option>不适用</option></select> |
| F5 线束绝缘 | 记录 E 固件配置、转接板固定、盖和扎带配合。检查两端针序、正负线端到端连通、无短接和无裸露。测阻前线束两端均脱离板卡 | <input size="14" aria-label="F5 线束绝缘" autocomplete="off"> | <select aria-label="F5结论" autocomplete="off"><option>未测</option><option>符合</option><option>复查</option><option>不适用</option></select> |
| F6 线端 HS | 独立水样线的 SIG 至回板 IN 线端各约 4.7 kΩ，依次记录 A、B，不得直接短接 | <input size="14" aria-label="F6 线端 HS" autocomplete="off"> | <select aria-label="F6结论" autocomplete="off"><option>未测</option><option>符合</option><option>复查</option><option>不适用</option></select> |
| F7 线端 HB | 独立水样线的本路 V+ 至回板 IN 线端各约 10 kΩ，SIG 到 V+ 各约 14.7 kΩ。依次记录 A、B 或附件号 | <input size="14" aria-label="F7 线端 HB" autocomplete="off"> | <select aria-label="F7结论" autocomplete="off"><option>未测</option><option>符合</option><option>复查</option><option>不适用</option></select> |
| F8 输出驱动 | 记录两路模块能吸收及提供所需电流的证据和适配结论。3–6 mA 整机耗流不能作证明，未确认则停止双杯准备 | <input size="14" aria-label="F8 输出驱动" autocomplete="off"> | <select aria-label="F8结论" autocomplete="off"><option>未测</option><option>符合</option><option>复查</option><option>不适用</option></select> |

确认记录的配置标识为 E，且电路与配置相符。理论稳态正常包络 223–523，偏置前断线 589–625，回板线开路并有 4.7 MΩ 寄生通路时 0–17，IN 等于 V+ 时 817–850。这些仅作仿真对照。断线、短接和异常电压只在程序中注入，严禁实物复现。

## 7　问题闭环与结论

有未查明问题时保持断电。返修后另开记录，重复受影响步骤。若仅做干测，注明未装模块和未进行的项目。样机记录只适用于所列配置，不能作为医疗、安全认证或性能标定文件。

| 记录项 | 填写 | 记录项 | 填写 |
| --- | --- | --- | --- |
| 异常步骤与附件号 | <input size="14" aria-label="异常步骤与附件号" autocomplete="off"> | 原因及处置编号 | <input size="14" aria-label="原因及处置编号" autocomplete="off"> |
| 返修或复测编号 | <input size="14" aria-label="返修或复测编号" autocomplete="off"> | 未测项目及原因 | <input size="14" aria-label="未测项目及原因" autocomplete="off"> |
| 操作人确认及日期 | <input size="14" aria-label="操作人确认及日期" autocomplete="off"> | 复核人确认及日期 | <input size="14" aria-label="复核人确认及日期" autocomplete="off"> |

本轮记录状态　<select aria-label="本轮记录结论" autocomplete="off"><option>未实测</option><option>部分完成，待补测</option><option>异常停用，待复查</option><option>已完成所列干测</option><option>已完成干测和双杯准备</option></select>
