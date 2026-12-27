# 清流 W01 Rev D · 本机仿真与软件回归

**本轮 E 水样复核**　[交互回放](water/index.html) · [端点和时间模型](water/README.md) · [转接板检查](../electronics/water/README.md) · [外壳验证](../mechanical/water/README.md)

运行完整回归前，先按[固件说明](../firmware/README.md)生成两个 HEX。E 版独立执行 188 个窗口、12,032 次 ADC 转换。每路均遍历七段故障与恢复，另有六组单点极值边界。测试包括 1,296 种双路边界序列、协议配置混入、计数回卷、坏行与伪终端。电路求解用理想采样网格生成输入码，模拟器逐码注入以验证实际固件。这个过程不能检验实物模拟带宽或输出驱动能力。下方 100 kΩ 线束结果均为 D 对照。

[交互报告](index.html)　·　[验证摘要](session.txt)　·　[首件验收](../guide.html#qa)

仅供清水和食盐水教学。全部输入均为模拟数据，没有接入人体、物理串口或医疗设备，未制板、烧录、试装或试焊。通过下列检查不能推论现场检出率。

## 三个旧问题怎么回放

1. [同一批起点重放](analog/matched.py)使用 [C.1 原始时刻](emulator/revc1-events.json)和 [D 版时刻](emulator/events.json)，每个场景均为 8,000 个事件起点。500 ms 拉到零、2,500 ms 理想开路、3,050 ms 且有 0.30 µA 漏电的开路，C.1 低值命中依次为 4,019、4,515 和 0，D 版均为 8,000。
2. [连续输入与 36 万组起点](analog/README.md)核对每个保留读数，再分开计算瞬时低值和连续三组的疑似断线。另对[带偏置水样线](analog/harness.md)计算 512 个直流端点、409,600 个断开和恢复相位。另外用 ngspice 核对 513 个工作点。SIG 至 HS 断开前后可同为 176 计数，回板线断开后也可能受寄生通路影响而漏报。A、B 的判定彼此独立。另用 1,620 条组合路径、9,720 行记录逐行核对两个接收端。
3. [机械检查](mech/README.md)覆盖 5 件 STL、34 条穿行路径和 16 组端子倾斜条件。另对整只三脚端子检查 17,280 组姿态。旧卡孔算例在限定倾斜方向有约 0.078 mm 余量。按相同公差假设、1.5° 任意倾斜方向，保证下界约 0.072 mm。超出假设、试焊填充和真实受力另验。

## 其它回归

- [电路回读](../electronics/README.md)包括两种导出、引脚 CSV、68 个脚位和 42 个故障反例。[电路仿真](analog/README.md)包括 9 组直流工况、128 组分压端点、2,000 个频点、108 组参数变化，以及单路阶跃、断开和共用供电扰动。
- [固件模拟器](emulator/README.md)执行本版 3,886 字节 HEX。13 组稳态与边界、5 组尖峰、12 组同源干扰和 120 组连续事件合计 150 行，逐行校验 CRC、极值和均值。两路保留样本最大间隔为 6.2990 / 6.2989 ms。
- [固件压力测试](firmware/README.md)运行 480 万组虚拟采样，核对正常运行、回卷、拥塞、异常读数、掉电和15 种故意变异。保留 160 Hz 混叠反例。可对照[三种采样排布](firmware/schedule.md)。
- [串口接收器](serial/README.md)覆盖 9 组基础伪终端、超时残行与额外坏行插入测试，以及 [7 组模拟回放](roundtrip.json)。两个读取端拒绝 16,002 个单比特翻转、数字替换及截断样例，分类一致。把 404 改为 405 而保留旧 CRC 的反例被拒绝。重算 CRC 可通过，校验码不能验证来源。
- [观察台](../dashboard/README.md)与命令行对连续输入的 8 次状态切换一致。86,400 组是约 2.4 小时的数据容量，测试采用加速回放。

## 本机复测

先按[固件说明](../firmware/README.md)从源码编译 HEX，再在项目根目录运行下列命令。默认命令不安装软件、不开服务器、不访问既有串口，不会下载或烧录程序。首条含原有检查、ngspice、四种 Rev D HEX 回放、主机压力、伪终端、公差与报告复核。第二条是独立的断网浏览器回归，要求本机能加载 Playwright 和 Chrome。

```sh
sh testing/check.sh
sh tools/browser.sh
```

源码包 保留工程、报告、代码、网表及 AVR8js，未分发平台专属的编译器、ngspice 或浏览器。换机器只查看报告、原始数据和工程不需要安装工具。复跑需要 Python 3.9+、Node.js 18+、C++11 编译器、POSIX 伪终端，另外按以下情况准备。

- 电路求解器由 [ngspice 47 官方源码](https://downloads.sourceforge.net/project/ngspice/ng-spice-rework/47/ngspice-47.tar.gz)编译。源码 SHA-256 为 `894e649651f1838a14095e5a5439e7d3aa63e87ede14d283173fda4fcdef675f`。可把 NGSPICE 设为已有可执行文件的绝对路径。仿真脚本只执行本地生成的网表。
- 已随附 [AVR8js 0.21.2](https://registry.npmjs.org/avr8js/-/avr8js-0.21.2.tgz) 的 CommonJS 代码及[许可](emulator/vendor/avr8js/LICENSE)。单独执行 `node testing/emulator/run.cjs` 或加 `--hum`、`--spikes`、`--events` 可以使用已保存的输入运行本地编译的 Rev D HEX。
- 重编译使用[固件工具链](../firmware/README.md)。其他机器可设 AVR_TOOLCHAIN、AVR_CORE。不同版本的编译器可能产生不同的二进制，请勿用新的指纹覆盖旧测试结果。
- 重建留档前先保留现有版本。按顺序对电路脚本、HEX 四种模式、`testing/analog/windows.py` 和串口回放脚本使用 `--report`，再按各目录说明复核压力、串口及公差。运行 `python3 -B testing/report.py` 生成交互报告。Rev B 对照来自[历史仿真摘录](emulator/revb-baseline.json)。
