# 0004. Oversampling with half-band filters, 4× by default, the delay made up

Taken 2026-12-02. Stands.

## Context

Bending a wave adds harmonics. Those above half the sample rate fold back
down as tones that are not in tune with the note - the harsh, glassy edge
of cheap digital distortion. Running the bend at a higher rate gives them
room, then filters them away before coming back down.

## Decision

Off, 2×, 4× or 8×, a REAPER slider and buttons over the canvas; **4× at
first**. Each doubling is a half-band filter, a Kaiser window (β 10),
139 taps for the first stage, 27 and 19 for the next two (each later stage
has more room, so needs fewer), polyphase, the same filter up and down.

Measured, Hard Clip with a 7 kHz tone driven 6 dB, the loudest tone not in
tune with it: Off −27 dB, 2× −42, 4× −52, 8× −65. Soft Clip: −24, −55,
−77. Wavefolder, the harshest: −2, −63, −84. Clean comes through flat
within 0.01 dB to 18 kHz at every factor, whole at 20 kHz at 44.1 kHz.

The delay is 69, 75 or 77 samples (1.4, 1.6 or 1.6 ms at 48 kHz), the same
for left and right, told to REAPER, which makes up for it; the plain sound
(Mix, Bypass) is delayed alike, so the two always line up. Each stage's
delay is a whole number of samples at its own rate less a half, because
coming down keeps the later of each pair; the fractions are rounded up to
a whole sample at the track's rate and the remainder made up at the top
rate (`os_pad`), so the bent and plain sound line up to the sample (a
half-sample error measured −23 dB against the plain sound at first).

Changing the oversampling while the song plays dips the sound out over
5 ms, empties the filters, waits while they fill, and brings it back over
5 ms, each fade a raised cosine: a dip of about 13 ms, no click.

## Alternatives

- **8× by default**: 13 dB less of the out-of-tune tones on a hard clip,
  for twice 4×'s work. 4× already puts Soft Clip's 77 dB down; 8× is a
  click away.
- **Antiderivative anti-aliasing** (ADAA): cheap and no delay, but it needs
  the curve's integral and works best on smooth curves; a drawn curve with
  steps and corners is the worst case. Left open.
- **Minimum-phase filters**: less delay, but every harmonic shifted
  differently in time. 1.6 ms is already short.
