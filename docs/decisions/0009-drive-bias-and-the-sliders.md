# 0009. Drive, Bias, Mix, Output, Oversampling and Bypass are REAPER's sliders

Taken 2026-12-02. Stands.

## Decision

Six REAPER sliders, shown in the window too, so each can be automated,
modulated and saved by REAPER:

| | | |
| --- | --- | --- |
| Drive | −12 to +36 dB | turns the level up into the curve: further along it, more distortion |
| Bias | −50 to +50% | moves the level in up or down: the top and bottom of the wave meet different parts of the curve, so even a symmetrical curve gives even harmonics |
| Mix | 0-100% | bent against plain, in time (0004) |
| Output | ±24 dB | the level of what comes out |
| Oversampling | Off, 2×, 4×, 8× | 0004 |
| Bypass | Off, On | the plain sound with the same delay, so switching never jumps; Space |

A slider moved in the window calls `slider_automate`, so REAPER records it
while automation is being written.

**Nothing clicks.** Drive, Bias, Mix and Output glide to a new value
through two 5 ms smoothers in a row: one alone starts with a corner,
measured seven times a steady sine's change, which is a click on a loud
low note. A new curve crossfades in over 10 ms. The oversampling changes
with a dip of about 13 ms (0004).

The curve itself is not automatable: it is 1024 numbers. Drive and Bias
are the two that move a sound along it.

## Alternatives

- **Automatic gain** (Output following Drive so the loudness stays put):
  wanted by some; but how loud a curve sounds depends on the music, and a
  guess that is wrong is worse than none. Left open.
