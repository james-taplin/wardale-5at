using System;
using System.IO;
using UnityEditor;
using UnityEngine;

public static partial class Proto5ATBuild
{
    // Editor-generated original PCM loops. Runtime playback uses only DV/CCL's
    // existing layered audio, Engine mixer routing and simulation port readers.
    // Inputs are actual powered states, smoothed by the simulation rather than
    // handle positions: no electric supply means no continuously running hum.
    static void BuildFanAudio(Transform sound)
    {
        var volume = new AnimationCurve(
            new Keyframe(0, 0), new Keyframe(.1f, .28f),
            new Keyframe(.3f, .62f), new Keyframe(.6f, .84f), new Keyframe(1, 1));
        // cp95: keep the accepted PCM and maximum gain. Previously the ordinary
        // 30% starting setting produced only ~0.30 of that gain and pitched the
        // 96-Hz motor down to ~78 Hz, making low fan settings hard to hear.
        // A more legible low-speed response preserves zero/off and full power;
        // it does not change simulated speed, airflow or electrical demand.
        BuildElectricalLoopAudio(sound, "Electric draught fan", "5AT_draught_fan.wav",
            new Vector3(0, 1.45f, -1.6f), "fiveATFanSpeed.OUT", .30f,
            volume, AnimationCurve.Linear(0, .88f, 1, 1.15f), false);
    }

    static void BuildStarterAudio(Transform sound)
    {
        var volume = new AnimationCurve(
            new Keyframe(0, 0), new Keyframe(.15f, .15f),
            new Keyframe(.5f, .55f), new Keyframe(1, 1));
        BuildElectricalLoopAudio(sound, "Electric starting burner", "5AT_starting_burner.wav",
            new Vector3(0, 1.8f, -1.8f), "fiveATStarterSound.OUT", .24f,
            volume, AnimationCurve.Linear(0, .8f, 1, 1.05f), true);
    }

    static void BuildElectricalLoopAudio(Transform sound, string name, string file,
        Vector3 position, string port, float gain, AnimationCurve volume,
        AnimationCurve pitch, bool starter)
    {
        const string folder = "Assets/5AT/Electrical";
        Folder(folder);
        string clipPath = folder + "/" + file;
        WriteElectricalMotorLoop(clipPath, starter);
        AssetDatabase.ImportAsset(clipPath, ImportAssetOptions.ForceSynchronousImport);
        var importer = (AudioImporter)AssetImporter.GetAtPath(clipPath);
        var settings = importer.defaultSampleSettings;
        settings.loadType = AudioClipLoadType.DecompressOnLoad;
        settings.compressionFormat = AudioCompressionFormat.PCM;
        settings.sampleRateSetting = AudioSampleRateSetting.PreserveSampleRate;
        importer.defaultSampleSettings = settings;
        importer.forceToMono = true;
        importer.loadInBackground = false;
        importer.preloadAudioData = true;
        // Do not normalize a deliberately quiet, already-mono original.
        var importerData = new SerializedObject(importer);
        var normalize = importerData.FindProperty("m_Normalize") ?? importerData.FindProperty("normalize");
        if (normalize != null) { normalize.boolValue = false; importerData.ApplyModifiedPropertiesWithoutUndo(); }
        importer.SaveAndReimport();
        var clip = AssetDatabase.LoadAssetAtPath<AudioClip>(clipPath);
        if (!clip || clip.channels != 1 || clip.frequency != 22050 || clip.samples != 88200)
            throw new InvalidOperationException(name + ": expected original four-second 22050-Hz mono loop");

        var root = Child(sound, name, position);
        var audio = Add(root.gameObject, "CCL.Types.Proxies.Audio.LayeredAudioProxy");
        Set(audio, "masterVolume", gain);
        Set(audio, "type", 0); // Continuous, not a repeated one-shot.
        Set(audio, "audioMixGroup", 7); // CCL DVAudioMixerGroup.Engine, same native bus as locomotive motors.
        Set(audio, "randomizeStartTime", true);
        audio.GetType().GetMethod("AddLayer").Invoke(audio, null);
        var layer = root.GetComponentInChildren(T("CCL.Types.Proxies.Audio.AudioLayerProxy"));
        Set(layer, "name", name + " motor and airflow");
        Set(layer, "volumeCurve", volume);
        Set(layer, "usePitchCurve", true);
        Set(layer, "pitchCurve", pitch);
        // The shared simulation port already models spin-up/down. Native layer
        // inertia would smooth it twice and can tie pitch to volume, not speed.
        Set(layer, "inertia", 0f);
        Set(layer, "inertialPitch", false);
        var source = layer.GetComponent<AudioSource>();
        source.clip = clip;
        source.loop = true;
        source.playOnAwake = false;
        source.volume = 0;
        source.pitch = 1;
        source.spatialBlend = 1;
        source.dopplerLevel = 0;
        source.minDistance = 1.5f;
        source.maxDistance = starter ? 25 : 35;
        source.priority = 180;
        source.rolloffMode = AudioRolloffMode.Custom;
        source.SetCustomCurve(AudioSourceCurveType.CustomRolloff, new AnimationCurve(
            new Keyframe(0, 1), new Keyframe(.15f, .45f),
            new Keyframe(.5f, .08f), new Keyframe(1, 0)));

        var reader = Add(root.gameObject, "CCL.Types.Proxies.Audio.LayeredAudioPortReaderProxy");
        Set(reader, "portId", port);
        Set(reader, "updateType", 0); // Native SET_VOLUME_AND_PITCH.
        Set(reader, "useValueMapper", true);
        Set(reader, "inMapMin", 0f); Set(reader, "inMapMax", 1f);
        Set(reader, "outMapMin", 0f); Set(reader, "outMapMax", 1f);

        // Check the response at construction, before saving a sound prefab.
        float previousVolume = -1, previousPitch = -1;
        for (int i = 0; i <= 100; i++)
        {
            float input = i / 100f, v = volume.Evaluate(input), p = pitch.Evaluate(input);
            if (v < 0 || v > 1.001f || v < previousVolume - .0001f ||
                p <= 0 || p < previousPitch - .0001f)
                throw new InvalidOperationException(name + ": invalid monotonic native audio response");
            previousVolume = v; previousPitch = p;
        }
        if (volume.Evaluate(0) != 0 || volume.Evaluate(1) != 1)
            throw new InvalidOperationException(name + ": audio must be silent at zero and reach calibrated gain at full speed");
        Line(name + ": original seamless mono loop, native Engine mixer, powered port " + port + ", gain " + gain);
    }

