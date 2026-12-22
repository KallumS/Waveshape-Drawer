"""The window, against the mocked gfx: Apple's HIG rules checked on every
state, then every tool, the mirror, every menu item, key, the library, the
sliders, the oversampling, the keyboard, the harmonics and the text size.

    python3 tests/test_ui.py
"""

import math

import check as C
from check import call, curve, set_curve, lvl
from gfx_mock import contrast, hexc, pick, menu_items
from eel import char_value


def ord(c):
    """A key as gfx_getchar gives it: 'a', or several characters as 'del'."""
    return int(char_value(c))


PALETTE = {
    "#FFF200", "#FFF42E", "#D1C600",          # accent, hover, held
    "#A9AFBA", "#C0C6CF", "#8F96A2",          # controls
    "#23272E", "#1A1D23", "#3A404A", "#14171C",
    "#DDE1E7", "#B0B6C0", "#8A919C",
    "#111419", "#1E2228", "#2A2F37", "#1B1F25", "#F2F4F7",
    "#FF9E96", "#6D7581",
}
DISABLED = (0x8A, 0x91, 0x9C)
CMD, SHIFT, ALT = 4, 8, 16
SR = 48000.0
N = 1024


def fresh(w=1040, h=640, mac=False):
    files = {}
    if mac:
        files["/System/Library/CoreServices/SystemVersion.plist"] = dict(nch=0, srate=0, data=[])
    fx = C.load(srate=SR, host={"files": files, "track": 3})
    g = fx.gfx
    g.w, g.h = w, h
    fx.vm["slider9"] = 1     # the fades have a suite of their own (test_look.py)
    g.frame(mouse=(0, 0), cap=0)
    return fx, fx.vm, g


def controls(vm):
    base = int(vm["CTL"])
    out = []
    for i in range(int(vm["ctl_n"])):
        e = [vm.mem[base + 6 * i + k] for k in range(6)]
        out.append(dict(id=int(e[0]), x=e[1], y=e[2], w=e[3], h=e[4], kind=int(e[5])))
    return out


def ctl(vm, cid):
    for c in controls(vm):
        if c["id"] == cid:
            return c
    raise AssertionError(f"control {cid} is not on screen")


def hig(fx, what):
    """Apple's HIG, as the family's windows keep it, on the frame just drawn."""
    vm, g = fx.vm, fx.gfx
    S = vm["S"]
    bad = []
    for op in g.ops:
        col = op[-1][:3]
        if hexc(col) not in PALETTE:
            bad.append(hexc(col))
    C.ok(not bad, f"{what}: every colour is the house scheme's {sorted(set(bad))[:5]}")
    low = []
    disabled = [c for c in controls(vm) if c["kind"] == 0]
    for t in g.texts:
        if not t["text"].strip():
            continue
        if t["bg"] is None:
            low.append((t["text"], "off screen"))
            continue
        # Apple exempts disabled text - only a disabled control's label
        if tuple(t["color"]) == DISABLED and any(
                c["x"] - 0.5 <= t["x"] and t["x"] + t["w"] <= c["x"] + c["w"] + 0.5 and
                c["y"] - 0.5 <= t["y"] and t["y"] + t["h"] <= c["y"] + c["h"] + 0.5 for c in disabled):
            continue
        r = contrast(t["color"], t["bg"])
        if r < 7:
            low.append((t["text"][:30], round(r, 2), hexc(t["color"]), hexc(t["bg"])))
    C.ok(not low, f"{what}: every line of text 7:1 on its ground {low[:3]}")
    out = [t["text"][:30] for t in g.texts
           if t["x"] < -0.5 or t["y"] < -0.5 or t["x"] + t["w"] > g.w + 0.5 or t["y"] + t["h"] > g.h + 0.5]
    C.ok(not out, f"{what}: no text runs off the window {out[:3]}")
    cs = controls(vm)
    tall = round(28 * S)
    short = [c["id"] for c in cs if c["h"] < tall - 0.5]
    C.ok(not short, f"{what}: every control {tall} px tall (28 points) {short[:5]}")
    off = [c["id"] for c in cs if c["x"] < 0 or c["y"] < 0 or c["x"] + c["w"] > g.w + 0.5 or c["y"] + c["h"] > g.h + 0.5]
    C.ok(not off, f"{what}: every control inside the window {off[:5]}")
    over = []
    for i, a in enumerate(cs):
        for b in cs[i + 1:]:
            if a["x"] < b["x"] + b["w"] - 0.5 and b["x"] < a["x"] + a["w"] - 0.5 and \
               a["y"] < b["y"] + b["h"] - 0.5 and b["y"] < a["y"] + a["h"] - 0.5:
                over.append((a["id"], b["id"]))
    C.ok(not over, f"{what}: no control overlaps another {over[:3]}")
    narrow = []
    for c in cs:
        if c["kind"] in (1, 2, 0) and c["id"] < 1000:
            inside = [t for t in g.texts if c["x"] - 0.5 <= t["x"] and t["x"] + t["w"] <= c["x"] + c["w"] + 0.5
                      and c["y"] - 0.5 <= t["y"] and t["y"] + t["h"] <= c["y"] + c["h"] + 0.5]
            if not inside:
                narrow.append(c["id"])
    C.ok(not narrow, f"{what}: every button wide enough for its label {narrow[:5]}")
    # no line under a chosen button: the accent says it
    lined = []
    for c in cs:
        if c["kind"] == 2 and c["id"] < 400:
            bars = [op for op in g.ops if op[0] == "rect" and op[-1][:3] == (0x14, 0x17, 0x1C) and op[5]
                    and c["x"] <= op[1] and op[1] + op[3] <= c["x"] + c["w"] and c["y"] + c["h"] / 2 < op[2] < c["y"] + c["h"]]
            if bars:
                lined.append(c["id"])
    C.ok(not lined, f"{what}: no line under a chosen button {lined[:5]}")
    # nothing drawn over the canvas is text, but for a tooltip floating over it
    if vm["cv_ok"] and not (vm["hover_frames"] > 15 and vm["hover_tip"] > 0):
        on = [t["text"][:20] for t in g.texts if vm["cvx"] <= t["x"] < vm["cvx"] + vm["cvw"] - 1
              and vm["cvy"] <= t["y"] < vm["cvy"] + vm["cvh"] - 1]
        C.ok(not on, f"{what}: no text on the canvas {on[:3]}")


