"""The sound: the real effect run on test signals and measured with numpy.
Latency and alignment at every oversampling, exactness where nothing is
asked, Drive, Bias, Mix, Output, Bypass, the offset taken away, aliasing
at every oversampling, the harmonics the window shows against what plays,
glides, the crossfade to a new curve, changing the oversampling, left and
right apart, the sample rate changing, what a project keeps, the levels.

    python3 tests/test_dsp.py
"""

import math

import numpy as np

import check as C
from check import call, curve, set_curve


def fresh(os_=2, sr=48000.0, lib=None, **sl):
    """The effect at oversampling os_ (0 off .. 3 8x), a library curve,
    sliders by number (s1=6 is Drive +6 dB), settled: nothing gliding."""
    fx = C.load(srate=sr)
    vm = fx.vm
    vm["slider5"] = os_
    for k, v in sl.items():
        vm[f"slider{int(k[1:])}"] = v
    if lib is not None:
        call(fx, "lib_load", lib)
    call(fx, "dsp_setup")
    fx.run("slider")
    vm["pdc_delay"] = call(fx, "dsp_latency")
    return fx, vm


def run(fx, left, right=None):
    left = list(map(float, left))
    right = left if right is None else list(map(float, right))
    L, R = fx.block(len(left), [left, right])
    return np.array(L), np.array(R)


def sine(f, n, sr=48000.0, a=0.5, ph=0.0):
    return a * np.sin(2 * np.pi * f * np.arange(n) / sr + ph)


def db(x):
    return 20 * math.log10(max(abs(x), 1e-300))


def amp(y, f, sr=48000.0):
    """The level of f in y (a whole number of cycles, or near enough)."""
    n = len(y)
    t = np.arange(n) / sr
    w = np.hanning(n)
    c = np.sum(y * w * np.exp(-2j * np.pi * f * t))
    return 2 * abs(c) / np.sum(w)


SR = 48000.0
LAT = {0: 0, 1: 69, 2: 75, 3: 77}

# --------------------------------------------------------------------------
# Latency: what REAPER is told is what happens

for os_ in range(4):
    fx, vm = fresh(os_)
    C.eq(int(vm["pdc_delay"]), LAT[os_], f"Oversampling {2 ** os_ if os_ else 'off'}: REAPER is told {LAT[os_]} samples")
    fx.block(64)
    C.eq(int(vm["pdc_delay"]), LAT[os_], "and @block keeps telling it")
    C.eq((int(vm["pdc_bot_ch"]), int(vm["pdc_top_ch"])), (0, 2), "for both channels")
    x = np.zeros(400)
    x[100] = 0.5
    L, R = run(fx, x, -x)
    d = LAT[os_]
    C.ok(int(np.argmax(np.abs(L))) == 100 + d, f"a click comes out exactly {d} samples later (at {int(np.argmax(np.abs(L))) - 100})")
    if os_:
        sym = max(abs(L[100 + d - k] - L[100 + d + k]) for k in range(1, 60))
        C.ok(sym < 1e-3, f"evenly either side of it: every frequency delayed alike ({sym:.1e})")
    C.ok(np.allclose(R, -L), "left and right alike")

for sr in (44100.0, 96000.0):
    fx, vm = fresh(3, sr=sr)
    C.eq(int(vm["pdc_delay"]), 77, f"at {int(sr)} Hz, 77 samples at 8x too")

# --------------------------------------------------------------------------
# Clean: what comes in comes out, at every oversampling

for os_ in range(4):
    fx, vm = fresh(os_)
    worst = 0
    for f in (1000, 6000, 12000, 18000):
        n = 2400
        x = sine(f, n + 200)
        L, _ = run(fx, x)
        a = amp(L[200 + LAT[os_]:200 + LAT[os_] + 1920], f)
        worst = max(worst, abs(db(a / 0.5)))
    C.ok(worst < 0.01, f"Clean, oversampling {os_}: 1 to 18 kHz within 0.01 dB ({worst:.4f})")
fx, vm = fresh(2, sr=44100.0)
x = sine(20000, 3000, sr=44100.0)
L, _ = run(fx, x)
C.ok(abs(db(amp(L[300:2500], 20000, 44100.0) / 0.5)) < 0.01, "20 kHz at 44.1 kHz comes through whole")

