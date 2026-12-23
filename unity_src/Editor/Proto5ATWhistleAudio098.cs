using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;

public static partial class Proto5ATBuild
{
    // Original single-bell source files are generated offline, then copied
    // unchanged. Native DV/CCL owns the actual valve/steam flow, layering,
    // articulation, mixer, Doppler and spatial sound. No audio runtime code.
    public const string OriginalWhistleRootName098 = "Original 5AT single bell hooter";
    public const string OriginalWhistlePort098 = "exhaust.WHISTLE_FLOW_NORMALIZED";
    public const string OriginalWhistlePressurePort098 = "boiler.PRESSURE";
    public const string OriginalWhistleClipFolder098 = "Assets/5AT/Audio098/Whistle";
    public const float OriginalWhistleMasterVolume098 = 1f;
    public const float OriginalWhistleMinDistance098 = 20f;
    public const float OriginalWhistleMaxDistance098 = 1500f;
    // Port readers update only when the value changes. SmoothDamp inertia can
    // otherwise leave a final nonzero volume after the last zero-flow event.
    // The unchanged physical valve supplies its own continuous flow envelope.
    public const float OriginalWhistleLayerInertia098 = 0f;
    public const int OriginalWhistleMixer098 = 12; // Installed DVAudioMixerGroup.Horn.
    public const int OriginalWhistleFrequency098 = 48000;
    public const int OriginalWhistleSamples098 = 288000;
    public const int OriginalWhistleLayerCount098 = 2;
    public const float OriginalWhistleFundamental098 = 450f;
    public const float OriginalWhistleMinimumPitch098 = .94f;
    public const float OriginalWhistlePressureMaximum098 = 22f;

    public static void BuildOriginalWhistle098(Transform soundEngine)
    {
        if (!soundEngine) throw new ArgumentNullException("soundEngine");
        if (soundEngine.Find(OriginalWhistleRootName098))
            throw new InvalidOperationException("5AT original hooter already exists in this sound prefab");

        // The old copied S282 instrument has five chime layers with different
        // pitches. A new supported LayeredAudio component is necessary for one
        // bell; changing only those five clips would retain the wrong chord.
        var node = Child(soundEngine, OriginalWhistleRootName098,
            new Vector3(0, 4.0f, -1.72f));
        var audio = Add(node.gameObject, "CCL.Types.Proxies.Audio.LayeredAudioProxy");
        Set(audio, "masterVolume", OriginalWhistleMasterVolume098);
        Set(audio, "type", 0); // Continuous; valve/flow creates the envelope.
        Set(audio, "audioMixGroup", OriginalWhistleMixer098);
        // One complete approved single-note body, plus only its quiet exact
        // octave at the very top. A separate harmonic is never a detuned voice
        // or a new note. Native starts can change its fixed relative phase,
        // but the fundamental dominates at every possible phase relationship.
        Set(audio, "randomizeStartTime", false);
        Set(audio, "linearPitchLerp", true);
        Set(audio, "minPitch", OriginalWhistleMinimumPitch098);
        Set(audio, "maxPitch", 1f);

        BuildOriginalWhistleLayer098(audio, 0, "Single bell bright body and steam",
            "5at_single_note_hooter_pre4_body_loop.wav", OriginalWhistleVolumeCurve098(.67f));
        BuildOriginalWhistleLayer098(audio, 1, "Top-flow second harmonic bloom",
            "5at_single_note_hooter_pre4_top_octave_loop.wav", OriginalWhistleOvertoneCurve098());

        // Native reader Init resets its LayeredAudio. Pitch MUST initialize
        // first, then volume, so an already-held whistle remains audible when
        // audio streams back in. Both are supported CCL readers, no audio hook.
        var pressureReader = Add(node.gameObject, "CCL.Types.Proxies.Audio.LayeredAudioPortReaderProxy");
        Set(pressureReader, "portId", OriginalWhistlePressurePort098);
        Set(pressureReader, "updateType", 2); // SET_PITCH only.
        Set(pressureReader, "useValueMapper", true);
        Set(pressureReader, "inMapMin", 1f); Set(pressureReader, "inMapMax", OriginalWhistlePressureMaximum098);
        Set(pressureReader, "outMapMin", 0f); Set(pressureReader, "outMapMax", 1f);
        var reader = Add(node.gameObject, "CCL.Types.Proxies.Audio.LayeredAudioPortReaderProxy");
        Set(reader, "portId", OriginalWhistlePort098);
        Set(reader, "updateType", 1); // SET_VOLUME only; real pressure owns pitch.
        Set(reader, "useValueMapper", true);
        Set(reader, "inMapMin", 0f); Set(reader, "inMapMax", 1f);
        Set(reader, "outMapMin", 0f); Set(reader, "outMapMax", 1f);

        ValidateOriginalWhistlePre4(node.gameObject);
        Line("whistle: approved 450-Hz single bell with quiet exact octave bloom above85% flow; " +
             "native Horn mixer + Doppler + flow reader, master gain " +
             OriginalWhistleMasterVolume098 + "; full-body peak +3.88dB, real-pressure pitch .94..1 across0..21bar gauge");
    }