def pt(x):
    return (x + 1) * (N - 1) / 2


def at(vm, x, y):
    """The screen point for level x in, level y out."""
    S = vm["S"]
    sx = vm["cvx"] + pt(x) * (vm["cvw"] - 1) / (N - 1)
    sy = vm["cvy"] + round(6 * S) + (1 - y) / 2 * (vm["cvh"] - round(12 * S))
    return (sx, sy)


def cat(fx, x):
    """The curve at level x."""
    u = pt(x)
    i = int(u)
    c = curve(fx)
    return c[i] + (c[min(i + 1, N - 1)] - c[i]) * (u - i)


def msg(vm):
    return vm.getstr(vm.named_id("#msg"))


def status(vm, g):
    """The status line under the canvas, its wrapped lines joined."""
    return [" ".join(t["text"] for t in g.texts if vm["cvy"] + vm["cvh"] < t["y"] < vm["cvy"] + vm["cvh"] + 3 * g.texts[0]["h"])]


def words(g):
    return " ".join(t["text"] for t in g.texts)


# --------------------------------------------------------------------------
# HIG on every state

fx, vm, g = fresh()
hig(fx, "First open, with the welcome")
C.ok(g.has("Dismiss"), "The welcome sits at the top with Dismiss")
C.ok([t for t in g.texts if t["text"].startswith("Draw the distortion")][0]["y"] < 80, "The message is at the top")
g.click("Dismiss")
g.frame()
g.frame()
C.ok(not any(t["text"].startswith("Draw the distortion") for t in g.texts), "Dismiss hides it")
hig(fx, "No message")

for tab in ("Mine", "Curves"):
    g.click(tab)
    g.frame()
    hig(fx, f"Library: {tab}")

names = [vm.getstr(int(vm["S_TOOL"]) + k) for k in range(10)]
C.eq(names, ["Move", "Select", "Pencil", "Brush", "Line", "Eraser", "Smooth", "Smudge", "Louder", "Quieter"], "The ten tools")
for k, name in enumerate(names):
    g.click(name)
    g.frame(mouse=at(vm, 0.3, 0.3))
    C.eq(int(vm["tool"]), k, f"Clicking {name} chooses it")
    hig(fx, f"Tool {name}")

g.click("Select")
vm["sel_a"], vm["sel_b"], vm["has_sel"] = 600, 800, 1
g.frame(mouse=at(vm, 0.3, 0.3))
hig(fx, "A selection with handles")

for b in ("Off", "8×", "Bypass", "Mirror"):
    g.click(b)
    g.frame()
    hig(fx, f"After {b}")
C.ok(any("Bypassed" in t for t in status(vm, g)), "Bypassed: the status line says so")

fx, vm, g = fresh()
tone = [0.4 * math.sin(2 * math.pi * 300 * i / SR) for i in range(4096)]
fx.block(4096, [tone, tone])
g.frame(); g.frame()
C.eq(vm["lvl_live"], 1.0, "Sound in: the levels show")
hig(fx, "With the levels")
mountain = [op for op in g.ops if op[0] == "rect" and op[-1][:3] == (0x2A, 0x2F, 0x37) and vm["cvx"] <= op[1] < vm["cvx"] + vm["cvw"]
            and op[2] + op[4] >= vm["cvy"] + vm["cvh"] - 1 and op[2] > vm["cvy"]]
xs = [op[1] for op in mountain]
C.ok(xs and min(xs) > at(vm, -0.45, 0)[0] and max(xs) < at(vm, 0.45, 0)[0] and min(xs) < at(vm, -0.35, 0)[0],
     "the grey mountain covers the levels heard, −0.4 to +0.4, and no further")
g.click("Levels")
g.frame()
C.ok(not [op for op in g.ops if op[0] == "rect" and op[-1][:3] == (0x2A, 0x2F, 0x37) and vm["cvx"] <= op[1] < vm["cvx"] + vm["cvw"]
          and op[2] > vm["cvy"] and op[4] < vm["cvh"] - 2], "Levels off hides it")

for size, label in ((1.25, "125%"), (1.5, "150%"), (2, "200%")):
    fx, vm, g = fresh()
    vm["ui_text"] = size
    g.frame()
    hig(fx, f"Text size {label}")
    C.eq(round(ctl(vm, 601)["h"]), round(28 * size), f"At {label} the buttons grow with the text")

for w, h in ((700, 480), (560, 420), (1040, 640)):
    for size in (1, 2):
        fx, vm, g = fresh(w, h)
        vm["ui_text"] = size
        g.frame()
        hig(fx, f"A window {w}x{h} at {int(size * 100)}%")
fx, vm, g = fresh(700, 480)
C.ok(not g.has("Library") and vm["stacked"] == 0, "A narrower window puts the library away")
fx, vm, g = fresh(560, 420)
C.ok(vm["stacked"] == 1 and ctl(vm, 100)["y"] > vm["cvy"] + vm["cvh"], "A narrow one puts the canvas on top, the tools under it")
C.eq(vm["harm_on"], 0.0, "and the harmonics away")

fx, vm, g = fresh()
call(fx, "say", '"Something went wrong. Try again."', 1)
g.frame()
hig(fx, "A warning")
C.eq(tuple(g.find("Something went wrong. Try again.")[0]["color"]), (0xFF, 0x9E, 0x96), "A warning's text is the light red")

fx, vm, g = fresh()
c = ctl(vm, 100 + 7)
for _ in range(20):
    g.frame(mouse=(c["x"] + 5, c["y"] + 5), cap=0)