    static void WriteElectricalMotorLoop(string path, bool starter)
    {
        const int rate = 22050, seconds = 4, samples = rate * seconds, partialCount = 80;
        var data = new double[samples];
        var frequencies = new double[partialCount];
        var phases = new double[partialCount];
        var weights = new double[partialCount];
        var random = new System.Random(starter ? 50981 : 50980);
        double weightSquares = 0;
        for (int n = 0; n < partialCount; n++)
        {
            // Integer cycles per four-second loop make the airy component
            // periodic too: no cut random-noise seam and no fade-out gap.
            frequencies[n] = random.Next(starter ? 720 : 480, starter ? 10000 : 7200) / 4.0;
            phases[n] = random.NextDouble() * Math.PI * 2;
            weights[n] = 1 / Math.Sqrt(frequencies[n]);
            weightSquares += weights[n] * weights[n];
        }
        double noiseScale = 1 / Math.Sqrt(weightSquares);
        double fundamental = starter ? 128 : 96, peak = 0;
        for (int i = 0; i < samples; i++)
        {
            double time = (double)i / rate, phase = 2 * Math.PI * fundamental * time;
            double motor = .65 * Math.Sin(phase) + .17 * Math.Sin(phase * 2) + .05 * Math.Sin(phase * 3);
            double air = 0;
            for (int n = 0; n < partialCount; n++)
                air += weights[n] * Math.Sin(2 * Math.PI * frequencies[n] * time + phases[n]);
            // The starter is a softer whirr/whoosh, distinguishable from the
            // lower draught-fan hum. No borrowed recordings or sample assets.
            data[i] = motor * (starter ? .6 : 1) + air * noiseScale * (starter ? .25 : .12);
            peak = Math.Max(peak, Math.Abs(data[i]));
        }
        using (var writer = new BinaryWriter(File.Create(path)))
        {
            writer.Write(System.Text.Encoding.ASCII.GetBytes("RIFF")); writer.Write(36 + samples * 2);
            writer.Write(System.Text.Encoding.ASCII.GetBytes("WAVEfmt ")); writer.Write(16);
            writer.Write((short)1); writer.Write((short)1); writer.Write(rate); writer.Write(rate * 2);
            writer.Write((short)2); writer.Write((short)16);
            writer.Write(System.Text.Encoding.ASCII.GetBytes("data")); writer.Write(samples * 2);
            for (int i = 0; i < samples; i++) writer.Write((short)Math.Round(19660 * data[i] / peak));
        }
    }
}
