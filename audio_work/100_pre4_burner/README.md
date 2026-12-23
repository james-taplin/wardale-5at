# Burner sound stages — pre4 candidates

Original deterministic sound design, mono 48 kHz PCM16. No borrowed recording, lossy export or mastering limiter. These are believable mechanical and combustion interpretations, not measured 5AT equipment acoustics. Generation/format/headroom evidence: `generation.json`.

`PREVIEW_stages_and_contactor.wav` is a dry listening draft: ON at 0.5 s, purge/priming, ignition ticks near 2.7 s, proved flame catch at 3.1 s, electric starter OFF at 6 s while the main flame continues until 9 s. Isolated ON/OFF impacts repeat at 10 and 11 s. Timing is illustrative; the game follows actual simulation events rather than playing this recorded sequence.

| Stage | Source file | Native state/control | Authored gain | Meaning |
|---|---|---|---:|---|
| ON | `5AT_burner_on.wav` | `oilValve.STATE == 1`, native equal-threshold one shot | 0.62 | Accepted start and purge, not flame success |
| Priming | `5AT_burner_priming_loop.wav` | STATE curve 0→0, 1→1, 2→1, 3→0.62, 4→0 | 0.22 | Pump/motor operates through purge and ignition, quieter after proof |
| Firing | `5AT_burner_sparks_loop.wav` | `oilValve.IGNITION` | 0.33 | Sparks only during actual ignition trial, not indefinitely after start |
| Flame catch | `5AT_burner_flame_catch.wav` | `oilValve.STATE == 3` | 0.34 | Short combustion catch only after the simulation proves the starting flame |
| Burning | `5AT_burner_burning_loop.wav` | actual `firebox.COMBUSTION_RATE_NORMALIZED`, master-gated by `firebox.FIRE_ON` | 0.18 maximum | Continuous turbulent flame; survives starter OFF if the main flame survives |
| OFF | `5AT_burner_off.wav` | presentation-only sequence activity falling below 0.5 | 0.60 | Starter mechanism disengages on cancellation/stop/trip, including cancelled purge |

All native audio routes through the existing Engine mixer, with close 3D positioning, no Doppler pitch modulation on fixed cab machinery, zero-inertia readers and muted-at-rest looping sources. Mixer volume, real cab occlusion, locomotive load and the fan affect audibility; the preview does not reproduce them.

## Native OFF arming and restore

A raw `STATE == Off/Lockout` cue cannot distinguish a real trip from a saved lockout's first published state. Three existing CCL presentation definitions compute `(4 - (STATE-2)^2)/3`, which is zero in Off0 and Lockout4, and greater than 0.5 in Purge1, Trial2 and Running3. The final native OUT begins at zero. A native below-threshold clip reader then sees only a return from a previously active sequence. No synthetic cold-load clunk, denied-start clunk, or second clunk on lockout reset is intended. These definitions read STATE and feed only audio; they do not modify burner physics, saves or runtime DLL code.

The flame master reader is inserted before its combustion reader: native reader Init resets cached inputs, so volume must initialize last. This preserves held steady flames on sound-system reinitialization/load and lets FIRE_ON mute residual smoothed combustion immediately.

## Replacements and preservation

The old command-driven `Electric starting burner` holder is removed from the sound prefab to avoid two motor loops. The native coal-fire `Fire` holder is also removed because the new oil-flame bed replaces it. `FireboxWind` and the electric draught fan are left for the parent agent's separate fan repair. No fan source file, chuff, whistle or previously generated electrical WAV is edited by this work.

Source ownership: `tools/draft_burner_feedback100_pre4.py` and `unity_src/Editor/Proto5ATBurnerFeedback100.cs`. Native callback/restore fixture: `reference/cp95_audio_controls/Proto5ATBurnerStageAudioPre4Checks.cs`. Parent coordinates Editor compilation, export, actual native fixture execution and game installation.

Passing sample/loop checks establishes clean files, not convincing timbre or final game loudness. James must judge the sounds in the game.
