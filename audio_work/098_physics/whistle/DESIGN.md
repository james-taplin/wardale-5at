# 5AT original single-bell hooter study

These are original, dry synthesized prototypes, not recordings or measured predictions. No build, installation, model change, or existing Unity asset change is performed by this script. The final sound must be heard in game before judging volume or quality.

## Geometry and physics

The model describes one closed bell: outside diameter 110 mm, internal diameter 90 mm, central stem diameter 28 mm. The crown-to-lip distance is 182–194 mm, with 218 mm crown-to-languid distance. The visible model does not establish the exact acoustically effective driving plane, so 182–218 mm brackets it. Treating the annular mouth as an equivalent circular opening gives radius 42.77 mm; an assumed 0.6-radius end correction gives effective length about 208–244 mm. The textbook quarter-wave estimate `f = c / (4 L)` gives 352–413 Hz at room-air sound speed 343 m/s; assumed hot steam-rich values of 400–500 m/s imply about 410–602 Hz.

The shared nominal pitch is **450 Hz**, consistent with an assumed sound speed of about 374–439 m/s. This is a plausible warm whistle pitch, not a tuning measurement. A short assumed air/steam transient approaches that pitch from roughly 375 Hz. The gas mixture and real jet slit are not defined by the visible mesh. Boiler pressure alone does not determine pitch, and steam temperature in the boiler is not the temperature throughout the external bell.

The closed bell motivates stronger odd resonances. Weak even harmonics and broad turbulent breath approximate nonlinear jet excitation; their exact strengths are voicing decisions. The three candidates share the same fundamental: dark does not contain an invented low octave or multiple independent bells. There is no relationship between silver surface colour and fundamental pitch in this model.

## Candidate files

- `5at_hooter_nominal_*`: balanced and throaty, recommended first audition.
- `5at_hooter_dark_*`: fewer upper partials and more breath, same pitch.
- `5at_hooter_clear_*`: brighter odd partials and a cleaner sustained jet, same pitch.

The **native candidate is the 4 s seamless steady loop**. Each candidate also includes an 11.2 s audition with soft, strong, short repeated and medium blows. Optional 0.5 s start and 0.42 s release files are offline sound-design studies, not a claim that native DV expects separate phases. Auditions are dry. All files are mono 48 kHz PCM16 WAV. Shared gain preserves the design studies' relative levels; sustained variants are RMS matched. Peak ceiling is -3 dBFS. These are source levels, **not a proposed in-game gain**.

Noise, harmonic-phase wander and gentle multi-rate roughness all share the loop period. The loop does not rely on an endpoint crossfade, duplicate endpoint, or a periodic loudness wobble. The audition file is not a substitute for the steady native loop.

Installed DV/CCL uses continuous **LayeredAudio**, with a LayeredAudioPortReader reading `exhaust.WHISTLE_FLOW_NORMALIZED`. Native articulation comes from the valve/flow envelope and layer inertia, not an automatic start/loop/release sequence. A custom LayeredAudioProxy + AudioLayerProxy + LayeredAudioPortReaderProxy can reference the steady loop through supported authoring data. PCM16 mono 48 kHz is supported. Keep native spatialisation and the existing mixer. Do not install the audition recording as a loop, add artificial reverberation, or replay the separate design studies on every valve movement. In-game reader gains, curves and pressure/pitch behaviour still need a dedicated integration and listening pass.

## Evidence and limitations

`measurements.json` records sample format, every file's RMS/peak/DC/clipping, 450 Hz loop peaks, harmonic-band energy, below-250 Hz energy, loop seam steps against ordinary sample steps, segment boundary steps and SHA256. The generator is deterministic and editable. Passing digital checks establishes file integrity and continuity; it does **not** establish pleasant timbre, convincing steam behaviour or correct game loudness. Human listening remains required.
