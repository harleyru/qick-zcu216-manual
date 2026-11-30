# 教程

四个完整的示例，从接线到取回数据。每个教程都先用回环线或示波器调通，再接真实的实验。

教程代码接在[连接](#install-connect)之后，在同一个 Python 会话里运行，因为它们要用到 `soc` 和 `soccfg`。每个示例文件运行后，`prog` 就是该示例的程序。

```{toctree}
:maxdepth: 2

tutorial_sequence
tutorial_spin
tutorial_cavity
tutorial_counting
```
