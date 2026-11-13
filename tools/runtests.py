"""Run every test file and print one line per file. Exit code 1 if anything fails.

Usage: python tools/runtests.py
The tests are plain functions named test_*; no test framework is needed.
"""
import glob
import importlib
import os
import sys
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

total = failed = 0
for path in sorted(glob.glob(os.path.join(ROOT, "tests", "test_*.py"))):
    name = os.path.splitext(os.path.basename(path))[0]
    mod = importlib.import_module(name)
    n = bad = 0
    for k, f in list(vars(mod).items()):
        if k.startswith("test_") and callable(f):
            n += 1
            try:
                f()
            except Exception:
                bad += 1
                print("FAIL", name, k)
                traceback.print_exc(limit=2)
    print("%-16s %d / %d" % (name, n - bad, n))
    total += n
    failed += bad
print("TOTAL %d / %d passed" % (total - failed, total))
sys.exit(1 if failed else 0)
