# 0011. Soft Clip on the output, at the oversampled rate

Taken 2026-12-03. Stands.

## Context

"Could you add a soft clipping option to Waveshape Drawer?" Asked which
kind - a clipper on the output, the curve's corners rounded, or an edit
that bends the curve - the user chose a clipper on the output: whatever is
drawn, and however loud Output is, peaks round off gently at full level
instead of going over.

## Decision

**Soft Clip Output** - named so, because the library already has a
Soft Clip curve - a REAPER slider (7, Off or On, **Off at first**, so 1.0's
sound and projects are unchanged) and a button under Output in the Sound
section. It acts last, after Mix and Output: below 0.7 (−3 dB) the sound
is untouched, bit for bit; above, it bends along a tanh - which leaves the
straight line without a corner - toward full level, never past it. Full
level in comes out at 0.93; 6 dB over, at 0.9999.

**At the oversampled rate.** Rounding off adds harmonics, and at the
track's rate they would fold back as out-of-tune tones, undoing what
oversampling is for. So Mix and Output are worked out a second time at the
top rate - the plain sound recovered from what went up as (u − Bias) ÷
Drive, the filters being linear and passing a steady level exactly; the
bent sound's offset taken away there too - rounded off, and brought down
through a second set of down filters. Measured, a 7 kHz tone 6 dB over:
out-of-tune tones −28 dB without oversampling, −66 at 4×, −82 at 8×.

- **No more delay**: the second way down is as long as the first.
- **No more work while off**: the second way down only runs while Soft
  Clip is on or fading.
- **No click**: turning it on lets the second way down fill (the delay
  and 8 samples), then fades it in over the glides' 20 ms; turning it off,
  or Bypass, fades it out, then stops it, and the sound is bit for bit as
  if it had never been on.

## Consequences

- **A very high note can peak a little over.** Filtering away the
  rounded-off harmonics above hearing changes the wave's shape: a 7 kHz
  tone driven 6 dB over peaks at +0.5 dB when oversampled (a 1 kHz one
  within 0.002 dB). Without oversampling peaks never pass full level, but
  the out-of-tune tones are back. A true-peak limiter would be the next
  step; not asked for.
- The harmonics panel still shows the curve alone (Drive, Bias and the
  curve), not Mix, Output or Soft Clip.

## Alternatives

- **At the track's rate**: simplest, but a hard-driven high note made
  out-of-tune tones 38 dB louder than at 4×.
- **A second set of filters up and down around the clipper**: cleaner in
  principle, but twice the delay, and the delay changing with the switch.
- **Antiderivative anti-aliasing**: no oversampling needed, but it is a
  half-sample average - the top octave dulled even when nothing clips.
