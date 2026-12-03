# 嘉立创 EDA 原生分压仿真

在 macOS（Apple Silicon）上的嘉立创 EDA 专业版 3.2.186，使用「文件 → 导入 → 嘉立创 EDA（专业版）」导入同目录的 .epro2，新建本地工程，打开 MB05 R49-R50 ACT_MON 7.4V 仿真页并运行。2026 年 12 月 3 日 23:41:58（成都时间）的运行生成两条波形。PRV1 测 R49/R50 中点 ACT_MON，PRV2 测 ACT_V 输入。项目内布线按元件真实引脚坐标回读核对过。

本次在 Mac 本地编译了嘉立创公开的仿真服务，通过 EDA 使用的本机接口执行 NGspice。服务源码提交为 f06a1dd20b60ea37284ab8033269ddf1212f31af，运行库为 ngspice 47。为适配 Apple Clang 与 libc++，调整了编译链接、头文件和兼容类型。服务只在本机环回地址监听。测试记录通过在请求、响应边界各保存一份原始文件取得，计算使用真实 NGspice。本工程可在配有兼容引擎的嘉立创客户端重新导入。另见[嘉立创服务端源码](https://github.com/easyeda/easyeda-simulation-engine/tree/f06a1dd20b60ea37284ab8033269ddf1212f31af)及[官方仿真入门](https://prodocs.lceda.cn/cn/simulation/quick-start/)。

在 7.4 V 理想直流源和标称电阻下，从 0 到 25 ms 共得到 5,008 个同步时间点，两条曲线均保持平直。R49 为 127 kΩ，R50 为 10 kΩ，分压计算为 7.4 × 10 / 137 ≈ 0.5401459854 V，与每个采样点一致。此次查询的是供 U12.3 使用的舵机电源监测分压，不含比较器输出功能。

本次运行记录了 0 项仿真错误和 1 项初始化提醒，原文可在引擎日志中查看。引擎未找到 spinit 初始化文件，随后正常结束了由理想直流源和两个电阻构成的计算。未在这个回路中验证需要额外初始化的模型。实物参考源误差、电阻容差、比较器输入特性和动态负载仍需另外验证。

| 文件 | 内容 |
|---|---|
| jlc-emitted.cir | 嘉立创实际发给引擎的网表 |
| jlc-response.json | 引擎实际回传给嘉立创的两条完整波形及提醒 |
| jlc-waveforms.csv | 同步时间、ACT_V 与 ACT_MON 两路电压 |
| jlc-engine.log | 本次运行的原始服务端日志 |
| native-divider-readback.json | 独立回读的引脚连接、模型与瞬态参数 |
| summary.json | 采样数、范围、解析结果和原始文件的 SHA-256 |
