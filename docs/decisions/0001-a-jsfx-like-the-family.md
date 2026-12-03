# 0001. A JSFX, built like Audio, Filter and EQ Drawer

Taken 2026-12-02. Stands.

## Context

"You've made a few Reaper JSFX that allow users to draw in shapes using the
mouse. The next one is Waveshape Drawer which will allow users to draw in
waveshapes (distortion curves). Check my other repos Audio Drawer, Filter
Drawer and EQ Drawer."

## Decision

A JSFX, for the reason the family gives
([Audio Drawer's 0001](https://github.com/KallumS/Audio-Drawer/blob/main/docs/decisions/0001-a-jsfx-not-a-reascript.md)):
a distortion works on the track's audio as it plays, and only an effect is
in the audio path. Four files, as Filter Drawer: the curve (`ws_curve`),
the sound (`ws_dsp`), the window (`ws_ui`) and the effect that joins them.
Filter Drawer's widgets, menus, keys, layout, tests and docs are carried
over, so the four feel like one family.

## Consequences

- The window is drawn with `gfx_`.
- Sliders are REAPER's own, so they can be automated (0009).
- REAPER is told the oversampling's delay (`pdc_delay`) and makes up for it
  (0004).