C.ok(any(t["text"].startswith("Smudge (Shift+R)") for t in g.texts), "Hovering a tool shows its tooltip")
hig(fx, "A tooltip")
lib = ctl(vm, 400 + 1)
for _ in range(20):
    g.frame(mouse=(lib["x"] + lib["w"] - 2, lib["y"] + 3), cap=0)
C.ok(any(t["text"].startswith("Quiet parts pass") for t in g.texts), "Hovering a curve shows what it does")
hig(fx, "A tooltip at the window's right edge")

# --------------------------------------------------------------------------
# The canvas: words beside it, the grid, the curve

fx, vm, g = fresh()
g.click("Dismiss")
g.frame()
g.frame(mouse=at(vm, 0.5, 0.25))
C.ok(any(s.startswith("In +0.50 (−6.0 dB), out +0.25 (−12.0 dB).") for s in status(vm, g)),
     f"Over the canvas, the status line says the level in and out under the pointer {status(vm, g)[:1]}")
g.frame(mouse=at(vm, -1, 0))
C.ok(any(s.startswith("In −1.00 (0.0 dB), out 0.00.") for s in status(vm, g)), f"at full level and silence {status(vm, g)[:1]}")
g.frame(mouse=(0, 0))
C.ok(any(s.startswith("4× oversampling: 1.6 ms of delay, which REAPER makes up for.") for s in status(vm, g)), f"Elsewhere, it says the delay {status(vm, g)[:1]}")
for lab in ("−1", "−½", "0", "+½", "+1"):
    C.ok(len(g.find(lab)) == 2, f"The scales show {lab}, across and up")
yellow = [op for op in g.ops if op[0] == "line" and op[-1][:3] == (0xFF, 0xF2, 0x00) and vm["cvx"] <= op[1] < vm["cvx"] + vm["cvw"]]
C.ok(len(yellow) >= vm["cvw"], f"The curve is drawn in the accent, two pixels thick, right across ({len(yellow)} lines)")
C.ok(all(abs(op[4] - at(vm, (op[3] - vm["cvx"]) / (vm["cvw"] - 1) * 2 - 1, 0)[1] + at(vm, 0, 0)[1]
             - at(vm, 0, (op[3] - vm["cvx"]) / (vm["cvw"] - 1) * 2 - 1)[1]) <= 1.6 for op in yellow),
     "on the clean line, corner to corner, at first")
C.ok(any(op[0] == "line" and op[-1][:3] == (0x3A, 0x40, 0x4A) for op in g.ops), "the clean line is drawn under it, to compare")

# --------------------------------------------------------------------------
# The harmonics

fx, vm, g = fresh()
g.click("Dismiss")
g.frame()
C.eq(vm["harm_on"], 1.0, "The harmonics show under the canvas")
C.ok(g.has("A sine at full level comes out clean: no distortion."), "Clean: no distortion, it says")
g.click((ctl(vm, 401)["x"] + 5, ctl(vm, 401)["y"] + 5))
g.frame()
w = [t["text"] for t in g.texts if t["text"].startswith("A sine at full level")]
C.ok(w and "% distortion" in w[0] and "odd harmonics only" in "".join(t["text"] for t in g.texts), f"Soft Clip: how much, and odd harmonics only {w[:1]}")
for k in (1, 2, 3, 10, 16):
    C.ok(g.has(str(k)), f"harmonic {k} is numbered under its bar")
bars = [op for op in g.ops if op[0] == "rect" and op[-1][:3] == (0xA9, 0xAF, 0xBA) and op[1] >= vm["harm_x"] and op[2] >= vm["harm_y"]]
C.eq(len(bars), 8, "Soft Clip: eight bars, 1, 3, 5 … 15 (the even ones are silent)")
vm["sine_req"] = 0
c = ctl(vm, 211)
g.click((c["x"] + c["w"] * 0.7, c["y"] + 10))
C.eq(vm["sine_req"], 0.0, "A slider moved in the window works out the harmonics again (and the request is met)")
C.ok(vm["slider2"] > 10, "Bias moved")
g.frame()
C.ok(any("odd and even" in t["text"] or "mostly odd" in t["text"] for t in g.texts), "and Bias brings even harmonics in, it says")
fx.vm["sines"] = 0
fx.vm["slider1"] = 12
fx.run("slider")
g.frame()
C.eq(vm["sines"], 1.0, "REAPER moving a slider (automation) does too")
fx.vm["slider1"] = 0
fx.vm["slider2"] = 0
fx.run("slider")
call(fx, "lib_load", 10)
g.frame()
C.ok("harmonics alone" in words(g) and "even harmonics only" in words(g), "Second Harmonic: harmonics alone, even only")
g.menu_answer = pick("Show Harmonics")
g.click("View")
g.menu_answer = None
g.frame()
C.eq(vm["harm_on"], 0.0, "View > Show Harmonics hides them")
C.ok(not any(t["text"].startswith("A sine at full level") for t in g.texts), "words and all")

# --------------------------------------------------------------------------
# Tools on the canvas

fx, vm, g = fresh()
g.click("Dismiss")
g.frame()
g.click("Mirror")
C.eq(vm["mirror"], 0.0, "Mirror can be turned off")
g.click("Pencil")
vm["play_req"] = 0
g.drag(at(vm, 0.2, 0.8), at(vm, 0.6, 0.8), steps=12)
C.near(cat(fx, 0.4), 0.8, 0.02, "Pencil: under the pointer's path")
C.near(cat(fx, 0.1), 0.1, 1e-9, "nothing before the stroke")
C.near(cat(fx, -0.4), -0.4, 1e-9, "and nothing on the other half, with Mirror off")
C.eq(vm.getstr(call(fx, "undo_name")), "Pencil", "A stroke is one step: Pencil")
C.eq(int(vm["hist_n"]), 2, "one step for the whole stroke")
C.eq(vm["play_req"], 1.0, "and the sound follows")

