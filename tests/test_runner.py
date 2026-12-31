"""The test script itself: a suite that fails, crashes or is missing must
make tools/test.sh fail. Stand-in suites, so it takes a moment.

    python3 tests/test_runner.py
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile

import check as C

SCRIPT = os.path.join(C.ROOT, "tools", "test.sh")
PARTS = [p for p in re.findall(r"(?:tests|tools)/\w+\.py", open(SCRIPT).read()) if p != "tests/eel.py"]
PARTS = list(dict.fromkeys(PARTS))


def run(**changed):
    """test.sh's exit status with every part passing, but for `changed`."""
    with tempfile.TemporaryDirectory() as d:
        for sub in ("tools", "tests", "bin"):
            os.mkdir(os.path.join(d, sub))
        shutil.copy(SCRIPT, os.path.join(d, "tools"))
        os.symlink(sys.executable, os.path.join(d, "bin", "python3"))
        for p in PARTS:
            body = changed.get(p, "print('1 checks passed')")
            if body is not None:
                with open(os.path.join(d, p), "w") as f:
                    f.write(body)
        env = dict(os.environ, PATH=os.path.join(d, "bin") + os.pathsep + os.environ["PATH"])
        return subprocess.run(["sh", "tools/test.sh"], cwd=d, env=env, capture_output=True, text=True)


on_disk = {"tests/" + f for f in os.listdir(C.HERE) if f.startswith("test_") and f.endswith(".py")}
C.eq(on_disk - set(PARTS), set(), "test.sh runs every suite there is")
C.eq(run().returncode, 0, "Every suite passing: test.sh passes")
for p in PARTS:
    C.ok(run(**{p: "print('FAIL  x'); raise SystemExit(1)"}).returncode != 0, f"{p} failing: test.sh fails")
    out = run(**{p: "raise RuntimeError('stopped early')"})
    C.ok(out.returncode != 0, f"{p} crashing: test.sh fails")
    C.ok("stopped early" in out.stdout + out.stderr, f"{p} crashing: test.sh says why")
    C.ok(run(**{p: None}).returncode != 0, f"{p} missing: test.sh fails")

# a number that isn't one is never near anything
nan = float("nan")
code = f"import sys; sys.path.insert(0, {C.HERE!r}); import check as C; C.near(float('nan'), 1, 0.1, 'x'); C.done()"
C.ok(subprocess.run([sys.executable, "-c", code], capture_output=True).returncode != 0, "near() refuses a NaN")

C.done()
