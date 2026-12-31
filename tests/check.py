"""The few lines every suite shares: counting checks and failures, and
saying how it went. Imported by each test, so each still runs on its own:

    python3 tests/test_curve.py

WAVESHAPE_DRAWER_SAY=1 prints passing checks too, with their numbers.
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
JSFX_PATH = os.path.join(ROOT, "effects", "Waveshape Drawer.jsfx")
sys.path.insert(0, HERE)

SAY = os.environ.get("WAVESHAPE_DRAWER_SAY")
failures = 0
checks = 0


def ok(cond, what):
    global failures, checks
    checks += 1
    if not cond:
        failures += 1
        print("FAIL  " + what)
    elif SAY:
        print("ok    " + what)
    return bool(cond)


def eq(got, want, what):
    global failures, checks
    checks += 1
    if got != want:
        failures += 1
        print(f"FAIL  {what}\n        got  {got!r}\n        want {want!r}")
        return False
    if SAY:
        print(f"ok    {what}: {got!r}")
    return True


def near(got, want, tol, what):
    global failures, checks
    checks += 1
    if not abs(got - want) <= tol:  # so a NaN fails
        failures += 1
        print(f"FAIL  {what}\n        got  {got!r}\n        want {want!r} (within {tol})")
        return False
    if SAY:
        print(f"ok    {what}: {got!r}")
    return True


def done():
    if failures:
        print(f"{failures} of {checks} checks failed")
        sys.exit(1)
    print(f"{checks} checks passed")


def load(**kw):
    from eel import JSFX
    fx = JSFX(JSFX_PATH, **kw)
    fx.init()
    return fx


def curve(fx):
    vm = fx.vm
    a = int(vm["CURVE"])
    return list(vm.mem[a:a + int(vm["NPTS"])])


def lvl(i, n=1024):
    """The level in at point i."""
    return i / ((n - 1) / 2) - 1


def set_curve(fx, values):
    """The curve, from NPTS values or a function of the level in (-1..1).
    The sound follows on the next block, as after any edit."""
    vm = fx.vm
    a, n = int(vm["CURVE"]), int(vm["NPTS"])
    if callable(values):
        values = [values(lvl(i, n)) for i in range(n)]
    for i, v in enumerate(values):
        vm.mem[a + i] = v
    vm["play_req"] = 1
    vm["sine_req"] = 1


def call(fx, name, *args):
    """Calls one of the scripts' functions by name. Numbers go through
    variables, since EEL2 refuses an exponent in a number (1e-06)."""
    parts = []
    for k, a in enumerate(args):
        if isinstance(a, str):
            parts.append(a)
        else:
            fx.vm[f"call_arg{k}"] = float(a)
            parts.append(f"call_arg{k}")
    f = fx.vm.run_src(f"{name}({', '.join(parts)})", "call")
    fx.section = "gfx"
    try:
        return f()
    finally:
        fx.section = None
