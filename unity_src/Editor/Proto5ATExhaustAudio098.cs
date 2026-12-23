using System;
using System.IO;
using UnityEditor;
using UnityEngine;

public static partial class Proto5ATBuild
{
    // Native CopyChuffSystem keeps all six ports and the stock wet/ash feedback.
    // Imported, disabled clip holders are data for the existing pack loader's
    // bounded prefab setup. Only regular banks/loops change; no playback code.
    static void BuildOriginalExhaust098(Transform soundEngine)
    {
        string input = Path.GetFullPath(Path.Combine(Application.dataPath,
            "..", "..", "audio_work", "100_timbre_v2", "chuffs"));
        string loopInput = Path.GetFullPath(Path.Combine(Application.dataPath,
            "..", "..", "audio_work", "100_timbre_v2", "chuffs", "loops"));
        const string folder = "Assets/5AT/Audio098/Exhaust";
        Folder(folder);
        Folder(folder + "/OneShots");
        Folder(folder + "/Loops");
        var root = Child(soundEngine, "5AT Original Exhaust Data", new Vector3(0, 3.9f, 5.118f));
        string[] pressures = { "low", "medium", "high" };
        for (int pressure = 0; pressure < pressures.Length; pressure++)
            for (int phase = 0; phase < 4; phase++)
                for (int take = 0; take < 3; take++)
                {
                    string stem = "5at_" + pressures[pressure] + "_phase" + phase + "_take" + take;
                    var clip = ImportOriginalSteamClip098(Path.Combine(input, "oneshots", stem + ".wav"),
                        folder + "/OneShots/" + stem + ".wav", 23040);
                    var holder = Child(root, "bank_" + pressures[pressure] + "_phase" + phase + "_take" + take, Vector3.zero);
                    var source = holder.gameObject.AddComponent<AudioSource>();
                    source.clip = clip;
                    source.enabled = false;
                    source.playOnAwake = false;
                    source.loop = false;
                    source.volume = 0;
                    source.dopplerLevel = 0;
                }

        foreach (int frequency in new[] { 12, 24, 36 })
        {
            var node = Child(root, "5AT Exhaust " + frequency + "Hz", Vector3.zero);
            var layered = Add(node.gameObject, "CCL.Types.Proxies.Audio.LayeredAudioProxy");
            Set(layered, "masterVolume", 1f); // Native ChuffLoop supplies speed crossfade.
            Set(layered, "type", 0);
            Set(layered, "audioMixGroup", 4); // DVAudioMixerGroup.Chuffs, verified below.
            Set(layered, "randomizeStartTime", false);
            for (int pressure = 0; pressure < pressures.Length; pressure++)
            {
                string stem = "5at_" + pressures[pressure] + "_" + frequency + "chuffs_loop";
                var clip = ImportOriginalSteamClip098(Path.Combine(loopInput, stem + ".wav"),
                    folder + "/Loops/" + stem + ".wav", 192000);
                layered.GetType().GetMethod("AddLayer").Invoke(layered, null);
                var layers = node.GetComponentsInChildren(T("CCL.Types.Proxies.Audio.AudioLayerProxy"));
                var layer = layers[layers.Length - 1];
                Set(layer, "name", pressures[pressure]);
                Set(layer, "volumeCurve", OriginalExhaustPressureCurve098(pressure));
                Set(layer, "usePitchCurve", true);
                Set(layer, "pitchCurve", AnimationCurve.Linear(0, 0, 80, 80f / frequency));
                Set(layer, "inertia", 0f);
                Set(layer, "inertialPitch", false);
                var source = layer.GetComponent<AudioSource>();
                if (!source) throw new InvalidOperationException("Original exhaust layer AudioSource is missing.");
                source.name = "5AT exhaust " + frequency + "Hz " + pressures[pressure];
                source.clip = clip;
                source.loop = true;
                source.playOnAwake = false;
                source.volume = 0;
                source.pitch = 1;
                source.spatialBlend = 1;
                source.minDistance = 3;
                source.maxDistance = 500;
                source.rolloffMode = AudioRolloffMode.Logarithmic;
                source.dopplerLevel = 0; // AddLayer supplies the native Doppler proxy.
                source.bypassEffects = false;
                source.bypassListenerEffects = false;
                source.bypassReverbZones = false;
            }
        }
        var enumType = T("CCL.Types.Proxies.Audio.DVAudioMixerGroup");
        if (Convert.ToInt32(Enum.Parse(enumType, "Chuffs")) != 4)
            throw new InvalidOperationException("CCL Chuffs mixer value changed; inspect native mapping.");
        Line("Original 5AT exhaust: 36 unchanged pressure/phase/take pulses + 9 phase-tolerant running beds; sharp jet undertone; native wet/ash donor retained.");
    }

    static AudioClip ImportOriginalSteamClip098(string source, string destination, int samples)
    {
        if (!File.Exists(source)) throw new FileNotFoundException("Missing original 5AT audio", source);
        // Do not rewrite unchanged source bytes and force unnecessary GUID/import churn.
        if (!File.Exists(destination) || !SameAudioBytes098(source, destination))
            File.Copy(source, destination, true);
        AssetDatabase.ImportAsset(destination, ImportAssetOptions.ForceSynchronousImport);
        var importer = (AudioImporter)AssetImporter.GetAtPath(destination);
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
        if (normalize != null)
        {
            normalize.boolValue = false;
            serialized.ApplyModifiedPropertiesWithoutUndo();
        }
        importer.SaveAndReimport();
        var clip = AssetDatabase.LoadAssetAtPath<AudioClip>(destination);
        if (!clip || clip.channels != 1 || clip.frequency != 48000 || clip.samples != samples)
            throw new InvalidOperationException("Expected exact mono48kPCM original clip: " + destination);
        return clip;
    }

    static bool SameAudioBytes098(string a, string b)
    {
        byte[] x = File.ReadAllBytes(a), y = File.ReadAllBytes(b);
        if (x.Length != y.Length) return false;
        for (int i = 0; i < x.Length; i++) if (x[i] != y[i]) return false;
        return true;
    }

    static AnimationCurve OriginalExhaustPressureCurve098(int bank)
    {
        // Native ChuffLoop passes GAUGE exhaust pressure. Layer weights sum to
        // one; all three textures must never add at full gain together.
        var curve = new AnimationCurve();
        for (int i = 0; i <= 60; i++)
        {
            float pressure = i * .5f;
            float low = 1 - Mathf.InverseLerp(4, 6, pressure);
            float high = Mathf.InverseLerp(7, 9, pressure);
            float weight = bank == 0 ? low : bank == 2 ? high : 1 - low - high;
            float strength = pressure <= 1 ? .6986543f * pressure
                : Mathf.Lerp(.6986543f, 1, Mathf.InverseLerp(1, 10, pressure));
            curve.AddKey(pressure, .8f * weight * strength);
        }
        for (int i = 0; i < curve.length; i++)
        {
            AnimationUtility.SetKeyLeftTangentMode(curve, i, AnimationUtility.TangentMode.Linear);
            AnimationUtility.SetKeyRightTangentMode(curve, i, AnimationUtility.TangentMode.Linear);
        }
        curve.preWrapMode = WrapMode.ClampForever;
        curve.postWrapMode = WrapMode.ClampForever;
        return curve;
    }
}
