# Waveshape Drawer

A JSFX for REAPER that distorts by drawing: the user draws the transfer
curve - what each level coming in comes out as, −1 to +1 across and up -
with a pencil and Photoshop's other tools (move, select, brush, line,
eraser, smooth, smudge, dodge and burn as Louder and Quieter), a Mirror
that keeps the curve symmetrical, its menus (Edit, Transform, and Shape
for Photoshop's Filter) and keys, starting from a calculated library of
curves, over the levels coming in and above the harmonics a full-level
sine comes out with; the track's audio is bent by exactly that curve,
oversampled. **The user is a musician, not a programmer - explain in
those terms.**

The sister of Audio Drawer, Filter Drawer and EQ Drawer
(KallumS/Audio-Drawer, KallumS/Filter-Drawer, KallumS/EQ-Drawer), built
the same way, in the house style of Good Idea (KallumS/Good-Idea): the
colours, Apple's HIG as they read it, decision records, session logs,
tests that are proved to bite, a ReaPack index pinned to commits. When in
doubt, do what Filter Drawer does; for the house style, what Good Idea
does.

## Shape of it

| | |
| --- | --- |
| `effects/Waveshape Drawer.jsfx` | The effect: sliders, `@init`, `@slider`, `@block`, `@sample`, `@gfx` (the window), `@serialize` (what a project keeps). Joins the three below. |
| `effects/ws_curve.jsfx-inc` | The curve: the memory map, points and levels, every edit (`op_*`), the mirror (`sym_range`), every brush (`brush_*`), the history, the library (`lib_*`), thumbnails, what a sine becomes (`sine_update`). **No `gfx_`, no `spl`.** |
| `effects/ws_dsp.jsfx-inc` | The sound: the oversampling filters (`os_*`), the curve as played (`shape`), glides, crossfade, the offset filter, Mix, the switch between oversamplings, the levels coming in. **No `gfx_`.** |
| `effects/ws_ui.jsfx-inc` | The window: colours, `px()`, widgets (`button`, `ui_slider`, `card`), menus, keys, the canvas and its tools, the harmonics panel, the panels, the message, the tooltip. |
| `tests/eel.py` | The family's EEL2 interpreter and JSFX loader (EQ Drawer's), unchanged (0002). |
| `tests/gfx_mock.py` | `@gfx` drawn into a Pillow image; mouse, keys and menus driven by the tests. Unchanged. |
| `tests/check.py` | `ok`, `eq`, `near`, `done`; `load`, `curve`, `set_curve`, `call` (any script function by name), `lvl(i)`. |
| `tools/test.sh` | The case check, then every suite (about three minutes). |
| `tools/case_check.py` | Fails on two names that differ only in case (EEL2 ignores case). |
| `tools/check_install.py` | After a release: fetches the README's ReaPack address and compares every file with the commit's. Needs the network, so not in `test.sh`. |
| `tools/bite.sh` | Breaks the code on purpose in a copy and runs a suite: proves a test bites. |
| `tools/shot.py` | Screenshots (the README's, at 200%). |
| `tools/backup.py` | The chat, from the session's transcript, as an `.odt` in `docs/`. |
| `docs/Waveshape Drawer backup 010127.odt` | The chat of 30 December 2026 to 1 January 2027: the outside review, its fixes, 1.4.1 and its copy in Kalibre. |
| `docs/decisions/` | Why things are the way they are. |
| `docs/sessions/` | What happened in a session. |
| `docs/HANDOVER.md` | The prompt to start a fresh session with. |

An import carries only `@init` (functions and constants): REAPER runs the
imports' `@init` before the main file's, and takes other sections from the
main file. The interpreter refuses anything else in an import.

## EEL2, as REAPER reads it

The family's list, all of which holds here. Read it before writing EEL2.

- **Precedence**, highest first: unary `- + !`, `^`, `% << >>`, `/`, `*`,
  `-`, `+`, `& | ~`, comparisons, `&& ||`, `?:`. So `a*b%c` is `a*(b%c)`
  and `-x^2` is `(-x)^2`. Parenthesise.
- `%` works on **absolute** integers: `-1 % 5` is 1. Keep what goes into
  `%` non-negative.
- `==` is within 0.00001; a value is true when `|x| >= 0.00001`.
- **A function must be defined before anything calls it**, with the right
  number of arguments. Imports come first: the curve's, then the sound's,
  then the window's. The interpreter holds both rules.
- **Names ignore case**: `CLIP` and `clip` are one variable.
  `tools/case_check.py` fails on any two names that differ only in case.
- **Never define a JSFX built-in**: `slider()` is REAPER's, so the window's
  is `ui_slider`.
- **A function's parameters and locals are its own storage**, kept between
  calls; no recursion. Globals are everything not in `local()`.
- No exponents in numbers (`1e-7` is not EEL2: write `0.0000001`); no
  chained assignment (`a = b = 0`). Indexing an expression,
  `(expr)[11]`, is unreliable: put it in a local first.
- **A nested `?:` inside an assignment inside a `?:` chain**: parenthesise
  the assignment, `c == 'R' ? ( tool = tool == A ? B : A; ) : ...`.
- Strings: literals, `#named` (global), and numbered 0..1023. The library's
  names are 300+, its hints 340+, history names 400..463, tool names 500+,
  tool hints 520+.
- `gfx_getchar`: Ctrl/Cmd+A..Z are 1..26, and Tab is 9, Return 13,
  Backspace 8 - so check `mouse_cap & 4` before reading 1..26 as a
  shortcut (Ctrl+I and Tab are both 9). `mouse_cap`: 1 left, 2 right, 4
  Cmd (Mac) or Ctrl, 8 Shift, 16 Option/Alt.
- `gfx_showmenu` numbers items from 1, **skipping separators and submenu
  titles**: `m_item` keeps `MENUACT` in step.
- `@serialize` reads and writes the same lines: `file_avail(0) >= 0` while
  reading. Values go through **32-bit floats**. Everything read goes
  through `sane()` in `ui_loaded`, so a damaged project cannot load NaN.
- `ext_noinit = 1`, or `@init` runs at every play. `@init` still runs when
  the sample rate changes: the curve is kept, the filters and glides set
  again (`dsp_setup`).
- **`fft`** (REAPER's): output in REAPER's own order; `fft_permute` after
  it to read bins by frequency (`sine_update`). A buffer an `fft` runs on
  must not cross a 65536 boundary (`SFT` sits at 32768).
- A slider set from the window (`set_slider(n, v)`, sliders 1-7): assigns
  `sliderN`, calls `slider_automate(2 ^ (n - 1))` and sets `sine_req` -
  `@slider` does not run by itself.

## The memory map

| | | |
| --- | --- | --- |
| `CURVE` | 0 | the curve, `NPTS` = 1024 points, levels out −1..+1 |
| `CLIP`, `SCR` | 1024, 2048 | the clipboard; a drag's start (`snap_begin`) and edits' working copy |
| `LVL`, `LVLD` | 3072, 3328 | the levels coming in: counts from `@sample`, `LVLN` = 256 bins; what the window draws |
| `HARM`, `WAVE` | 3584, 3712 | what a sine becomes: harmonics 1..16 (`HARMN`), one cycle (`WAVEN` = 256) |
| `THUMBS`, `USERUSED`, `USER` | 5120, 7168, 8192 | thumbnails (64 a curve), the user's eight curves |
| `PLAYA`, `PLAYB` | 16384, 17920 | the curve as the sound plays it, and the one crossfading in (`NPTS` + 1 each) |
| `OSMEM` | 20480 | the oversampling: stage tables `OSS`, the samples at each rate `OSB`, the top-rate pad `PADL`/`PADR` and `PADUL`/`PADUR`, the plain sound's delay `DRYL`/`DRYR`, coefficients and delay lines; from +4096 Soft Clip Output's second way down (`SCW` write positions, `SCB` samples, delay lines in stage tables' `[12..15]`) |
| `SFT` | 32768 | `sine_update`'s fft, `SINEN` = 1024 |
| `HIST` | 65536 | the history ring, 64 curves |
| `UIMEM` | 131072 | the window's: `CTL`, `CTLP`, `MENUACT` |

`options:maxmem=262144`.

## The curve

- Point `i` is level `pt_lvl(i)` = `i/HALFN − 1`, `HALFN` = 511.5;
  `lvl_pt(x)` back. Points `i` and `1023 − i` are the same level either
  side of silence. Levels out are held to −1..+1 (`clamp_y`). Between
  points the sound reads a straight line; beyond the ends it holds.
- **Every edit calls `curve_touch()`**: it sets `play_req` (the sound
  crossfades to it), `sine_req` (the harmonics) and `thumbs_cur`. A
  finished edit in the window calls `done(name)`: one history step.
- The window's edits work on `rng()`: the selection, or everything.
- **The mirror** (`mirror`, on at first): every stroke path in
  `canvas_input` calls `mirror_after(a, b, p)`, which, when on, calls
  `sym_range(a, b, right)` with the half the pointer is on. `sym_range`
  copies upside down: first the far half's touched points whose partner
  was not touched, then the pointer's half - so a stroke across the middle
  comes out symmetrical with the pointer's side winning. Menu edits never
  mirror.
- **Drags redo from their start**: Move and the handles keep the curve in
  `SCR` (`snap_begin`) and every frame put it back and apply the whole
  drag again, so Esc can undo it. Brushes apply dab by dab.
- **History** (`hist_*`): each step keeps the whole curve, 64 in a ring;
  `undo_name()` and `redo_name()` for the menu.
- **The library** is formulas (`lib_y(id, x)`), 16 curves (`LIBN`); the
  user's eight are entries `LIBN + k` for thumbnails.
- **What a sine becomes** (`sine_update`, from the window when
  `sine_req`): a full-level sine through Drive, Bias and the curve (read
  as the sound reads it), its mean taken away, every fourth sample into
  `WAVE`, `fft`, `HARM[k]` = 2|X_k|/`SINEN`. `harm_words` turns it into a
  sentence.

## The sound

Per sample (`dsp_sample`):

1. Drive, Bias, Mix and Output **glide**: two one-pole smoothers in a row
   (`h_*` then `g_*`, 5 ms each, `k_glide`); within 0.0000001 a value
   snaps. One alone starts with a corner (a click on a low note).
2. In: `spl · g_drive + g_bias`. Its level is counted into `LVL` (not
   silence: `|spl| > 0.00001`).
3. The plain sound into a 128-sample ring, read `dry_d` back.
4. `os_process`: up through `os_k` half-band stages (`os_up`), the curve
   at the top rate (`shape`, linear between points, clamped, blended
   `play_a`→`play_b` while `xf_on`), `os_pad` samples of delay there,
   down (`os_down`) to `y_l`, `y_r`.
5. The offset taken away: a one-pole high-pass at 5 Hz (`dc_r`).
6. Out: `(dl + (wet − dl) · g_mix) · g_out`, faded toward the soft-clipped
   sound by `g_sc` while Soft Clip Output runs, then `· sw_g`. Bypass sets
   the targets to Mix 0, Output 1 and Soft Clip off.

- **The filters** (`os_design(s, taps, β)`): Kaiser half-band, β 10;
  139, 27 and 19 taps for stages 1-3; polyphase - one branch the `m` + 1
  distinct taps (`m` = (taps − 3)/4), the other the middle tap alone; the
  branch normalised to sum to exactly 1, so a steady level stays
  steady. Stage table at `OSS + 16s`: `[0]` coefficients, `[1]` m, `[2]` ring length, `[3]`/`[4]` up rings, `[5]`
  up write, `[6..9]` down rings, `[10]` down write, `[11]` taps. Rings
  are written twice so a read never wraps.
- **The delay** (`os_lat_exact`, `os_latency`): each stage adds
  (taps − 2)/2^(s+1) samples at the track's rate - the down stage keeps the
  later sample of each pair, so it is half a top-rate sample short of the
  middle tap. Rounded up (`os_latency`: 0, 69, 75, 77 for Off to 8×); the
  remainder made up at the top rate (`os_pad`, 1 sample). `dry_d` delays
  the plain sound alike; `pdc_delay` is set every `@block`, so REAPER
  sees a new delay on the next block.
- **A new curve** (`dsp_block`): when `play_req` and no crossfade is
  running, `play_copy(play_b)` and crossfade over 10 ms (`xf_len`); then
  the two swap.
- **A new oversampling** (`sw_state`): 1 - a raised-cosine fade out over
  5 ms (`sw_len`); then `os_clear(os_want())` empties the filters and sets
  the new delay; 3 - wait `2 · dry_d + 8` samples while the filters fill;
  2 - fade back in over 5 ms.
- **Soft Clip Output** (slider 7, `t_sc`; 0011): `soft_clip(x)` is x up
  to `SC_KNEE` (0.7), then `SC_KNEE + 0.3 · tanh((|x| − SC_KNEE)/0.3)`.
  Without oversampling it rounds off the output itself. With it, at the
  top rate in `os_process`: the plain sound recovered as
  (`PADUL` − `g_bias`) · `inv_drive`, the bent sound's offset taken away
  at the top rate (`tdy*`, `dc_rt`, always running so it is settled),
  mixed, times `g_out`, rounded off into `SCB`, and down a second set of
  delay lines (`os_dn` with `t + 12`, `SCW + s`) to `z_l`, `z_r`. The
  same delay. `sc_state`: 0 off (no work); 1 filling (`dry_d` + 8
  samples); 2 running, `g_sc` gliding to `t_sc` - and back to 0 when
  `t_sc` is 0 and `g_sc` has reached 0, its delay lines emptied.
- `dsp_setup` (`@init`): the glides straight to their targets (Soft Clip
  straight to running when on: every filter is empty anyway), the filters
  designed, everything empty.

## The window

Immediate mode: everything is drawn and its input read every frame in
`ui_frame`. The family's rules (0008):

- **Every size through `px()`** (text size × retina). Controls 28 tall,
  12 apart. `bw(label)` is a button's least width.
- **Every control through `button`, `ui_slider` or `card`**: they draw,
  take the mouse and the focus, show their tooltip, and list themselves in
  `CTL`. A control is drawn only where it `fits()` whole. Ids: tools 100+,
  brush sliders 200-201, Drive/Bias/Mix/Output 210-213, library cards
  400+, Mirror 601, Bypass 603, Levels 604, oversampling 605-608, Soft
  Clip Output 609 (in the Sound section, under Output: the bar over the
  canvas has no room left at 560×420).
- **Every colour is a `C_` name** from `docs/COLOUR.md`; the test fails on
  any other. Text 7:1 on its ground; `C_DIM` for secondary text,
  `C_WARN_TEXT` for warnings, `C_DISABLED` only for disabled labels.
  **No text on the canvas** (a tooltip may float over it).
- **Text in a fixed width through `wrap_text`.** **Messages through
  `say(text, warn)`**: what happened, then what to do.
- **Words**: Apple's (title case on buttons and menu items, sentence case
  and full stops in hints and messages, curly quotes, em dashes, "…" for
  more, − for minus). Shortcuts after a tab, through `key_label` (Cmd on a
  Mac, Ctrl elsewhere). Levels as `fmt_lvl`: "+0.50 (−6.0 dB)".
- **Every action goes through `do_action(A_...)`**.
- Layout: wide - tools, the level gutter and canvas, library side by side;
  narrower - the library goes; narrow (`stacked`) - canvas across the top,
  tools and library under it. The harmonics panel (`harm_on`) shows under
  the canvas when `show_harm`, not stacked, and the canvas keeps 200
  points. The canvas: `p2x`/`x2p` across (points), `d2y`/`y2d` up (level
  out).
- The levels (`lvl_update`, every other frame): each bin's share of the
  total, on a log scale, falling 0.02 an update.

## Tests

```
tools/test.sh
WAVESHAPE_DRAWER_SAY=1 python3 tests/test_dsp.py    # passing checks too
```

| | |
| --- | --- |
| `test_curve.py` | Points and levels; every edit and brush by what it promises; the mirror (a stroke either side, across the middle); Move and resize; copy and paste; the history (names, undo, redo, the 64-step ring); all 16 library curves by their shape; thumbnails; what a sine becomes (Clean, Soft Clip odd only, Second Harmonic the octave alone, Bias bringing even harmonics, the offset taken away, Drive). |
| `test_dsp.py` | The delay at every oversampling against `pdc_delay`, to the sample; Clean flat to 20 kHz at each; Mix and Bypass exact; Drive, Bias, Output; the offset filter; aliasing at each oversampling, measured (Hard Clip, Soft Clip, Wavefolder); the harmonics panel against the real sound within 0.2 dB; glides without a corner; the crossfade without a click; switching oversampling while it plays; left and right apart; Soft Clip Output (off at first and idle, peaks at every oversampling, under the knee bit for bit, Drive, Bias and Mix recovered at the top rate, the same delay, its aliasing, fading on and off without a click, bit for bit once off, Bypass, left and right, an oversampling change); other sample rates; what a project keeps, and a damaged one; the levels counted. |
| `test_runner.py` | `tools/test.sh` itself, with stand-in suites: one that fails, crashes or is missing makes it fail; `near()` refuses a NaN. |
| `test_ui.py` | Apple's HIG on every state (colours from the scheme, text 7:1 from the pixels under it, nothing off the window, controls 28 tall, none overlapping, labels fitting) at 100-200% and three window sizes; the levels' and harmonics' drawing and words; the status line; every tool on the canvas; the mirror; the handles; Move; Esc; every tool key; every shortcut; Tab, the ring, Return, arrows; text size keys; the sliders (REAPER's, double-click to reset); the oversampling buttons and the delay they say; Soft Clip Output's button (REAPER's slider 7, shown on, its tooltip); every menu item doing what it says, on the selection; the library and Mine; Mac and Windows wording; the writing rules. |

