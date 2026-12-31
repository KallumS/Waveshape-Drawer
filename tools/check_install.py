"""Can a musician install it? After a release, fetches the address the
README gives, as ReaPack would, and compares every file of the newest
version with this repository's.

    python3 tools/check_install.py [commit, or HEAD]

Needs the network, so tools/test.sh doesn't run it.
"""

import os
import re
import subprocess
import sys
import urllib.parse
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def get(url):
    # curl, as a Mac's Python may have no certificates of its own
    r = subprocess.run(["curl", "-fsSL", "--max-time", "30", url], capture_output=True)
    if r.returncode:
        sys.exit(f"FAIL  {url}: {r.stderr.decode().strip()}")
    return r.stdout


ref = sys.argv[1] if len(sys.argv) > 1 else "HEAD"
readme = open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
url = re.search(r"https://raw\.githubusercontent\.com/\S+/index\.xml", readme).group(0)
index = ET.fromstring(get(url))
bad = seen = 0
for pack in index.iter("reapack"):
    version = pack.findall("version")[-1]
    print(f"{pack.get('desc')} {version.get('name')}, from {url}")
    for source in version.findall("source"):
        address = source.text.strip()
        name = urllib.parse.unquote(address).rsplit("/", 1)[1]
        want = subprocess.run(["git", "show", f"{ref}:effects/{name}"], cwd=ROOT, capture_output=True)
        same = want.returncode == 0 and want.stdout == get(address)
        print(("ok    " if same else "FAIL  ") + name)
        bad += not same
        seen += 1
sys.exit(1 if bad or not seen else 0)
