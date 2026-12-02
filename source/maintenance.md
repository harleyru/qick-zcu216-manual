# 固件与维护

日常使用不需要看这一页。以下内容写给管理设备的人，说明固件包含哪些模块、重启服务后要做什么，以及如何更换固件。

(maintenance-fw)=
## 本手册对应的固件

本手册对应的固件是 `2026-11-28_216_tprocv2r26_rfbv2_v6tile1_palign_c`，`print(soccfg)` 输出的构建时间为 `Fri Nov 27 21:43:34 2026`。

这个固件不在 QICK 官方发布里。可从 [GitHub Release](https://github.com/harleyru/qick-zcu216-manual/releases/tag/firmware-2026-11-30) 下载。如有问题，请联系 Shihao Ru（shihao.ru@ntu.edu.sg）。

它基于 QICK 官方的 ZCU216 + 射频板 v2 标准固件（`2025-08-16_216_tprocv2r26_rfbv2_standard`），做了以下三处修改。

| 改动 | 官方固件 | 本固件 | 对使用的影响 |
|---|---|---|---|
| RF Out 的发生器（gen 4–7） | 3 个内插发生器 + 1 个 8 路复用发生器，6.88 GS/s | 4 个全速率发生器，9.58 GS/s | 支持全速率任意包络，可逐脉冲设定频率和相位，没有复用发生器 |
| 相位对齐模块 | 无 | 有，接在处理器触发口 4 | 校准对齐偏移并在程序开头加前导后，多次加载之间相位可重复，见[相位重复性](#phase) |
| 全速率发生器的版本 | 修订 6 | 修订 8 | 内部延时略有变化，功能相同 |

其余模块均与官方固件相同，即处理器 tProc v2 修订 26、DC Out 的内插发生器、所有读出通道、边沿计数、时间标记模块，以及 DDR4 和 MR 缓冲区。

查阅 QICK 官方文档时，需要记住下面三点差别。

- 没有复用发生器，官方示例里用 `config_mux_gen` 的代码在这里不能用。在本固件的 9.58 GS/s 配置下，全速率发生器和复用发生器不能放在同一块子卡上，因为同一子卡的 4 个 DAC 共用一个采样时钟，而复用发生器需要的数字混频通路最高只支持 7.0 GS/s。
- 数字管脚只有 0–3 可用。触发口 4 用于相位对齐模块，`soccfg` 不把它列为输出管脚。
- RF Out 的发生器没有数字混频器，调用 `declare_gen` 时不要给 `mixer_freq`。

(maintenance-multitone)=
## 多频固件

多频固件为 `2026-11-30_216_tprocv2r26_rfbv2_v6tile1_palign_sum_a`，`print(soccfg)` 输出的构建时间为 `Mon Nov 30 06:33:15 2026`，也在同一个 [GitHub Release](https://github.com/harleyru/qick-zcu216-manual/releases/tag/firmware-2026-11-30) 中提供下载。

它在上一节的固件基础上增加了一处改动。

| 改动 | 上面的固件 | 多频固件 | 对使用的影响 |
|---|---|---|---|
| 没有子卡的全速率发生器（gen 0–3） | 没有输出 | 数字相加到 RF Out 的四个发生器上，由处理器数据口上的路由字选择加到哪一个输出 | 一个 RF 输出可以同时带最多五个频率，见[多频输出](#multitone) |

其余模块和 `soccfg` 里的通道均与上一版相同。换用后的几处差别（如所有 RF 输出晚 10 ns 等）见[和原固件的差别](#multitone-diff)，安装步骤见[更换固件](#maintenance-change)。

(maintenance-restart)=
## 重启 qick-server

:::{admonition} 重启会影响所有正在使用设备的人
:class: warning

重启会重新加载固件，正在运行的程序会停止，射频板设置复位，对齐偏移校准失效。重启前先确认没有别人在用设备，并关闭输出。
:::

如果 qick-server 装成了系统服务，在板子上执行下面的命令，服务名以你的实际安装为准：

```bash
sudo systemctl restart qick-server.service
```

重启后按顺序执行以下步骤：

1. 等几分钟。刚重启时各时钟之间的相位还在漂移，这时做的校准无法长期使用。
2. 重新[校准对齐偏移](#phase-shift)。校准程序开头自带一次预热运行。如果不做校准，先运行一次程序并忽略其结果，因为重启后的第一个程序可能读回无意义的数据。
3. 重新设置射频板。RF Out 的两级衰减器各自回到了 31.75 dB（共 63.5 dB），RF In 的衰减器回到了 31.75 dB，DC In 放大器已关断，滤波器也要重新设置。

(maintenance-change)=
## 更换固件

每一版固件是一个目录，里面的 `.bit` 和 `.hwh` 两个文件要放在一起。qick-server 的启动脚本里有一行用来指定加载的 `.bit` 文件。

1. 把新固件的目录复制到板子上。
2. 备份启动脚本，然后把其中指定固件的那一行改指新的 `.bit` 文件。
3. 重启服务，按[重启之后](#maintenance-restart)的步骤操作。对齐偏移校准只适用于带相位对齐模块的固件。
4. 重新生成[设备配置文件](#maintenance-soccfg)。
5. 用[快速开始](#quickstart)的两个例子确认输出和读出正常。如果新固件的通道分配不同，例子里的通道号要跟着改。

要退回原来的固件，把那一行改回去，重启服务，再把第 3 到第 5 步重做一遍。

(maintenance-soccfg)=
## 设备配置文件

离线编译用的 `helpers/zcu216_soccfg.json` 是从设备上读出来的。更换固件后，先备份原文件，然后重新[连接](#install-connect)设备并用新的 `soccfg` 重新生成该文件：

```python
with open("helpers/zcu216_soccfg.json", "w") as f:
    f.write(soccfg.dump_cfg())
```
