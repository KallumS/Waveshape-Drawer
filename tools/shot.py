"""Screenshots of the window, drawn by the test mock (Liberation Sans for
Arial), for the README and for looking at a change.

    python3 tools/shot.py docs/images
"""

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tests"))
import numpy as np  # noqa: E402
import check as C  # noqa: E402
from check import call  # noqa: E402

out = sys.argv[1] if len(sys.argv) > 1 else "."
os.makedirs(out, exist_ok=True)
SR = 48000.0


def music(fx, n=8192, level=0.5):
    """Something to see in the levels: a bass note and a chord, at about
    half of full level."""
    t = np.arange(n) / SR
    x = 0.25 * np.sin(2 * np.pi * 55 * t)
    for f in (220, 277.2, 329.6):
        x += 0.08 * np.sin(2 * np.pi * f * t)
    x = list(x * level / 0.5)
    fx.block(n, [x, x])


def shot(name, setup, w=1040, h=640, scale=2):
    fx = C.load(srate=SR, host={"files": {}, "track": 0})
    g = fx.gfx
    g.w, g.h = w * scale, h * scale
    fx.vm["ui_text"] = scale
    g.frame(mouse=(0, 0), cap=0)
    setup(fx, fx.vm, g)
    g.save(os.path.join(out, name))
    print(os.path.join(out, name))


def at(vm, x, y):
    S = vm["S"]
    px = vm["cvx"] + (x + 1) / 2 * (vm["cvw"] - 1)
    py = vm["cvy"] + round(6 * S) + (1 - y) / 2 * (vm["cvh"] - round(12 * S))
    return (px, py)


def welcome(fx, vm, g):
    call(fx, "lib_load", 1)
    vm["lib_last"] = 1
    vm["slider1"] = 6
    vm["sine_req"] = 1
    music(fx)
    g.frame(); g.frame()


def drawing(fx, vm, g):
    g.click("Dismiss")
    g.frame()
    call(fx, "lib_load", 4)
    vm["lib_last"] = 4
    g.click("Brush")
    vm["slider1"] = 9
    vm["sine_req"] = 1
    music(fx, level=0.7)
    g.frame()
    g.frame(mouse=at(vm, 0.55, 0.2), cap=0)
    g.frame(mouse=at(vm, 0.55, 0.2), cap=0)


def select(fx, vm, g):
    g.click("Dismiss")
    g.frame()
    call(fx, "lib_load", 6)
    vm["lib_last"] = 6
    g.click("Select")
    vm["sel_a"], vm["sel_b"], vm["has_sel"] = 640, 900, 1
    music(fx)
    g.frame(mouse=(0, 0), cap=0)
    g.frame(mouse=(0, 0), cap=0)


if __name__ == "__main__":
    shot("waveshape-drawer.png", welcome)
    shot("waveshape-drawer-brush.png", drawing)
    shot("waveshape-drawer-select.png", select)