fx, vm = fresh(2, s3=50)
x = sine(15000, 3000)
L, _ = run(fx, x)
C.ok(abs(db(amp(L[400:2800], 15000) / 0.5)) < 0.02, "Mix 50% of Clean at 15 kHz is whole: the plain sound lines up with the shaped")

fx, vm = fresh(2, lib=2, s1=12, s4=-12, s6=1)
rng = np.random.default_rng(1)
x = rng.uniform(-0.5, 0.5, 2000)
L, R = run(fx, x)
C.ok(np.array_equal(L[75:], x[:-75]), "Bypass: the plain sound, bit for bit, 75 samples later - Hard Clip, Drive and Output set aside")
fx, vm = fresh(2, s3=0)
L, R = run(fx, x)
C.ok(np.array_equal(L[75:], x[:-75]), "Mix 0%: the same")
fx, vm = fresh(0, s3=25)
set_curve(fx, lambda v: -v)
fx.block(64)
fx.block(1000)
L, R = run(fx, sine(1000, 4800))
C.ok(abs(db(amp(L, 1000) / 0.25)) < 0.01 and abs(db(amp(R, 1000) / 0.25)) < 0.01,
     "Mix 25% of Upside Down: three quarters plain less a quarter bent, half the level, left and right")
fx, vm = fresh(0, s3=0)
L, R = run(fx, x)
C.ok(np.array_equal(L, x), "with no oversampling, with no delay")

# --------------------------------------------------------------------------
# Drive, Bias, Output and the offset

fx, vm = fresh(2, s1=6.0206)
L, _ = run(fx, sine(1000, 2400, a=0.25))
C.near(amp(L[400:2320], 1000), 0.5, 0.001, "Drive +6 dB through Clean: twice as loud")
fx, vm = fresh(2, s4=-6.0206)
L, _ = run(fx, sine(1000, 2400))
C.near(amp(L[400:2320], 1000), 0.25, 0.001, "Output −6 dB: half")
fx, vm = fresh(2, lib=2, s1=-12)
L, _ = run(fx, sine(1000, 2400))
spec = [amp(L[400:2320], 1000 * k) for k in (1, 2, 3)]
C.ok(spec[2] < 1e-4, "Hard Clip with Drive −12 dB never clips")
fx, vm = fresh(2, lib=2, s1=6)
L, _ = run(fx, sine(1000, 2400))
C.ok(amp(L[400:2320], 3000) > 0.1, "with +6 dB it clips: a strong third harmonic")

fx, vm = fresh(2, lib=1, s2=30)
L, _ = run(fx, sine(500, 20000))
y = L[12000:19680]
C.ok(amp(y, 1000) > 0.02, f"Bias on Soft Clip: an even harmonic ({amp(y, 1000):.3f})")
C.ok(abs(np.mean(y)) < 0.002, f"and the offset it leaves is taken away ({np.mean(y):.5f})")
fx, vm = fresh(0, lib=8, s1=6.0206, s2=25)
L, _ = run(fx, sine(1000, 9600, a=0.2))
want = np.maximum(0, 2 * sine(1000, 9600, a=0.2) + 0.25)
C.near(db(amp(L[4800:], 1000) / amp(want[4800:], 1000)), 0, 0.05,
       f"Drive then Bias: Half Wave of 0.4 sin + 0.25, partly cut off ({amp(L[4800:], 1000):.4f}, not the whole 0.4)")
fx, vm = fresh(2, lib=7)
L, _ = run(fx, sine(500, 20000))
C.ok(abs(np.mean(L[12000:19680])) < 0.002, "Octave Up: its offset too")
C.ok(amp(L[12000:19680], 1000) > 0.1 and amp(L[12000:19680], 500) < 0.001, "and the note comes out an octave up")
call(fx, "lib_load", 2)
fx.block(64)
L, _ = run(fx, np.zeros(48000))
C.ok(abs(L[-1]) < 1e-6, "Silence after it dies away to silence")

# --------------------------------------------------------------------------
# Aliasing: harmonics above the top of hearing must not fold back down

N = 4096
K = 597                       # a tone at 7 kHz, a whole number of cycles in N


