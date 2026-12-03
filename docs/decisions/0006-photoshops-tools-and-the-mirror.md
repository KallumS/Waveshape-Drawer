# 0006. Photoshop's tools for a transfer curve, and Mirror Strokes

Taken 2026-12-02. Stands.

## Context

Filter Drawer translated Photoshop's tools, names and keys to a curve
([its 0006](https://github.com/KallumS/Filter-Drawer/blob/main/docs/decisions/0006-photoshops-tools-for-a-curve.md)).
A transfer curve has one thing a filter curve does not: two halves, the
top of the wave and the bottom, which most distortion shapes alike.

## Decision

Filter Drawer's ten tools and keys, named for what they do to a level:
Move (V), Select (M), **Pencil** (N, the default), Brush (B), Line (U),
Eraser (E, back toward the clean line), Smooth (R), Smudge (Shift+R),
**Louder** (O, away from silence) and **Quieter** (Shift+O, toward it).

**Mirror Strokes**, as Photoshop's symmetry painting: on, what is drawn on
one half is copied to the other, upside down, so the curve stays
symmetrical - odd harmonics only, as tape and most saturation. **On at
first**, because most distortion is symmetrical and it halves the work;
off (the button over the canvas, or Edit > Mirror Strokes) for Tube-like
lopsided curves. It copies only what a stroke touches, so a lopsided curve
loaded from the library stays lopsided until drawn on. Menu items act on
what they say, without mirroring.

Menus:

- **Transform**: Upside Down, Back to Front, **Harder** (twice the drive)
  and **Softer** (half), Louder and Quieter (3 dB), Normalize, Through the
  Middle.
- **Shape**: Smooth, Roughen, Steps (Bit Crush, eighths), Ripple, Rectify
  (Octave Up), Half Rectify, and **Symmetrical** - odd harmonics (the left
  half the right upside down) or even (the left the right as it is).

Left out, as in Filter Drawer: Hand and Zoom, Clone, Sharpen.
