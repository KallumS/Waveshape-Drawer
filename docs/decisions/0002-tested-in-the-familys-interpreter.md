# 0002. Tested outside REAPER, in the family's EEL2 interpreter

Taken 2026-12-02. Stands.

## Context

Nothing outside REAPER runs a JSFX but ysfx, which could not be built in
Audio Drawer's container. Audio Drawer wrote a strict EEL2 interpreter and
a `gfx_` mock; EQ Drawer added to the interpreter what it lacked.

## Decision

Copy EQ Drawer's `tests/eel.py` and the family's `tests/gfx_mock.py`
unchanged, with `tests/check.py` pointed at this effect. The sound is
tested by putting sines, sweeps and clicks through the real code and
measuring what comes out with numpy: the delay, the flatness of Clean, the
aliasing at each oversampling, the harmonics against the panel's.

## Consequences

- The interpreter runs about a thousand times slower than REAPER (about
  0.9 ms a sample at 8×), so the sound suite takes about two minutes and
  keeps its signals short.
- Not checked here: REAPER's compiler, LICE's drawing, the audio thread's
  timing, and the CPU each oversampling costs.
