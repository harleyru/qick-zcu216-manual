# QICK ZCU216 使用手册

[English](README.md) | **中文**

**在线阅读：<https://quantru.org/qick-zcu216-manual/zh/>**。英文版见 <https://quantru.org/qick-zcu216-manual/en/>，GitHub Pages 镜像见 <https://harleyru.github.io/qick-zcu216-manual/>。

这是运行固件 `2026-11-28_216_tprocv2r26_rfbv2_v6tile1_palign_c` 的 QICK 机箱（ZCU216 + RF 板 v2）使用手册，内容包括如何连接、如何编写脉冲程序、如何取回数据，以及典型技术指标。

手册面向这版固件的所有用户。这个库里不放某一台设备或某一个实验室的路径、地址、私有工具和测试过程。

手册有中文和英文两个版本，中文版是母本。每一页右上角有语言按钮，点一下就能打开另一种语言的同一页。

手册用 Sphinx 和 Read the Docs 主题生成，和仪器厂商的在线手册是同一套模板。网站发布在 <https://quantru.org/qick-zcu216-manual/>（我们自己的服务器，每次推送到 main 后自动重建），GitHub Pages 上另有镜像 <https://harleyru.github.io/qick-zcu216-manual/>（由 `.github/workflows/pages.yml` 自动构建）。本地构建后打开 `html/index.html`。

## 目录

```text
source/               中文版的 Sphinx 工程：conf.py、各章的 Markdown（MyST 写法）、_static/、_templates/
source_en/            英文版：同名的各章；conf.py 沿用中文版的设置，只改语言和标题
examples/*.py         手册里的示例程序（中文注释），每个文件以 prog = ... 结尾；各章用 literalinclude 引用
examples_en/*.py      同样的示例，英文注释；代码必须和 examples/ 完全相同（check_examples.py 会检查）
helpers/              随手册发布的辅助模块：readback.py（取数）、align_scan.py（对齐偏移校准）、
                      zcu216_soccfg.json（设备配置，离线编译用）
html/zh、html/en      生成的网站（多页，带搜索）；不进 git
tools/build.py        构建两个版本和发布用的单页
tools/make_artifact.py   把两个单页版合成一个自包含的页面（两种语言都在里面，右上角切换）
check_examples.py     用 helpers/zcu216_soccfg.json 离线编译两套示例，并检查它们的代码相同（不接触设备）
notes/translation_brief.md   翻译的规则和术语表
```

## 生成

生成文档需要 `sphinx`、`sphinx_rtd_theme` 和 `myst-parser`。

```powershell
python -X utf8 tools/build.py
```

该命令生成多页网站 `html/zh` 和 `html/en`、单页版 `single/zh` 和 `single/en`，以及用于发布的合并单页 `artifact/qick-zcu216-manual.html`。构建有任何警告都算失败。

## 写法

- `source/index.md` 和各部分索引页（`getting_started.md`、`hardware.md`、`tutorials.md`、`api.md`、`guides.md`）中的 `toctree` 定义了章节层级。
- 提示框：`:::{note}`、`:::{warning}`、`:::{danger}`，带标题的写成 `:::{admonition} 标题` 加一行 `:class: warning`。
- 定义锚点时在标题前一行写 `(名字)=`。引用锚点写 `[文字](#名字)`，引用整页写 `[文字](#文件名)`。
- 正文面向所有读者，不写日期、“本机实测”、排查过程、本地路径、IP 地址和私有工具。具体数值放进“技术指标”，测量过程和单台设备的环境不入库。
- 状态标记只有 `<span class="st lib">试验性</span>` 和 `<span class="st no">不可用</span>` 两种，前者表示接口可调用但结果没有用信号核对。验证过的功能不加标记。
- 正文里给读者的代码必须能照原样运行，发布前要在设备上实际跑一遍。
- 示例代码放在 `examples/`，正文里用 `literalinclude` 引用，保证手册里的代码就是编译并运行过的那一份。

## 两种语言

- 先改中文版（`source/` 和 `examples/`），再把同样的改动同步到英文版（`source_en/` 和 `examples_en/`）。两边的文件名、锚点和章节顺序都要一致，语言按钮靠同名页面互相跳转。
- 英文用词遵循 `notes/translation_brief.md` 里的术语表。
- 英文版里的 `literalinclude` 指向 `../examples_en/`。`helpers/` 的注释本来就是英文，两个版本共用。

## 中文搜索

Sphinx 自带的中文搜索依赖 jieba 分词库，生成的脚本在浏览器里会报错（Sphinx 9.0.4）。`conf.py` 里改用另一套方案，按相邻两个汉字建索引，查询时做同样切分，方法名等英文词仍按英文处理。

## 修改之后

- 运行 `check_examples.py`，确认全部示例仍然能编译。
- 改了给读者的代码或更换固件后，在设备上把这些代码实际运行一遍，按结果更新“技术指标”。
- 更换固件后先按手册“固件与维护”一章的方法重新生成 `helpers/zcu216_soccfg.json`。

## 作者与授权

作者：Shihao Ru，新加坡南洋理工大学（NTU）Weibo Gao 教授课题组。

- 手册正文和插图（`source/`、`source_en/` 里的各章，README 和 `notes/`）按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 授权，见 [LICENSE-docs](LICENSE-docs)。
- 代码（`examples/`、`examples_en/`、`helpers/`、`tools/`、`check_examples.py`，以及 Sphinx 的配置、模板和样式表）按 MIT 许可证授权，见 [LICENSE](LICENSE)。

## 免责声明

- 手册按“现状”提供，不作任何担保。技术指标是在一台设备上测得的典型值，不是保证值。
- 适用固件是基于 QICK 自行构建的版本，不属于 QICK 官方发布。可从 [GitHub Release](https://github.com/harleyru/qick-zcu216-manual/releases/tag/firmware-2026-11-30) 下载。如有问题，请联系 Shihao Ru（shihao.ru@ntu.edu.sg）。
- 手册没有 RF In 和 DC In 最大输入电平的数据。接外部器件前先查 RF 板的硬件文档，并从大衰减开始。
- QICK、ZCU216、AMD、Xilinx、Read the Docs 等名称属于各自的所有者。本手册与这些机构没有关联，也没有经过它们的认可。
