"""Build both editions of the manual.

    python -X utf8 tools/build.py            html/zh, html/en, html/index.html, single/zh, single/en, artifact/

html/     the multi-page site: Chinese in html/zh (from source/), English in html/en (from source_en/);
          html/index.html sends the browser to the Chinese edition. Every page has a language button at the
          top right that opens the same page of the other edition.
single/   the single-page builds that tools/make_artifact.py turns into one page for publishing.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDITIONS = (("zh", "source"), ("en", "source_en"))
SINGLE = ["-D", "html_theme_options.collapse_navigation=0", "-D", "html_theme_options.navigation_depth=2"]

REDIRECT = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>QICK ZCU216 使用手册</title>
<meta http-equiv="refresh" content="0; url=zh/index.html"></head>
<body><p><a href="zh/index.html">中文</a> · <a href="en/index.html">English</a></p></body></html>
"""


def sphinx(builder, source, out, extra=()):
    cmd = [sys.executable, "-X", "utf8", "-m", "sphinx", "-b", builder, "-q", "-E", "-W", "--keep-going", *extra,
           os.path.join(HERE, source), os.path.join(HERE, out)]
    print(builder, source, "->", out, flush=True)
    return subprocess.run(cmd, cwd=HERE).returncode


def main():
    failed = 0
    for lang, source in EDITIONS:
        failed += sphinx("html", source, os.path.join("html", lang))
        failed += sphinx("singlehtml", source, os.path.join("single", lang), SINGLE)
    with open(os.path.join(HERE, "html", "index.html"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(REDIRECT)
    if failed:
        raise SystemExit("a build reported warnings or errors")
    sys.path.insert(0, os.path.join(HERE, "tools"))
    import make_artifact
    make_artifact.main()


if __name__ == "__main__":
    main()
