"""The curve: points and levels, every edit and brush by what it promises,
the mirror, the history, the library (each curve by its shape and by what
a sine becomes through it), what a sine becomes, thumbnails.

    python3 tests/test_curve.py
"""

import math

import check as C
from check import call, curve, set_curve, lvl

N = 1024
fx = C.load(srate=48000.0)
vm = fx.vm


def cv():
    return curve(fx)


def harm(lib=None, drive=0.0, bias=0.0):
    """What a full-level sine becomes: the levels of harmonics 1..16."""
    if lib is not None:
        call(fx, "lib_load", lib)
    vm["slider1"], vm["slider2"] = drive, bias
    call(fx, "sine_update")
    h = int(vm["HARM"])
    return [None] + [vm.mem[h + k] for k in range(1, 17)]


def clean():
    set_curve(fx, lambda x: x)


# --------------------------------------------------------------------------
# Points and levels

C.near(call(fx, "pt_lvl", 0), -1, 1e-12, "Point 0 is −1, full level downward")
C.near(call(fx, "pt_lvl", N - 1), 1, 1e-12, "the last point is +1")
C.near(call(fx, "lvl_pt", 0), (N - 1) / 2, 1e-12, "silence is half way across, between two points")
C.ok(all(abs(lvl(i) + lvl(N - 1 - i)) < 1e-12 for i in range(N)), "points i and NPTS−1−i are the same level either side of silence")
C.ok(all(abs(v - lvl(i)) < 1e-12 for i, v in enumerate(cv())), "A new effect starts clean: out as it came in")
set_curve(fx, lambda x: 0.5 * x)
C.near(call(fx, "curve_at", call(fx, "lvl_pt", 0.4)), 0.2, 1e-9, "curve_at reads between points")
C.near(call(fx, "curve_at", -5), -0.5, 1e-12, "and holds beyond the ends")
vm["play_req"] = 0
call(fx, "curve_touch")
C.eq((vm["play_req"], vm["sine_req"]), (1.0, 1.0), "Every edit asks for the sound and the harmonics to follow")
C.eq(call(fx, "sane", 0.5, -1, 1, 7), 0.5, "sane passes a level through")
vm["nanv"] = float("nan")
C.eq(fx.vm.run_src("sane(nanv, -1, 1, 7)", "x")(), 7.0, "and turns NaN into the default")

# --------------------------------------------------------------------------
# Edits

clean()
call(fx, "op_set", 100, 200, 3)
C.ok(cv()[150] == 1 and cv()[99] == lvl(99) and cv()[200] == lvl(200), "op_set sets [a, b), held to full level")
call(fx, "op_clean", 0, N)
C.ok(all(abs(v - lvl(i)) < 1e-12 for i, v in enumerate(cv())), "op_clean: the straight line")

set_curve(fx, lambda x: math.tanh(2 * x))
b4 = cv()
call(fx, "op_invert", 0, N)
C.ok(all(abs(a + b) < 1e-12 for a, b in zip(cv(), b4)), "Upside Down turns every level out over")
set_curve(fx, b4)
call(fx, "op_reverse", 0, N)
C.ok(all(abs(cv()[i] - b4[N - 1 - i]) < 1e-12 for i in range(N)), "Back to Front: the left end becomes the right")
set_curve(fx, b4)
call(fx, "op_scale", 0, N, 0.5)
C.near(cv()[900], b4[900] * 0.5, 1e-12, "op_scale: every level out times f")
call(fx, "op_scale", 0, N, 10)
C.eq(max(cv()), 1.0, "held to full level")

set_curve(fx, lambda x: x + 0.3)
call(fx, "op_center", 0, N)
C.near(call(fx, "curve_at", call(fx, "lvl_pt", 0)), 0, 1e-9, "Through the Middle: silence in gives silence out")
set_curve(fx, lambda x: 0.4 * x)
call(fx, "op_normalize", 0, N)
C.near(max(abs(v) for v in cv()), 1, 1e-12, "Normalize: the loudest point to full level")
C.near(cv()[700], lvl(700), 1e-9, "the rest in proportion")

clean()
call(fx, "op_squeeze", 0, N, 2)
C.near(call(fx, "curve_at", call(fx, "lvl_pt", 0.25)), 0.5, 1e-3, "Harder: what was at 0.5 in is now at 0.25 (twice the drive)")
C.eq(cv()[N - 1], 1.0, "and the ends hold")
C.near(call(fx, "curve_at", call(fx, "lvl_pt", 0.75)), 1, 1e-9, "beyond half, full level")
clean()
call(fx, "op_squeeze", 0, N, 0.5)
C.near(call(fx, "curve_at", call(fx, "lvl_pt", 1)), 0.5, 2e-3, "Softer: full level in gives what half gave (half the drive)")

