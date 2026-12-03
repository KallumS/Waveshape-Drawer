"""EEL2 names ignore case: a function's local `br` is the same name as the
global table `BR`, and hides it inside that function. This lists every
function whose body uses a name that matches one of its parameters or
locals in all but case - almost always a global that the local hides.

    python3 tools/case_check.py
"""
import glob
import os
import re
import sys

here = os.path.dirname(os.path.abspath(__file__))
bad = 0
for path in sorted(glob.glob(os.path.join(here, "..", "effects", "*"))):
    src = re.sub(r"//[^\n]*", "", open(path, encoding="utf-8").read())
    src = re.sub(r'"(\\.|[^"\\])*"', '""', src)
    for m in re.finditer(r"function\s+(\w+)\s*\(([^)]*)\)\s*(?:local\(([^)]*)\))?", src):
        own = [x.strip() for x in (m.group(2) + "," + (m.group(3) or "")).split(",") if x.strip()]
        # the body: from here to the next function
        nxt = src.find("function ", m.end())
        body = src[m.end(): nxt if nxt > 0 else len(src)]
        names = set(re.findall(r"(?<![\w#$.])([A-Za-z_]\w*)", body))
        for o in own:
            clash = sorted(n for n in names if n.lower() == o.lower() and n != o)
            if clash:
                bad += 1
                print(f"{os.path.basename(path)}: {m.group(1)}: local {o} hides {', '.join(clash)}")
        low = {}
        for o in own:
            if o.lower() in low and low[o.lower()] != o:
                bad += 1
                print(f"{os.path.basename(path)}: {m.group(1)}: {low[o.lower()]} and {o} are one name")
            low[o.lower()] = o
sys.exit(1 if bad else 0)