g.frame(keys=[26], cap=CMD)
g.frame(cap=0)
C.ok(all(abs(v - lvl(i)) < 1e-12 for i, v in enumerate(curve(fx))), "Ctrl+Z undoes the stroke")
g.frame(keys=[26], cap=CMD | SHIFT)
g.frame(cap=0)
C.near(cat(fx, 0.4), 0.8, 0.02, "Ctrl+Shift+Z redoes it")
g.frame(keys=[26], cap=CMD)
g.frame(keys=[25], cap=CMD)
g.frame(cap=0)
C.near(cat(fx, 0.4), 0.8, 0.02, "Ctrl+Y redoes too")

set_curve(fx, [0.0] * N)
g.click("Line")
g.drag(at(vm, -0.5, -1), at(vm, 0.5, 1), steps=5)
C.near(cat(fx, 0), 0, 0.02, "Line: straight through the middle")
C.near(cat(fx, 0.25), 0.5, 0.02, "and steady")
C.eq(cat(fx, 0.8), 0.0, "nothing outside it")
C.eq(vm.getstr(call(fx, "undo_name")), "Line", "Line is one step")

set_curve(fx, [0.0] * N)
g.click("Brush")
vm["bstrength"] = 100
g.drag(at(vm, 0.4, 0.6), at(vm, 0.5, 0.6), steps=10)
C.ok(cat(fx, 0.45) > 0.5, "Brush paints toward the pointer")
C.eq(cat(fx, -0.5), 0.0, "Brush: nothing far from it")

set_curve(fx, [0.6] * N)
g.click("Eraser")
g.drag(at(vm, 0.3, 0), at(vm, 0.4, 0), steps=10)
C.ok(abs(cat(fx, 0.35) - 0.35) < 0.05 and cat(fx, -0.5) == 0.6, "Eraser paints back toward the clean line where it goes")

for name, test in (("Louder", lambda a, b: a > b), ("Quieter", lambda a, b: a < b)):
    set_curve(fx, lambda x: x)
    g.click(name)
    g.drag(at(vm, 0.5, 0), at(vm, 0.52, 0), steps=6)
    C.ok(test(cat(fx, 0.51), 0.51) and abs(cat(fx, -0.5) + 0.5) < 1e-9, f"{name} under the brush")

set_curve(fx, [0.5 if i % 2 else -0.5 for i in range(N)])
g.click("Smooth")
g.drag(at(vm, 0.4, 0), at(vm, 0.5, 0), steps=8)
C.ok(abs(curve(fx)[round(pt(0.45))]) < 0.2, "Smooth calms the curve under the brush")

set_curve(fx, [0.0] * N)
g.click("Smudge")
g.drag(at(vm, 0.5, 0), at(vm, 0.5, 0.5), steps=8)
C.ok(cat(fx, 0.5) > 0.2, "Smudge drags the curve up with the pointer")

# the mirror
fx, vm, g = fresh()
g.click("Dismiss")
g.frame()
C.eq(vm["mirror"], 1.0, "Mirror starts on")
C.ok(ctl(vm, 601)["kind"] == 2, "and shows it")
g.click("Pencil")
g.drag(at(vm, 0.3, 0.9), at(vm, 0.7, 0.9), steps=10)
C.near(cat(fx, 0.5), 0.9, 0.02, "A stroke on the right half")
C.near(cat(fx, -0.5), -0.9, 0.02, "is copied to the left, upside down")
C.ok(all(abs(a + b) < 1e-12 for a, b in zip(curve(fx), curve(fx)[::-1])), "so the curve stays symmetrical")
g.click("Brush")
g.drag(at(vm, -0.8, -0.2), at(vm, -0.6, -0.2), steps=10)
C.ok(all(abs(a + b) < 1e-12 for a, b in zip(curve(fx), curve(fx)[::-1])), "a brush on the left half: the same")
C.ok(cat(fx, 0.7) < 0.8, "copied to the right")
g.click("Move")
g.drag(at(vm, 0.5, 0), at(vm, 0.5, -0.1), steps=4)
C.ok(all(abs(a + b) < 1e-12 for a, b in zip(curve(fx), curve(fx)[::-1])), "Move keeps it symmetrical too")
call(fx, "lib_load", 4)
g.click("Pencil")
g.drag(at(vm, 0.9, 0.5), at(vm, 0.95, 0.5), steps=3)
C.near(cat(fx, -0.5), call(fx, "lib_y", 4, -0.5), 1e-5, "Mirror copies only what a stroke touched: Tube's bottom elsewhere stays")
C.near(cat(fx, -0.92), -0.5, 0.03, "and the stroke's own mirror image is there")
call(fx, "lib_load", 0)
g.frame()
g.frame()
g.click(at(vm, 0.5, 0.9))
i = max(range(N), key=lambda k: curve(fx)[k] - lvl(k))
C.ok(abs(curve(fx)[i] - 0.9) < 0.02 and curve(fx)[N - 1 - i] == -curve(fx)[i], "A single click of the Pencil is mirrored too")
call(fx, "lib_load", 0)
g.frame()   # the harmonics' words change length, and the canvas with them
g.frame()
g.drag(at(vm, -0.3, 0.5), at(vm, 0.3, 0.5), steps=1)
C.ok(abs(cat(fx, 0.2) - 0.5) < 0.02 and abs(cat(fx, -0.2) + 0.5) < 0.02,
     "A stroke across the middle: the half the pointer ends on wins, the other is its mirror image")

