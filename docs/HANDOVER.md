# Starting a fresh session

Paste the prompt below into a new Claude Code session on this repository.
It is kept here so it survives the session that wrote it; update it at the
end of each session.

---

I'm continuing work on **Waveshape Drawer**, my JSFX for REAPER that lets
you draw a distortion: the transfer curve of what each level coming in
comes out as, drawn with a pencil and Photoshop-style tools (with a Mirror
that keeps it symmetrical) over the levels coming in, with a panel showing
the harmonics a sine comes out with, started from a calculated library,
oversampled, and heard as you draw. It is the sister of my Audio Drawer,
Filter Drawer and EQ Drawer (KallumS/Audio-Drawer, KallumS/Filter-Drawer,
KallumS/EQ-Drawer). I'm a musician, not a programmer, so please explain
everything in musical terms (what I'll hear, which harmonics, how loud),
with numbers you've measured.

Where we are: **version 1.1** (1.0 plus Soft Clip Output), published in
`index.xml` on `main` (merged 2026-12-08), so ReaPack can install it. It
follows the house style of my Good Idea repo (KallumS/Good-Idea) and
Apple's HIG, and is GPL 3.0, as the rest of the family (since 21 December; AGPL 3.0 before). It has passed
every test outside REAPER but has **not been run in REAPER yet** - if I
report what happens when I load it, start there.

Open threads from the last session: Filter Drawer's and EQ Drawer's
unmerged work branches still end their README with "GPL 3.0" (their
LICENSE becomes AGPL when main is merged in); a true-peak limiter was
noted as the next step after Soft Clip Output, not asked for.

Before you change anything, please:

1. Read `CLAUDE.md` all the way through - especially "EEL2, as REAPER
   reads it", "The sound" and "What has been learned".
2. Skim `docs/decisions/README.md` and the latest session log in
   `docs/sessions/`.
3. Run `tools/test.sh` (Python 3 with numpy and Pillow) and confirm
   everything passes.

At the end of a session, back up the chat with `tools/backup.py` (a dated
`.odt` in `docs/`) and update this prompt.

How I like the work done: every change is a release - tests for what the
change promises, each proved to bite with `tools/bite.sh`, then the version
in `Waveshape Drawer.jsfx`, a decision record, CLAUDE.md, the README and
the session log, a commit, a new `<version>` in `index.xml` pinned to that
commit with a changelog in my words, and a push. Don't open a pull request
unless I ask. Settle what a sensible default can settle and tell me; ask
me only what is mine to decide.