set_curve(fx, [1.0 if i == 500 else 0.0 for i in range(N)])
call(fx, "op_smooth", 0, N)
c = cv()
C.ok(c[500] < 0.2 and c[516] > 0 and c[517] == 0 and c[484] > 0 and c[483] == 0, "Smooth spreads a spike 16 points either side (8, twice)")
C.near(sum(c), 1, 1e-9, "and keeps how much there was")

clean()
vm["edits"] = 3
call(fx, "op_roughen", 0, N)
d = [cv()[i] - lvl(i) for i in range(N)]
C.ok(max(abs(x) for x in d) <= 0.04 + 1e-12 and max(abs(x) for x in d) > 0.03, "Roughen: up to 0.04 either way")
C.ok(all(abs(d[i] - d[512]) < 1e-12 for i in range(512, 520)) and abs(d[520] - d[519]) > 1e-9, "a new amount every 8 points")
r1 = cv()
clean()
call(fx, "op_roughen", 0, N)
C.ok(cv() == r1, "the same every time for the same edit")

set_curve(fx, lambda x: x)
call(fx, "op_steps", 0, N)
C.ok(all(abs(v * 8 - round(v * 8)) < 1e-12 for v in cv()) and len(set(cv())) == 17, "Steps: every level to the nearest eighth (17 levels)")

clean()
call(fx, "op_ripple", 0, N)
d = [cv()[i] - lvl(i) for i in range(100, 900)]
C.near(max(d), 0.08, 1e-3, "Ripple: 0.08 up")
C.near(min(d), -0.08, 1e-3, "and down")
d = [cv()[i] - lvl(i) for i in range(N)]
downs = sum(1 for i in range(1, N) if d[i - 1] > 0 >= d[i])
C.eq(downs, 8, "eight times across")

clean()
call(fx, "op_rectify", 0, N)
C.ok(all(abs(v - abs(lvl(i))) < 1e-12 for i, v in enumerate(cv())), "Rectify: the bottom turned up")
clean()
call(fx, "op_half", 0, N)
C.ok(all(abs(v - max(0, lvl(i))) < 1e-12 for i, v in enumerate(cv())), "Half Rectify: the bottom taken away")

set_curve(fx, lambda x: x if x > 0 else 0.2)
call(fx, "op_symmetric", 1)
C.ok(all(abs(cv()[i] + cv()[N - 1 - i]) < 1e-12 for i in range(N)), "Symmetrical (odd): the left half is the right, upside down")
C.ok(abs(cv()[900] - lvl(900)) < 1e-12, "made from the right half")
set_curve(fx, lambda x: x if x > 0 else 0.2)
call(fx, "op_symmetric", 0)
C.ok(all(abs(cv()[i] - cv()[N - 1 - i]) < 1e-12 for i in range(N)), "Symmetrical (even): the left half is the right, as it is")

set_curve(fx, lambda x: x)
e = call(fx, "op_resize", 500, 600, 200)
C.eq(e, 700.0, "op_resize returns the new end")
C.near(cv()[600], lvl(500 + 100 * 99 / 199), 1e-9, "and spreads the selection: what was in its middle is now in the middle")
C.near(cv()[750], lvl(650), 1e-9, "what was after it follows on")
C.near(cv()[N - 1], lvl(N - 101), 1e-9, "to the end")
set_curve(fx, lambda x: x)
call(fx, "op_resize", 500, 600, 50)
C.near(cv()[N - 1], lvl(N - 1), 1e-12, "squeezed: the end holds its last value")
C.near(cv()[N - 40], lvl(N - 1), 1e-12, "where nothing is left to follow on")

set_curve(fx, lambda x: 0.9 if 0.2 <= x < 0.4 else x)
call(fx, "snap_begin")
a = round(call(fx, "lvl_pt", 0.2)) + 1
na = call(fx, "op_move_from", a, a + 50, -200, -0.1)
C.eq(na, a - 200.0, "Move: the selection's new start")
C.near(cv()[a - 200 + 10], 0.8, 1e-9, "moved, and down by 0.1")
C.near(cv()[a + 10], lvl(a + 10), 1e-12, "leaving the clean line behind")
set_curve(fx, lambda x: x)
call(fx, "snap_begin")
call(fx, "op_move_all", 100, 0.1)
C.near(cv()[600], lvl(500) + 0.1, 1e-9, "Move all: everything along and up")
C.near(cv()[10], lvl(0) + 0.1, 1e-9, "the end that is left open holds")

