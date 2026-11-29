# 编程接口

按功能说明 QICK 库在这版固件上的用法：信号发生、读出、时序处理器、采集、计数和缓冲区，最后是方法速查表。

各章的示例文件都假定 `soc` 和 `soccfg` 已经存在（见[连接](#install-connect)），文件运行后 `prog` 就是那个示例的程序。示例只构造程序；怎样播放或采集，写在示例后面的正文里。示例里的增益和衰减是按[示例所用的接线](#hardware-bench)定的，接别的器件前先核对电平。

```{toctree}
:maxdepth: 2

generators
readouts
tproc
acquire
counting
buffers
reference
```
