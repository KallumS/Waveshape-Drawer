# Waveshape Drawer

Draw a distortion, for REAPER. A distortion is a curve - what each level
that comes in comes out as - and a curve can be drawn: pencil it in, paint
it, smooth it, smudge it, fold it, mirror it, with tools like Photoshop's.
Whatever you draw is what you hear, as you draw it.

![Waveshape Drawer: tools on the left, the curve over the levels coming in, the harmonics under it, the library on the right](docs/images/waveshape-drawer-brush.png)

Across the canvas is the level coming in: the bottom of the wave at full
level on the left, silence in the middle, the top of the wave at full
level on the right. Up the canvas is the level going out. The thin
diagonal, corner to corner, is **Clean** - everything out as it went in.
Bend the curve flatter at the ends and loud parts are squashed (saturation,
clipping); make it fold back and they fold (a wavefolder); lift the left
half and the bottom of the wave turns up (an octave up). The status line
reads the curve under the pointer: "In +0.55 (−5.2 dB), out +0.20
(−14.0 dB)."

Behind the curve, the **levels** coming in, as a grey mountain: which part
of the curve the music is playing. Under it, the **harmonics**: what a
sine at full level comes out as - one cycle of it, its first 16 harmonics
as bars, and in words: "A sine at full level comes out with 37%
distortion: mostly odd harmonics."

## The tools

Photoshop's tools, with Photoshop's keys, for a curve:

| | Key | What it does to the curve |
| --- | --- | --- |
| **Move** | V | Drags the selection to other levels and up or down, leaving the clean line behind. With nothing selected, moves the whole curve. |
| **Select** | M | Drag across to choose a range of levels. Drag the selection's right edge to **spread it wider or squeeze it**; its top edge to make it **louder or quieter**. |
| **Pencil** | N | Draws exactly where you drag. |
| **Brush** | B | Paints toward the pointer with a soft edge. |
| **Line** | U | A straight line from where you start to where you let go. |
| **Eraser** | E | Paints back toward the clean line. |
| **Smooth** | R | Rounds off the curve under the brush: softer corners, fewer high harmonics. |
| **Smudge** | Shift+R | Pushes the curve along with the pointer. |
| **Louder** | O | Away from silence, under the brush (Photoshop's Dodge). |
| **Quieter** | Shift+O | Toward silence (Burn). |

**Mirror** (over the canvas, on at first): what you draw on one half is
copied to the other, upside down, so the top and bottom of the wave are
bent alike - odd harmonics only, the sound of tape and most saturation.
Turn it off to draw each half its own way, for the even harmonics of a
tube or a diode.

`[` and `]` change the brush's size, the number keys its strength (1 for
10%, 0 for 100%). **Space** switches between the bent and the plain sound.

## The menus

