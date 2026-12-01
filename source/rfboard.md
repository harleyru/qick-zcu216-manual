# 射频板控制

用 `soc.rfb_*` 方法可以设置每块子卡的模拟前端（衰减器、滤波器、放大器）。重新加载程序不会改变这些设置。重启 qick-server 后的状态见下表。qick-server 不初始化滤波器，重启后要自己设置。

重启后的初始状态：

| 前端 | 初始状态 |
|---|---|
| RF Out 衰减器 | 两级都是 31.75 dB。第一次调用 `rfb_set_gen_rf` 时打开这一路的供电 |
| RF In 衰减器 | 31.75 dB。第一次调用 `rfb_set_ro_rf` 时打开这一路的供电 |
| DC In 放大器 | 关断，第一次调用 `rfb_set_ro_dc` 时打开 |
| 滤波器 | qick-server 不设置。需要确定的状态时显式设一次 |
| 偏置电压 | 8 路打开，0 V |

所以每次实验开始时，把用到的每一路都显式设置一遍，不要依赖上一次留下的状态。

(rfboard-out-att)=
## 输出衰减器

```python
att1, att2 = soc.rfb_set_gen_rf(5, 20.0, 10.0)    # gen 5：第一级 20 dB，第二级 10 dB
```

- 两级，各 0–31.75 dB，步进 0.25 dB，超出范围会报错。
- 返回实际设定值。
- 调用时会同时打开这一路的 5 V 供电。

:::{admonition} 检查返回值
:class: warning

衰减器决定了输出到实验的功率。衰减值按 0.25 dB 的步进取整。设置后检查返回的两个值是否等于设定值，不相等时不要继续播放脉冲。
:::

(rfboard-in-att)=
## 输入衰减器

```python
soc.rfb_set_ro_rf(0, 31.75)            # readout 0 的输入衰减 31.75 dB
```

一级，0–31.75 dB，步进 0.25 dB。

接收链路的增益很高。输入衰减低于 31.75 dB 时，读数不和信号成正比，见[故障排查](#trouble-rfin)。一般把输入衰减设在 31.75 dB，用输出衰减器和外接衰减器调节电平。

RFSoC 芯片内部还有一个 ADC 步进衰减器 <span class="st lib">试验性</span>：

```python
soc.rfb_set_rfadc_attenuator(4, 10)    # ADC 端口 4（RF in 0），0–27 dB，步进 1 dB
```

(rfboard-dc)=
## 直流通路

```python
soc.rfb_set_gen_dc(13)                 # 打开 gen 13 的直流输出通路
gain = soc.rfb_set_ro_dc(10, 0.0)      # readout 10 的输入增益，−6 到 +26 dB，步进 1 dB
```

- DC Out 没有可调参数，只有通路开关。
- DC In 的可变增益放大器在 qick-server 重启后是关断的，第一次调用 `rfb_set_ro_dc` 才打开。
- 0 dB 以外的增益档没有核对过实际增益。

(rfboard-filter)=
## 滤波器

RF Out 和 RF In 的每一路都有一个可调滤波器。不需要滤波时设为旁路。

RF In 的带通和高通已经在 RF in 0 上用过。对 2870 MHz 的信号，2.70–3.40 GHz 的带通使读数降低 6.6 dB，噪声降低 10.5 dB，外来干扰造成的幅度起伏从 2 %–3 % 降到约 0.1 %。通带的完整形状没有测量过。RF Out 上旁路以外的设置为<span class="st lib">试验性</span>，可以写入，但没有用信号核对过。

```python
soc.rfb_set_gen_filter(5, fc=2.87, bw=1.0, ftype="bandpass")   # 频率单位 GHz
soc.rfb_set_ro_filter(0, fc=3.05, bw=0.7, ftype="bandpass")    # RF in 0，2.70–3.40 GHz 带通
soc.rfb_set_ro_filter(0, fc=0, ftype="bypass")                 # 旁路
```

| `ftype` | 含义 | 用到的参数 |
|---|---|---|
| `"bypass"` | 旁路 | 无 |
| `"lowpass"` | 低通 | `fc` |
| `"highpass"` | 高通 | `fc` |
| `"bandpass"` | 带通：高通在 `fc − bw/2`，低通在 `fc + bw/2` | `fc`、`bw` |

截止频率必须落在滤波器芯片的某个频段内，否则报错：

| 类型 | 可用频段（GHz） |
|---|---|
| 低通 | 2.05–3.85、3.35–7.25、7.00–13.00、12.55–18.85 |
| 高通 | 1.75–3.55、3.40–7.25、6.60–12.60、12.50–19.90 |

每个频段内有 16 档。所以 2.87 GHz 附近可以设低通（如 3.2 GHz）或高通（如 2.0 GHz），但带通的两个边都要落在各自的频段里。

(rfboard-bias)=
## 偏置电压

<span class="st lib">试验性</span>

主板上有 8 路偏置电压输出，20 位，±10 V，每步约 19 µV。

设置之前先确认这一路接的负载允许这个电压：

```python
v = soc.rfb_set_bias(0, 1.5)           # 第 0 路设为 1.5 V，返回实际值
soc.rfb_get_bias(0)                    # 读回第 0 路的电压
```

`soc.rfb_disable_bias()` 把 8 路一起关断，`soc.rfb_enable_bias()` 一起打开。它们影响所有 8 路，其他路接有负载时不要随意调用。

qick-server 启动时会打开全部 8 路并设为 0 V。本手册不给出偏置输出的噪声和负载能力。

(rfboard-by-port)=
## 按硬件端口编号设置

<span class="st lib">试验性</span>

上面的方法按发生器或读出编号寻址。还有一组方法按射频板的硬件端口编号寻址。硬件端口编号不是面板上的标签，也不是发生器或读出编号，例如面板上的 RF in 0 是 ADC 端口 4。`print(soccfg)` 的输出列出了每个发生器和读出通道所在的端口。通常用按通道编号的方法就够了。

| 按通道编号 | 按硬件端口编号 | 端口编号范围 |
|---|---|---|
| `rfb_set_gen_rf(gen_ch, att1, att2)` | `rfb_set_dac_rf(dac_port, att1, att2)` | DAC 端口 0–15 |
| `rfb_set_gen_dc(gen_ch)` | `rfb_set_dac_dc(dac_port)` | DAC 端口 0–15 |
| `rfb_set_gen_filter(gen_ch, ...)` | `rfb_set_dac_filter(dac_port, ...)` | DAC 端口 0–15 |
| `rfb_set_ro_rf(ro_ch, att)` | `rfb_set_adc_rf(adc_port, att)` | ADC 端口 0–7 |
| `rfb_set_ro_dc(ro_ch, gain)` | `rfb_set_adc_dc(adc_port, gain)` | ADC 端口 0–7 |
| `rfb_set_ro_filter(ro_ch, ...)` | `rfb_set_adc_filter(adc_port, ...)` | ADC 端口 0–7 |

如果通道没有对应的子卡，或子卡类型不对，调用这些方法会报错。

(rfboard-interrupts)=
## ADC 过载检查

每轮采集开始前，库会检查 ADC 是否报告了过载等中断。如果有，`acquire` 会抛出 `ADCInterruptError`。原因通常是输入信号过大。确认之后，先加大输入衰减或降低 DC In 增益。
