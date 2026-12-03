# 0005. The silence-offset a lopsided curve leaves is always taken away

Taken 2026-12-02. Stands.

## Context

A curve that does not pass through the middle, or whose two halves differ
(Tube, Fuzz, Half Wave, Second Harmonic, anything with Bias), pushes the
whole wave up or down: silence no longer comes out as silence. That offset
is inaudible but takes headroom, and makes a click when the sound starts
or stops.

## Decision

A 5 Hz filter on the bent sound takes the offset away, always - no
switch. The lowest note on a piano is 27.5 Hz, which it leaves alone. The
plain sound, mixed in by Mix, never has one, so it is not filtered. The
harmonics panel takes the offset away too (0010), so it shows what is
heard.

## Consequences

- The very start of a lopsided sound sinks back to centre over about 30 ms
  (the filter settling), as on any amp.
- Turning the curve so silence gives out something (Through the Middle
  undone) is never heard as a level, only as its changes.