# Select, its handles, and Move
fx, vm, g = fresh()
g.click("Dismiss")
g.frame()
g.click("Mirror")
set_curve(fx, lambda x: 0.8 if 0.2 <= x < 0.4 else x)
call(fx, "hist_reset", '"Open"')
g.click("Select")
g.drag(at(vm, 0.2, 0), at(vm, 0.4, 0), steps=5)
C.ok(vm["has_sel"] == 1 and abs(vm["sel_a"] - pt(0.2)) < 3 and abs(vm["sel_b"] - pt(0.4)) < 3, "Select: drag across to choose a range of levels")
g.frame(mouse=(0, 0))
C.ok(any("Selected: in +0.20 to +0.4" in s for s in status(vm, g)), f"The status line says what is selected {status(vm, g)[:1]}")
g.frame()
hx, hy = vm["h_rx"], vm["h_ry"]
g.drag((hx, hy), at(vm, 0.6, 0), steps=6)
C.near(cat(fx, 0.55), 0.8, 1e-6, "The right handle spreads the selection: it now reaches 0.6")
C.near(vm["sel_b"], pt(0.6), 3, "and the selection with it")
C.eq(vm.getstr(call(fx, "undo_name")), "Spread", "one step: Spread")
g.frame()
tx, ty = vm["h_tx"], vm["h_ty"]
g.drag((tx, ty), (tx, at(vm, 0, 0.4)[1]), steps=4)
C.near(cat(fx, 0.3), 0.4, 0.02, "Dragging the top handle down to 0.4 makes it quieter")
C.eq(vm.getstr(call(fx, "undo_name")), "Change Level", "one step: Change Level")
g.frame(keys=[26], cap=CMD)
g.frame(keys=[26], cap=CMD)
g.frame(cap=0)
C.near(cat(fx, 0.5), 0.5, 1e-9, "Undo twice: back as it was")
g.click(at(vm, -0.8, 0.9))
C.eq(int(vm["has_sel"]), 0, "A click without a drag clears the selection")

set_curve(fx, lambda x: x)
g.click("Move")
g.drag(at(vm, 0, 0), at(vm, 0, 0.2), steps=5)
C.near(cat(fx, 0), 0.2, 0.01, "Move with nothing selected moves the whole curve: up 0.2")
g.frame(keys=[26], cap=CMD)
set_curve(fx, lambda x: 0.8 if 0.2 <= x < 0.4 else x)
vm["sel_a"], vm["sel_b"], vm["has_sel"] = pt(0.2), pt(0.4), 1
g.drag(at(vm, 0.3, 0), at(vm, 0.6, 0), steps=5)
C.near(vm["sel_a"], pt(0.5), 2, "Move drags the selection along")
C.near(cat(fx, 0.6), 0.8, 1e-6, "with what was in it")
C.near(cat(fx, 0.3), 0.3, 1e-6, "leaving the clean line behind")

# Esc during a stroke puts it back
fx, vm, g = fresh()
call(fx, "hist_reset", '"Open"')
g.frame()
g.click("Pencil")
p0, p1 = at(vm, 0.2, 0.9), at(vm, 0.8, 0.9)
g.frame(mouse=p0, cap=0)
g.frame(mouse=p0, cap=1)
g.frame(mouse=p1, cap=1)
g.frame(mouse=p1, cap=1, keys=[27])
g.frame(mouse=p1, cap=0)
C.ok(all(abs(v - lvl(i)) < 1e-12 for i, v in enumerate(curve(fx))), "Esc during a stroke puts the curve back, mirror and all")

# --------------------------------------------------------------------------
# Keys

fx, vm, g = fresh()
for key, want in (("v", 0), ("m", 1), ("n", 2), ("b", 3), ("u", 4), ("e", 5), ("r", 6), ("o", 8)):
    g.frame(keys=[ord(key)])
    C.eq(int(vm["tool"]), want, f"Key {key.upper()} chooses {names[want]}")
g.frame(keys=[ord("r"), ord("R")])
C.eq(int(vm["tool"]), 7, "Shift+R: Smooth to Smudge")
g.frame(keys=[ord("R")])
C.eq(int(vm["tool"]), 6, "and back to Smooth")
g.frame(keys=[ord("o"), ord("O")])
C.eq(int(vm["tool"]), 9, "Shift+O: Louder to Quieter")
g.frame(keys=[ord("b"), ord("B")])
C.eq(int(vm["tool"]), 2, "Shift+B: Brush to Pencil")
vm["bsize"] = 40
g.frame(keys=[ord("]")])
C.eq(vm["bsize"], 50.0, "] makes the brush bigger")
g.frame(keys=[ord("["), ord("[")])
C.eq(vm["bsize"], 32.0, "[ smaller")
g.frame(keys=[ord("3")])
C.eq(vm["bstrength"], 30.0, "3: strength 30%")
g.frame(keys=[ord("0")])
C.eq(vm["bstrength"], 100.0, "0: strength 100%")

call(fx, "lib_load", 4)
before = curve(fx)
g.frame(keys=[9], cap=CMD)
g.frame(cap=0)
C.ok(curve(fx)[200] == -before[200] and before[200] < -0.5, "Ctrl+I turns it upside down")
C.ok(vm["nav_on"] == 0, "and does not move the focus")
g.frame(keys=[1], cap=CMD)
C.eq((int(vm["has_sel"]), vm["sel_b"]), (1, 1024.0), "Ctrl+A selects everything")
g.frame(keys=[4], cap=CMD)
C.eq(int(vm["has_sel"]), 0, "Ctrl+D deselects")
vm["sel_a"], vm["sel_b"], vm["has_sel"] = 100, 300, 1
g.frame(keys=[3], cap=CMD)
C.eq(int(vm["clen"]), 200, "Ctrl+C copies the selection")
vm["sel_a"], vm["sel_b"] = 600, 800
g.frame(keys=[22], cap=CMD)
C.ok(curve(fx)[700] == curve(fx)[200], "Ctrl+V pastes it into the selection")
g.frame(keys=[ord("del")], cap=0)
C.ok(all(abs(curve(fx)[i] - lvl(i)) < 1e-12 for i in range(600, 800)), "Delete straightens the selection")
vm["has_sel"] = 0
b4 = curve(fx)
g.frame(keys=[ord("del")], cap=0)
C.ok(curve(fx) == b4, "With nothing selected, Delete does nothing")
g.frame(keys=[14], cap=CMD)
C.ok(all(abs(v - lvl(i)) < 1e-12 for i, v in enumerate(curve(fx))), "Ctrl+N resets to clean")
vm["sine_req"] = 0
g.frame(keys=[ord(" ")], cap=0)
C.eq(vm["slider6"], 1.0, "Space: Bypass")
C.ok(fx.automated and fx.automated[-1] == 32, "REAPER is told (slider 6)")
g.frame(keys=[ord(" ")], cap=0)
C.eq(vm["slider6"], 0.0, "Space again: the shaped sound back")

