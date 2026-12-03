# Sphinx configuration of the RFSoC QICKspin manual (Read the Docs theme, Markdown sources through MyST).
import re

from sphinx.search import languages
from sphinx.search.en import SearchEnglish

project = "RFSoC QICKspin 使用手册"
author = "Shihao Ru"
copyright = "2026, Shihao Ru, Weibo Gao group, Nanyang Technological University. Text: CC BY 4.0; code: MIT"
version = "palign_c"
release = "2026-11-28_216_tprocv2r26_rfbv2_v6tile1_palign_c"
language = "zh_CN"

extensions = ["myst_parser", "sphinx_rtd_theme"]
myst_enable_extensions = ["colon_fence"]
myst_heading_anchors = 0
source_suffix = {".md": "markdown"}
root_doc = "index"
exclude_patterns = []

html_theme = "sphinx_rtd_theme"
html_theme_options = {
    "navigation_depth": 4,
    "collapse_navigation": True,
    "sticky_navigation": True,
    "titles_only": False,
    "prev_next_buttons_location": "bottom",
    "style_external_links": False,
}
html_title = "RFSoC QICKspin 使用手册"
html_short_title = "RFSoC QICKspin 使用手册"
html_static_path = ["_static"]
html_css_files = ["custom.css"]
html_show_sourcelink = False
html_copy_source = False
html_show_sphinx = True
html_last_updated_fmt = "%Y-%m-%d"
pygments_style = "default"
highlight_language = "python"


# ---------------------------------------------------------------- search in Chinese text
# Sphinx's own Chinese search needs the jieba tokenizer, and the script it writes fails in the browser
# ("ChineseStemmer is not defined", Sphinx 9.0.4). This language indexes every pair of neighbouring Chinese
# characters instead, and splits a query the same way: "边沿计数" looks for pages that hold 边沿, 沿计 and 计数.
# Latin words (method names, units) are handled as in English.
_TOKEN = re.compile(r"[㐀-鿿]+|[A-Za-z0-9_]+")
_CJK = re.compile(r"[㐀-鿿]")


class SearchCJKBigram(SearchEnglish):
    lang = "zh"
    language_name = "English"            # names the stemmer the page loads (EnglishStemmer)
    js_splitter_code = r"""
function splitQuery(query) {
  const out = [];
  for (const m of query.matchAll(/[㐀-鿿]+|[A-Za-z0-9_]+/g)) {
    const s = m[0];
    if (/[㐀-鿿]/.test(s)) {
      if (s.length === 1) out.push(s);
      for (let i = 0; i + 1 < s.length; i++) out.push(s.slice(i, i + 2));
    } else {
      out.push(s);
    }
  }
  return out;
}
"""

    def split(self, input: str) -> list[str]:
        out = []
        for s in _TOKEN.findall(input):
            if _CJK.match(s):
                if len(s) == 1:
                    out.append(s)
                out.extend(s[i:i + 2] for i in range(len(s) - 1))
            else:
                out.append(s)
        return out

    def word_filter(self, word: str) -> bool:
        return bool(_CJK.match(word)) or super().word_filter(word)


languages["cjkpairs"] = SearchCJKBigram
html_search_language = "cjkpairs"


# ---------------------------------------------------------------- two languages
# The Chinese edition is built from source/ into html/zh, the English one from source_en/ into html/en
# (tools/build.py). _templates/breadcrumbs.html puts a link to the same page of the other edition at the top
# right of every page.
templates_path = ["_templates"]
html_context = {"other_lang_dir": "en", "other_lang_code": "en", "other_lang_label": "English"}
