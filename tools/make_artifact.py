"""The two single-page builds (Chinese and English) as one self-contained page body for publishing as an Artifact.

    python tools/build.py                    builds everything, this included
    python tools/make_artifact.py            single/zh + single/en -> artifact/qick-zcu216-manual.html

The Artifact publisher wraps the file in its own <html><head><body>, and its page may load nothing from the
site's own _static folder that is not inlined. So: the theme's CSS and JS go inline, the icon font goes in as a
data: URI, Lato and Roboto Slab come from Google Fonts (the one font host the publisher allows), and the search
box (which needs the multi-page build's search.html) is hidden. The multi-page site in html/ is the full manual.

Both languages are in the page, one of them hidden. Every id and in-page link of the English copy gets the
prefix "en-", so the two copies do not share anchors. The language button at the top right shows the other
copy at the same section; the choice is remembered in the browser where that is allowed.
"""
import base64
import os
import re

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(HERE, "single")
OUT = os.path.join(HERE, "artifact", "qick-zcu216-manual.html")
LANGS = ("zh", "en")
PREFIX = {"zh": "", "en": "en-"}

SWITCH_JS = r"""
(function () {
  var KEY = "qick-manual-lang";
  var docs = Array.prototype.slice.call(document.querySelectorAll(".lang-doc"));
  function prefix(lang) { return lang === "en" ? "en-" : ""; }
  function current() { return docs.filter(function (d) { return !d.hidden; })[0]; }
  function sectionInView(doc) {                 // id of the last section heading above the top of the window
    var found = null, secs = doc.querySelectorAll("section[id]");
    for (var i = 0; i < secs.length; i++) {
      if (secs[i].getBoundingClientRect().top <= 90) found = secs[i].id; else if (found) break;
    }
    return found;
  }
  function show(lang, section) {
    docs.forEach(function (d) { d.hidden = d.getAttribute("data-lang") !== lang; });
    document.documentElement.lang = lang === "zh" ? "zh-CN" : "en";
    try { localStorage.setItem(KEY, lang); } catch (e) {}
    if (section === null) return;
    var el = section ? document.getElementById(prefix(lang) + section) : null;
    if (el) el.scrollIntoView(); else window.scrollTo(0, 0);
  }
  document.addEventListener("click", function (ev) {
    var a = ev.target.closest ? ev.target.closest("a.lang-link") : null;
    if (!a) return;
    ev.preventDefault();
    var from = current(), id = from ? sectionInView(from) : null;
    show(a.getAttribute("data-lang"), id ? id.replace(/^en-/, "") : "");
  });
  var want = null, hash = decodeURIComponent(location.hash.replace(/^#/, ""));
  try { want = localStorage.getItem(KEY); } catch (e) {}
  if (hash && document.getElementById(hash)) want = /^en-/.test(hash) ? "en" : "zh";
  show(want === "en" ? "en" : "zh", null);
  if (hash && document.getElementById(hash)) document.getElementById(hash).scrollIntoView();
})();
"""


def read(rel, mode="r"):
    with open(os.path.join(SRC, rel), mode, **({} if "b" in mode else {"encoding": "utf-8"})) as fh:
        return fh.read()


def theme_css(lang):
    css = read(f"{lang}/_static/css/theme.css")
    # Lato and Roboto Slab: from Google Fonts instead of the theme's own files
    css = re.sub(r"@font-face\{font-family:(?:Lato|Roboto Slab|\"Roboto Slab\")[^}]*\}", "", css)
    # FontAwesome (the theme's icons): the woff2 file as a data: URI
    fa = base64.b64encode(read(f"{lang}/_static/css/fonts/fontawesome-webfont.woff2", "rb")).decode()
    css = re.sub(r"@font-face\{font-family:FontAwesome;[^}]*\}",
                 "@font-face{font-family:FontAwesome;font-style:normal;font-weight:400;"
                 f"src:url(data:font/woff2;base64,{fa}) format(\"woff2\")}}", css)
    left = re.findall(r"url\((?!data:)[^)]*\)", css)
    if left:
        raise SystemExit(f"theme.css still loads files: {left[:3]}")
    return css


def body_of(lang):
    """The <body> content of one language's single page, with in-page links and (for English) prefixed ids."""
    page = read(f"{lang}/index.html")
    body = re.search(r"<body[^>]*>(.*)</body>", page, re.S).group(1)
    # links of the single page point at index.html#...: the page is its own index
    body = body.replace('href="index.html#', 'href="#').replace('href="index.html"', 'href="#"')
    body = re.sub(r'<link rel="(?:index|search)"[^>]*>', "", body)
    body = re.sub(r'(<a class="lang-link" )href="[^"]*"', r'\1href="#"', body)        # the switch works in the page
    if "lang-link" not in body:
        raise SystemExit(f"{lang}: the page has no language link")
    p = PREFIX[lang]
    if p:
        body = re.sub(r'(\s(?:id|for|aria-labelledby|aria-controls)=")([^"]+)"', lambda m: f'{m.group(1)}{p}{m.group(2)}"', body)
        body = re.sub(r'(href="#)([^"]+)"', lambda m: f'{m.group(1)}{p}{m.group(2)}"', body)
        body = re.sub(r"url\(#([^)]+)\)", lambda m: f"url(#{p}{m.group(1)})", body)
    return body


def main():
    head = read("zh/index.html").split("<body")[0]
    title = re.search(r"<title>(.*?)</title>", head, re.S).group(1).split("—")[0].strip()
    scripts = re.findall(r'<script src="([^"?]+)[^"]*"></script>', head)
    css = "\n".join([read("zh/_static/pygments.css"), theme_css("zh"), read("zh/_static/custom.css"),
                     # the publisher's frame: the theme's page background, no search box (no search.html here)
                     "body{background:#fcfcfc}.wy-side-nav-search [role=search]{display:none}"])
    js = "\n".join("<script>\n" + read("zh/" + s).replace("</script", "<\\/script") + "\n</script>" for s in scripts)
    docs = "\n".join(f'<div class="lang-doc" data-lang="{lang}"{"" if lang == "zh" else " hidden"}>\n{body_of(lang)}\n</div>'
                     for lang in LANGS)
    # the charset first: opened as a local file (no HTTP charset) the browser only looks in the first 1024 bytes
    out = ('<meta charset="utf-8">\n'
           f"<title>{title}</title>\n"
           '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Lato:ital,wght@0,400;0,700;1,400;1,700'
           '&family=Roboto+Slab:wght@400;700&display=swap">\n'
           f"<style>\n{css}\n</style>\n{js}\n"
           f'<div class="wy-body-for-nav">\n{docs}\n</div>\n<script>{SWITCH_JS}</script>\n')
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(out)
    print(f"{OUT}: {len(out) / 1024:.0f} KB, scripts inlined: {[os.path.basename(s) for s in scripts]}")


if __name__ == "__main__":
    main()