# Esc: the focus, then a drag, then the selection, then the message
fx, vm, g = fresh()
vm["has_sel"], vm["sel_a"], vm["sel_b"] = 1, 100, 200
g.frame(keys=[9])
C.ok(vm["ui_focus"] >= 0 and vm["nav_on"] == 1, "Tab takes the focus")
g.frame(keys=[27])
C.ok(vm["ui_focus"] == -1 and vm["has_sel"] == 1, "Esc lets go of the focus first")
g.frame(keys=[27])
C.ok(vm["has_sel"] == 0 and vm["msg_on"] == 1, "then the selection")
g.frame(keys=[27])
C.eq(vm["msg_on"], 0.0, "then the message")

# Tab round every control, the ring, Return
fx, vm, g = fresh()
ids = [c["id"] for c in controls(vm)]
seen = []
for _ in range(len(ids)):
    g.frame(keys=[9])
    seen.append(int(vm["ui_focus"]))
C.eq(sorted(set(seen)), sorted(set(ids)), "Tab reaches every control")
g.frame(keys=[9], cap=SHIFT)
C.eq(int(vm["ui_focus"]), seen[-2], "Shift+Tab goes back")
for _ in range(300):
    if int(vm["ui_focus"]) == 100 + 9:
        break
    g.frame(keys=[9])
g.frame()
c = ctl(vm, 109)
ring = [op for op in g.ops if op[0] == "rect" and not op[5] and op[-1][:3] == (0xF2, 0xF4, 0xF7) and op[1] < c["x"]]
C.ok(ring, "The focus ring is the near-white, not the accent")
g.frame(keys=[13])
C.eq(int(vm["tool"]), 9, "Return presses the focused button: Quieter")
for _ in range(300):
    if int(vm["ui_focus"]) == 210:
        break
    g.frame(keys=[9])
a = vm["slider1"]
fx.automated.clear()
g.frame(keys=[ord("rght")])
C.ok(vm["slider1"] > a and fx.automated == [1], "Right moves the focused slider (Drive) up, and REAPER is told")

# text size keys
fx, vm, g = fresh()
g.frame(keys=[ord("=")], cap=CMD)
C.eq(vm["ui_text"], 1.25, "Ctrl+= bigger text")
g.frame(keys=[ord("=")], cap=CMD)
g.frame(keys=[ord("=")], cap=CMD)
g.frame(keys=[ord("=")], cap=CMD)
C.eq(vm["ui_text"], 2.0, "up to 200%")
g.frame(keys=[ord("-")], cap=CMD)
C.eq(vm["ui_text"], 1.5, "Ctrl+- smaller")
g.frame(keys=[ord("0")], cap=CMD)
C.eq(vm["ui_text"], 1.0, "Ctrl+0: 100%")

# --------------------------------------------------------------------------
# The sliders in the window are REAPER's

fx, vm, g = fresh()
g.click("Dismiss")
g.frame()
c = ctl(vm, 210)
fx.automated.clear()
g.drag((c["x"] + c["w"] / 2, c["y"] + 10), (c["x"] + c["w"] * 0.75, c["y"] + 10), steps=3)
C.near(vm["slider1"], 24, 1, "Dragging Drive sets REAPER's slider")
C.ok(fx.automated and set(fx.automated) == {1}, "and tells REAPER, so automation records it")
C.ok(g.has("+24.0 dB") or any(t["text"].startswith("+2") and "dB" in t["text"] for t in g.texts), "and says how much")
p = (c["x"] + 5, c["y"] + 10)
g.frame(mouse=p, cap=0); g.frame(mouse=p, cap=1); g.frame(mouse=p, cap=0); g.frame(mouse=p, cap=1); g.frame(mouse=p, cap=0)
C.eq(vm["slider1"], 0.0, "A double-click puts it back to 0 dB")
for cid, sl, frac, want, what in ((212, 3, 0.25, 25, "Mix"), (213, 4, 0.25, -12, "Output")):
    c = ctl(vm, cid)
    g.click((c["x"] + c["w"] * frac, c["y"] + 10))
    C.near(vm[f"slider{sl}"], want, 1, f"{what} sets slider {sl}")

for label, q, ms in (("Off", 0, None), ("2×", 1, 1.4), ("8×", 3, 1.6), ("4×", 2, 1.6)):
    fx.automated.clear()
    g.click(label)
    fx.block(64)
    for _ in range(8):
        fx.block(256)
    g.frame(mouse=(0, 0))
    C.eq(vm["slider5"], float(q), f"{label} sets REAPER's Oversampling slider")
    C.ok(fx.automated == [16], "and tells REAPER")
    C.ok(ctl(vm, 605 + q)["kind"] == 2 and all(ctl(vm, 605 + k)["kind"] == 1 for k in range(4) if k != q), f"{label} is shown chosen, the others not")
    want = "No oversampling: no delay." if ms is None else f"{label} oversampling: {ms} ms of delay, which REAPER makes up for."
    C.ok(any(s.startswith(want) for s in status(vm, g)), f"and the status line says: {want} {status(vm, g)[:1]}")
hig(fx, "Oversampling 4×")
c = ctl(vm, 608)
for _ in range(20):
    g.frame(mouse=(c["x"] + 5, c["y"] + 5), cap=0)
C.ok(any(t["text"].startswith("Eight times as fine") for t in g.texts), "8×'s tooltip says what it does")

