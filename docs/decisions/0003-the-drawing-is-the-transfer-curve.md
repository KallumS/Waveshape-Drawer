# 0003. The drawing is the transfer curve

Taken 2026-12-02. Stands.

## Context

A waveshaper bends each sample's level: a level in becomes a level out.
That bend is a curve, and the curve is what the user asked to draw.

## Decision

The canvas is the curve itself, as every waveshaper draws it: the level
coming in runs across, −1 (the bottom of the wave at full level) to +1
(the top), silence in the middle; the level going out runs up, −1 to +1.
The straight diagonal, corner to corner, is **Clean**: everything comes
out as it went in.

1024 points (`NPTS`): point `i` is level `i/511.5 − 1`, so points `i` and
`1023 − i` are the same level either side of silence, which the mirror and
the symmetrical edits need. Between points the sound reads a straight
line; beyond the ends the curve holds, so a level driven past full comes
out at the curve's end - a drawn curve always clips at its ends, which is
what a waveshaper does.

Levels out are held to −1..+1: nothing drawn can come out louder than full
level, before Output.

## Alternatives

- **A curve of a few nodes, joined smoothly** (as most waveshapers): easier
  to keep smooth, but not drawn. The Pencil, Smooth and Steps give both.
- **Only the right half drawn, the left made from it**: half the work for a
  symmetrical curve, but no Tube, Fuzz, Diode or Half Wave, whose two
  halves differ. Mirror Strokes (0006) gives the half-the-work way as a
  choice.
