# Original 5AT audio — 0.9.8

This document describes the original audio included in the combined 0.9.8
release candidate. Current packaging and installation are recorded in HANDOFF.md
and `build_out/release098/installation-receipt.json`. Sound balance still needs
live driving acceptance; this document does not certify that listening test.

## Intended sound

The regular exhaust uses a white-noise-like pressure body with a restrained,
sharp, snake-like steam-jet undertone. Pressure strengthens that upper texture;
the hiss remains tied to each release. It is not a constant cymbal wash and does
not add a pitched squeal. The native engine still decides when every exhaust
event happens. Oil firing does not change the four-beat cadence into a different
engine configuration, and fuel combustion crackle is not added to the cylinder
exhaust.

The whistle is an original, comparatively bright, rich single-bell hooter. It
replaces the copied multi-chime instrument. Body, jet edge and steam breath are
combined into **one coherent six-second source loop**, so native playback and
feathering cannot start the components at different phases. Separate source
layers remain offline studies. Its geometry-informed sustained base note is
450 Hz. The silver-coloured finish does not itself prescribe the pitch.

The earlier 0.9.8 draught-fan hum and electric-starting-burner whirr are retained.
Their playback follows actual powered operation. This audio change does not
alter the starter sequence, heating gain, electrical loads, control movement,
simulated steam consumption or burner permissions.

## What comes from the locomotive, and what is a voicing choice

Wardale's York paper supplies the 1.88 m drivers, two double-acting cylinders,
450 mm bore, 90 mm piston and tail rods, 800 mm stroke and design steam
conditions. Two quartered double-acting cylinders give four evenly spaced
exhaust events per wheel revolution. With these drivers, 113 km/h gives about
21.26 events per second. Actual playback timing continues to come from the
native simulation rather than a soundtrack linked only to the speedometer.

The offline pulse generator uses a reduced fixed-volume ideal-gas blowdown model
to inform a bounded decay envelope. It assumes release at 90% of stroke,
10.6% clearance volume, discharge coefficient 0.72, effective nozzle participation
45% and gamma 1.30. The quoted total nozzle area, 0.01654 m², is **165.4 cm²**;
it is not the area of one nozzle. Representative starting exhaust pressures are
3, 7.5 and 11 bar absolute. The model omits piston-driven exhaust, changing
valve area, real-steam properties, heat transfer, condensation and entrainment
feedback. Its released mass is only the initial blowdown portion, not total
cycle steam use or a validation of the rated 4.5 kg/s design point.

Jet-noise bandwidth, acoustic gain, weak broad tract colouring and the extra hiss
are creative choices. The hiss has useful energy around 3–9 kHz, a finite
approximately 3 ms onset, and an RMS budget of about 17%, 22% and 29% of the
original low-, medium- and high-pressure main texture. Running-loop bursts share
the original event phase; increasing speed does not repeatedly stack a long hiss
tail on top of itself. A common gain for each complete bank preserves relative
pressure and random-take differences while keeping peak headroom.

Read-only measurement of the modelled whistle finds a 110 mm bell outside
diameter, 90 mm bore, 28 mm central post, 182 mm inner cavity depth and 218 mm
closed-crown-to-disc length. A simple quarter-wave estimate with an explicitly
assumed end correction gives roughly 410–482 Hz at an illustrative 400 m/s
sound speed. This supports trying a 450 Hz note; it does not predict the exact
sound of an unbuilt whistle. The actual nozzle slit, valve coefficient, cavity
temperature, wetness and pressure are unresolved. The source is a single closed
bell, so the new sound is not an invented multi-chime chord.

The model has two broad chimney exits, each about 450 mm in diameter. Its
569 mm visible dark recess is not the full exhaust tract. No physical resonant
length is inferred from the decorative bottom cap. Full geometry evidence and
the cross-section are in `reference/audio098/whistle_geometry/`.

## Native playback and the small configuration step

The exported sound prefab retains CCL's supported **CopyChuffSystem**, including
all six native ports. This preserves the native water-in-cylinders and ash
feedback. The existing pack DLL performs one bounded configuration step after
CCL registers the locomotive, replacing only its regular dry chuff banks and
regular running loops. The installed CCL proxy for constructing a custom chuff
reader does not expose the required ash port, which is why retaining the
complete copied native reader is preferable to using that incomplete proxy.

There is no custom audio playback engine, per-frame patch, Harmony hook or
additional mod dependency. DV still schedules events, selects random variations,
crossfades pressure textures, plays the loops, mixes spatial sound and supplies
the existing cab occlusion. Configuration validates its donor and new data
before mutation. A malformed replacement retains the compatible donor path and
logs an error; that is a fault fallback, not a silently accepted audio pass.

Regular exhaust contains three pressure banks, each with four ordered beat
slots and three original random takes: **36 single-event clips**. The running
texture has 12, 24 and 36 chuffs/second base loops at each pressure: **nine
loops**. The native reader pitches these using actual chuff frequency. Wet and
ash banks and loops retain the native donor sources. The new regular loops use
explicit overlapping speed envelopes rather than the donor's much lower-speed
single-chuff fade.

