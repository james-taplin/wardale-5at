// Editor-only review of current cab plaques and protected native fan/burner audio.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    static readonly string[] Burner098Captions = Cab100Captions;

    // Does not exit the Editor, save scenes, or change prefab/material/audio assets.
    // The simulation fixture can call this after completing its native graph checks.
    static void ReviewBurnerAssets098(Action<bool, string> check, string directory)
    {
        Directory.CreateDirectory(directory);
        var previous = SceneManager.GetActiveScene();
        // Headless executeMethod starts with a clean untitled scene; Unity refuses
        // additive creation alongside it. Replace only that empty, unmodified scene.
        bool replaceUntitled = previous.IsValid() && string.IsNullOrEmpty(previous.path) && !previous.isDirty;
        var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,
            replaceUntitled ? NewSceneMode.Single : NewSceneMode.Additive);
        SceneManager.SetActiveScene(scene);
        var created = new List<GameObject>();
        try {
            string prefix = "Assets/_CCL_CARS/PROTO 5AT/PROTO5AT";
            GameObject body = null, interior = null;
            foreach (string suffix in new[] { "_template", "_interior", "_interactables" }) {
                var asset = AssetDatabase.LoadAssetAtPath<GameObject>(prefix + suffix + ".prefab");
                check(asset != null, "burner review source " + suffix + " prefab exists");
                if (!asset) throw new InvalidOperationException("Missing burner review prefab " + suffix);
                var copy = Object.Instantiate(asset); created.Add(copy);
                SceneManager.MoveGameObjectToScene(copy, scene);
                foreach (var group in copy.GetComponentsInChildren<LODGroup>(true)) group.ForceLOD(0);
                foreach (var particle in copy.GetComponentsInChildren<ParticleSystem>(true)) particle.gameObject.SetActive(false);
                foreach (var lamp in copy.GetComponentsInChildren<Light>(true)) lamp.enabled = false;
                if (suffix == "_template") { body = copy; var lod = copy.transform.Find("[interior LOD]"); if (lod) lod.gameObject.SetActive(false); }
                if (suffix == "_interior") interior = copy;
            }
            var plaques = interior.transform.Find("Burner control labels");
            var lodPlaques = body.transform.Find("[interior LOD]/Burner control labels");
            check(plaques && lodPlaques, "native cab and exterior interior-LOD both contain the burner plaques");
            if (!plaques || !lodPlaques) throw new InvalidOperationException("Missing current cab plaque root.");
            var captions = plaques.GetComponentsInChildren<TextMesh>(true);
            var lodCaptions = lodPlaques.GetComponentsInChildren<TextMesh>(true);
            check(captions.Length == Burner098Captions.Length && lodCaptions.Length == Burner098Captions.Length &&
                captions.Select(t => t.text).OrderBy(t => t).SequenceEqual(Burner098Captions.OrderBy(t => t)) &&
                lodCaptions.Select(t => t.text).OrderBy(t => t).SequenceEqual(Burner098Captions.OrderBy(t => t)),
                "exactly twelve correct captions exist in each native visual root");
            check(plaques.GetComponentsInChildren<Collider>(true).Length == 0 && lodPlaques.GetComponentsInChildren<Collider>(true).Length == 0,
                "new plaques are visual-only and introduce no control-blocking colliders");

            var controlNames = new[] { "blower", "atomiser", "oil_burner", "ignition_spray", "feed_pump",
                "brake_release", "cylinder_cocks", "damper", "blowdown", "sander", "", "" };
            var plaqueBounds = new List<Bounds>();
            for (int i = 0; i < Burner098Captions.Length; i++) {
                string caption = Burner098Captions[i];
                var text = captions.Single(t => t.text == caption);
                text.font.RequestCharactersInTexture(text.text, text.fontSize, text.fontStyle);
                var renderer = text.GetComponent<Renderer>();
                var plate = text.transform.parent.Find("Plate").GetComponent<Renderer>();
                var rim = text.transform.parent.Find("Rim").GetComponent<Renderer>();
                // Evaluate text in plaque coordinates, including the horizontal floor plate.
                var bounds = CabPlaqueLocalBounds100(renderer, text.transform.parent);
                check(bounds.size.x > .025f && bounds.size.x <= .143f && bounds.size.y > .003f && bounds.size.y <= .030f,
                    caption + " text fits the 155 x 35 mm plaque; text bounds " + bounds.size);
                check(renderer.sharedMaterial && renderer.sharedMaterial.shader.name == "5AT/Depth Tested Label" &&
                    renderer.shadowCastingMode == ShadowCastingMode.Off && !renderer.receiveShadows,
                    caption + " uses the established depth-tested label material without text shadows");
                var plateBounds = CabPlaqueLocalBounds100(plate, text.transform.parent);
                check(plateBounds.size.x <= .156f && plateBounds.size.y <= .036f &&
                    plate.sharedMaterial.shader.name == "5AT/Dry Interior" && rim.sharedMaterial.shader.name == "5AT/Dry Interior",
                    caption + " has correctly sized matte interior plaque geometry");
                var expanded = rim.bounds; expanded.Expand(.002f);
                plaqueBounds.Add(expanded);
                if (controlNames[i].Length == 0) continue; // Instrument qualifiers, not controls.
                var control = interior.transform.Find("Controls/Control " + controlNames[i]);
                check(control != null, caption + " corresponding physical control exists");
                if (!control) continue;
                Physics.SyncTransforms();
                bool overlaps = control.GetComponentsInChildren<Collider>(true).Any(c => c.enabled && expanded.Intersects(c.bounds));
                check(!overlaps, caption + " plaque does not intersect its control's grab colliders");
                float maximumDistance = controlNames[i] == "sander" || controlNames[i] == "cylinder_cocks" ? .35f : .25f;
                check(Vector3.Distance(rim.bounds.center, control.position) < maximumDistance,
                    caption + " is adjacent to its own control within " + maximumDistance + " m");
                if (controlNames[i] == "sander")
                    check(Vector3.Dot(-text.transform.parent.forward, Vector3.up) > .99f,
                        "SANDER floor plaque faces up behind the pedal");
            }
            for (int i = 0; i < plaqueBounds.Count; i++)
                for (int j = i + 1; j < plaqueBounds.Count; j++)
                    check(!plaqueBounds[i].Intersects(plaqueBounds[j]), Burner098Captions[i] + " and " + Burner098Captions[j] + " plaques do not overlap");

            RenderSettings.ambientMode = AmbientMode.Flat;
            RenderSettings.ambientLight = new Color(.65f, .65f, .65f);
            var light = new GameObject("0.9.8 unsaved cab review key"); created.Add(light);
            var key = light.AddComponent<Light>(); key.type = LightType.Directional;
            key.intensity = 1.05f; key.transform.rotation = Quaternion.Euler(35, -155, 0);
            Capture(Path.Combine(directory, "burner098-backhead.png"), new Vector3(0, 2.75f, -4.45f), new Vector3(0, 2.68f, -2.74f), 0);
            Capture(Path.Combine(directory, "burner098-firing-controls.png"), new Vector3(0, 2.72f, -3.65f), new Vector3(0, 2.63f, -2.74f), 0);
            Capture(Path.Combine(directory, "cab100-low-controls.png"), new Vector3(-.25f, 2.55f, -4.05f), new Vector3(-.10f, 1.83f, -2.90f), 0);
            check(File.Exists(Path.Combine(directory, "burner098-backhead.png")) && File.Exists(Path.Combine(directory, "burner098-firing-controls.png")),
                "two unsaved-scene cab review renders were written for human visual inspection");
            CheckBurnerAudioAssets098(check);
        }
        finally {
            foreach (var item in created) if (item) Object.DestroyImmediate(item);
            if (previous.IsValid() && previous.isLoaded) SceneManager.SetActiveScene(previous);
            if (scene.IsValid() && scene.isLoaded) EditorSceneManager.CloseScene(scene, true);
        }
    }

    static Bounds CabPlaqueLocalBounds100(Renderer renderer, Transform plaque)
    {
        var world = renderer.bounds;
        var local = new Bounds(plaque.InverseTransformPoint(world.center), Vector3.zero);
        for (int x = -1; x <= 1; x += 2)
            for (int y = -1; y <= 1; y += 2)
                for (int z = -1; z <= 1; z += 2)
                    local.Encapsulate(plaque.InverseTransformPoint(world.center + Vector3.Scale(world.extents, new Vector3(x, y, z))));
        return local;
    }

    // Targeted authoring update and review; does not export a bundle or install anything.
    public static void ConfigureAndReviewCabLabels100()
    {
        Loco.Folder = "Assets/_CCL_CARS/PROTO 5AT";
        try { ConfigureBurnerLabels(); }
        catch (Exception error) { Debug.LogException(error); EditorApplication.Exit(1); return; }
        ReviewBurner098();
    }

    static void CheckBurnerAudioAssets098(Action<bool, string> check)
    {
        var sound = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_CCL_CARS/PROTO 5AT/PROTO5AT_Sound.prefab");
        check(sound != null, "native 0.9.8 sound prefab exists");
        if (!sound) throw new InvalidOperationException("Missing locomotive sound prefab.");
        var engine = sound.transform.Find("[sim] Engine");
        foreach (var row in new[] { ("Electric draught fan", "fiveATFanSpeed.OUT", .22f), ("Electric starting burner", "fiveATStarterSound.OUT", .13f) }) {
            var node = engine.Find(row.Item1);
            check(node != null, row.Item1 + " native layered sound exists");
            if (!node) continue;
            var audio = node.GetComponent(T("CCL.Types.Proxies.Audio.LayeredAudioProxy"));
            var reader = node.GetComponent(T("CCL.Types.Proxies.Audio.LayeredAudioPortReaderProxy"));
            var layer = node.GetComponentInChildren(T("CCL.Types.Proxies.Audio.AudioLayerProxy"));
            check(audio && reader && layer, row.Item1 + " retains native layered audio, layer and port-reader components");
            if (!audio || !reader || !layer) continue;
            check(Get<string>(reader, "portId") == row.Item2 && Get<int>(reader, "updateType") == 0,
                row.Item1 + " reads actual powered state " + row.Item2 + " using native volume-and-pitch mode");
            check(Get<int>(audio, "type") == 0 && Get<int>(audio, "audioMixGroup") == 7 &&
                Get<float>(audio, "masterVolume") > 0 && Get<float>(audio, "masterVolume") <= .25f &&
                Math.Abs(Get<float>(audio, "masterVolume") - row.Item3) < .0001f,
                row.Item1 + " is continuous, uses the native Engine mixer and has restrained calibrated gain");
            var source = layer.GetComponent<AudioSource>();
            check(source && source.clip && source.loop && !source.playOnAwake && source.volume == 0 && source.spatialBlend == 1 && source.dopplerLevel == 0,
                row.Item1 + " is a silent-at-rest spatial loop with no Doppler pitch distortion");
            if (source && source.clip) check(source.clip.channels == 1 && source.clip.frequency == 22050 && source.clip.samples == 88200,
                row.Item1 + " original clip is four seconds of 22050 Hz mono audio");
            var data = new SerializedObject(layer);
            var volume = data.FindProperty("volumeCurve").animationCurveValue;
            var pitch = data.FindProperty("pitchCurve").animationCurveValue;
            bool monotonic = true; float lastVolume = -1, lastPitch = -1;
            for (int i = 0; i <= 100; i++) {
                float input = i / 100f, v = volume.Evaluate(input), p = pitch.Evaluate(input);
                monotonic &= v >= -.0001f && v <= 1.001f && v >= lastVolume - .0001f && p > 0 && p >= lastPitch - .0001f;
                lastVolume = v; lastPitch = p;
            }
            check(monotonic && volume.Evaluate(0) == 0 && Math.Abs(volume.Evaluate(1) - 1) < .0001f && Get<bool>(layer, "usePitchCurve"),
                row.Item1 + " volume and pitch rise monotonically; zero powered speed is silent");
        }
    }

    public static void ReviewBurner098()
    {
        string directory = Environment.GetEnvironmentVariable("PROTO_CHECK_OUT") ?? OutPath("build_out/test098/visuals");
        Directory.CreateDirectory(directory);
        var report = new StringBuilder(); int count = 0, failures = 0;
        Action<bool, string> check = (ok, message) => { count++; if (!ok) failures++; report.AppendLine((ok ? "PASS " : "FAIL ") + message); };
        try { ReviewBurnerAssets098(check, directory); }
        catch (Exception error) { failures++; report.AppendLine(error.ToString()); }
        report.AppendLine("Checks: " + count + "; failures: " + failures + ". Authoring assets and Editor renders only; in-game audibility, grabbing and VR remain unverified.");
        File.WriteAllText(Path.Combine(directory, "burner098-visual-checks.txt"), report.ToString());
        EditorApplication.Exit(failures == 0 ? 0 : 1);
    }
}
