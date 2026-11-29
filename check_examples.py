"""Compile every example of the manual against the saved board configuration. No board contact.

examples/ holds the examples with Chinese comments, examples_en/ the same code with English comments. Both sets
are compiled, and each pair is checked to hold the same code (comments and docstrings aside).

Run with a Python that has NumPy 1.26 and QICK 0.2.422 (see the manual's installation chapter):
    python check_examples.py

If QICK is not installed in that interpreter, list the folders that hold NumPy, Pyro4 and the QICK library in
the environment variable QICK_PATHS (separated by ; on Windows, : elsewhere). They go in front of the import
path in the given order.
"""
import ast
import glob
import json
import os
import re
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
SOCCFG = os.path.join(HERE, "helpers", "zcu216_soccfg.json")

for p in reversed([p for p in os.environ.get("QICK_PATHS", "").split(os.pathsep) if p]):
    sys.path.insert(0, p)

import logging  # noqa: E402

from qick import QickConfig  # noqa: E402

logging.disable(logging.WARNING)                 # the library's version-mismatch note


def code_only(path):
    """The syntax tree of a file without its docstrings (comments are not in the tree)."""
    with open(path, encoding="utf-8") as fh:
        tree = ast.parse(fh.read())
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if isinstance(node, (ast.FunctionDef, ast.ClassDef, ast.Module)) and body \
                and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], "value", None), ast.Constant) \
                and isinstance(body[0].value.value, str):
            node.body = body[1:] or [ast.Pass()]
    return ast.dump(tree)


def main():
    with open(SOCCFG, encoding="utf-8") as fh:
        soccfg = QickConfig(json.load(fh))
    bad = 0
    for folder in ("examples", "examples_en"):
        for path in sorted(glob.glob(os.path.join(HERE, folder, "*.py"))):
            name = os.path.join(folder, os.path.basename(path))
            ns = {"soccfg": soccfg, "__name__": "example"}
            try:
                with open(path, encoding="utf-8") as fh:
                    exec(compile(fh.read(), path, "exec"), ns)
                prog = ns["prog"]
                words = len(prog.binprog["pmem"])
                waves = len(prog.binprog["wmem"]) if prog.binprog.get("wmem") is not None else 0
                print(f"ok    {name:36s} {words:5d} program words, {waves:3d} waveforms")
            except Exception:
                bad += 1
                print(f"FAIL  {name}")
                traceback.print_exc(limit=3)
    zh = {os.path.basename(p) for p in glob.glob(os.path.join(HERE, "examples", "*.py"))}
    en = {os.path.basename(p) for p in glob.glob(os.path.join(HERE, "examples_en", "*.py"))}
    for name in sorted(zh | en):
        if name not in zh or name not in en:
            bad += 1
            print(f"FAIL  {name}: missing in {'examples' if name not in zh else 'examples_en'}")
            continue
        if code_only(os.path.join(HERE, "examples", name)) != code_only(os.path.join(HERE, "examples_en", name)):
            bad += 1
            print(f"FAIL  {name}: the Chinese and English copies hold different code")
        with open(os.path.join(HERE, "examples_en", name), encoding="utf-8") as fh:
            if re.search(r"[\u4e00-\u9fff]", fh.read()):
                bad += 1
                print(f"FAIL  examples_en/{name}: Chinese text left")
    print(f"{bad} failed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
