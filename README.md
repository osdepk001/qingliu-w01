# 清流 W01 F · 双杯扩散教学数字样机

**简体中文** · [English](README.en.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md)

下载源码并解压后，用浏览器打开根目录的 `index.html`。在线浏览源码时可直接查看 [设计图](electronics/assembly.svg)、[仿真说明](testing/README.md)和[元器件清单](docs/bom.csv)。

**[打开本地项目首页](index.html)**　·　[三维拆装](mechanical/viewer.html)　·　[离线观察台](dashboard/index.html)　·　[物料与预算](docs/cost.html)　·　[使用手册](guide.html)

**当前方案采用 F 独立教学采集板。** 解压后打开下方的离线仿真页。F 用自己的 W01F 固件和 F1 记录格式。不得与 D、E 版混接或混用固件、数据。仅作清水、食盐水双杯教学，禁止接入人或动物、体液、医疗管路和临床设备。未打样、烧录、打印、试装或实测。

[F 故障扫描及帧回放](testing/fast/index.html) · [嘉立创原理图和 PCB](electronics/fast/W01F_LCEDA_Std.zip) · [F 机盒装配](mechanical/fast/assembly.svg) · [40 项物料](docs/bom-f.csv) · [F 预算](docs/cost-f.html) · [仿真边界](testing/fast/README.md)

双相激励在指定模型中可识别 68 kΩ 寄生通路掩盖的断线，10 kΩ 反例仍可漏检。比较器在 20 µs 高值脉冲模型的 1,000 个起点均触发，短时开路仍可漏检。正向限流和二极管钳位有工作范围。缓冲器降低了模块负载，双向驱动仍需实测。U3 用 MCP6562-E/SN 窄体 SOIC-8 和同脚序转接载板。

无模块干测主机估算 74.61 元，双杯配置 263.07 元，含可选辅助盒 270.63 元，未询价。F 的独立程序、工程文件和历史记录分目录存放。统一构建脚本生成三份 HEX，完整回归需三份同时存在。预算表修改后另运行 `python3 -B docs/cost-f.py`。

本项目把长期目标“降低透析服务成本”拆成两项可以独立复核的工作。W01 用常压敞口杯、清水和食盐水演示小离子扩散，验证双通道采集与本地记录。另有[机构成本比较工具](docs/lifecycle.html)，用于分析采购、运维、耗材和实际使用量，不引用台架材料费推断医疗服务价格。

> **W01 不能用于血液透析或诊疗。禁止接入人体、动物、血液、体液、医疗管路或临床设备。** 本版没有血路、治疗执行器、医疗隔离或防水能力。仅完成数字样机。未采购、打样、烧录、打印、试装或实测。设备安全边界和机构合作建议见[后续研究](docs/roadmap.md)。

## 历史配置 · E 水样转接板与 D 主板

[七种故障回放](testing/water/index.html) · [转接板嘉立创工程](electronics/water/W01E_LCEDA_Std.zip) · [E 板接线与复核](electronics/water/README.md) · [焊线图](electronics/water/assembly.svg) · [独立盒](mechanical/water/assembly.svg) · [电路假设与漏报边界](testing/water/README.md) · [合成 CSV](testing/water/simulated_water.csv)

**先选对配置。** 主板保留 D 版。干测使用 W01。水样使用 E 双路转接板、独立盒和 W01E 固件（W01E.hex），替换原 100 kΩ 偏置接头。每路 HS 为 4.7 kΩ，HB 改为 10 kΩ。不要重复安装旧偏置电阻。脚本一次编译两版，直接用 IDE 的默认设置只会得到 D。

在相同的旧反例中，SIG 断开前后从 176 → 176 变为 346 → 610。按 E 模型扩展端点，正常 223–523，偏置前断开 589–625，回板线断开且有 4.7 MΩ 寄生通路时 0–17，IN 与正极等电位时 817–850。每组低至 120 或高至 560 即标记，720 起另提示异常高值。两端接收器按连续三整组确认。配置标记在 flags 位值 16，禁止在一段记录内混用。

**仿真有边界。** 更强的寄生通路可能产生 236 等窗口内读数，短时故障仍会漏报。模块输出驱动及实物装配未经验证。禁止实物短接、过压注入或带电换线。HB 及板上下拉电阻尚未锁定厂商和料号。新附件两件 STL 与原五件分开，预算增加 15.87 元。水样不含选配辅助盒时约 268.47 元。

### 原 D 设计与旧线束测试对照