g.frame(mouse=(0, 0))
C.eq(ctl(vm, 609)["kind"], 1, "Soft Clip Output starts off, shown so")
fx.automated.clear()
g.click("Soft Clip Output")
g.frame(mouse=(0, 0))
C.eq(vm["slider7"], 1.0, "Soft Clip sets REAPER's slider 7")
C.ok(fx.automated == [64], "and tells REAPER, so automation records it")
C.eq(ctl(vm, 609)["kind"], 2, "and shows it on, with its ink bar")
hig(fx, "Soft Clip on")
c = ctl(vm, 609)
for _ in range(20):
    g.frame(mouse=(c["x"] + 5, c["y"] + 5), cap=0)
C.ok("never goes over full level" in words(g) and "below −3 dB it is untouched" in words(g), "Its tooltip says what it does")
g.click("Soft Clip Output")
C.eq(vm["slider7"], 0.0, "Clicked again: off")

# --------------------------------------------------------------------------
# Menus

fx, vm, g = fresh()
g.click("Dismiss")
g.frame()


def menu(name, item):
    g.menu_answer = pick(item)
    g.click(name)
    g.menu_answer = None
    g.frame(cap=0)


def shown(name):
    g.menu_answer = lambda s: 0
    g.click(name)
    g.menu_answer = None
    return menu_items(g.menus[-1][0])


for m in ("File", "Edit", "Transform", "Shape", "View"):
    items = shown(m)
    C.ok(items, f"{m} opens its menu")
    labels = [x[1] for x in items]
    C.ok(all(lab[:1].isupper() or lab[:1].isdigit() for lab in labels), f"{m}: every item starts with a capital {labels[:3]}")

edit = shown("Edit")
C.ok(any(x[1] == "Undo" and x[2] for x in edit), "Edit: Undo greyed with nothing to undo")
C.ok(any(x[1] == "Paste" and x[2] for x in edit), "Paste greyed with nothing copied")
C.ok(any(x[1] == "Mirror Strokes" and x[3] for x in edit), "Mirror Strokes ticked")
C.ok("\tCtrl+Z" in g.menus[-1][0], "Shortcuts after a tab, Ctrl on Windows")
fxm, vmm, gm = fresh(mac=True)
gm.menu_answer = lambda s: 0
gm.click("Edit")
C.ok("\tCmd+Z" in gm.menus[-1][0], "and Cmd on a Mac")
menu("Edit", "Mirror Strokes")
C.eq(vm["mirror"], 0.0, "Edit > Mirror Strokes turns it off")

call(fx, "lib_load", 1)
call(fx, "hist_reset", '"Open"')
soft = curve(fx)


def fresh_soft():
    set_curve(fx, soft)
    vm["has_sel"] = 0


for item, check in (
    ("Upside Down", lambda: abs(cat(fx, 0.5) + call(fx, "lib_y", 1, 0.5)) < 1e-3),
    ("Back to Front", lambda: abs(cat(fx, 0.5) + call(fx, "lib_y", 1, 0.5)) < 1e-3 and abs(cat(fx, 1) + 1) < 1e-9),
    ("Harder (Twice the Drive)", lambda: abs(cat(fx, 0.25) - call(fx, "lib_y", 1, 0.5)) < 2e-3),
    ("Softer (Half the Drive)", lambda: abs(cat(fx, 1) - call(fx, "lib_y", 1, 0.5)) < 2e-3),
    ("Louder (+3 dB)", lambda: abs(cat(fx, 0.1) - math.sqrt(2) * call(fx, "lib_y", 1, 0.1)) < 1e-3 and cat(fx, 1) == 1),
    ("Quieter (−3 dB)", lambda: abs(cat(fx, 1) - math.sqrt(0.5)) < 1e-9),
    ("Through the Middle", lambda: abs(cat(fx, 0)) < 1e-9),
):
    fresh_soft()
    menu("Transform", item)
    C.ok(check(), f"Transform > {item}")
    C.eq(vm.getstr(call(fx, "undo_name")), item.split(" (")[0], f"is one step, named ({vm.getstr(call(fx, 'undo_name'))})")
set_curve(fx, [min(1, v + 0.2) for v in soft])
menu("Transform", "Through the Middle")
C.ok(abs(cat(fx, 0)) < 1e-9 and abs(cat(fx, -0.5) - call(fx, "lib_y", 1, -0.5)) < 1e-3,
     "Transform > Through the Middle: a curve lifted 0.2 is brought back down through silence")
fresh_soft()
call(fx, "op_scale", 0, N, 0.5)
menu("Transform", "Normalize")
C.near(max(curve(fx)), 1, 1e-12, "Transform > Normalize")

for item, check in (
    ("Smooth", lambda: max(abs(a - b) for a, b in zip(curve(fx), soft)) > 3e-4 and abs(cat(fx, 0.5) - call(fx, "lib_y", 1, 0.5)) < 0.02),
    ("Roughen", lambda: max(abs(a - b) for a, b in zip(curve(fx), soft)) > 0.02),
    ("Steps (Bit Crush)", lambda: len(set(curve(fx))) <= 17),
    ("Ripple", lambda: max(abs(a - b) for a, b in zip(curve(fx), soft)) > 0.07),
    ("Rectify (Octave Up)", lambda: min(curve(fx)) >= 0 and cat(fx, -0.5) > 0.5),
    ("Half Rectify", lambda: min(curve(fx)) == 0 and cat(fx, -0.5) == 0),
):
    fresh_soft()
    menu("Shape", item)
    C.ok(check(), f"Shape > {item}")
for item, sign in (("Symmetrical (Odd Harmonics)", -1), ("Symmetrical (Even Harmonics)", 1)):
    call(fx, "lib_load", 4)
    menu("Shape", item)
    C.ok(all(abs(a - sign * b) < 1e-12 for a, b in zip(curve(fx), curve(fx)[::-1])), f"Shape > {item}")
    C.near(cat(fx, 0.5), call(fx, "lib_y", 4, 0.5), 1e-3, "made from the right half")

