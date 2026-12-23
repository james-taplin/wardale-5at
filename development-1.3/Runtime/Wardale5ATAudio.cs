using System;
using System.Collections.Generic;
using System.Linq;
using CCL.Importer;
using DV.ModularAudioCar;
using UnityEngine;
using UnityModManagerNet;

namespace Wardale5AT
{
    // A bounded prefab configuration job, alongside the existing paint/burner
    // registration. Native DV still schedules every event, chooses variations,
    // handles loops and supplies water/ash feedback. No playback Update or hook.
    public static class OriginalAudio
    {
        public const string DataPath = "[sim] Engine/5AT Original Exhaust Data";
        public const string ReaderContainer = "SteamChuffMain";
        public const float IndividualGain = 0.8f;

        private static readonly string[] PressureNames = { "low", "medium", "high" };
        private static readonly int[] LoopRates = { 10, 14, 20, 29 };

        public static bool Install(UnityModManager.ModEntry entry)
        {
            try
            {
                var cars = CarManager.CustomCarTypes.Where(c => c.id == "PROTO5AT").ToArray();
                Require(cars.Length == 1, "Expected one registered PROTO5AT car type.");
                bool configured = ConfigurePrefab(cars[0].SimAudioPrefab);
                entry.Logger.Log(configured
                    ? "Registered original 5AT exhaust banks; native wet/ash feedback preserved."
                    : "Original exhaust data absent; retaining the compatible native donor sound system.");
                // Absence is intentional compatibility with earlier 0.9.8 data,
                // not a reason to retry the job every frame.
                return true;
            }
            catch (Exception error)
            {
                entry.Logger.Error("Original 5AT exhaust registration failed; donor retained: " + error);
                return false;
            }
        }

        // Also used by the native Editor fixture. All references and cleanup
        // ownership are checked before assigning anything to the donor reader.
        public static bool ConfigurePrefab(GameObject prefab)
        {
            Require(prefab != null, "5AT imported simulation audio prefab is unavailable.");
            var data = prefab.transform.Find(DataPath);
            if (data == null) return false;

            var readers = prefab.GetComponentsInChildren<ChuffClipsSimReader>(true)
                .Where(r => r.transform.parent != null && r.transform.parent.name == ReaderContainer).ToArray();
            // CopyChuffSystem instantiates a native SteamChuff as its own child.
            Require(readers.Length == 1, "Expected exactly one copied 5AT native chuff reader.");
            var reader = readers[0];
            Require(reader.chuffEventPortId == "steamEngine.CHUFF_EVENT" &&
                reader.exhaustPressurePortId == "steamEngine.EXHAUST_PRESSURE" &&
                reader.chuffFrequencyPortId == "steamEngine.CHUFF_FREQUENCY" &&
                reader.cylinderWaterNormalizedPortId == "steamEngine.WATER_IN_CYLINDERS_NORMALIZED" &&
                reader.cylinderCockControlPortId == "cylinderCock.EXT_IN" &&
                reader.ashesInPipesPortId == "steamEngine.ASHES_IN_PIPES",
                "Copied chuff reader does not have the complete expected native port map.");
            Require(reader.regularChuffConfig != null && reader.pressureToVolumeCurve != null &&
                reader.regularChuffConfig.parent != null && reader.regularChuffConfig.spatialCurve != null,
                "Native regular chuff configuration is incomplete.");
            Require(reader.waterChuffConfig != null && reader.ashChuffConfig != null &&
                reader.waterChuffLoops != null && reader.ashChuffLoops != null,
                "Native wet/ash configuration is incomplete.");

            var banks = new ChuffClipsSimReader.OrderedChuffClips[3][];
            for (int pressure = 0; pressure < banks.Length; pressure++)
            {
                banks[pressure] = new ChuffClipsSimReader.OrderedChuffClips[4];
                for (int phase = 0; phase < 4; phase++)
                {
                    var variations = new AudioClip[3];
                    for (int take = 0; take < variations.Length; take++)
                    {
                        string name = "bank_" + PressureNames[pressure] + "_phase" + phase + "_take" + take;
                        var holder = data.Find(name);
                        Require(holder != null, "Missing original exhaust clip holder: " + name);
                        var sources = holder.GetComponents<AudioSource>();
                        Require(sources.Length == 1, "Expected one disabled clip holder source: " + name);
                        var source = sources[0];
                        Require(source.clip != null && source.clip.length > 0 && !source.enabled &&
                            !source.playOnAwake && !source.loop,
                            "Invalid or audible exhaust clip holder: " + name);
                        variations[take] = source.clip;
                    }
                    banks[pressure][phase] = new ChuffClipsSimReader.OrderedChuffClips { chuffVariations = variations };
                }
            }

            var loops = new ChuffClipsSimReader.ChuffLoop[LoopRates.Length];
            for (int i = 0; i < loops.Length; i++)
            {
                var node = data.Find("5AT Exhaust " + LoopRates[i] + "Hz");
                Require(node != null, "Missing original running exhaust loop: " + LoopRates[i]);
                var audio = node.GetComponent<LayeredAudio>();
                Require(audio != null && audio.layers != null && audio.layers.Length == 3,
                    "Original running loop must have three native pressure layers.");
                foreach (var layer in audio.layers)
                    Require(layer != null && layer.source != null && layer.source.clip != null &&
                        layer.source.loop && !layer.source.playOnAwake,
                        "Original running loop has an incomplete or non-looping source.");
                loops[i] = new ChuffClipsSimReader.ChuffLoop {
                    chuffLoop = audio,
                    chuffFrequencyToMasterVolume = FrequencyGain(i)
                };
            }

            if (SameBank(reader.lowPressureClips, banks[0]) &&
                SameBank(reader.mediumPressureClips, banks[1]) &&
                SameBank(reader.highPressureClips, banks[2]) &&
                reader.chuffLoops != null && reader.chuffLoops.Length == loops.Length &&
                reader.chuffLoops.Select(l => l.chuffLoop).SequenceEqual(loops.Select(l => l.chuffLoop)))
                return true; // Already configured: never scale gain twice.

            var obsolete = new List<GameObject>();
            var retained = (reader.waterChuffLoops.Concat(reader.ashChuffLoops))
                .Where(l => l != null && l.chuffLoop != null).Select(l => l.chuffLoop.transform)
                .Concat(new[] { reader.waterChuffConfig.parent, reader.ashChuffConfig.parent, data })
                .Where(t => t != null).ToArray();
            foreach (var old in reader.chuffLoops ?? new ChuffClipsSimReader.ChuffLoop[0])
            {
                Require(old != null && old.chuffLoop != null, "Copied regular loop is incomplete.");
                var oldTransform = old.chuffLoop.transform;
                Require(oldTransform != reader.transform && oldTransform.IsChildOf(reader.transform),
                    "Refusing to delete a regular loop outside the copied reader's hierarchy.");
                Require(!retained.Any(t => t == oldTransform || t.IsChildOf(oldTransform)),
                    "Copied regular loop contains retained native wet/ash/data objects.");
                obsolete.Add(oldTransform.gameObject);
            }
            Require(obsolete.Distinct().Count() == obsolete.Count,
                "Copied reader has duplicate regular loop objects.");

            var original = reader.regularChuffConfig;
            var regular = new ChuffClipsSimReader.IndividualChuffAudioSourceConfig {
                parent = original.parent,
                chuffFrequencyToMasterVolume = LinearCurve(0, 0, .01f, 0, .10f, 1, 7, 1, 9, 0),
                pitch = original.pitch,
                spatialCurve = new AnimationCurve(original.spatialCurve.keys) {
                    preWrapMode = original.spatialCurve.preWrapMode,
                    postWrapMode = original.spatialCurve.postWrapMode
                },
                spread = original.spread,
                minDistance = original.minDistance,
                maxDistance = original.maxDistance,
                mixerGroup = original.mixerGroup
            };
            var pressureKeys = reader.pressureToVolumeCurve.keys;
            for (int i = 0; i < pressureKeys.Length; i++)
            {
                var key = pressureKeys[i];
                key.value *= IndividualGain;
                key.inTangent *= IndividualGain;
                key.outTangent *= IndividualGain;
                pressureKeys[i] = key;
            }
            var pressureCurve = new AnimationCurve(pressureKeys) {
                preWrapMode = reader.pressureToVolumeCurve.preWrapMode,
                postWrapMode = reader.pressureToVolumeCurve.postWrapMode
            };

            reader.lowPressureClips = banks[0];
            reader.mediumPressureClips = banks[1];
            reader.highPressureClips = banks[2];
            reader.regularChuffConfig = regular;
            reader.pressureToVolumeCurve = pressureCurve;
            reader.chuffLoops = loops;
            // Everything above was validated before mutation. Every obsolete
            // object belongs to this copied reader, never a static donor prefab.
            foreach (var old in obsolete) UnityEngine.Object.DestroyImmediate(old);
            return true;
        }

