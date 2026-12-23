# 5AT 0.9.8 running-bed repair candidate

This is an offline, nine-loop-only sound-data candidate for the reported doubled
chuffs. It has not itself been imported, built, installed or accepted in the game.

`loops/` contains the nine replacement WAVs with the same basenames, lengths,
mono 48 kHz PCM16 format and base frequency contract as the current running loops.
There is deliberately no replacement `oneshots/` directory. Integrate only these
nine loops, preserving the existing 36 event clips in `exhaust_hiss/oneshots/`.
Do not redirect the whole authoring input folder here without that distinction.

The current deterministic pressure-body carriers, noise spectra, pressure
strengths and high-frequency hiss budgets are retained. Smooth broader amplitude
modulation replaces the hard repeated release envelope in the running beds.
Each new loop matches its previous complete-file RMS. This is a deliberate sound
design compromise: low-speed chuffs remain sharp individual events, while the
running exhaust has a denser, gentler pulse texture that tolerates independently
started overlapping native layers. The intervention does not synchronize layers.

`auditions/*_A_old_B_repair.wav` plays the old production-curve model first,
one second of silence, then the repair using one shared headroom factor.
The most relevant files are the 100 and 120 km/h phase-offset comparisons.
`pressure_sweep_100kph`, `speed_sweep_40_to_170kph`, `coast_reopen_120kph` and
`speed_pressure_sweep_control_stalls` exercise all active banks together.
The previous audition selected one speed bank and did not test these overlaps.

The model parses the actual speed curves from current runtime C# and checks the
production pressure-key construction, native .01 playback threshold and donor
event curve. It models source restarts, held pitch, controlled start offsets and
unchanged low-speed events. It is not a Unity/DV render: no DSP, cab, Doppler,
voice allocation, authentic frame catch-up or human listening acceptance.
The offset sweeps and delayed control updates are illustrative stress tests,
not measurements of the failed gameplay run.

`generation.json` records provenance, source/unchanged-event/hooter hashes and
per-loop levels. `validation.json` records 76 checks, ten multi-bank A/B cases,
activation counts, envelope statistics and the explicit limitations.
All 76 offline checks currently pass. Across the six steady 100/120 km/h cases,
the worst 5 ms energy-envelope variation falls from about .805 to .404 and the
worst 95th/5th percentile RMS envelope span from 12.79 to 5.16 dB. These quantify
reduced strong pulses, not proof that no perceptual artifact remains.

Generator: `tools/synthesize_5at_exhaust_beds098.py`
Checks/audition model: `tools/check_exhaust_beds098.py`

Native acceptance still needs speed/pressure ramps, coasting and reopening,
wheel slip, doors/windows, near/far and cab listening, plus deliberate frame
stalls. A data-only bed change cannot fix a driver underrun, main-thread stall
or batched low-speed events. No custom scheduler is added or proposed here.
