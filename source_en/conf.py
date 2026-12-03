# Sphinx configuration of the English edition: the settings of the Chinese edition (source/conf.py) with the
# language, the titles and the search changed. Templates and static files are shared with the Chinese edition.
import os

_here = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(_here, "..", "source", "conf.py"), encoding="utf-8") as _fh:
    exec(compile(_fh.read(), "conf.py", "exec"))

project = "RFSoC QICKspin User Manual"
language = "en"
html_title = project
html_short_title = project
html_search_language = "en"
html_static_path = ["../source/_static"]
templates_path = ["../source/_templates"]
html_context = {"other_lang_dir": "zh", "other_lang_code": "zh-CN", "other_lang_label": "中文"}
