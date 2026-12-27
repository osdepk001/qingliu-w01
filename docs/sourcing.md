# 清流 W01 D 主板与 E 水样附件 · 选件与备料依据

打开[交互备料页](parts.html)可从图上点击元件，或搜索位号、参考型号和立创编号。原始[物料表](bom.csv)含 52 项物料、15 列，覆盖主板、工具、干测、水实验和选配件。[手装表](placement.csv)按 19 个位号逐行列出脚群中心、1 脚及方向，坐标原点为 PCB 元件面左上，单位毫米，向右和向下为正。手装表不可用于自动贴片。下列厂家与商城链接需主动联网查阅。

**当前为备选清单。尚未锁定供应商、询价、采购或验证批次。** 立创编号用于查找候选物料，不能替代完整制造商型号。未查到可靠对应项的编号留空。嘉立创中的自建封装没有绑定库料，不能直接按商城一键配料。确认可采购状态、最小包装、含税价、运费及替代审批后，再将实际单价填入[预算页](cost.html)。课程用采集台架禁止接入人体、血液或医疗设备。

## 板上用量和参考型号

| 位号 | 每台用量与型号 | 选型依据及来料要点 |
| --- | --- | --- |
| U1 | 1 块 [Arduino A000005](https://store.arduino.cc/products/arduino-nano)，[C19189484](https://www.lcsc.com/product-detail/C19189484.html) | 经典版，5 V，16 MHz，ATmega328P。[引脚顺序](https://docs.arduino.cc/resources/pinouts/A000005-full-pinout.pdf)和 USB 方向都要核对。预算按兼容板估价 22 元，原装板另询 |
| U1 插座 | 2 条 [Samtec SSW-115-01-F-S](https://www.samtec.com/products/ssw-115-01-f-s)，[C6236582](https://www.lcsc.com/product-detail/C6236582.html) | 1×15，2.54 mm。U1 的两排孔先装排母，模块要带公针。按实际尾脚对角和成品孔公差试插，核对 USB 高度 |
| R1、R2、R3 | 3 只 YAGEO [MFR-25FBF52-1K](https://www.lcsc.com/product-detail/C1364484.html) | 1 kΩ。干测另需同款 2 只，一起备料共 5 只 |
| R4、R6 | 2 只 YAGEO [MFR-25FBF52-4K7](https://www.lcsc.com/product-detail/C1371435.html) | 4.7 kΩ。与下拉电阻一起影响读数，焊前分袋测阻。水样线 HS 另用同款 2 只 |
| R5、R7 | 2 只 22 kΩ，厂商与料号待定 | 1/4 W、±1% 轴向卧装，折脚间距 10.16 mm，卧装本体不大于 7 × 2.7 mm，核对 Ø0.90 mm 成品孔。勿把E 板 HB 的 10 kΩ 装到这里 |
| C1、C2 | 2 只 [TDK FG14X7R1E475KRT00](https://product.tdk.com/en/search/capacitor/ceramic/lead-mlcc/info?part_no=FG14X7R1E475KRT00)，立创编号未核实 | 信号滤波。4.7 µF、X7R、25 V、±10%，标称脚距 2.50 mm，板上 2.54 mm。按宽 4.5、厚 3.0、高 5.5 mm 上限试配，检查脚形、偏移和实际偏压下的有效容量 |
| C3、C4 | 2 只 [KEMET C320C104K5R5TA](https://search.kemet.com/download/specsheet/C320C104K5R5TA)，[C600221](https://www.lcsc.com/product-detail/C600221.html) | 电源去耦。100 nF、X7R、±10%，耐压至少 16 V，参考件 50 V。2.54 mm 脚距。最大厚度 3.18 mm，C3 与 F1 紧邻，须校对本体偏移 |
| F1、F2 | 2 只 [Bourns MF-R005-2](https://www.bourns.com/docs/product-datasheets/mf-r.pdf)，[C913267](https://www.lcsc.com/product-detail/Resettable-Fuses_BOURNS-MF-R005-2_C913267.html) | 标称 5.1 mm 脚距，板上 5.08 mm。最大宽 8.0 mm、厚 3.1 mm。样件检查焊脚成形、相邻焊点、热影响和压降 |
| D1 | 1 只 [Kingbright WP7113LGD](https://www.kingbrightusa.com/images/catalog/SPEC/WP7113LGD.pdf) | 绿色漫射。[C6751669](https://www.lcsc.com/product-image/C6751669.html) 只有图片索引作为检索线索，未确认该编号详情，下单前需二次核对 |
| D2 | 1 只 [Kingbright WP7113LVBC/D](https://www.kingbrightusa.com/images/catalog/SPEC/WP7113LVBC-D.pdf)，[C6350219](https://www.lcsc.com/product-detail/C6350219.html) | 透明蓝光。先在盒盖下观察亮度和眩光 |
| D3 | 1 只 [Kingbright WP7113LYD](https://www.kingbrightusa.com/images/catalog/SPEC/WP7113LYD.pdf)，[C7117619](https://www.lcsc.com/product-detail/C7117619.html) | 黄光漫射，对应图纸 AMBER。三灯都用 Ø5 mm，右脚阳极 |
| J1、J2 | 2 只 [Phoenix Contact 1729131](https://www.phoenixcontact.com/en-us/products/printed-circuit-board-terminal-mkdsn-15-3-508-1729131)，[C91154](https://www.lcsc.com/product-detail/C91154.html) | **待试配。** 3 位、脚距 5.08 mm，宽 15.24 mm、深 8.15 mm。候选推荐 Ø1.30 mm，Rev D 的镀后成品孔改为 Ø1.50 mm。偏离推荐值，须确认孔差、试插与试焊 |

19 个位号合计包含 1 个 U1 模块、7 个电阻、4 个电容、3 只 LED、2 只 PPTC、2 个三位端子。两条排母共用 U1 孔位，不另计位号。安装孔不计入 68 个电气焊盘。

## 先解决三处实物问题

1. **端子和导线。** 参考件插针标称截面 0.5 × 1.0 mm，名义对角约 1.12 mm。在 Ø1.50 mm 成品孔内居中时角点余量约 0.191 mm，Ø3 mm 铜盘名义环宽 0.75 mm。Ø1.45 mm 只是[几何计算](../testing/mech/README.md)的成品孔低限假设，组合误差仍可能卡阻。用最小成品孔与最大插针尺寸复核，再试插全部三脚。检查焊锡填充、线束受力、右侧进线、螺钉方向和线径。若不满足，调整设计或更换端子并重跑检查。不要强压引脚或手工扩大金属化孔。
2. **灯窗和光强。** 三种 LED 的手册在 2 mA 下给出约 1.90、2.65、1.85 V 的典型正向压降。用 5 V 理想高电平和 1 kΩ 粗估电流分别为 3.10、2.35、3.15 mA。实际压降随电流变化，GPIO 输出也有压降。蓝灯比另两只亮，完整组结束时蓝灯亮约 20 ms，正常约每秒 10 次，避免近距离直视。先低装并用盖板试视角和眩光。高装选件为 6 段独立绝缘支撑套管，需结合灯身和短脚长度裁切，不能靠裸脚支撑。
3. **供电与装配。** 先用[实寸纸模](../mechanical/template.svg)检查孔位，四个 Ø3.60 mm 非金属化安装孔与 M3 螺钉的单边名义余量为 0.30 mm。实板四颗螺钉应能同时自由穿入。确认排母、USB 插头、F1 与 R3、C3、F2 与 Nano 尾部的间隙。PPTC 有热动作延迟，两路共地，不能提供电气隔离。详见[计算和假设](analog.md)及[试装测算](../mechanical/fit.html)。

## 板外附件与预算

- 干测用两个带绝缘旋钮的 B10k 线性电位器、两组三芯引线、另备两只 1 kΩ 电阻、绝缘测试板与 4 根跳线。只在干区使用，按[接线顺序](electronics.md)分开测试。
- 水实验用两套 [DFRobot SEN0244](https://wiki.dfrobot.com/sen0244)，每套配自己的转接板、探头及三芯转接线。若附赠线已适配，避免重复购买。模块本体和所有接头留在干区。先确认模块的模拟输出能双向驱动[远端偏置负载](../testing/analog/harness.md)，再按[水实验指南](water-lab.md)备齐独立杯、膜袋、夹具和接水盘。
- [E 转接板](../electronics/water/assembly.svg)约 48 × 56 mm，布置在模块侧干区。HS1、HS2 为 4.7 kΩ，与主板串阻共四只。HB1、HB2 为 10 kΩ，均用 ±1%、1/4 W 轴向电阻。HB 没有锁定厂商和料号。核实本体长径、折脚距 10.16 mm 与引脚孔径。W3、W4 接两套模块线，W1、W2 接另两组回板线。两路电源分开，四组三芯线均直焊。覆铜、孔径和板厚按[板图](../electronics/water/README.md)复核。
- [E 转接板独立盒](../mechanical/water/README.md)另含两件打印件、8 颗 M3 × 8 螺钉、4 片绝缘垫片、4 条扎带，合计约 9.87 元。新增裸板 5 元、回板线 2 元，去掉原绝缘支撑 1 元，整体预算增加 15.87 元。
- [主机等五件打印件与紧固件](../mechanical/README.md)全部计入完整预算。主盒含两座过线台，合盖后 116 × 88 × 42.4 mm，另计线束和外露紧固件空间。主盒用 8 颗 M3 × 8 mm、4 片尼龙垫片，选用辅助盒再加 4 颗同款螺钉。自备项目以零元列出，实际缺少的工具需另计。
- 主机两路各用一条尼龙扎带，宽 2.5 mm、厚 ≤1.2 mm、长约 100 mm。两座过线台各宽 17 mm，沿出线方向有 R2.4 mm 圆角，核对 4.4 × 3.0 mm 穿带通道，扣头留在通道外。预算只计一次装配，换线需另备。

| 配置 | 每台假设预算 | 口径 |
| --- | ---: | --- |
| 主机 | 62.94 元 | 含两只 PPTC、两条扎带及 0.30 元高装套管，低装可省套管 |
| 主机加干测 | 68.04 元 | 在主机上加 5.10 元 |
| 主机加双杯 | 268.47 元 | 在主机上加 205.53 元，不含辅助盒与干测附件 |
| 双杯含辅助盒 | 276.03 元 | 在双杯配置上加 7.56 元，不含干测附件 |
| 全部配齐 | 281.13 元 | 主机只计一次，含干测、水实验和辅助盒 |

预算仅供比较教学配置，不含运费、起订差额、损耗、人工和未拥有的工具。外部型号未经实物验证。所有结果都应在[首件记录](qa.md)中按本台样件重做。
