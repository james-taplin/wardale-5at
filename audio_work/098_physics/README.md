# 5AT exhaust and single-bell hooter — listening prototypes

Original sounds created 18 October 2026. **Not installed, not a release, and no
gameplay or Unity asset changes.** The installed 0.9.8 burner/fan build is intact.
All new samples are dry, mono 48 kHz PCM16 WAV, with no borrowed recordings.
Source levels are audition levels, not calibrated in-game gains.

## Listen

- [Brighter, silvery hooter revision](whistle_bright/5at_hooter_bright_audition.wav):
  current response to James's feedback. Stronger coherent upper harmonics with
  quieter broadband breath; the six-second native loop is RMS-matched to the
  earlier nominal. It keeps the single 450 Hz fundamental. This remains dry,
  offline audio, not an installed change.
- [Illustrative valve/flow pitch range](whistle_bright/5at_hooter_bright_flow_pitch_illustration.wav):
  a proposed approximately 374–450 Hz response. The native flow signal caps its
  pressure availability at about 1 bar gauge; higher-pressure pitch response
  is not automatically present. See whistle_bright/DESIGN.md for that boundary.
- [Exhaust with the reduced blowdown envelope](exhaust/5AT_exhaust_physics_audition.wav):
  four seven-second sections, separated by silence: 5, 25, 80 and 160 km/h.
  Wheel-derived rates are 0.941, 4.703, 15.050 and 30.100 exhaust events/second.
  These are illustrative load settings at a stationary listener, without track
  noise, distance, Doppler or cab filtering. It is an offline approximation of
  single pulses merging into loops, not output recorded from the game.
- [Original hooter — nominal](whistle/5at_hooter_nominal_audition.wav): earlier
  candidate, retained for comparison, with soft, stronger and short blows.
- [Hooter — darker](whistle/5at_hooter_dark_audition.wav): same fundamental,
  softer upper partials and a little more breath.
- [Hooter — clearer](whistle/5at_hooter_clear_audition.wav): same fundamental,
  brighter odd harmonics and less breath.

The earlier `exhaust/5AT_exhaust_speed_audition.wav` was the first preview before
the reduced blowdown calculation. It is retained for comparison, not the
current recommended exhaust audition.

## What the physics determines

The documented two double-acting cylinders and 1.880 m driving wheels give
four exhaust events per revolution. At 113 km/h this is 21.258 events/second;
the quoted 4.5 kg/s cylinder steam rate would average 0.212 kg per event.
The model's 450 mm bore, 90 mm piston/tail rods and 800 mm stroke give an
effective annular swept volume of 0.12215 m³ per stroke.

Pulse-decay shapes use a simplified, fixed-volume adiabatic venting model. It
uses the cylinder scale, quoted 10.6% clearance and a Lempor nozzle-area
reference of 165.4 cm². Release at 90% stroke, effective area participation,
discharge coefficient, ideal-gas properties and pressure examples are explicit
assumptions. The initial blowdown portion omits later piston-driven exhaust,
valve-area history, condensation and heat transfer. Its released mass is not
the whole exhaust mass or a validation of rated steam consumption.

The whistle mesh measures 110 mm across, with a 90 mm bore and an estimated
182–218 mm physical acoustic length. A closed-bell quarter-wave estimate,
with uncertain mouth correction and warm gas speed, supports a first voicing
around **450 Hz**. Its shared fundamental is deliberately retained across all
three candidates. The silver finish supplies no tuning information. The
model does not resolve the real steam slit, plenum or operating gas mixture.

Harmonic balance, noise, acoustic efficiency, weak broad tract coloration and
articulation remain sound-design choices. Neither pressure nor oil firing
uniquely determines a locomotive's audible signature. This is a physically
informed interpretation of an unbuilt engine, not a recovered authentic sound.

Primary design evidence: [Wardale's York paper](https://advanced-steam.org/wp-content/uploads/2017/07/Dave_Wardale_York_paper.pdf)
and the [5AT team's 2005 presentation](https://advanced-steam.org/wp-content/uploads/2017/07/DRES-Presentation-8-Dec-05.pdf).
The whistle interpretation also uses a [primary hooter-building account](https://fonema.liljencrantz.se/whistle/hotwhiz.html).

## DV/CCL format and integration boundary

**Exhaust:** 36 individual pulse WAVs: three pressure banks × four ordered event
slots × three random takes. Nine continuous textures cover 12/24/36 chuffs per
second at three pressures. Native selection reads actual exhaust pressure;
native events/wheel slip retain timing authority. Native loop pitch follows
chuff frequency. These new loops require their own crossover curves, with
single pulses retained until 8–12 Hz; stock S282 fades single pulses by 2 Hz and
uses seven lower-frequency banks. Copying stock fades would leave a gap.
The proposed curves are recorded in `exhaust/exhaust_design_and_checks.json`.

Installed CCL 3.1.11's custom `ChuffClipsSimReaderProxy` omits
`ashesInPipesPortId`, while DV's native reader requires that sixth port before
subscribing to chuff events. Existing `CopyChuffSystem` sets it correctly but
does not expose custom banks. Therefore these chuff files are **not a drop-in
repaint or safe data-only replacement yet**. A bounded assignment to the native
sound prefab at the existing pack-loader setup point is a possible small fix;
that integration has not been implemented or tested here. No new runtime,
Harmony patch or dependency was added for these prototypes. Retain stock wet
cylinder/water effects when integrating; do not make superheated cylinders
immune to condensation or priming.

**Whistle:** native playback is continuous layered audio driven by
`exhaust.WHISTLE_FLOW_NORMALIZED`. Only each four-second `*_loop.wav` is a native
candidate. Separate start/release files are optional offline design studies;
native whistle playback has no automatic three-part attack/loop/release bank.
The audition's exact glide and breath tail are therefore not already wired
native behaviour. Native flow curves, gain, pitch, inertia and enclosed-cab
filtering must be tuned in the subsequent integration pass.

## Evidence and reproduction

`exhaust/exhaust_design_and_checks.json` and `whistle/measurements.json` record
parameters, assumptions, clip hashes, PCM levels and loop continuity. Geometry
and native-contract evidence is under `reference/audio098/` in the source
project. `audio-validation.json` records an independent file-integrity and
determinism check. These checks cannot judge pleasantness or real game volume.
That report covers the original 58-file set. The subsequent six bright files
have their own checks in `whistle_bright/measurements.json`, including level
matching, split-layer recombination, loop integrity and retained original hashes.

Generators are the source project's `tools/synthesize_5at_exhaust098.py` and
`tools/synthesize_5at_hooter098.py`; both need only Python, NumPy and the standard
library. Use the existing project Python environment. No network, game process
or model import is required. These original first-party assets follow the
project's existing Unlicense terms; upstream DV/CCL code remains separate.
