# 附录：辅助模块

手册附带的 `helpers/` 目录里有两个模块和一份设备配置文件。用法见各章，这里给出源码。把 `helpers` 目录加进 Python 的模块搜索路径后即可导入，见[安装与连接](#install-pc)。

| 文件 | 内容 | 用在哪里 |
|---|---|---|
| `readback.py` | `read_accumulated`、`AccStream` | [取每一发的数据](#acquire-raw)、[连续读出](#stream) |
| `align_scan.py` | `scan_shifts`、`choose_shift` | [校准对齐偏移](#phase-shift) |
| `zcu216_soccfg.json` | 本手册对应固件的设备配置 | [离线编译](#install-offline) |

(helpers-readback)=
## readback.py

```{literalinclude} ../helpers/readback.py
:language: python
:caption: helpers/readback.py
```

(helpers-align)=
## align_scan.py

```{literalinclude} ../helpers/align_scan.py
:language: python
:caption: helpers/align_scan.py
```
