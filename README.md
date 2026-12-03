# RFSoC QICKspin User Manual

**English** | [中文](README_zh.md)

**Read the manual online at <https://quantru.org/qick-zcu216-manual/>.** The Chinese edition is at <https://quantru.org/qick-zcu216-manual/zh/>, and a GitHub Pages mirror is at <https://harleyru.github.io/rfsoc-qickspin/en/>.

This manual covers the QICK chassis (ZCU216 + RF board v2) running firmware `2026-11-28_216_tprocv2r26_rfbv2_v6tile1_palign_c`. It explains how to connect the chassis, write pulse programs, and retrieve data, and lists typical specifications.

The body of this manual covers the ZCU216. A separate chapter explains what differs when you use QICK on the Real Digital RFSoC 4x2, including its two firmware builds, multi-tone output, and multi-tone readback.

The manual is written for anyone using this firmware. This repository keeps no paths, addresses, private tools, or test procedures tied to a particular instrument or lab.

The manual has Chinese and English editions, with the Chinese edition as the master. A language button at the top right of every page opens the matching page in the other language.

The manual is built with Sphinx and the Read the Docs theme, the same template used by instrument vendors for their online manuals. It is published at https://quantru.org/qick-zcu216-manual/ on our own server, which rebuilds on every push to main, and mirrored on GitHub Pages at https://harleyru.github.io/rfsoc-qickspin/ via `.github/workflows/pages.yml` on every push to main. After a local build, open `html/index.html`.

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

Building the manual requires `sphinx`, `sphinx_rtd_theme`, and `myst-parser`.

```powershell
python -X utf8 tools/build.py
```

The command generates the multi-page sites `html/zh` and `html/en`, the single-page versions `single/zh` and `single/en`, and the merged single-page file `artifact/rfsoc-qickspin.html` for publishing. Any build warning fails the build.

## Writing conventions

- The `toctree` in `source/index.md` and the section index pages (`getting_started.md`, `hardware.md`, `tutorials.md`, `api.md`, `guides.md`) defines the chapter hierarchy.
- Admonitions: `:::{note}`, `:::{warning}`, `:::{danger}`; one with a title is written `:::{admonition} Title` followed by a line `:class: warning`.
- To place an anchor, write `(name)=` on the line before a heading. Reference an anchor as `[text](#name)`, or reference a whole page as `[text](#file-name)`.
- Write the body for all readers, without dates, "measured on this unit", troubleshooting narrative, local paths, IP addresses, or private tools. Put numbers in "Specifications", and keep measurement procedures and the environment of a particular instrument out of this repository.
- There are only two status marks: `<span class="st lib">Experimental</span>` (the interface can be called, but the result has not been checked against a signal) and `<span class="st no">Not available</span>`. Verified features carry no mark.
- Code given to the reader in the body must run as written, so run it on the instrument before publishing.
- Keep example code in `examples/` and include it in the body with `literalinclude`, so the code shown in the manual is always the copy that was compiled and run.

## Two languages

- Edit the Chinese edition first (`source/` and `examples/`), then apply the same changes to the English edition (`source_en/` and `examples_en/`). Keep file names, anchors, and chapter order identical in both editions, because the language button links pages by file name.
- Follow the glossary in `notes/translation_brief.md` for English wording.
- In the English edition, point `literalinclude` to `../examples_en/`. Both editions share `helpers/`, whose comments are already in English.

## Chinese search

Sphinx's built-in Chinese search needs the jieba segmentation library, and in Sphinx 9.0.4 the script it generates fails in the browser. `conf.py` replaces it with an index built from pairs of adjacent Chinese characters and splits queries the same way, while handling method names and other English words as English.

## After making changes

- Run `check_examples.py` to confirm that all examples still compile.
- After changing reader-facing code or updating the firmware, run that code on the instrument and update "Specifications" from the results.
- When the firmware changes, regenerate `helpers/zcu216_soccfg.json` first by following the "Firmware and maintenance" chapter.

## Author and license

Author: Shihao Ru, group of Prof. Weibo Gao, Nanyang Technological University (NTU), Singapore.

- The text and figures of the manual (the chapters in `source/` and `source_en/`, the READMEs, and `notes/`) are licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See [LICENSE-docs](LICENSE-docs).
- The code (`examples/`, `examples_en/`, `helpers/`, `tools/`, `check_examples.py`, and the Sphinx configuration, templates, and style sheets) is licensed under the MIT License. See [LICENSE](LICENSE).

## Disclaimer

- The manual is provided "as is", without warranty of any kind. The specifications are typical values measured on one instrument, not guaranteed values.
- The applicable firmware is a custom build based on QICK and is not part of the official QICK releases. Contact Shihao Ru (shihao.ru@ntu.edu.sg) to obtain it.
- The manual has no data for the maximum input level of RF In and DC In. Before connecting external devices, consult the RF board hardware documentation and start with high attenuation.
- QICK, ZCU216, AMD, Xilinx, Read the Docs, and other names belong to their respective owners. This manual is not affiliated with or endorsed by those organizations.