    static void BuildOriginalWhistleLayer098(Component audio, int index, string label,
        string filename, AnimationCurve volumeCurve)
    {
        var clip = ImportOriginalWhistleLoop098(filename);
        audio.GetType().GetMethod("AddLayer").Invoke(audio, null);
        var layers = new SerializedObject(audio).FindProperty("layers");
        if (layers == null || layers.arraySize != index + 1)
            throw new InvalidOperationException("5AT hooter: native layered-audio list was not created");
        var layer = layers.GetArrayElementAtIndex(index).objectReferenceValue as Component;
        if (!layer) throw new InvalidOperationException("5AT hooter: missing native audio layer");
        layer.gameObject.name = label;
        Set(layer, "name", label);
        Set(layer, "volumeCurve", volumeCurve);
        Set(layer, "usePitchCurve", true);
        Set(layer, "pitchCurve", OriginalWhistlePitchCurve098());
        // Preserve rapid pull/release and trills. Pitch follows actual pressure;
        // flow zero must mute exactly even when no further port event arrives.
        Set(layer, "inertia", OriginalWhistleLayerInertia098);
        Set(layer, "inertialPitch", false);
        var source = layer.GetComponent<AudioSource>();
        if (!source) throw new InvalidOperationException("5AT hooter: missing native layer AudioSource");
        Set(layer, "source", source);
        source.clip = clip;
        source.loop = true;
        source.playOnAwake = false;
        source.volume = 0;
        source.pitch = 1;
        source.spatialBlend = 1;
        source.spatialize = false;
        source.minDistance = OriginalWhistleMinDistance098;
        source.maxDistance = OriginalWhistleMaxDistance098;
        source.rolloffMode = AudioRolloffMode.Logarithmic;
        source.priority = 40;
        source.ignoreListenerPause = false;
        source.bypassEffects = false;
        source.bypassListenerEffects = false;
        source.bypassReverbZones = false;
        source.reverbZoneMix = 1;
        source.dopplerLevel = 0; // Native Doppler owns pitch; never double-shift.
        // CCL's AddLayer already adds this empty marker in the installed version.
        // Native LayeredAudio finds Doppler on the same GameObject as source;
        // there is no AudioSource field to assign on DopplerProxy itself.
        var dopplerType = T("CCL.Types.Proxies.Audio.DopplerProxy");
        if (!source.GetComponent(dopplerType)) source.gameObject.AddComponent(dopplerType);

        var expectedSource = new SerializedObject(layer).FindProperty("source");
        if (expectedSource == null || expectedSource.objectReferenceValue != source)
            throw new InvalidOperationException("5AT hooter: native layer source reference did not persist");
    }

    public static AnimationCurve OriginalWhistlePitchCurve098()
    {
        // The SET_PITCH reader maps absolute1..22bar to0..1 independently of
        // valve flow. This is gentle pitch sag, not simulated pipe overblowing.
        return OriginalWhistleCurve098(x => OriginalWhistleMinimumPitch098 +
            (1 - OriginalWhistleMinimumPitch098) * Mathf.Sqrt(x));
    }

    public static AnimationCurve OriginalWhistleVolumeCurve098(float exponent)
    {
        // File amplitude is1.25x the approved body. Below70% pull this retains
        // the previous .8*x^.67 effective level, then grows to +3.88dB at full.
        return OriginalWhistleCurve098(x => .64f * Mathf.Pow(x, exponent) + .36f * Mathf.SmoothStep(0, 1, Mathf.InverseLerp(.70f, 1, x)));
    }

    public static AnimationCurve OriginalWhistleOvertoneCurve098()
    {
        return OriginalWhistleCurve098(x => Mathf.SmoothStep(0, 1, Mathf.InverseLerp(.85f, 1, x)));
    }

    static AnimationCurve OriginalWhistleCurve098(Func<float, float> evaluate)
    {
        // Linear tangents between close samples cannot overshoot the endpoints
        // or momentarily reverse while the player feathers the physical lever.
        // Include the exact bloom boundaries, so interpolation cannot leak
        // the octave into the rest of the valve travel.
        var times = Enumerable.Range(0, 129).Select(i => i / 128f)
            .Concat(new[] { .70f, .85f }).Distinct().OrderBy(x => x).ToArray();
        var keys = new Keyframe[times.Length];
        for (int i = 0; i < keys.Length; i++)
            keys[i] = new Keyframe(times[i], evaluate(times[i]));
        var curve = new AnimationCurve(keys);
        for (int i = 0; i < curve.length; i++)
        {
            AnimationUtility.SetKeyLeftTangentMode(curve, i, AnimationUtility.TangentMode.Linear);
            AnimationUtility.SetKeyRightTangentMode(curve, i, AnimationUtility.TangentMode.Linear);
        }
        curve.preWrapMode = WrapMode.ClampForever;
        curve.postWrapMode = WrapMode.ClampForever;
        return curve;
    }