**Prove a test bites** (`tools/bite.sh "what" test_x.py "r(path, old,
new)"`): a sabotage must change behaviour; a MISSED is a gap or a dead
sabotage - find which. 1.0's batch, 70 sabotages, is in the session
log: eleven gaps found and closed, one run against the wrong suite,
three dead. 1.1's Soft Clip Output: 19, 18 caught, one dead (see
2026-12-03). `bite.sh` gives a suite 15 minutes: a sabotage that makes a test run forever reports
"BIT (timed out)", so keep the tests' loops bounded.

## Releasing

As the family: `index.xml` pins every file to a commit. A release is:
tests pass, sabotages bite, bump `version:` in `Waveshape Drawer.jsfx`, a
decision record where a choice was made, this file, the README, the day's
session log; commit the code; add a `<version>` pinned to that commit with
a changelog in the musician's words; commit; push. Never edit a published
`<version>`. ReaPack keys the package by its name: do not rename
`Waveshape Drawer.jsfx`.

## What has been learned

The family's lessons hold (a test helper can lie; look where the case
lives; the interpreter must be as strict as REAPER; a layout read before
Dismiss is stale; a flag set at load hides a missing one). New here:

- **Rounding off, then filtering, lets a high note's peaks rise.** The
  harmonics a clipper adds above hearing are what keep its peaks flat;
  filtered away, a 7 kHz tone's peaks come back 0.5 dB over. Only a
  true-peak limiter would hold them; a 1 kHz tone stays within 0.002 dB.