def worst_alias(fx):
    f = K * SR / N
    x = sine(f, N + 400)
    L, _ = run(fx, x)
    X = np.abs(np.fft.rfft(L[400:400 + N])) / (N / 2)
    harm = {h * K for h in range(1, 50) if h * K < N // 2}
    lim = int(20000 / SR * N)
    al = max(X[b] for b in range(1, lim) if all(abs(b - h) > 1 for h in harm))
    return db(al / X[K])


hard = {}
for os_ in range(4):
    fx, vm = fresh(os_, lib=2, s1=6)
    hard[os_] = worst_alias(fx)
C.ok(hard[0] > -35, f"Hard Clip at 7 kHz, no oversampling: out-of-tune tones {hard[0]:.0f} dB")
C.ok(hard[1] < -38 and hard[1] < hard[0] - 10, f"2x: {hard[1]:.0f} dB")
C.ok(hard[2] < -48 and hard[2] < hard[1] - 5, f"4x: {hard[2]:.0f} dB")
C.ok(hard[3] < -60 and hard[3] < hard[2] - 5, f"8x: {hard[3]:.0f} dB")
fx, vm = fresh(2, lib=1, s1=6)
soft = worst_alias(fx)
C.ok(soft < -70, f"Soft Clip at 4x: {soft:.0f} dB")
fx, vm = fresh(0, lib=6, s1=6)
fold0 = worst_alias(fx)
fx, vm = fresh(2, lib=6, s1=6)
fold2 = worst_alias(fx)
C.ok(fold0 > -20 and fold2 < -70, f"Wavefolder: {fold0:.0f} dB off, {fold2:.0f} dB at 4x")

# --------------------------------------------------------------------------
# What the window says a sine becomes is what plays

for lib, drive, bias in ((1, 6, 0), (4, 3, 0), (1, 0, 25), (11, 0, 0)):
    fx, vm = fresh(3, lib=lib, s1=drive, s2=bias)
    call(fx, "sine_update")
    shown = [vm.mem[int(vm["HARM"]) + k] for k in range(1, 6)]
    k0 = 32
    f0 = k0 * SR / N
    L, _ = run(fx, np.sin(2 * np.pi * f0 * np.arange(N + 3000) / SR))
    X = np.abs(np.fft.rfft(L[3000:3000 + N])) / (N / 2)
    heard = [X[k0 * k] for k in range(1, 6)]
    bad = [(k + 1, round(db(s), 1), round(db(h), 1)) for k, (s, h) in enumerate(zip(shown, heard))
           if s > 0.003 and abs(db(s) - db(h)) > 0.2]
    C.ok(not bad, f"Library {lib}, Drive {drive}, Bias {bias}: the harmonics shown are the harmonics heard, within 0.2 dB {bad}")

# --------------------------------------------------------------------------
# Glides: nothing jumps


def jerk(y):
    """The largest change of slope: a click, even at a zero crossing."""
    return float(np.max(np.abs(np.diff(y, 2))))


fx, vm = fresh(2)
x = sine(200, 14000, a=0.1)
L1, _ = run(fx, x[:2000])
steady = jerk(L1[200:])
vm["slider1"] = 12
L2, _ = run(fx, x[2000:])
C.ok(jerk(L2) < 4 * 1.1 * steady, f"Drive jumping 12 dB glides: no click ({jerk(L2) / steady:.2f} of the steady slope change)")
C.near(amp(L2[-1920:], 200), 0.4, 0.002, "and gets there")
C.ok(abs(vm["g_drive"] - 10 ** 0.6) < 1e-6, "exactly")

fx, vm = fresh(2)
x = sine(200, 4000)
L1, _ = run(fx, x[:2000])
vm["slider3"] = 0
vm["slider4"] = 6
L2, _ = run(fx, x[2000:])
C.ok(jerk(L2) < 2.5 * jerk(L1[200:]), "Mix and Output glide too")

# --------------------------------------------------------------------------
# A new curve crossfades in

fx, vm = fresh(2, s1=6)
x = sine(200, 4000)
L1, _ = run(fx, x[:2000])
steady = jerk(L1[200:])
call(fx, "lib_load", 15)
C.eq(vm["play_req"], 1.0, "A changed curve asks for the sound to follow")
L2, _ = run(fx, x[2000:2064])
C.eq((vm["xf_on"], vm["play_req"]), (1.0, 0.0), "the next block starts a crossfade to it")
L3, _ = run(fx, x[2064:])
C.eq(vm["xf_on"], 0.0, "which ends")
both = np.concatenate([L2, L3])
fx2, vm2 = fresh(2, lib=15, s1=6)
L4, _ = run(fx2, np.concatenate([x, x[2000:]]))
sq = jerk(L4[2400:])
C.ok(jerk(both[:600]) < 1.2 * max(steady, sq), f"Clean to Square while a note plays: no click ({jerk(both[:600]) / sq:.2f} of Square's own)")
C.ok(float(np.max(np.abs(np.diff(both[:600])))) < 1.2 * float(np.max(np.abs(np.diff(L4[2400:])))), "no step steeper than Square's own")
C.ok(np.max(np.abs(L4[-1000:] - L3[-1000:])) < 0.005, "after it, the new curve")
fx, vm = fresh(2)
set_curve(fx, lambda v: -v)
fx.block(64)
n = int(vm["xf_len"])
C.eq(n, 480, "A crossfade takes 10 ms (480 samples at 48 kHz)")
call(fx, "lib_load", 0)
fx.block(64)
C.eq(vm["xf_on"], 1.0, "a curve changing during a crossfade waits")
C.eq(vm["play_req"], 1.0, "and is still asked for")
fx.block(n)
fx.block(64)
C.eq((vm["xf_on"], vm["play_req"]), (1.0, 0.0), "then it is played")

# --------------------------------------------------------------------------
# Changing the oversampling: a short dip, no click, the new latency

fx, vm = fresh(1)
x = sine(300, 6000)
L1, _ = run(fx, x[:2000])
vm["slider5"] = 3
L2, _ = run(fx, x[2000:])
C.eq(int(vm["os_k"]), 3, "Oversampling 2x to 8x while a note plays: it changes")
fx.block(64)
C.eq(int(vm["pdc_delay"]), 77, "and REAPER is told the new latency")
env = np.abs(L2[:1200]) / 0.5
C.ok(np.max(env[230:400]) < 0.1, "the sound dips: 5 ms down, a wait while the new filters fill")
C.ok(np.max(np.abs(L2[700:800])) > 0.45, "and 5 ms back up")
C.ok(jerk(L2) < 1.5 * jerk(L1[200:]), f"without a click ({jerk(L2) / jerk(L1[200:]):.2f})")
C.ok(abs(amp(L2[-1920:], 300) - 0.5) < 0.001, "and comes back whole")

# --------------------------------------------------------------------------
# Left and right apart

fx, vm = fresh(2, lib=1, s1=6)
L, R = run(fx, sine(1000, 2000), np.zeros(2000))
C.ok(np.max(np.abs(R)) < 1e-12 and np.max(np.abs(L)) > 0.5, "Sound only on the left: nothing on the right")
fx, vm = fresh(2, lib=1, s1=6)
L, R = run(fx, sine(1000, 2000), sine(1000, 2000, a=-0.5))
C.ok(np.max(np.abs(L[400:] + R[400:])) < 1e-9, "the same curve on each, each on its own")

# --------------------------------------------------------------------------
# The sample rate changing; what a project keeps

fx, vm = fresh(2, lib=6)
c = curve(fx)
vm["srate"] = 96000.0
fx.run("init")
C.eq(curve(fx), c, "The sample rate changing keeps the curve")
C.eq(int(vm["pdc_delay"]), 75, "and the latency in samples")
C.near(vm["xf_len"], 960, 0, "the crossfade still 10 ms")
L, _ = run(fx, sine(1000, 1500, sr=96000.0))
C.ok(np.max(np.abs(L)) > 0.3, "and it plays")
C.eq(curve(fx)[0:4], [vm.mem[int(vm["play_a"]) + i] for i in range(4)], "the new rate plays the kept curve")

# and with no @init, which REAPER doesn't promise: as if made at that rate
fx, vm = fresh(2, lib=6, s7=1)
c = curve(fx)
run(fx, sine(1000, 500))
vm["srate"] = 96000.0
fx.run("block")
fy, vy = fresh(2, sr=96000.0, lib=6, s7=1)
for name in ("k_glide", "dc_r", "dc_rt", "xf_len", "sw_len", "pdc_delay"):
    C.near(vm[name], vy[name], 1e-12, f"A new rate with no @init: {name} is the new rate's")
C.eq(curve(fx), c, "the curve is kept")
x = sine(1000, 1500, sr=96000.0)
C.ok(np.max(np.abs(run(fx, x)[0] - run(fy, x)[0])) < 1e-9, "and it sounds as one started at that rate")

fx, vm = fresh(2)
set_curve(fx, lambda v: math.tanh(3 * v))
vm["mirror"], vm["show_lvl"], vm["show_harm"], vm["ui_text"], vm["tool"] = 0, 0, 0, 1.5, 5
um = int(vm["USER"])
vm.mem[int(vm["USERUSED"]) + 2] = 1
for i in range(1024):
    vm.mem[um + 2 * 1024 + i] = 0.25
data = fx.save()
c = curve(fx)
fx2 = C.load(srate=48000.0)
fx2.load(data)
v2 = fx2.vm
C.ok(np.allclose(curve(fx2), c, atol=1e-6), "A project keeps the curve")
C.eq((v2["mirror"], v2["show_lvl"], v2["show_harm"], v2["ui_text"], v2["tool"]), (0.0, 0.0, 0.0, 1.5, 5.0), "and the window's choices")
C.eq(v2.mem[int(v2["USER"]) + 2048 + 7], 0.25, "and the user's kept curves")
C.eq(v2["play_req"], 1.0, "and plays what it kept")
data[1 + 10] = float("nan")
data[1 + 1024 + 1] = float("nan")
fx3 = C.load(srate=48000.0)
fx3.load(data)
v3 = fx3.vm
C.near(curve(fx3)[10], C.lvl(10), 1e-12, "A damaged point opens as the clean line's")
C.eq(v3["tool"], 2.0, "a damaged tool as the Pencil")

# --------------------------------------------------------------------------
# Soft Clip: what comes out kept under full level

fx, vm = fresh(2)
C.eq((vm["slider7"], vm["sc_state"]), (0.0, 0.0), "Soft Clip starts off, and its second way down does no work")
OVER = 10 ** (0.01 / 20)
for os_ in range(4):
    for f, most in ((1000, OVER), (7000, OVER if os_ == 0 else 10 ** (0.6 / 20))):
        fx, vm = fresh(os_, s4=12, s7=1)
        L, R = run(fx, sine(f, 4800))
        pk = float(np.max(np.abs(L[400:])))
        C.ok(0.99 < pk < most and np.array_equal(L, R),
             f"Oversampling {os_}, {f} Hz 6 dB over full level, Output +12 dB: peaks at {pk:.5f} ({db(pk):+.2f} dB)")
fx, vm = fresh(0, s4=6.0206)
L0, _ = run(fx, sine(1000, 4800, a=0.345))
fx, vm = fresh(0, s4=6.0206, s7=1)
L, _ = run(fx, sine(1000, 4800, a=0.345))
C.ok(np.array_equal(L, L0) and float(np.max(np.abs(L))) > 0.69, f"Just under −3 dB ({float(np.max(np.abs(L))):.3f}) untouched, bit for bit")
x = [0.5, -0.5, 0.25, 0.0]
fx, vm = fresh(0, s4=6.0206, s7=1)
L, _ = run(fx, x)
C.ok(all(abs(a - b) < 2e-3 for a, b in zip(L, (0.7 + 0.3 * math.tanh(1), -0.7 - 0.3 * math.tanh(1), 0.5, 0.0))),
     f"Full level becomes 0.93 (0.7 + 0.3 tanh 1), half stays half {list(np.round(L, 4))}")
for os_ in (0, 2):
    fx, vm = fresh(os_, lib=2, s1=6.0206, s2=10, s3=50)
    L0, _ = run(fx, sine(1000, 4800, a=0.1))
    fx, vm = fresh(os_, lib=2, s1=6.0206, s2=10, s3=50, s7=1)
    L1, _ = run(fx, sine(1000, 4800, a=0.1))
    d = float(np.max(np.abs(L0[400:] - L1[400:])))
    C.ok(d < 2e-4 and np.max(np.abs(L0[400:])) > 0.2,
         f"Oversampling {os_}, under −3 dB with Drive, Bias and Mix 50%: the same as without Soft Clip, within {db(d):.0f} dB")
fx, vm = fresh(2, s7=1)
C.eq(int(vm["pdc_delay"]), 75, "The same delay with Soft Clip on")
x = np.zeros(400)
x[10] = 0.5
L, _ = run(fx, x)
C.eq(int(np.argmax(np.abs(L))), 85, "a click comes out exactly 75 samples later")
sca = {}
for os_ in (0, 2, 3):
    fx, vm = fresh(os_, s4=12, s7=1)
    sca[os_] = worst_alias(fx)
C.ok(sca[0] > -35 and sca[2] < -60 and sca[3] < -75,
     f"Rounding off at the top rate: a 7 kHz tone 6 dB over, out-of-tune tones {sca[0]:.0f} dB without oversampling, {sca[2]:.0f} at 4x, {sca[3]:.0f} at 8x")

for os_ in (0, 2):
    fx, vm = fresh(os_, s4=12)
    x = sine(200, 12000, a=0.25)
    L1, _ = run(fx, x[:2000])
    vm["slider7"] = 1
    fx.run("slider")
    L2, _ = run(fx, x[2000:8000])
    steady = jerk(L2[-2000:])
    C.ok(jerk(L2) < 1.5 * steady, f"Oversampling {os_}: Soft Clip turned on while playing fades in, no click ({jerk(L2) / steady:.2f} of the clipped sound's own)")
    C.ok(float(np.max(np.abs(L2[-3000:]))) < OVER and np.max(np.abs(L1[200:])) > 0.99, "and is fully on within 60 ms")
    vm["slider7"] = 0
    fx.run("slider")
    L3, _ = run(fx, x[8000:])
    C.ok(jerk(L3) < 1.5 * steady, "turned off: fades out, no click")
    C.eq(vm["sc_state"], 0.0, "then stops")
fx, vm = fresh(2, s4=12)
x = sine(200, 10000, a=0.25)
L0, _ = run(fx, x)
fx, vm = fresh(2, s4=12, s7=1)
run(fx, x[:1000])
vm["slider7"] = 0
fx.run("slider")
L1, _ = run(fx, x[1000:])
C.ok(np.array_equal(L1[-2000:], L0[-2000:]), "Once off, the sound is bit for bit as if it had never been on")

fx, vm = fresh(2, lib=2, s1=12, s4=12, s7=1)
run(fx, sine(300, 2000))
vm["slider6"] = 1
fx.run("slider")
run(fx, sine(300, 8000))
x = rng.uniform(-0.9, 0.9, 2000)
L, _ = run(fx, x)
C.ok(np.array_equal(L[75:], x[:-75]), "Bypass with Soft Clip on: the plain sound, bit for bit")

fx, vm = fresh(2, s4=12, s7=1)
L, R = run(fx, sine(1000, 4800), sine(1000, 4800, a=0.1))
fx, vm = fresh(2, s4=12)
_, R0 = run(fx, sine(1000, 4800), sine(1000, 4800, a=0.1))
C.ok(float(np.max(np.abs(L))) < OVER and float(np.max(np.abs(R - R0))) < 2e-4, "Left rounded off, right (under −3 dB) untouched: each on its own")

fx, vm = fresh(2, s4=12, s7=1)
x = sine(200, 12000, a=0.25)
L1, _ = run(fx, x[:2000])
vm["slider5"] = 3
L2, _ = run(fx, x[2000:])
C.ok(float(np.max(np.abs(L2))) < OVER and abs(float(np.max(np.abs(L2[-2000:]))) - (0.7 + 0.3 * math.tanh(1))) < 0.005,
     "Changing the oversampling with Soft Clip on: still never over full level, and on again after (full level in, 0.93 out)")

# --------------------------------------------------------------------------
# The levels that come in

fx, vm = fresh(2, s1=6.0206)
run(fx, sine(100, 4800, a=0.25))
lv = [vm.mem[int(vm["LVL"]) + b] for b in range(256)]
used = [b for b in range(256) if lv[b] > 0]
C.ok(min(used) in (63, 64) and max(used) in (191, 192), f"A sine at a quarter, driven 6 dB: levels from −½ to +½ ({min(used)}..{max(used)})")
C.eq(sum(lv), 9560.0, "every sample counted, left and right, but the 20 exactly silent ones")
call(fx, "lvl_update")
call(fx, "memset", "LVL", 0, 256)
run(fx, np.zeros(1000))
C.eq(sum(vm.mem[int(vm["LVL"]) + b] for b in range(256)), 0.0, "Silence is not counted")

C.done()
