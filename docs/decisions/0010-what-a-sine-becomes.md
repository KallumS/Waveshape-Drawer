# 0010. The harmonics panel: what a sine at full level becomes

Taken 2026-12-02. Stands.

## Context

A transfer curve says what happens to a level, not what it sounds like.
What it sounds like is which harmonics it adds, and how loud.

## Decision

Under the canvas, a sine at full level is put through Drive, Bias and the
curve (offset taken away, as the sound's, 0005), and the panel shows:

- one cycle of what comes out, over the faint sine that went in;
- its first 16 harmonics as bars, 0 dB to −90, the note itself first;
- a sentence: how much distortion (all harmonics against the note, in
  percent), and of which kind - odd harmonics only (as a symmetrical curve
  gives), mostly odd, even only (octaves), mostly even, or odd and even.

It is worked out whenever the curve, Drive or Bias changes, from the
window, by REAPER's `fft` (1024 points). Measured against the real sound,
at every harmonic within 0.2 dB. View > Show Harmonics hides it; a short
window drops it so the canvas keeps its room.

## Alternatives

- **Harmonics of the music playing**: they would move with every note and
  say little about the curve. A full-level sine is the curve's own
  signature, steady while drawing.
