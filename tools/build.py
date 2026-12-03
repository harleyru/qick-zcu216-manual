"""Build both editions of the manual.

    python -X utf8 tools/build.py            html/zh, html/en, html/index.html, single/zh, single/en, artifact/

html/     the multi-page site: Chinese in html/zh (from source/), English in html/en (from source_en/);
          html/index.html sends the browser to the English edition. Every page has a language button at the
          top right that opens the same page of the other edition.
single/   the single-page builds that tools/make_artifact.py turns into one page for publishing.
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDITIONS = (("zh", "source"), ("en", "source_en"))
SINGLE = ["-D", "html_theme_options.collapse_navigation=0", "-D", "html_theme_options.navigation_depth=2"]

REDIRECT = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>RFSoC QICKspin User Manual</title>
<link rel="canonical" href="en/index.html">
<meta http-equiv="refresh" content="0; url=en/index.html"></head>
<body><p><a href="en/index.html">English</a> · <a href="zh/index.html">中文</a></p></body></html>
"""


def sphinx(builder, source, out, extra=()):
    cmd = [sys.executable, "-X", "utf8", "-m", "sphinx", "-b", builder, "-q", "-E", "-W", "--keep-going", *extra,
           os.path.join(HERE, source), os.path.join(HERE, out)]
    print(builder, source, "->", out, flush=True)
    return subprocess.run(cmd, cwd=HERE).returncode


def fix_single_links(path):
    """singlehtml writes a link to a label in another chapter as "#document-<page>#<label>", which no browser
    can follow (two fragments). Point it at "#<label>", which exists on the single page, and fail if any
    in-page link still has no target. Returns the number of links that were repaired."""
    with open(path, encoding="utf-8") as fh:
        html = fh.read()
    ids = set(re.findall(r'\bid="([^"]+)"', html))

    def repl(m):
        label = m.group(2)
        return f'href="#{label}"' if label in ids else m.group(0)

    html, n = re.subn(r'href="#(document-[^"#]+)#([^"]+)"', repl, html)
    missing = sorted({h for h in re.findall(r'href="#([^"]+)"', html) if h not in ids})
    if missing:
        raise SystemExit(f"{path}: links without a target: {missing[:10]}")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(html)
    return n


def main():
    failed = 0
    for lang, source in EDITIONS:
        failed += sphinx("html", source, os.path.join("html", lang))
        failed += sphinx("singlehtml", source, os.path.join("single", lang), SINGLE)
        n = fix_single_links(os.path.join(HERE, "single", lang, "index.html"))
        print(f"single/{lang}: repaired {n} cross-chapter links", flush=True)
    with open(os.path.join(HERE, "html", "index.html"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(REDIRECT)
    if failed:
        raise SystemExit("a build reported warnings or errors")
    sys.path.insert(0, os.path.join(HERE, "tools"))
    import make_artifact
    make_artifact.main()


if __name__ == "__main__":
    main()