set_curve(fx, lambda x: x)
call(fx, "op_copy", 600, 700)
C.eq(int(vm["clen"]), 100, "Copy keeps the selection")
call(fx, "op_paste_into", 0, 200)
C.near(cv()[0], lvl(600), 1e-12, "Paste fills the selection, stretched")
C.near(cv()[199], lvl(699), 1e-9, "to its end")
C.near(cv()[100], lvl(600) + 99 * (100 / 199) * (lvl(1) - lvl(0)), 1e-6, "in between, a straight line")

# --------------------------------------------------------------------------
# Brushes

C.eq(call(fx, "bweight", 10, 10, 5), 1.0, "A brush is full strength at its middle")
C.near(call(fx, "bweight", 12.5, 10, 5), 0.5, 1e-12, "half way out, half")
C.eq(call(fx, "bweight", 15, 10, 5), 0.0, "nothing at its edge")

clean()
call(fx, "brush_pencil", 100, 0.5, 200, -0.5)
C.near(cv()[150], 0, 1e-9, "Pencil: a straight line between two points")
C.eq(cv()[200], -0.5, "to the second")
C.near(cv()[201], lvl(201), 1e-12, "and no further")
call(fx, "brush_pencil", 300, 5, 300, 5)
C.eq(cv()[300], 1.0, "held to full level")

set_curve(fx, [0.0] * N)
call(fx, "brush_toward", 500, 20, 0.8, 1)
C.near(cv()[500], 0.8, 1e-12, "Brush: all the way at its middle at full strength")
C.ok(0 < cv()[510] < 0.8 and cv()[520] == 0, "less toward its edge, nothing at it")

set_curve(fx, [0.6] * N)
call(fx, "brush_clean", 800, 20, 1)
C.near(cv()[800], lvl(800), 1e-12, "Eraser: back to the clean line")
C.eq(cv()[700], 0.6, "only under the brush")

clean()
call(fx, "brush_gain", 900, 20, 1, 1)
C.near(cv()[900] - lvl(900), 0.02, 1e-12, "Louder on the right half: up by 0.02 a dab")
call(fx, "brush_gain", 100, 20, 1, 1)
C.near(cv()[100] - lvl(100), -0.02, 1e-12, "on the left, down: away from silence either way")
clean()
call(fx, "brush_gain", 900, 20, 1, 0)
C.near(cv()[900] - lvl(900), -0.02, 1e-12, "Quieter: toward silence")

set_curve(fx, [0.5 if i % 2 else -0.5 for i in range(N)])
call(fx, "brush_blur", 500, 40, 1)
C.ok(abs(cv()[500]) < 0.1 and abs(cv()[300]) == 0.5, "Smooth under the brush calms it there only")

set_curve(fx, [0.0] * N)
call(fx, "brush_smudge", 500, 40, 0, 0.3, 1)
C.near(cv()[500], 0.3, 1e-12, "Smudge pushes the curve with the pointer")
C.eq(cv()[540], 0.0, "within the brush")
clean()
call(fx, "brush_smudge", 500, 40, 10, 0, 1)
C.near(cv()[500], lvl(490), 1e-12, "Smudge to the right: what was 10 points left is under the pointer")

# --------------------------------------------------------------------------
# The mirror

clean()
call(fx, "brush_pencil", 700, 0.9, 800, 0.9)
call(fx, "sym_range", 699, 802, 1)
C.ok(all(abs(cv()[N - 1 - i] + 0.9) < 1e-12 for i in range(700, 801)), "Mirror: a stroke on the right is copied to the left, upside down")
C.near(cv()[100], lvl(100), 1e-12, "and nothing else")
clean()
call(fx, "brush_pencil", 450, 0.3, 560, 0.3)
call(fx, "sym_range", 449, 562, 1)
C.ok(all(abs(cv()[i] + cv()[N - 1 - i]) < 1e-12 for i in range(N)), "A stroke across the middle leaves it symmetrical")
C.near(cv()[540], 0.3, 1e-12, "the half the pointer is on wins")
C.near(cv()[450], 0.3, 1e-12, "and a point drawn on the other half, whose partner was not drawn, is copied across")
C.near(cv()[N - 1 - 450], -0.3, 1e-12, "upside down")
clean()
call(fx, "brush_pencil", 100, -0.2, 200, -0.2)
call(fx, "sym_range", 99, 202, 0)
C.near(cv()[N - 1 - 150], 0.2, 1e-12, "from the left half too")

