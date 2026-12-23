# 5AT 1.0 audio — revision 2, 21 October 2026

Offline drafts only. No imports, builds, installs, production curve changes or
runtime edits. Existing burner and fan audio remain explicitly protected.

James rejected revision 1: the hooter sounded chord-like; exhaust was too bassy,
the sharp hiss disappeared, medium speed resembled a machinegun and running
became distorted mush. Revision 1 remains preserved as rejected evidence.

## Listening files

- `previews/01_hooter_A_rejected_B_single_note.wav`: A is the rejected rounded
  hooter, B starts at 11.45 seconds and is the revised single-note version.
  Same soft call, held call, trills and medium call; pair RMS matched.
- `previews/hooter_single_note.wav`: revised version alone.
- `previews/02_chuffs_A_rejected_B_revised_at_each_speed.wav`: A then B at each
  speed. At 8 km/h: A 0–5 s, B 5.65–10.65 s. At 35 km/h: A 11.15–16.15 s,
  B 16.8–21.8 s. At 115 km/h: A 22.3–27.3 s, B 27.95–32.95 s.
- `previews/03_acceleration_35_to_170kmh_revised.wav`: revised bank through the
  existing source-bank overlaps, reaching 170 km/h at 12 seconds.

Hooter comparisons match passage RMS with common headroom and no limiter.
Chuff comparisons do the same per speed pair. Sparse slow chuffs need more
crest-factor headroom than running beds; cross-speed playback levels therefore
differ. The acceleration preview uses production-model gains without a separate
audition boost. No rendering includes added reverb, cab filtering or Doppler.

## What changed

The first Aeolus-derived draft had a 900 Hz octave stronger than its intended
450 Hz fundamental, with strong 1800 Hz/octave-register content and independently
detuned partial structure. Revision 2 uses analysis/resynthesis: recover fixed
relative harmonic phase and slow envelope movement from the same Aeolus capture,
then place all partials on ONE common phase trajectory. Fundamental is exactly
450 Hz, its strongest upper harmonic about 13.15 dB lower, upper octave about
26.94 dB lower. No fifth/suboctave stops, independent detuned voices or chorus.
Retained harmonics and quiet breath supply colour. This is resynthesis from the
emulator capture, not an unchanged real pipe recording. Same illustrative narrow
0.96–1.0 flow-to-pitch curve as revision 1; production whistle curves unchanged.

Exhaust uses twelve separate releases extracted from the existing CC0 keithpeter
Hall-class departure preview at 46.58–54.04 s. Source cuts/timestamps are listed
in `generation.json`. The earlier cleaned single event is not reused for every
beat. Leading swells are not all squeezed into the same short attack. Low-mid
body, recorded middle and an independently budgeted original sharp jet hiss are
balanced explicitly. At the three comparison speeds, 100–700 Hz is about
19–21% of power and 3–9.5 kHz about 32%, versus roughly 60% low-mid power in the
rejected first draft. Bass is reduced without dropping below the old thin bank's
body fraction in the corresponding first-draft scenarios.

Running beds are a continuous reconstruction of the average recorded exhaust
spectrum with dense independent phases and shallow native-rate modulation.
They do not repeat short recorded grains at a hidden grain rate. Modulation
depth decreases at the higher native base rates, allowing the exhaust to merge
into a continuous steam texture with hiss. No clipping/waveshaping/saturation.
This is a voicing interpretation, not a measured 5AT/Lempor waveform.

## Playback model and checks

Previews now use `check_exhaust_beds098.render` rather than revision 1's
single-selected-loop approximation. This reads the actual production C# speed
envelopes, sampled pressure-layer gains, 0.01 source start threshold, per-event
pitch hold and independent source restarts. Both one-shots and overlapping
pressure/speed layers are included. At 115 km/h the model's 5 ms energy-envelope
variation coefficient decreases from about .523 to .216 compared with rejected
revision 1, with the same native timing/starts/gains. That is an envelope result,
not a proof that a listener will find no artifact.

140 checks pass / zero failures: one-note spectral hierarchy; explicit body/hiss
budgets; same event/source control path; raw multibank headroom during speed
sweeps at five pressures; no clipped outputs; bounded DC and ordinary-step loop
joins; 229 protected file hashes unchanged. Native-model stress mix's largest
peak is about -9 dBFS before audition gain. These checks do not certify subjective
quality, real Unity DSP, physical sound pressure, full game performance or reload.

53 mono 48 kHz PCM16 WAVs: 36 events, nine running beds, one hooter loop and seven
previews. Reproducible generator: `tools/draft_audio100_v2.py`.
Per-file hashes/evidence: `generation.json`.

Source provenance/licence remains in `../100_timbre/SOURCES.json` and the
preserved source files. Chuff source remains a public HQ MP3 preview; preferably
replace it with the original lossless WAV before final mastering. Field cuts
may retain station/microphone colour, and their identification as individual
exhaust releases needs listening acceptance. No authenticity or subjective
listening approval is claimed. Existing release ZIPs, Unity assets, runtime,
burner and fan sources/playback are untouched.

Next: James listens to the B sections. Revise the voicing if needed before
integrating any audio into a production build.
