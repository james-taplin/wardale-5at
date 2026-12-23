# 5AT 1.0 audio — first timbre drafts, 21 October 2026

Status: offline audition material. No Unity import, build, installation or
production playback changes. No subjective listening approval is claimed.
James considers the existing burner and fan sounds excellent: preserve them.

## Listen first

`previews/01_hooter_comparison.wav`:

| Time | Voicing |
| --- | --- |
| 0–10.8 s | Current 0.9.9 source with the wider existing pitch range |
| 11.5–22.3 s | Aeolus-derived rounded hooter |
| 23–33.8 s | Aeolus-derived brighter hooter |

Each section has the same soft call, held full call, short trills and medium
call. Sections match whole-passage RMS, without a limiter. RMS matching controls
level bias; it is not a guarantee of equal perceived loudness. New drafts use an
illustrative 0.96–1.0 playback-pitch range (432–450 Hz), rather than the old
0.83–1.0 range. These are offline illustrations, not installed native curves.
Individual `previews/hooter_rounded.wav` and `hooter_bright.wav` are also supplied.

`previews/02_chuffs_comparison.wav`:

| Time | Material |
| --- | --- |
| 0–5 s | Current 0.9.9 at 8 km/h |
| 5.7–10.7 s | Recorded-body draft at 8 km/h |
| 11.4–16.4 s | Current at 35 km/h |
| 17.1–22.1 s | Draft at 35 km/h |
| 22.8–27.8 s | Current at 115 km/h |
| 28.5–33.5 s | Draft at 115 km/h |

Each old/new pair matches passage RMS with common peak headroom; the sparse
low-speed pair is quieter than the running pairs to avoid limiting its peaks.
Event rates are derived from 1.88 m drivers and four beats per revolution.
These examples do not reproduce the complete native scheduler, independently
started bank crossfades, actual pressure transitions, mixer, distance or cab.

## What was made

- Two six-second, mono hooter sustain loops from the CC0 FreePats Aeolus preset.
- A complete draft regular exhaust bank: 36 events and nine running loops,
  retaining three pressure banks, four beat slots and three derived variations.
- Eleven native-format source loops, 36 one-shots and comparison/individual
  preview files: 58 WAVs total, mono 48 kHz PCM16.
- Source registry, hashes and generation evidence in `SOURCES.json` and
  `generation.json`; reproducible offline generator: `tools/draft_audio100.py`.

The organ bank is a sampled emulator preset, not a verified isolated pipe or
real-organ recording. Its C5 capture was measured around 526.68 Hz, retuned once
to nominal 450 Hz, stripped of lower-octave/off-harmonic content and gently
reshaped. Recorded partial movement is retained; restrained nonlinear excitation
and quiet jet texture distinguish the rounded/bright versions. No additional
chimes, regular vibrato, chorus or reverb were added. Original sampled room
colour may remain. Actual sustained spectral peak is around 449.5 Hz.

The recorded chuff is birdOfTheNorth's cleaned single release, derived from
keithpeter's Hall-class 4-6-0 recording at Moor Street. Both source pages state
CC0. It gives real turbulent body; its distant swell was shortened and its
low-mid balance strengthened. A restrained sharp hiss remains. Derived takes
use small timing and colour changes; they are not separate recorded exhausts.
Running beds use overlapping recorded grains and broad rhythmic envelopes.
No 5AT/Lempor authenticity is claimed from the donor recording.

Public HQ MP3 previews were used for the recorded-chuff draft. These are not
lossless masters. The full departure preview is held for provenance/reference,
not mixed into the bank. Before final mastering, preferably obtain the original
WAV and rebuild from it; audition for MP3 grain, recording-room character,
repetitiveness and excess low-mid weight. Sources are credited in SOURCES.json.

## Checks and protected content

All outputs decode as mono 48 kHz PCM16, are finite, have bounded DC and no
digital clipping. Highest output peak is about -3.10 dBFS. All eleven loop joins
are below one ordinary p99 sample step. Hooter fundamentals remain near 450 Hz.
One-shot and running-source RMS levels match their predecessors; comparison
passages have separate matched audition gains. Body energy at 100–700 Hz rose
from roughly 9–15% to 61–64% in the three examples. This measures spectral change,
not acoustic fidelity or listener approval.

146 protected files were hashed before/after, including all earlier audio work,
the existing electrical WAVs and frozen 0.9.9 ZIP. All remain byte-identical.
No production input/timing, wet/ash feedback, physics, fan, burner or runtime
code was modified. No new dependency or playback engine is proposed.

Next: James chooses/revises the voicing from the previews. Then integrate only
the selected exhaust and hooter assets through the existing supported native
audio configuration, inspect the actual flow/pitch curves, and validate in-game
at slow/load/running transitions, during trills, in/outside the cab, and after
reload. Leave burner/fan sources and settings untouched throughout.
