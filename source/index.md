# QICK ZCU216 使用手册

本手册介绍一套基于 ZCU216 评估板、RF 板 v2 和 QICK 固件的脉冲发生与采集仪器。它有 4 路射频输出、4 路直流输出、2 路射频输入、2 路直流输入和 4 个数字输出，全部由一个时序处理器统一调度，命令的时间步进是 2.3 ns。

手册说明怎样连接设备、怎样写脉冲程序、怎样取回数据，并给出典型的技术指标。

适用固件：`2026-11-28_216_tprocv2r26_rfbv2_v6tile1_palign_c`。硬件配置见[机箱与端口](#ports)。

```{toctree}
:maxdepth: 3

getting_started
hardware
tutorials
software
api
guides
troubleshooting
helpers
changelog
```

(about)=
## 关于本手册

作者：Shihao Ru，新加坡南洋理工大学（NTU）Weibo Gao 教授课题组。

- **在线阅读**：手册也发布在 [https://quantru.org/qick-zcu216-manual/](https://quantru.org/qick-zcu216-manual/)（中文版：[https://quantru.org/qick-zcu216-manual/zh/](https://quantru.org/qick-zcu216-manual/zh/)）。
- **授权**：手册正文和插图按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 授权，转载、翻译和修改时注明出处；示例程序和辅助模块按 MIT 许可证授权。
- **适用固件**：上面的固件是基于 QICK 自行构建的版本，不属于 QICK 官方发布。需要的话请联系 Shihao Ru（shihao.ru@ntu.edu.sg）获取，改动见[本手册对应的固件](#maintenance-fw)。
- **免责声明**：本手册按"现状"提供，不作任何明示或暗示的担保。技术指标是在一台设备上测得的典型值，不是保证值；换了设备、固件或接线，结果可能不同。连接外部器件前，先按[机箱与端口](#ports)核对电平。因使用本手册造成的设备损坏、数据损失或其他后果，作者不承担责任。
- **商标**：QICK、ZCU216、AMD、Xilinx、Read the Docs 等名称属于各自的所有者。本手册与这些机构没有关联，也没有经过它们的认可。
