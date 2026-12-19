"""Byte-compile every project Python file to catch syntax errors early."""

import compileall
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
paths = [os.path.join(ROOT, "main.py"), os.path.join(ROOT, "shepherd")]
ok = True
for path in paths:
    if not compileall.compile_file(path, quiet=1) if os.path.isfile(path) else not compileall.compile_dir(path, quiet=1):
        ok = False
print("SYNTAX_OK" if ok else "SYNTAX_FAILED")
sys.exit(0 if ok else 1)