        private static bool SameBank(ChuffClipsSimReader.OrderedChuffClips[] a,
            ChuffClipsSimReader.OrderedChuffClips[] b)
        {
            return a != null && a.Length == b.Length && a.Select((v, i) =>
                v != null && v.chuffVariations != null && v.chuffVariations.SequenceEqual(b[i].chuffVariations)).All(v => v);
        }

        private static AnimationCurve FrequencyGain(int index)
        {
            switch (index)
            {
                case 0: return LinearCurve(7, 0, 9, 1, 11.5f, 1, 12.8f, 0);
                case 1: return LinearCurve(11.5f, 0, 12.8f, 1, 16.2f, 1, 18, 0);
                case 2: return LinearCurve(16.2f, 0, 18, 1, 23.5f, 1, 26, 0);
                default: return LinearCurve(23.5f, 0, 26, 1, 50, 1);
            }
        }

        // Specify slopes explicitly: Unity's default zero-tangent interpolation
        // can make overlapping amplitude crossfades exceed their intended sum.
        private static AnimationCurve LinearCurve(params float[] xy)
        {
            var keys = new Keyframe[xy.Length / 2];
            for (int i = 0; i < keys.Length; i++)
            {
                float incoming = i == 0 ? 0 : (xy[i * 2 + 1] - xy[i * 2 - 1]) / (xy[i * 2] - xy[i * 2 - 2]);
                float outgoing = i == keys.Length - 1 ? 0 : (xy[i * 2 + 3] - xy[i * 2 + 1]) / (xy[i * 2 + 2] - xy[i * 2]);
                keys[i] = new Keyframe(xy[i * 2], xy[i * 2 + 1], incoming, outgoing);
            }
            return new AnimationCurve(keys) { preWrapMode = WrapMode.ClampForever, postWrapMode = WrapMode.ClampForever };
        }

        private static void Require(bool condition, string message)
        {
            if (!condition) throw new InvalidOperationException(message);
        }
    }
}