# --------------------------------------------------------------------------
# History

clean()
call(fx, "hist_reset", '"New"')
for k in range(3):
    call(fx, "op_offset", 0, N, 0.1)
    call(fx, "hist_push", f'"Step {k}"')
C.eq(vm.getstr(call(fx, "undo_name")), "Step 2", "Each step is named")
call(fx, "hist_undo")
C.near(cv()[512], lvl(512) + 0.2, 1e-9, "Undo puts the curve back a step")
C.eq(vm.getstr(call(fx, "redo_name")), "Step 2", "and Redo names what it would do")
call(fx, "hist_redo")
C.near(cv()[512], lvl(512) + 0.3, 1e-9, "Redo does it again")
call(fx, "hist_undo")
call(fx, "op_offset", 0, N, -0.5)
call(fx, "hist_push", '"Other"')
C.eq(call(fx, "can_redo"), 0.0, "A new step after Undo drops what could be redone")
for k in range(70):
    call(fx, "hist_push", f'"Many {k}"')
C.eq(int(vm["hist_n"]), 64, "64 steps are kept")
C.eq(vm.getstr(call(fx, "undo_name")), "Many 69", "the newest last")
n = 0
while call(fx, "hist_undo"):
    n += 1
C.eq(n, 63, "and 63 can be undone")

# --------------------------------------------------------------------------
# The library: by shape

names = [vm.getstr(int(vm["S_LIBNAME"]) + k) for k in range(16)]
C.eq(names, ["Clean", "Soft Clip", "Hard Clip", "Tape", "Tube", "Fuzz", "Wavefolder", "Octave Up",
             "Half Wave", "Bit Crush", "Second Harmonic", "Third Harmonic", "Crossover", "Expander",
             "Diode", "Square"], "The library's sixteen curves")


def lib(k):
    call(fx, "lib_load", k)
    return lambda x: call(fx, "curve_at", call(fx, "lvl_pt", x))


