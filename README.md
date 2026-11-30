# QICK ZCU216 User Manual

**English** | [中文](README_zh.md)

**Read the manual online: <https://quantru.org/qick-zcu216-manual/>** (Chinese edition: <https://quantru.org/qick-zcu216-manual/zh/>; the same site is also served from GitHub Pages at <https://harleyru.github.io/qick-zcu216-manual/en/>)

User manual for the QICK chassis (ZCU216 + RF board v2) running the firmware `2026-11-28_216_tprocv2r26_rfbv2_v6tile1_palign_c`:
how to connect it, how to write pulse programs, how to retrieve data, and its typical specifications.

The manual is for everyone who uses this firmware. This repository contains no paths, addresses, private tools or test procedures belonging to a particular instrument or lab.

The manual has a Chinese and an English edition; the Chinese edition is the master. A language button at the top right of every page opens the same page in the other language.

The manual is generated with Sphinx and the Read the Docs theme, the same template as the instrument vendors' online manuals. It is published at https://quantru.org/qick-zcu216-manual/ (our own server, which rebuilds on every push to main) and mirrored on GitHub Pages at https://harleyru.github.io/qick-zcu216-manual/ (built by `.github/workflows/pages.yml` on every push to main); a local build opens at `html/index.html`.

## Layout

```text
source/               Chinese Sphinx project: conf.py, chapters in Markdown (MyST), _static/, _templates/
source_en/            English edition: chapters with the same file names; conf.py reuses the Chinese settings and changes only language and title
examples/*.py         example programs used in the manual (Chinese comments); each file ends with prog = ...; chapters include them with literalinclude
examples_en/*.py      the same examples with English comments; the code must be identical to examples/ (checked by check_examples.py)
helpers/              helper modules shipped with the manual: readback.py (data retrieval), align_scan.py (alignment offset calibration),
                      zcu216_soccfg.json (device configuration for offline compilation)
html/zh, html/en      generated website (multi-page, with search); not in git
tools/build.py        builds both editions and the single-page versions for publishing
tools/make_artifact.py   merges the two single-page versions into one self-contained page (both languages, switch at the top right)
check_examples.py     compiles both sets of examples offline against helpers/zcu216_soccfg.json and checks that their code is identical (no device access)
notes/translation_brief.md   translation rules and glossary
```

## Build

Requires `sphinx`, `sphinx_rtd_theme` and `myst-parser`.

```powershell
python -X utf8 tools/build.py
```

This produces `html/zh` and `html/en` (multi-page websites), `single/zh` and `single/en` (single-page versions) and `artifact/qick-zcu216-manual.html` (the merged single page for publishing). Any build warning counts as a failure.

## Writing conventions

- The chapter hierarchy is defined by the `toctree` in `source/index.md` and in the section index pages (`getting_started.md`, `hardware.md`, `tutorials.md`, `api.md`, `guides.md`).
- Admonitions: `:::{note}`, `:::{warning}`, `:::{danger}`; one with a title is written `:::{admonition} Title` followed by a line `:class: warning`.
- Anchors: write `(name)=` on the line before a heading and reference it as `[text](#name)`; reference a whole page as `[text](#file-name)`.
- The body is written for all readers: no dates, no "measured on this unit", no troubleshooting narrative, no local paths, IP addresses or private tools. Numbers go to "Specifications"; measurement procedures and the environment of a particular instrument stay out of this repository.
- There are only two status marks: `<span class="st lib">Experimental</span>` (the interface can be called, but the result has not been checked against a signal) and `<span class="st no">Not available</span>`. Verified features carry no mark.
- Code given to the reader in the body must run as written: run it on the device before publishing.
- Example code lives in `examples/` and is included in the body with `literalinclude`, so the code in the manual is the copy that was compiled and run.

## Two languages

- Change the Chinese edition first (`source/`, `examples/`), then make the same change in the English edition (`source_en/`, `examples_en/`). Keep file names, anchors and chapter order identical on both sides; the language button links pages by file name.
- English wording follows the glossary in `notes/translation_brief.md`.
- In the English edition `literalinclude` points to `../examples_en/`; the comments in `helpers/` are already in English and are shared by both editions.

## Chinese search

Sphinx's built-in Chinese search needs the jieba segmentation library, and the script it generates fails in the browser (Sphinx 9.0.4). `conf.py` defines a replacement:
the index is built from pairs of adjacent Chinese characters, and queries are split the same way. Method names and other English words are handled as English.

## After making changes

- Run `check_examples.py` and confirm that all examples still compile.
- After changing code given to readers, or after a firmware change: run that code on the device and update "Specifications" from the results.
- After a firmware change, regenerate `helpers/zcu216_soccfg.json` first; the procedure is in the manual's "Firmware and maintenance" chapter.

## Author and license

Author: Shihao Ru, group of Prof. Weibo Gao, Nanyang Technological University (NTU), Singapore.

- The text and figures of the manual (the chapters in `source/` and `source_en/`, the READMEs and `notes/`) are licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); see [LICENSE-docs](LICENSE-docs).
- The code (`examples/`, `examples_en/`, `helpers/`, `tools/`, `check_examples.py`, and the Sphinx configuration, templates and style sheets) is licensed under the MIT License; see [LICENSE](LICENSE).

## Disclaimer

- The manual is provided "as is", without warranty of any kind. The specifications are typical values measured on one instrument, not guaranteed values.
- The applicable firmware is a custom build based on QICK; it is not part of the official QICK releases. To obtain it, contact Shihao Ru (shihao.ru@ntu.edu.sg).
- The manual has no data for the maximum input level of RF In and DC In. Before you connect external devices, consult the hardware documentation of the RF board and start with high attenuation.
- QICK, ZCU216, AMD, Xilinx, Read the Docs and other names belong to their respective owners; this manual is not affiliated with or endorsed by these organizations.