[交互仿真报告](testing/index.html#windows)　·　[偏置线接线图](electronics/harness.svg)　·　[装配公差复核](testing/mech/README.md)　·　[离线复跑](testing/README.md)

| 原问题 | 这次改了什么 | 在同一旧用例中的表现 |
| --- | --- | --- |
| 组间最长约 907 ms 没有有效读数 | 组周期从 1,000 ms 改为 100 ms。每组仍有 16 对交替读数，每对目标相隔 6.25 ms | HEX 仿真中 A0 和 A1 最大间隔分别为 6.2990、6.2989 ms。500 ms 低电平的 8,000 个起点，低值命中从 4,019 增至 8,000 |
| 0.30 µA 漏电掩盖开路 | 主板 R5/R7 改成 22 kΩ 下拉。水样线在模块端新增偏置，观察台与 Python 分别判断两路连续三组低值 | 持续 3.05 s 的带漏电开路，8,000 个起点从零次命中变为全部出现低值。偏置线模型正常零输出 30–33，回板线开路稳态 0–1 |
| 端子斜入时卡孔 | J1/J2 六孔改为 Ø1.50 mm，Ø3 mm 焊盘不变。过线台加宽为 17 mm，边缘 R2.4，三根线平行引出 | 同一倾斜 1.5° 的反例，按两版成品孔低限假设 Ø1.28 与 Ø1.45，几何余量从 −0.00654 变为 +0.07846 mm |

**读数解释。** 上表是模型和固定起点的结果。单个低值提示与连续三组疑似断线分开统计。带漏电开路持续 500 ms 时，8,000 个起点均读到过低值，均未满足三整组条件。50 ms 降零仍可能完全漏掉。输出端到偏置接头之间断开可能仍有 171–181 计数。低值也可能来自对地短路、掉电或未装偏置。详见[断点范围与驱动电流](testing/analog/harness.md)。

**补充复核。** 固件会丢弃采样起点延迟超过 500 µs 的组。接收端会在坏行处中断连续计数，并丢弃跨静默或拼接超过 450 ms 的残行。寄生导电通路可能掩盖断线。上表的端子余量只对应给定倾斜方向，按相同假设，1.5° 任意方向的余量下界为 +0.07240 mm。

**D 版历史说明。** 原 D 十列 CSV 沿用 C 版格式，文件内没有 C、D 版本号。旧采样率与电路不同，两个版本不可混作一组实验。10 Hz 下 86,400 组约 2.4 小时。新孔比候选端子的推荐孔大 0.20 mm，尚待实物试配、试焊，模块双向电流能力未确认。

## D/E 版的使用方法

1. 在浏览器本地打开 [index.html](index.html)，无需服务器、账号或网络。查看合成演示、旋转模型或修改预算。请先确认观察页的样本来源，合成数据不能作为实测证据。
2. 嘉立创 EDA 专业版全离线模式导入[原理图与 PCB 标准版联合包](electronics/W01_LCEDA_Std.zip)。原 D 主板 PCB 的 126 项编辑器检查未发现问题，原理图检查未报错或警告。[设计记录](electronics/README.md)含重建步骤。查看板卡可直接打开[原理图](electronics/schematic.svg)、[PCB](electronics/pcb.svg)和[装配图](electronics/assembly.svg)。
3. 先评审[52 行物料表](docs/bom.csv)和[选件依据](docs/sourcing.md)，再按[电子指南](docs/electronics.md)做实物配合和无液体检查。干测和水实验共用一台主机。两种附件都购置且包含辅助盒的合计预算为 281.13 元。其中干测配置 68.04 元，双杯含辅助盒 276.03 元。未询价，未计全部工具、运费、人工、损耗和起订量。可在预算页输入供应商实际单价。新增的 22 kΩ 电阻按通用规格列出，未锁定厂家及商城编号。
4. [固件源码](firmware/W01/W01.ino)、[编译脚本](firmware/build_avr.sh)、[串口格式](firmware/README.md)和[观察台说明](dashboard/README.md)配套。原主机外壳、上盖、双杯托和辅助盒共五个 [STL](mechanical/parts/)，见[机械装配](mechanical/README.md)。完成实物干测前不开展[双杯水实验](docs/water-lab.md)。

## 如何复查

参见[离线检查摘要](docs/validation.txt)。本机离线重跑检查需 Python 3.9+、C++11 编译器和 Node.js 18+。检查程序会刷新两份 JSON 验证报告，不打开串口。重编译会更新 HEX 和容量记录。

```sh
# 先检查源码、设计、结构、BOM 和界面
sh tools/check.sh
# 参见 firmware/README.md，两个路径需替换成各自的本地安装目录
AVR_TOOLCHAIN=/path/to/avr-toolchain AVR_CORE=/path/to/ArduinoCore-avr sh tools/build-local.sh
# 完整回归还需本机 ngspice 和 POSIX 伪终端
sh testing/check.sh
```

源码包不附带编译器、Arduino 核心或已链接的 HEX。复核目标固件请用 avr-gcc 7.3.0-atmel3.6.1-arduino7 和 Arduino AVR Boards 1.8.8，参见[固件说明](firmware/README.md)。完整回归会核验编译产物的 SHA-256。手册静态页面已生成，更改 Markdown 后可用本地 Node.js 和 marked 包运行 `node tools/guide.cjs` 更新。

更改 BOM 后要运行下列两条生成命令，再运行整套检查。型号或设计变更还需更新独立预期、重新审核封装和运行专业版检查。交付时的[文件指纹](electronics/review.json)只用于发现偏离原版的改动。若修改了设计文件，当前版检查将主动报差异，不要直接覆盖指纹跳过技术复核。

```sh
python3 -B tools/parts.py
python3 -B tools/sync_cost.py
```

可选浏览器回归依赖本机 Playwright 和 Chrome。在可以解析 Playwright 的 Node.js 环境运行 `sh tools/browser.sh` 即可。测试采用临时配置和断网模式，不打开实际串口。

## 源码与数据

这份 F 独立板及历史 D、E 方案的源码快照含嘉立创标准版工程、可编辑模型、固件源码、测试和合成数据。此前版次仅提供报告所需的对照数据。专业版项目数据库、原始运行日志和用户采集文件均不随附。

观察台支持离线使用。请勿录入患者资料。手动导出的 `W01-*.csv` 与 `local-data/` 默认被 Git 忽略。提交修改前仍须检查新增文件。运行 `python3 -B tools/pack.py` 可按固定清单生成带 SHA-256 校验表的源码包 `W01_F_sources_local.zip`。

## 许可证

本项目的原创文件采用 [MIT 许可证](LICENSE)。第三方 AVR8js 代码保留其[原作者声明和 MIT 许可](testing/emulator/vendor/avr8js/LICENSE)。