f = lib(0)
C.ok(all(abs(v - lvl(i)) < 1e-12 for i, v in enumerate(cv())), "Clean: the straight line")
f = lib(1)
C.ok(f(1) == 1 and f(-1) == -1 and abs(f(0)) < 1e-12, "Soft Clip: from −1 to +1 through silence")
C.ok(f(0.05) > 0.12 and f(1) - f(0.8) < 0.04, "steep through the middle, nearly flat at the ends")
C.ok(all(b >= a for a, b in zip(cv(), cv()[1:])), "always rising")
f = lib(2)
C.ok(abs(f(0.25) - 0.5) < 1e-3 and f(0.6) == 1 and f(-0.6) == -1, "Hard Clip: twice as loud, flat beyond half")
f = lib(3)
C.ok(abs(f(1) - 1) < 1e-12 and f(0.95) > 0.996 and abs(f(0.1) - 0.1495) < 1e-5 and abs(f(0.5) - 0.6875) < 1e-4, "Tape: 1.5x − 0.5x³, level at full")
f = lib(4)
C.ok(abs(f(0)) < 1e-5 and abs(f(-1) + 1) < 1e-9 and abs(f(1) - 0.384) < 2e-3, "Tube: through silence, the top flattening at 0.38, the bottom reaching −1")
f = lib(5)
C.ok(f(0.5) == 1 and f(-0.5) == -0.5 and abs(f(0.1) - 0.5) < 3e-3, "Fuzz: five times, the top at full, the bottom at half")
f = lib(6)
top = max(range(N // 2, N), key=lambda i: cv()[i])
C.ok(abs(lvl(top) - 1 / 3) < 0.01 and f(1) < -0.99 and f(-1) > 0.99, "Wavefolder: up to full at a third, then folding back to −1 (and the other way below silence)")
f = lib(7)
C.ok(abs(f(-0.5) - 0.5) < 1e-9 and abs(f(0.5) - 0.5) < 1e-9, "Octave Up: |x|")
f = lib(8)
C.ok(f(-0.5) == 0 and abs(f(0.5) - 0.5) < 1e-9, "Half Wave: only the top")
lib(9)
C.eq(sorted(set(round(v, 9) for v in cv())), [k / 4 for k in range(-4, 5)], "Bit Crush: nine levels")
f = lib(10)
C.ok(abs(f(0.5) - 0.25) < 1e-6 and abs(f(-0.5) - 0.25) < 1e-6, "Second Harmonic: x²")
f = lib(11)
C.ok(abs(f(1) - 1) < 1e-9 and abs(f(0.5) + 1) < 1e-4 and abs(f(-1) + 1) < 1e-9, "Third Harmonic: 4x³ − 3x")
f = lib(12)
C.ok(f(0.1) == 0 and f(-0.14) == 0 and abs(f(0.5) - 0.35 / 0.85) < 1e-4 and abs(f(1) - 1) < 1e-9, "Crossover: nothing within 0.15 of silence, then straight up to full")
f = lib(13)
C.ok(abs(f(0.5) - 0.25) < 1e-6 and abs(f(-0.5) + 0.25) < 1e-6, "Expander: x·|x|")
f = lib(14)
C.ok(abs(f(-0.5) + 0.5) < 1e-6 and abs(f(1) - 0.6) < 1e-6 and f(0.5) > 0.5, "Diode: the bottom as it was, the top squashed to 0.6")
f = lib(15)
C.ok(f(0.07) == 1 and f(-0.07) == -1 and abs(f(0.03) - 0.48) < 0.01, "Square: full level from 1/16 up")

# --------------------------------------------------------------------------
# What a sine becomes (and the library, by its sound)

h = harm(0)
C.near(h[1], 1, 1e-9, "Clean: a full-level sine comes out a full-level sine")
C.ok(max(h[2:]) < 1e-6, "and nothing else")
wv = [vm.mem[int(vm["WAVE"]) + k] for k in range(256)]
C.near(wv[64], 1, 1e-9, "one cycle of it, peaking a quarter of the way")
C.near(wv[192], -1, 1e-9, "at −1 three quarters")
h = harm(1)
C.ok(max(h[k] for k in (2, 4, 6, 8)) < 1e-6 and h[3] > 0.05, "Soft Clip: odd harmonics only")
h = harm(4)
C.ok(h[2] > 0.05, f"Tube: a strong second harmonic ({h[2]:.3f})")
h = harm(10)
C.ok(h[1] < 1e-6 and abs(h[2] - 0.5) < 1e-4 and max(h[3:]) < 1e-4, "Second Harmonic: the octave alone")
h = harm(11)
C.ok(h[1] < 1e-4 and abs(h[3] - 1) < 1e-4 and max(h[4:]) < 1e-4, "Third Harmonic: the octave and a fifth alone, at full level")
h = harm(7)
C.ok(max(h[k] for k in (1, 3, 5, 7)) < 1e-6 and h[2] > 0.3, "Octave Up: even harmonics only")
h = harm(15)
C.ok(abs(h[3] / h[1] - 1 / 3) < 0.03 and abs(h[5] / h[1] - 1 / 5) < 0.04, "Square: odd harmonics falling as 1, 1/3, 1/5")
h = harm(2, drive=-6.1)
C.ok(max(h[2:]) < 1e-5 and abs(h[1] - 2 * 10 ** (-6.1 / 20)) < 1e-6, "Drive −6 dB: Hard Clip never clips, so it is clean (twice, then half)")
h = harm(2, drive=12)
C.ok(h[3] > 0.2, "Drive +12 dB: it clips hard")
h = harm(1, bias=20)
C.ok(h[2] > 0.01, f"Bias tips a symmetrical curve: even harmonics appear ({h[2]:.3f})")
wv = [vm.mem[int(vm["WAVE"]) + k] for k in range(256)]
C.near(sum(wv) / 256, 0, 1e-6, "and the offset it leaves is taken away, as the sound's is")
harm(0)

# --------------------------------------------------------------------------
# Thumbnails

for k in (0, 2, 6):
    call(fx, "thumb_build", k)
    base = int(vm["THUMBS"]) + 64 * k
    t = [vm.mem[base + p] for p in range(64)]
    call(fx, "lib_load", k)
    C.ok(all(abs(t[p] - call(fx, "curve_at", p * (N - 1) / 63)) < 1e-4 for p in range(64)), f"The thumbnail of {names[k]} is its curve")
set_curve(fx, lambda x: -x)
um = int(vm["USER"])
for i in range(N):
    vm.mem[um + 3 * N + i] = -lvl(i)
call(fx, "thumb_build", 16 + 3)
C.near(vm.mem[int(vm["THUMBS"]) + 64 * 19], 1, 1e-9, "A kept curve's thumbnail is that curve")

C.done()