fresh_soft()
vm["sel_a"], vm["sel_b"], vm["has_sel"] = pt(0.2), pt(0.5), 1
menu("Transform", "Quieter (−3 dB)")
C.ok(abs(cat(fx, 0.3) - math.sqrt(0.5) * call(fx, "lib_y", 1, 0.3)) < 1e-3 and abs(cat(fx, 0.8) - call(fx, "lib_y", 1, 0.8)) < 1e-3,
     "A menu item works on the selection only")
menu("Edit", "Copy")
vm["sel_a"], vm["sel_b"] = pt(-0.5), pt(-0.2)
menu("Edit", "Paste")
C.near(cat(fx, -0.4), cat(fx, 0.3), 2e-3, "Edit > Copy and Paste")
menu("Edit", "Straighten")
C.near(cat(fx, -0.4), -0.4, 1e-9, "Edit > Straighten")
menu("Edit", "Deselect")
C.eq(int(vm["has_sel"]), 0, "Edit > Deselect")
menu("Edit", "Select All")
C.eq(int(vm["has_sel"]), 1, "Edit > Select All")
edit = shown("Edit")
undo = [x for x in edit if x[1].startswith("Undo ")]
C.ok(undo and undo[0][1] == "Undo Straighten" and not undo[0][2], f"Edit > Undo names the last step {undo[:1]}")
menu("Edit", "Undo Straighten")
C.near(cat(fx, -0.4), cat(fx, 0.3), 2e-3, "and undoes it")
menu("Edit", "Redo Straighten")
C.near(cat(fx, -0.4), -0.4, 1e-9, "Redo")
menu("File", "Reset to Clean")
C.ok(all(abs(v - lvl(i)) < 1e-12 for i, v in enumerate(curve(fx))), "File > Reset to Clean")
menu("View", "Show Levels")
C.eq(vm["show_lvl"], 0.0, "View > Show Levels turns them off")
C.ok(any(x[1] == "Show Levels" and not x[3] for x in shown("View")), "and its tick goes")
menu("View", "150%")
C.eq(vm["ui_text"], 1.5, "View > Text Size > 150%")
C.ok(any(x[1] == "150%" and x[3] for x in shown("View")), "ticked")
menu("View", "100%")
vm["has_sel"] = 0
vm["clen"] = 0
call(fx, "do_action", vm["A_PASTE"])
C.ok(msg(vm).startswith("Nothing has been copied yet."), "Paste with nothing copied says what to do")

# --------------------------------------------------------------------------
# The library

fx, vm, g = fresh()
g.click("Dismiss")
g.frame()
lnames = [vm.getstr(int(vm["S_LIBNAME"]) + k) for k in range(16)]
for k, name in enumerate(lnames):
    c = ctl(vm, 400 + k) if any(x["id"] == 400 + k for x in controls(vm)) else None
    if c is None:
        lib = [x for x in controls(vm) if 400 <= x["id"] < 416][0]
        g.frame(mouse=(lib["x"] + 5, lib["y"] + 5), wheel=-120 * 10)
        g.frame()
        c = ctl(vm, 400 + k)
    g.click((c["x"] + 5, c["y"] + 5))
    got = curve(fx)
    call(fx, "lib_load", k)
    C.ok(got == curve(fx), f"Clicking {name} loads it")
    C.eq(vm.getstr(call(fx, "undo_name")), "Load " + name, "one step")
    C.eq(int(vm["lib_last"]), k, "and marks it chosen")
g.frame()
C.eq(ctl(vm, 415)["kind"], 2, "The chosen curve is marked")

fx, vm, g = fresh()
g.click("Dismiss")
g.frame()
call(fx, "lib_load", 5)
g.click("Mine")
C.ok(g.has("Empty") and g.has("Keep Current Curve"), "Mine starts empty, with Keep Current Curve")
g.click("Keep Current Curve")
g.frame()
C.ok(g.has("Curve 1") and msg(vm) == "Kept as Curve 1 in Mine.", "Keep: Curve 1, and it says so")
fuzz = curve(fx)
call(fx, "lib_load", 0)
g.click("Curve 1")
C.ok(curve(fx) == fuzz, "Clicking it loads it")
for k in range(7):
    call(fx, "do_action", vm["A_KEEP"])
call(fx, "do_action", vm["A_KEEP"])
g.frame()
C.ok(msg(vm).startswith("Your library is full."), "A ninth: the library is full, and what to do")
C.eq(vm["msg_warn"], 1.0, "as a warning")
g.menu_answer = pick("Remove from Library")
c = ctl(vm, 400 + 16 + 2)
g.click((c["x"] + 5, c["y"] + 5), right=True)
g.menu_answer = None
g.frame()
C.eq(vm.mem[int(vm["USERUSED"]) + 2], 0.0, "Right-click > Remove from Library")
set_curve(fx, [0.25] * N)
g.menu_answer = pick("Replace with Current Curve")
c = ctl(vm, 400 + 16 + 0)
g.click((c["x"] + 5, c["y"] + 5), right=True)
g.menu_answer = None
C.eq(vm.mem[int(vm["USER"]) + 10], 0.25, "Right-click > Replace with Current Curve")

# --------------------------------------------------------------------------
# Words

fx, vm, g = fresh()
texts = [vm.getstr(int(vm["S_TOOLHINT"]) + k) for k in range(10)] + \
        [vm.getstr(int(vm["S_LIBHINT"]) + k) for k in range(16)] + [msg(vm)]
C.ok(all(t.endswith(".") for t in texts), "Hints and messages are sentences, with full stops")
C.ok(not any("'" in t or '"' in t or "..." in t or " - " in t for t in texts),
     "Curly quotes and apostrophes, an em dash, one-character ellipses")
for k in (0, 1, 7, 10):
    call(fx, "lib_load", k)
    call(fx, "sine_update")
    call(fx, "harm_words")
    t = vm.getstr(vm.named_id("#hw"))
    C.ok(t.endswith(".") and "'" not in t, f"What a sine becomes, in a sentence: {t}")

C.done()
