# pre4 whistle only

This preserves the approved rich450Hz single-note body. The new body file is exactly that body scaled1.25, with a matching native volume curve that retains the old effective level through70percent pull and raises the full-pull body by3.8764dB. An exact second harmonic at35percent of the body fundamental amplitude blooms smoothly only over85..100percent native flow. This makes the top-register change more apparent while the fundamental remains dominant. It is a harmonic of the same note, not a detuned pipe, second fundamental, fifth, suboctave or chord.

Files to import (mono48k PCM16, six seconds each):
- `5at_single_note_hooter_pre4_body_loop.wav` -> `Assets/5AT/Audio098/Whistle/5at_single_note_hooter_pre4_body_loop.wav`
- `5at_single_note_hooter_pre4_top_octave_loop.wav` -> `Assets/5AT/Audio098/Whistle/5at_single_note_hooter_pre4_top_octave_loop.wav`

No OGG, extra start/end one-shots or runtime sound scheduler is required. Native valve flow creates onset/release and trills. Dedicated start/end one-shots would risk doubled articulation; the preview passages demonstrate the complete blow. Import through existing C# AudioImporter: PCM, DecompressOnLoad, preserve48k, normalization off, mono, preload. No .meta files edited.

Canonical authoring file updated: `unity_src/Editor/Proto5ATWhistleAudio098.cs`. Other canonical audio/runtime, chuffs, fan, burner and all existing sound files remain unchanged. Generated Editor copies and Unity assets have not been touched by this worker.

Native contract:
- Same whistle root, Horn mixer12, 5m/500m distances, native Doppler, master1, two loop layers.
- Body volume0.64*x^0.67 +0.36*smoothstep(0.70,1,x)
- Octave volume smoothstep(0.85,1,x)
- Both layer pitch0.94+0.06*sqrt(x), with actual boiler absolute pressure1..22bar mapped to0..1. This means450Hz at21barg, about441.6Hz at10barg,436.2Hz at5barg,428.9Hz at1barg, approaching423Hz atzero. Native flow simultaneously dies below1barg, becoming silent atzero.
- Native reader order is mandatory: boiler.PRESSURE SET_PITCH2 first; exhaust.WHISTLE_FLOW_NORMALIZED SET_VOLUME1 second. Native Init resets LayeredAudio on each reader; volume must initialize last so a held whistle remains audible when audio streams/reloads.
- Both layers use zero audio inertia. Confirmed native issue: Port.Value emits only on change and reader/controller have no continuing update; .020s SmoothDamp can leave a final residual volume when zero is delivered only once. The physical valve supplies its unchanged motion envelope, and zero audio inertia ensures full held level and exact final silence.

The octave layer starts when its own native level crosses the native.01 threshold; its absolute phase is not guaranteed to match the already-running body. Frequency is an exact harmonic and stays single-note; arbitrary relative source phase was allowed in the peak budget. Do not claim sample-perfect phase locking across native starts. Worst possible combined phase peak is bounded by0.59106FS; individual/output PCM checks have zero clipping. These are numerical checks, not a listening verdict or final game-mix measurement.

Source provenance remains FreePats Church Organ Emulation2019-09-24, Roberto/FreePats, Aeolus byFonsAdriaensen, CC0. It is an emulator capture analyzed/resynthesized for the previous approved voice, not a real5AT whistle recording. `generation.json` includes original source archive SHA, approved parent WAV SHA, PCM metrics, pressure table and protected-file hashes result.

Listen at actual proposed relative gain:
1. `previews/01_current_then_pre4_at_each_pull.wav`: current then proposed for35,70,88,100percent pulls, no loudness matching.
2. `previews/02_pressure_falling_21_to_0bar.wav`: held-full blow while pressure is reduced arithmetically21..0barg in12s. This is an illustrative sound preview, not measured boiler steam consumption.
3. `previews/03_trills_then_full_blow.wav`: quick calls, then full blow.

Native behavioral fixture prepared, not launched:
`unity_src/Editor/Proto5ATWhistleSound100Checks.cs`
Method `Proto5ATBuild.CheckWhistleSound100`
Set PROTO_REVIEW_BUNDLE to exact new ccl_bundle and PROTO_CHECK_OUT to an audit directory. It enters temporary Editor PlayMode then exits and writes whistle-native100-checks.txt. Uses exact exported two-layer definitions, explicitly constructs installed native audio/readers (not full CCL converter), tests ordered Init/deinit/reinit, pressure-only pitch, pull-only volume, final15percent octave, low-pull parity, terminalzero and negative reversed-order control. Moving Doppler is excluded from the stationary pitch measurement; production marker preservation is checked before exclusion.

Parent must update intentionally superseded expectations in broader OriginalAudioChecks: two whistle layers and two readers (pitch2 thenvolume1),11Doppler markers across9exhaust+2whistle. Do not hardcode a curve-key count; keytimes include exact.70/.85 boundaries. Chuff expectations remain unchanged.

Top-register refinement: exact second-harmonic layer increased from11percent to35percent of the scaled body fundamental amplitude. At full pull the combined octave remains about8.07..10.32dB below the fundamental for any relative starting phase. It can now read as a register break rather than a faint timbral change; this numerical harmonic relationship does not establish whether the final sound is pleasing. The body WAV is byte-identical to the previous pre4 candidate; only top harmonic and previews changed.
