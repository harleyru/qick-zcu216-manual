# 安装与连接

电脑端需要 Python 环境和 QICK 库。设备通过以太网连接，不需要驱动。

(install-need)=
## 需要什么

| 项目 | 要求 |
|---|---|
| 网络 | 电脑和设备在同一个受信任的网段，并且知道设备的 IP 地址 |
| Python | 手册的例子用 3.12 运行 |
| NumPy | **1.26**。不能用 NumPy 2 |
| QICK 库 | 0.2.422 |
| Pyro4 | 电脑和设备之间的远程调用库，随 `qick[full]` 安装 |
| 设备端 | 板上运行着 QICK 的 Pyro 服务（下文称 qick-server），加载的是本手册对应的固件 |

:::{admonition} 必须用 NumPy 1.26
:class: warning

用 NumPy 2 编译程序会报 `to_int has not been called on this QickParam`。这是 QICK 库的限制，和固件无关。
:::

(install-pc)=
## 安装电脑端的软件

用运行示例的那个 Python 环境执行：

```powershell
python -m pip install "numpy==1.26.*" "qick[full]==0.2.422"
```

`qick[full]` 会同时装上 Pyro4。

手册附带两个目录：

| 目录 | 内容 |
|---|---|
| `examples/` | 手册里的示例程序（注释是英文的同一套示例在 `examples_en/`）。每个文件都假定 `soccfg` 已经存在，并以 `prog = ...` 结尾 |
| `helpers/` | 辅助模块 `readback.py`（读取数据）和 `align_scan.py`（对齐偏移校准），以及设备配置文件 `zcu216_soccfg.json`。源码见[附录](#helpers) |

手册里的相对路径（`examples/...`、`helpers/...`）都假定 Python 的当前工作目录是这两个目录所在的目录。在别的目录下运行时，换成实际的路径。

用到辅助模块时，把 `helpers` 目录加进搜索路径：

```python
import sys

sys.path.append("helpers")
```

(install-connect)=
## 连接

只连接受信任的控制网络里、由设备管理员确认过的 qick-server：这里用的 `pickle` 序列化不适合暴露在不受信任的网络上。

```python
import Pyro4
from qick.pyro import make_proxy

QICK_HOST = "<设备的 IP 地址>"         # 换成你的设备的地址，例如 "10.0.0.5"

Pyro4.config.SERIALIZER = "pickle"
Pyro4.config.PICKLE_PROTOCOL_VERSION = 4
soc, soccfg = make_proxy(ns_host=QICK_HOST, ns_port=8888, proxy_name="myqick")
```

端口 `8888` 和代理名 `myqick` 是 QICK 的默认值。设备上的服务用了别的值时，这里跟着改。

得到两个对象，后面所有的例子都用它们：

| 对象 | 是什么 | 用来做什么 |
|---|---|---|
| `soc` | 设备的远程代理 | 加载和启动程序、读数据、设置射频板 |
| `soccfg` | 设备配置的本地副本 | 编译程序、换算单位；这些操作不需要连着设备 |

(install-check)=
## 检查连接

```python
print(soccfg)
```

输出的开头应该是：

```text
QICK running on ZCU216, software version 0.2.381

Firmware configuration (built Fri Nov 27 21:43:34 2026):

	Global clocks (MHz): tProc dispatcher timing 430.080, RF reference 245.760
	...
	16 signal generator channels:
	...
	11 readout channels:
```

- 第一行的 `0.2.381` 是板上 QICK 库的版本。
- 构建时间是 `Fri Nov 27 21:43:34 2026`，并且下面列出 16 个发生器、11 个读出通道，说明板上是本手册对应的固件（固件名里的日期是发布日期，比构建时间晚一天）。不是的话见[固件与维护](#maintenance)。
- 后面列出每个发生器、读出通道、缓冲区和射频板子卡，可以和[机箱与端口](#ports)对照。
- 电脑端的库（0.2.422）比板上的（0.2.381）新，连接时会有一条版本不一致的提示。这一组版本可以一起用，提示可以忽略；其他的版本组合要先确认兼容。

(install-offline)=
## 不连设备：离线编译

编译只需要 `soccfg`。`helpers/zcu216_soccfg.json` 是本手册对应固件的设备配置，没有连设备时可以用它检查程序能否编译、占多少程序存储：

```python
from qick import QickConfig

soccfg = QickConfig("helpers/zcu216_soccfg.json")
```

固件换过之后这份文件要重新生成，见[固件与维护](#maintenance-soccfg)。

(install-shared)=
## 多人共用时

- **同一时间只让一个程序使用设备。** 两个程序同时加载会互相覆盖，设备不会报错。
- **不要随意重启 qick-server。** 重启会重新加载固件：正在运行的程序停止，射频板设置复位，相位对齐的校准失效。见[固件与维护](#maintenance-restart)。
- **用完关闭输出**，见[快速开始](#quickstart-stop)。
