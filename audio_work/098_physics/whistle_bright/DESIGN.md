# Bright 5AT single-bell hooter — second study

The new audition aims for a clearer, silvery/brassy jet tone while retaining the model-constrained **450 Hz** single-bell fundamental. Stronger coherent 2nd–7th partials, further quiet upper partials and less broadband breath create the brightness. The upper edge develops more strongly at full flow; soft articulation remains rounder. This is a voicing interpretation, not a simulation proving what the fictional whistle would sound like. Silver finish does not determine these resonances.

`5at_hooter_bright_audition.wav` is the primary 11.8-second listening comparison: soft blow, full blow, four short repeated articulations and a medium blow. It is dry. Its source levels match the previous nominal loop's RMS, so the change is in timbre rather than a loudness trick. No listening was performed by the generator.

## Native candidates

The files are real mono 48 kHz PCM16 WAV generated at that rate, with no upsampling or borrowed recordings. This has ample bandwidth for the synthesised audible partials; a 24-bit container would not make a perceptually poor timbre convincing. Digital checks establish integrity, not listening quality.

Choose either the six-second `5at_hooter_bright_loop.wav` combined loop, **or** the separate `body_loop`, `edge_loop` and quiet `breath_loop` files. Do not layer both arrangements together. All three split loops share one fundamental and coherent phase. The body speaks at light valve opening, the edge should rise more steeply at full opening, and the breath should stay restrained. Source-file gain is not an in-game gain recommendation. Preserve native mixer/spatialisation and test at cab and trackside distances.

Installed native DV whistles use continuous LayeredAudio. The stock S282 has multiple chime layers with separate pitch offsets; replacing its samples alone would still make a multi-chime instrument. A dedicated single-bell LayeredAudioProxy with supported flow reader and curves is appropriate and requires no new DLL. Native valve/flow/layer inertia supplies the articulation; no new attack/release sequencer is required.

## Pitch and steam pressure

`5at_hooter_bright_flow_pitch_illustration.wav` demonstrates a **proposed** flow-driven ratio from 0.83 to 1.0, approximately **374–450 Hz**, using `0.83 + 0.17 * flow^0.55`. It also changes brightness and amplitude with flow. This illustrates a controllable range, not a statement that this new curve is installed or that the geometry determines it precisely.

Installed native `WHISTLE_FLOW_NORMALIZED` takes the minimum of handle opening and `clamp(absolute pressure in bar - 1, 0, 1)`. Pressure therefore affects this normalised flow below about **1 bar gauge**, while above that threshold the pressure factor is saturated. Handle movement still changes it. Native flow alone does **not** keep sharpening the whistle between, for example, 3 and 20 bar gauge. A broader actual-pressure pitch response would need a deliberately authored pressure/readout arrangement, and must be justified and tested separately.

The geometric frequency assumptions are preserved in `measurements.json`. Pitch is not inferred from boiler pressure or silver appearance alone. The first bank remains intact for comparison. No source asset, build, installed mod, or existing audio file is changed by this study.