- **File** - Reset to Clean, Keep Curve in Library.
- **Edit** - Undo and Redo (every stroke is one step, named: "Undo
  Brush"), Copy, Paste (into the selection, stretched to fit), Straighten
  (Delete), Select All, Deselect, Mirror Strokes.
- **Transform** - Upside Down, Back to Front, Harder (twice the drive),
  Softer (half), Louder and Quieter (3 dB), Normalize (the loudest point
  to full level), Through the Middle (silence in gives silence out).
- **Shape** - Smooth, Roughen, Steps (bit crush), Ripple, Rectify (octave
  up), Half Rectify, Symmetrical (odd harmonics), Symmetrical (even
  harmonics).
- **View** - Show Levels, Show Harmonics, and Text Size, 100% to 200%
  (Cmd+= and Cmd+-, Ctrl on Windows).
- **View → Theme**: the window in any of Kalibre's twenty colour themes:
  Midnight Yellow (as it always was), Violet Lime, Crimson Night, Obsidian,
  Silver Lagoon, Cobalt Flare, Emerald Glow, Ember Gold, Frostbite, Copper
  Tide, Plum Gold, Pebble Lemon, Graphite Tangerine, Gunmetal Blue, Slate
  Mint, Ink Azure, Chalk Apricot, Concrete Green, Steel Turquoise and Linen
  Meadow. Silver Lagoon, Pebble Lemon, Chalk Apricot, Concrete Green and Linen
  Meadow are the light ones.
- What a click changes in the window passes from how it was to how it is,
  instead of jumping. **Fades** in the same menu turns them off.

Everything works on the selection, or on the whole curve when nothing is
selected.

## The sound

| | |
| --- | --- |
| **Drive** | Turns the level up into the curve, −12 to +36 dB: further along it, more distortion. |
| **Bias** | Moves the level up or down, ±50%, so the top and bottom of the wave meet different parts of the curve: even a symmetrical curve then adds even harmonics (octaves), as a tube. |
| **Mix** | The bent sound against the plain sound, in time. |
| **Output** | The level of what comes out, ±24 dB. |
| **Oversampling** | Off, 2×, 4× (at first) or 8×. Distortion makes harmonics above the top of hearing, which fold back down as harsh tones out of tune with the note; oversampling makes room for them and filters them away. Hard clipping a 7 kHz tone, the loudest out-of-tune tone: −27 dB with none, −42 at 2×, −52 at 4×, −65 at 8×. |
| **Soft Clip Output** | Rounds off loud peaks, last of all: below −3 dB untouched, louder ones bending smoothly toward full level (full level in comes out at 0.93). With Oversampling on, loud, very high notes can still come out a little over full level - a 7 kHz tone 6 dB over peaked at up to +0.6 dB - so leave some headroom. Off at first. It works at the oversampled rate too, so it adds no out-of-tune tones of its own: a 7 kHz tone 6 dB over, −66 dB at 4×. |
| **Bypass** | The plain sound, to compare (Space). |

All seven are REAPER's own sliders, so they can be automated; drag one in
the window while writing automation and REAPER records it. Double-click a
slider to put it back. Every change glides, a new curve crossfades in, and
changing the oversampling dips out and back for about 13 ms - nothing
clicks, even while drawing on a playing track.

Oversampling delays the sound by 1.4 ms at 2× and 1.6 ms at 4× or 8× (at
48 kHz). REAPER makes up for it, so everything stays in time on playback.
Off has no delay.

The bent sound always has its offset taken away (a 5 Hz filter, far below
any note), so a lopsided curve can't push the wave off centre.

## The library

Each curve is a formula: Clean, Soft Clip, Hard Clip, Tape, Tube, Fuzz,
Wavefolder, Octave Up, Half Wave, Bit Crush, Second Harmonic (a sine
comes out an octave up, pure), Third Harmonic (an octave and a fifth up),
Crossover (a worn amplifier's dead spot), Expander, Diode and Square.

**Mine** keeps up to eight of your own, with **Keep Current Curve**. They
are saved with the project, and in any preset you save (REAPER's + button
over the FX), which is how to take them to another project.

![Wavefolder, with part of it selected](docs/images/waveshape-drawer-select.png)

## Installing

Needs REAPER 7.

With ReaPack: **Extensions > ReaPack > Import repositories…**, paste

    https://raw.githubusercontent.com/KallumS/Waveshape-Drawer/main/index.xml

then **Extensions > ReaPack > Browse packages**, find **Waveshape
Drawer** and install it.

By hand: copy the four files in `effects/` into one folder in REAPER's
`Effects` folder (Options > Show REAPER resource path), then add **JS:
Waveshape Drawer** to a track's FX.

## How it is made

A JSFX (REAPER's own effect language, EEL2), in four files: the curve and
its edits (`ws_curve.jsfx-inc`), the sound (`ws_dsp.jsfx-inc`), the window
(`ws_ui.jsfx-inc`) and the effect that joins them. Each sample is driven,
oversampled through half-band filters, read off the curve, filtered back
down and mixed with the plain sound, delayed to match. The window follows
Apple's Human Interface Guidelines, in the house style of Good Idea and
Audio, Filter and EQ Drawer. `CLAUDE.md` explains the code;
`docs/decisions/` why it is the way it is.

The tests run the real effect outside REAPER, in the family's EEL2
interpreter: `tools/test.sh` (Python 3 with numpy and Pillow), 832
checks, each kind proved to catch a mistake made on purpose.

## Status

Version 1.4.1. It has passed every check outside REAPER, but has not yet
been run inside REAPER: if anything doesn't load or behave as described
here, that is the first thing to fix. Soft Clip Output came in 1.1. Kalibre's themes and what a click changes fading came in 1.2 (22 December 2026), and its twenty themes in 1.4 (28 December).
1.4.1 (31 December) says how far Soft Clip Output can go over full level, and keeps its timing when the sample rate changes.

## Licence

GPL 3.0, as Good Idea and Kalibre.