    static void ValidateOriginalWhistlePre4(GameObject root)
    {
        var readers = root.GetComponents(T("CCL.Types.Proxies.Audio.LayeredAudioPortReaderProxy"));
        if (readers.Length != 2 || Get<string>(readers[0], "portId") != OriginalWhistlePressurePort098 ||
            Get<int>(readers[0], "updateType") != 2 || Get<string>(readers[1], "portId") != OriginalWhistlePort098 ||
            Get<int>(readers[1], "updateType") != 1)
            throw new InvalidOperationException("5AT whistle: native pressure reader must precede volume reader for held-whistle reload.");
        var body = OriginalWhistleVolumeCurve098(.67f);
        var top = OriginalWhistleOvertoneCurve098();
        var pitch = OriginalWhistlePitchCurve098();
        float previousBody = -1, previousTop = -1, previousPitch = -1;
        for (int i = 0; i <= 1000; i++)
        {
            float x = i / 1000f, b = body.Evaluate(x), t = top.Evaluate(x), p = pitch.Evaluate(x);
            if (b < 0 || b > 1.0001f || t < 0 || t > 1.0001f || p < OriginalWhistleMinimumPitch098 - .0001f || p > 1.0001f ||
                b < previousBody || t < previousTop || p < previousPitch || (x <= .85f && t != 0))
                throw new InvalidOperationException("5AT whistle: invalid pressure/volume or top-only harmonic response.");
            previousBody = b; previousTop = t; previousPitch = p;
        }
    }

    static AudioClip ImportOriginalWhistleLoop098(string filename)
    {
        string sourcePath = OutPath("audio_work/100_pre4_whistle/" + filename);
        if (!File.Exists(sourcePath))
            throw new FileNotFoundException("Generate the original bright 5AT hooter source bank first", sourcePath);
        Folder(OriginalWhistleClipFolder098);
        string clipPath = OriginalWhistleClipFolder098 + "/" + filename;
        var bytes = File.ReadAllBytes(sourcePath);
        bool unchanged = File.Exists(clipPath) && OriginalWhistleBytesEqual098(bytes, File.ReadAllBytes(clipPath));
        if (!unchanged) File.WriteAllBytes(clipPath, bytes);
        AssetDatabase.ImportAsset(clipPath, ImportAssetOptions.ForceSynchronousImport);
        var importer = AssetImporter.GetAtPath(clipPath) as AudioImporter;
        if (!importer) throw new InvalidOperationException("5AT hooter: AudioImporter unavailable for " + filename);
        var settings = importer.defaultSampleSettings;
        settings.loadType = AudioClipLoadType.DecompressOnLoad;
        settings.compressionFormat = AudioCompressionFormat.PCM;
        settings.sampleRateSetting = AudioSampleRateSetting.PreserveSampleRate;
        importer.defaultSampleSettings = settings;
        importer.forceToMono = true;
        importer.loadInBackground = false;
        importer.preloadAudioData = true;
        var serialized = new SerializedObject(importer);
        var normalize = serialized.FindProperty("m_Normalize") ?? serialized.FindProperty("normalize");
        if (normalize == null)
            throw new InvalidOperationException("5AT hooter: cannot verify disabled importer normalization");
        normalize.boolValue = false;
        serialized.ApplyModifiedPropertiesWithoutUndo();
        importer.SaveAndReimport();
        var clip = AssetDatabase.LoadAssetAtPath<AudioClip>(clipPath);
        if (!clip || clip.channels != 1 || clip.frequency != OriginalWhistleFrequency098 ||
            clip.samples != OriginalWhistleSamples098 || clip.loadType != AudioClipLoadType.DecompressOnLoad)
            throw new InvalidOperationException("5AT hooter: expected six-second 48-kHz mono PCM loop: " + filename);
        if (!OriginalWhistleBytesEqual098(bytes, File.ReadAllBytes(clipPath)))
            throw new InvalidOperationException("5AT hooter: imported source WAV changed unexpectedly");
        return clip;
    }

    static bool OriginalWhistleBytesEqual098(byte[] a, byte[] b)
    {
        if (a.Length != b.Length) return false;
        for (int i = 0; i < a.Length; i++) if (a[i] != b[i]) return false;
        return true;
    }
}