The hooter uses a standard LayeredAudio system with one combined source, native Horn mixer, Doppler
markers and `exhaust.WHISTLE_FLOW_NORMALIZED`. Native flow controls volume and
pitch. Its authored pitch range is 0.83–1.0 (about 374–450 Hz), so a soft pull begins lower and
reaches the 450 Hz base note with strong flow. Native flow is limited by handle
admission and low-pressure availability; it is **not** continuous tuning from
3 to 21 bar boiler pressure. The short native volume inertia preserves trills.
An offline warm-up glide is a voicing illustration, not an extra live thermal
simulation.

All new sources are mono, 48 kHz PCM WAVs. The importer preserves their sample
rate and gain, disables normalization and preloads short decompressed clips.
One-shots are 0.48 seconds, running loops four seconds and hooter loops six
seconds. Original synthesis scripts, seeds, manifests, waveform checks and
source WAVs remain in the project so another modder can change or replace them.

## Evidence and acceptance limits

The exported original-audio candidate passed **1,000 protected-content checks
with zero failures** on 18 October 2026. The baseline was the preceding
electric-burner export, SHA256
`ca30629f06974a6b121537189f7df8f7f3af3e4938910780b21adc58efb81f1c`.
The checked candidate bundle SHA256 is
`5f5677f9688996c63a1d2e0f3fecab9d8e70999f43f67a44d95adbbbc6b67742`.
Evidence is `build_out/test098_original_audio/preservation-audit.json`.
This confirms protected content, including all 642 meshes and 42 textures;
it does not establish installation or successful human listening.

Authoring/build validation passed **1,891 checks with zero failures**. A separate
native audio fixture passed **47 checks with zero failures**. The fixture
exercised the actual compiled bank-configuration code, preservation of the wet
and ash references, failure before mutation, repeat setup, gain/crossfade bounds,
and native reader initialization, a silent chuff event and cleanup against all
six real SimulationFlow ports.

The full installed CCL mapper could not initialize in this legacy Editor because
of unrelated dependency loading; one fixture-only profile-isolation attempt also
failed during temporary assembly writing. The passing fixture therefore
constructs native audio components explicitly from the authoring definitions.
It **does not test successful CCL conversion or mixer catalogue lookup**. The
supported mapping and synchronous import order were inspected separately in CCL
source. Both failed reports and the final scoped result remain in the output
folder; production code was not changed to bypass these fixture problems.

The hiss bank's `exhaust_hiss_design_and_checks.json` records 36 one-shots, nine
native loops, a 32-second speed audition and a 9.02-second matched-main A/B.
The added layer leaves the original main component intact before common gain.
Measured change below 2 kHz is under 0.00005 dB before that shared adjustment.
The new headroom gain lowers the retained main by about 0.94 dB for one-shots
and 0.18 dB for loops relative to the previous normalized offline bank. These
figures describe files, not an in-game sound-pressure measurement.

`tools/audit_original_audio098.py` compares the candidate with the preceding
electric-burner 0.9.8 export. Its report binds the checks to both bundle hashes.
It compares complete normalized protected serialized content, all meshes
including damage meshes, textures and their compressed bytes, materials,
shaders, animation, controls, physics/resource definitions, collider/gadget
configuration and built-in paint files. It also checks retained auxiliary
sounds, the complete chuff donor, declared new clips, canonical identity and the
current compiled runtime. The five retained burner types are also decompiled
from the old and new DLLs and compared, protecting the existing controller code
while the DLL gains its separate audio-configuration class. The sound prefab's declared audio subtree and bundle
preload relocation metadata are the expected exceptions. This is content
protection, not proof of how loud or pleasant the sound is to a person.

Before treating the audio as release-ready, test a fresh locomotive and a
reloaded locomotive, low and high exhaust pressure, short and long cutoff,
starting and stopping, wheel slip, the full speed range and rapid whistle
feathering/trills. Listen outside near and far, inside with doors/windows shut
and open, alongside fan/starter/compressor sounds, and with ordinary game mixer
settings. Confirm native wet-cylinder and ash feedback still replace or combine
with the regular texture appropriately. Check for silence through speed-bank
transitions, double playback, excessive hiss, harshness, loop repetition and log
exceptions. An offline preview cannot establish those results.

## Primary references

- David Wardale, [York paper](https://advanced-steam.org/wp-content/uploads/2017/07/Dave_Wardale_York_paper.pdf): design dimensions, performance and steam conditions.
- Johan Liljencrants, [Basic hooter whistle](https://fonema.liljencrantz.se/whistle/hotwhiz.html): closed-bell construction, jet drive, approximate resonance and steam/air pitch behaviour. Its example is not a recovered 5AT whistle specification.

This work is an original, physics-informed interpretation. It is not a recovered
recording or a claim that the real proposed locomotive would certainly have
sounded this way.