- **One name, one thing.** The library's Soft Clip curve made a switch
  called Soft Clip ambiguous (and a test clicking "Soft Clip" by its
  label could find either): the switch is Soft Clip Output.
- **A new curve moves the canvas.** The harmonics' sentence changes
  length with the curve, and the canvas with it, on the next frame: a
  test draws a frame after loading a curve before reading positions.
- **Decimating keeps the later sample.** A half-band stage's delay is not
  its middle tap but half a top-rate sample less; counting the middle tap
  left the bent sound half a sample off the plain one (−23 dB against it),
  which combs high notes when Mix is between. Measure the delay with a
  click.
- **A one-pole glide starts with a corner.** Its slope jumps at the first
  sample; on a loud low note that is a click seven times a steady sine's
  change. Two in a row start smoothly.
- **Emptied filters ring as they fill.** Switching oversampling needs the
  sound out until the new filters hold real samples, not just a fade.
- **An aliasing measure must look where aliases are.** Counting every bin
  that is not a harmonic hid the folded tones that land near one; count
  everything but the true harmonics.
- **A full-level test of Drive clips Clean.** Clean's ends are ±1; test a
  gain change with a quiet signal.

**Not yet run in REAPER.** 1.1 has passed every test here, but no one has
loaded it in REAPER yet. When the user does, what they report comes first:
REAPER's compiler, LICE's drawing, the audio thread, and the CPU 8× takes
are only checked there.

**Left open** (none asked for yet): a true-peak limiter (Soft Clip
Output lets a very high note peak 0.5 dB over, 0011); automatic gain
(Output following Drive); antiderivative anti-aliasing (ADAA) as a cheaper alternative to
oversampling; a separate curve for left and right, or mid and side; a
curve that changes with the frequency (bands); a tone control before or
after; morphing between two curves, or automating the curve; zooming the
canvas.

## Themes and fades

The window is drawn in one of twenty themes, chosen in View → Theme (0012),
and what a click changes fades. The `kt_…` functions hold both. Colours stay
written in the house scheme and are turned as they're set, so **every new
`gfx_set` or `gfx_r = …` goes through the function that ends with
`kt_turn()`**. `kt_begin()` starts a frame and `kt_end()` ends it; images 126
and 127 are theirs. New sliders go after Theme and Fades. `kt_host` set by the
host (Kalibre) means it does both itself. The code is the same in the whole
family: change it everywhere or nowhere.

## The sample rate

`srate` is watched in `@block` as well as in `@init`: with `ext_noinit`,
REAPER's documentation says not to rely on `@init` running when it changes.
`dsp_block` runs `dsp_setup` again when `srate` isn't `dsp_rate`.
