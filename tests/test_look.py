"""The look: Kalibre's themes, the fades, and no line under a chosen button.

    python3 tests/test_look.py
"""

import check as C
from gfx_mock import contrast, hexc, menu_items, pick

THEME, FADES = 8, 9      # the sliders that keep them
VIEW = "View"
# Each theme's ground and accent, as Kalibre has them.
THEMES = [
    ("Midnight Yellow", "#23272E", "#FFF200"),
    ("Violet Lime", "#2B163C", "#9BFF59"),
    ("Crimson Night", "#3F1317", "#FF7E6E"),
    ("Obsidian", "#0F0D14", "#C9B5FF"),
    ("Porcelain", "#E8DCF2", "#C6006A"),
    ("Cobalt Flare", "#12204C", "#FF8A70"),
    ("Emerald Glow", "#163C1E", "#6CFF8E"),
    ("Ember Gold", "#3F2412", "#FFCB45"),
    ("Frostbite", "#0C333A", "#8FF3FF"),
    ("Copper Tide", "#124033", "#FFA04D"),
    ("Plum Gold", "#451936", "#FFD166"),
    ("Pebble Lemon", "#C7BEA0", "#615600"),
    ("Graphite Tangerine", "#332F2C", "#FF7A00"),
    ("Gunmetal Blue", "#3D426B", "#77A0FF"),
    ("Slate Mint", "#344B43", "#B4F5A7"),
    ("Ink Azure", "#0B192D", "#3CB8FF"),
    ("Chalk Apricot", "#F3DBCD", "#AB4600"),
    ("Concrete Green", "#A8C1A4", "#2D5D00"),
    ("Steel Turquoise", "#22425C", "#3FDCC8"),
    ("Linen Meadow", "#ECE9D8", "#337216"),
    ("Silver Lagoon", "#C4D8EB", "#0864C0"),
]


def fresh(theme=0, fades=0, host=0):
    fx = C.load(host={"files": {}, "track": 3})
    g, vm = fx.gfx, fx.vm
    g.w, g.h = 1100, 680
    vm[f"slider{THEME}"], vm[f"slider{FADES}"], vm["kt_host"] = theme, fades, host
    vm.clock = 100.0
    g.frame(mouse=(0, 0), cap=0)
    return fx, vm, g


def view(g, label=None):
    seen = []

    def answer(s):
        seen.extend(menu_items(s))
        return pick(label)(s) if label else 0
    g.menu_answer = answer
    g.click(VIEW)
    g.menu_answer = None
    return seen


def apart(a, b):
    return max(abs(int(a[k:k + 2], 16) - int(b[k:k + 2], 16)) for k in (1, 3, 5))


def low(g, least):
    return [(t["text"][:24], round(contrast(t["color"], t["bg"]), 2)) for t in g.texts
            if t["text"].strip() and t["bg"] and contrast(t["color"], t["bg"]) < least]


# The menu: every theme, the one in use ticked, and Fades.
fx, vm, g = fresh()
items = {lab: ticked for _, lab, _, ticked in view(g)}
C.ok(all(n in items for n, _, _ in THEMES) and "Fades" in items, "View lists every theme, and Fades")
C.ok(items["Midnight Yellow"] and not items["Porcelain"] and items["Fades"], "The first theme and Fades are ticked to begin with")
plain = low(g, 7)

for i, (name, ground, accent) in enumerate(THEMES):
    view(g, name)
    vm.clock += 1
    g.frame(mouse=(0, 0), cap=0)
    C.eq(vm[f"slider{THEME}"], i, f"{name}: chosen, and kept with the project")
    C.ok(apart(hexc(g.img.getpixel((2, g.h - 2))), ground) <= 2, f"{name}: the window's ground is Kalibre's")
    g.frame(mouse=(0, 0), cap=0)
    drawn = {hexc(op[-1][:3]) for op in g.ops}
    near = min(apart(a, accent) for a in drawn)
    C.ok(near <= 3, f"{name}: what's chosen is in the theme's accent {near}")
    faint = [t for t in low(g, 4.5) if t[0] not in [p[0] for p in plain]]
    C.ok(not faint, f"{name}: every word stands out from its ground {faint[:4]}")

# The first theme is the window as it was drawn: nothing turned.
fx, vm, g = fresh()
C.ok("#FFF200" in {hexc(op[-1][:3]) for op in g.ops}, "Midnight Yellow is the house scheme itself")

# A click's change fades in, over a sixth of a second.
at = (4, g.h - 4)
fx, vm, g = fresh()
g.frame(mouse=at, cap=0)
before = g.img.copy()
g.frame(mouse=at, cap=1)
g.frame(mouse=at, cap=0)
blits = [op for op in g.ops if op[0] == "blit"]
C.ok(blits and blits[-1][2] > 0.99, "A click: what was shown is still there at first")
vm.clock += 0.08
g.frame(mouse=at, cap=0)
half = [op for op in g.ops if op[0] == "blit"][-1][2]
C.ok(0.4 < half < 0.6, f"Half way, half of it {half:.2f}")
vm.clock += 0.09
g.frame(mouse=at, cap=0)
C.ok(not [op for op in g.ops if op[0] == "blit"], "After a sixth of a second, none")

# A drag follows the hand.
g.frame(mouse=at, cap=1)
g.frame(mouse=(at[0] + 40, at[1]), cap=1)
C.ok(not [op for op in g.ops if op[0] == "blit"], "A drag isn't faded")
g.frame(mouse=(at[0] + 40, at[1]), cap=0)
C.ok(not [op for op in g.ops if op[0] == "blit"], "nor its end")

# Fades off, in the menu: nothing is kept or laid over.
view(g, "Fades")
C.eq(vm[f"slider{FADES}"], 1, "Fades, clicked, is off, and kept with the project")
vm.clock += 1
g.frame(mouse=at, cap=0)
g.frame(mouse=at, cap=1)
g.frame(mouse=at, cap=0)
C.ok(not [op for op in g.ops if op[0] == "blit"], "With Fades off a click's change is there at once")
C.ok(not {lab: t for _, lab, _, t in view(g)}["Fades"], "and it isn't ticked")

# In Kalibre, which does both itself, neither.
fx, vm, g = fresh(theme=3, host=1)
C.eq(hexc(g.img.getpixel((2, g.h - 2))), THEMES[0][1], "A host that colours the window is left to")
C.ok("Fades" not in [lab for _, lab, _, _ in view(g)], "and the menu doesn't offer them")

C.done()
