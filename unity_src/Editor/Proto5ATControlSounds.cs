using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    // Native CCL resource aliases are resolved before the control proxies are
    // converted. No game clips are extracted or included in the vehicle bundle.
    // Run before creating exploded prefab copies so those copies inherit sounds.
    static void ConfigureControlSounds()
    {
        Section("Native cab / external control sounds");
        var inventory = new StringBuilder("Prefab\tControl\tClass\tField\tVanilla clip\n");
        int count = 0;
        foreach (var car in new[] { Loco, Tender })
        foreach (string suffix in car.Tender ? new[] { "interactables" } : new[] { "interior", "interactables" })
        {
            string path = car.Folder + "/" + car.Id + "_" + suffix + ".prefab";
            var root = PrefabUtility.LoadPrefabContents(path);
            try
            {
                var controls = root.GetComponentsInChildren(T("CCL.Types.Proxies.Controls.ControlSpecProxy"), true);
                foreach (var control in controls)
                {
                    var aliases = ControlSoundAliases(control);
                    if (aliases.Length == 0) throw new InvalidOperationException("No sound policy for " + path + ": " + control.name);
                    // Idempotent refresh, confined to this control's own grabber.
                    foreach (var old in control.GetComponents(T("CCL.Types.Components.SoundGrabber")).Cast<Component>()
                        .Where(x => new SerializedObject(x).FindProperty("ScriptToAffect").objectReferenceValue == control).ToArray())
                        Object.DestroyImmediate(old);
                    var grabber = Add(control.gameObject, "CCL.Types.Components.SoundGrabber");
                    Set(grabber, "ScriptToAffect", control);
                    SetArraySize(grabber, "Replacements", aliases.Length);
                    for (int i = 0; i < aliases.Length; i++)
                    {
                        string p = "Replacements.Array.data[" + i + "]";
                        RequireAudioAlias(control, aliases[i].field, aliases[i].clip);
                        Set(grabber, p + ".FieldName", aliases[i].field);
                        Set(grabber, p + ".ReplacementName", aliases[i].clip);
                        Set(grabber, p + ".IsArray", false);
                        Set(grabber, p + ".ArrayIndex", 0);
                        inventory.AppendLine(car.Id + "_" + suffix + "\t" + ControlSoundName(control) + "\t" + control.GetType().Name + "\t" + aliases[i].field + "\t" + aliases[i].clip);
                    }
                    // CCL exports the replacement table via its native JSON field.
                    grabber.GetType().GetMethod("OnValidate", BF).Invoke(grabber, null);
                    if (string.IsNullOrEmpty(new SerializedObject(grabber).FindProperty("_json").stringValue))
                        throw new InvalidOperationException("Sound aliases did not serialize: " + control.name);
                    count++;
                }
                PrefabUtility.SaveAsPrefabAsset(root, path);
            }
            finally { PrefabUtility.UnloadPrefabContents(root); }
        }
        // The imported 0.9.1 baseline has 27 cab controls and 16 external
        // controls/openables. A new control must be explicitly reviewed here.
        if (count != 40) throw new InvalidOperationException("Control sound coverage changed: " + count + " (expected 40; cp92 removed three branch fuse switches)");
        File.WriteAllText(Path.Combine(outDir, "control-sound-inventory.tsv"), inventory.ToString());
        Line("40 physical controls/openables use native CCL sound aliases; no new AudioClips or runtime code");
    }

    static string ControlSoundName(Component control)
    {
        // The two sliding windows use a common Slider node under a named mount.
        return control.name == "Slider" ? control.transform.parent.name : control.name;
    }

    static (string field, string clip)[] ControlSoundAliases(Component control)
    {
        string name = ControlSoundName(control), kind = control.GetType().Name;
        bool openable = name.StartsWith("Openable ", StringComparison.Ordinal);
        if (kind == "Screw")
        {
            bool reverser = name == "Control reverser";
            return new[] { ("Drag", reverser ? "LeverDrag_10_MetalSqueak" : "LeverDrag_06_MetalLightSqueak"), ("LimitHit", "LeverLimit_04_MetalMedium") };
        }
        if (kind == "ToggleSwitchProxy")
        {
            string clip = name == "Control battery_breaker" ? "Switch_10_Solid" :
                name.StartsWith("Control fuse_", StringComparison.Ordinal) ? "Switch_05_Solid" :
                name == "Control dynamo" || name == "Control lubricator" || name == "Control compressor" || name == "Control oil_master" ? "LeverNotch_12_DeepMetal" : "Switch_03_Tick";
            return new[] { ("toggle", clip) };
        }
        if (kind == "ButtonProxy") return new[] { ("press", "ButtonClick_02_Push") };
        if (kind == "PullerProxy") return new[] { ("drag", "LeverDrag_08_MetalLightDirt"), ("limitHit", "LeverLimit_03_MountLight") };
        if (kind == "LeverProxy")
        {
            if (openable)
            {
                bool cabDoor = name == "Openable door_L" || name == "Openable door_R" || name == "Openable rear_door";
                return new[] { ("drag", cabDoor ? "LeverDrag_07_MetalHeavyLubricated" : "LeverDrag_08_MetalLightDirt"),
                    ("limitHit", cabDoor ? "LeverLimit_09_Door" : "LeverLimit_08_MetalLight") };
            }
            if (name == "Control handbrake" || name == "Control tender_handbrake")
                return new[] { ("notch", "LeverNotch_12_DeepMetal"), ("drag", "LeverDrag_10_MetalSqueak"), ("limitHit", "LeverLimit_06_MetalHeavy") };
            if (name == "Control headlight_front" || name == "Control wipers")
                return new[] { ("notch", "Switch_03_Tick"), ("drag", "LeverDrag_07_MetalHeavyLubricated"), ("limitHit", "LeverLimit_08_MetalLight") };
            if (name == "Control whistle") return new[] { ("drag", "LeverDrag_06_MetalLightSqueak"), ("limitHit", "LeverLimit_08_MetalLight") };
            return new[] { ("notch", "LeverNotch_04_Tick"), ("drag", "LeverDrag_07_MetalHeavyLubricated"), ("limitHit", "LeverLimit_04_MetalMedium") };
        }
        throw new InvalidOperationException("Unsupported control sound type " + kind + " on " + name);
    }

    static void RequireAudioAlias(Component control, string fieldName, string clip)
    {
        var field = control.GetType().GetField(fieldName, BF);
        if (field == null || field.FieldType != typeof(AudioClip))
            throw new InvalidOperationException(control.GetType().Name + " lacks native AudioClip field " + fieldName);
        var names = (ISet<string>)T("CCL.Types.Components.SoundGrabber").GetField("SoundNames", BF).GetValue(null);
        if (!names.Contains(clip)) throw new InvalidOperationException("Unknown CCL vanilla sound " + clip);
    }

    // Run after export: validates the serialized player-bundle aliases, native
    // JSON recovery and the installed CCL grabber's actual field replacement.
    // This fixture cannot establish how loud/pleasant the result sounds in game.
    public static void CheckControlSounds()
    {
        // The native grabber uses deferred Destroy for cleanup. Run the actual
        // method in a blank Play Mode scene, rather than changing its code or
        // generating edit-mode destruction errors. SessionState survives the
        // normal domain reload; no project settings are changed.
        if (EditorApplication.isPlaying) { CheckControlSoundsInPlayMode(); return; }
        // executeMethod runs during startup; scene managers may not exist yet.
        // Create the test scene only from a normal Editor update.
        EditorApplication.update -= StartControlSoundFixture;
        EditorApplication.update += StartControlSoundFixture;
    }

    static void StartControlSoundFixture()
    {
        if (EditorApplication.isCompiling || EditorApplication.isUpdating) return;
        EditorApplication.update -= StartControlSoundFixture;
        UnityEditor.SceneManagement.EditorSceneManager.NewScene(UnityEditor.SceneManagement.NewSceneSetup.EmptyScene,
            UnityEditor.SceneManagement.NewSceneMode.Single);
        SessionState.SetBool("PROTO5AT.SoundFixturePending", true);
        ScheduleControlSoundFixture();
        EditorApplication.isPlaying = true;
    }

    [InitializeOnLoadMethod]
    static void ScheduleControlSoundFixture()
    {
        if (!SessionState.GetBool("PROTO5AT.SoundFixturePending", false)) return;
        EditorApplication.update -= ResumeControlSoundFixture;
        EditorApplication.update += ResumeControlSoundFixture;
    }

    static void ResumeControlSoundFixture()
    {
        if (!EditorApplication.isPlaying) return;
        EditorApplication.update -= ResumeControlSoundFixture;
        SessionState.EraseBool("PROTO5AT.SoundFixturePending");
        EditorApplication.delayCall += CheckControlSoundsInPlayMode;
    }

    static void CheckControlSoundsInPlayMode()
    {
        string output = Environment.GetEnvironmentVariable("PROTO_SOUND_CHECK_OUT") ?? OutPath("reference/cp57_sounds/native-checks");
        string bundlePath = Environment.GetEnvironmentVariable("PROTO_REVIEW_BUNDLE") ?? OutPath("build_out/release091_uv2/Wardale 5AT/ccl_bundle");
        Directory.CreateDirectory(output);
        var report = new StringBuilder(); int checks = 0, code = 0;
        Action<bool, string> check = (ok, text) => { checks++; report.AppendLine((ok ? "PASS " : "FAIL ") + text); if (!ok) code = 1; };
        string game = @"B:\SteamLibrary\steamapps\common\Derail Valley", managed = Path.Combine(game, "DerailValley_Data/Managed"), ccl = Path.Combine(game, "Mods/DVCustomCarLoader");
        ResolveEventHandler resolver = (s, e) => {
            foreach (string dir in new[] { managed, ccl, Path.Combine(managed, "UnityModManager") }) {
                string p = Path.Combine(dir, new AssemblyName(e.Name).Name + ".dll"); if (File.Exists(p)) return Assembly.LoadFrom(p);
            }
            string installed = Directory.GetFiles(Path.Combine(game, "Mods"), new AssemblyName(e.Name).Name + ".dll", SearchOption.AllDirectories).FirstOrDefault();
            if (installed != null) return Assembly.LoadFrom(installed);
            return null;
        };
        AppDomain.CurrentDomain.AssemblyResolve += resolver;
        AssetBundle bundle = null; var temporaryClips = new List<AudioClip>();
        try
        {
            Assembly.LoadFrom(Path.Combine(managed, "Assembly-CSharp.dll"));
            Assembly.LoadFrom(Path.Combine(ccl, "CCL.Importer.dll"));
            report.AppendLine("Candidate serialization checked separately: " + bundlePath);
            check(Application.isPlaying, "native resource hydration executes in an isolated blank Play Mode scene");
            var sourcePath = AssetDatabase.FindAssets("t:CustomCarPack", new[] { "Assets/_CCL_CARS/PROTO 5AT" })
                .Select(AssetDatabase.GUIDToAssetPath).Single();
            var pack = AssetDatabase.LoadAssetAtPath<CCL.Types.CustomCarPack>(sourcePath); pack.AfterImport();
            report.AppendLine("Behavior fixture uses generated source pack: " + sourcePath);
            foreach (var car in pack.Cars) foreach (var variant in car.liveries) variant.AfterImport();
            // The export's top-level asset list contains the pack, not all of
            // its prefab dependencies. Follow the actual native pack graph.
            var prefabs = pack.Cars.SelectMany(c => c.liveries).SelectMany(v => new[] {
                (prefab: v.interiorPrefab, exploded: false),
                (prefab: v.externalInteractablesPrefab, exploded: false),
                (prefab: v.explodedInteriorPrefab, exploded: true),
                (prefab: v.explodedExternalInteractablesPrefab, exploded: true)
            }).Where(p => p.prefab).ToArray();
            var processor = T("CCL.Importer.Processing.GrabberProcessor");
            var processSounds = processor.GetMethod("ProcessGrabberOnPrefab", BF).MakeGenericMethod(
                T("CCL.Types.Components.SoundGrabber"), typeof(AudioClip));
            var cache = processor.GetField("s_soundCache", BF).GetValue(null);
            var cacheField = cache.GetType().GetField("_cachedResources", BF);
            object previousCache = cacheField.GetValue(cache);
            var clips = new Dictionary<string, AudioClip>();
            // Temporary zero-sample markers verify identity replacement only.
            // They are never saved, exported or used for listening evidence.
            foreach (string name in (ISet<string>)T("CCL.Types.Components.SoundGrabber").GetField("SoundNames", BF).GetValue(null)) {
                var clip = AudioClip.Create("fixture " + name, 1, 1, 8000, false); clips.Add(name, clip); temporaryClips.Add(clip);
            }
            cacheField.SetValue(cache, clips);
            try
            {
                int count = 0, explodedCount = 0;
                foreach (var entry in prefabs)
                {
                    var prefab = entry.prefab;
                    // Protect the serialized export data from any Editor
                    // OnValidate callback fired while a prefab is cloned.
                    var sourceJson = new Dictionary<string,string>();
                    foreach (Component grabber in prefab.GetComponentsInChildren(T("CCL.Types.Components.SoundGrabber"), true))
                    {
                        string path = AnimationUtility.CalculateTransformPath(grabber.transform, prefab.transform);
                        sourceJson.Add(path, new SerializedObject(grabber).FindProperty("_json").stringValue);
                        grabber.GetType().GetMethod("AfterImport").Invoke(grabber, null);
                    }
                    var holder = new GameObject("Inactive native sound fixture"); holder.SetActive(false);
                    var clone = Object.Instantiate(prefab, holder.transform);
                    try
                    {
                        var controls = clone.GetComponentsInChildren(T("CCL.Types.Proxies.Controls.ControlSpecProxy"), true).Cast<Component>().ToArray();
                        foreach (var control in controls)
                        {
                            var all = control.GetComponents(T("CCL.Types.Components.SoundGrabber")).Cast<Component>().ToArray();
                            check(all.Length == 1, prefab.name + "/" + ControlSoundName(control) + " has one alias table");
                            if (all.Length != 1) continue;
                            var grabber = all[0];
                            string path = AnimationUtility.CalculateTransformPath(grabber.transform, clone.transform);
                            var json = new SerializedObject(grabber); json.FindProperty("_json").stringValue = sourceJson[path];
                            json.ApplyModifiedPropertiesWithoutUndo();
                            check((Object)grabber.GetType().GetMethod("GetScript").Invoke(grabber, null) == control, control.name + " alias target is its own control");
                            // Mirrors the native bundle lifecycle (JSON fields
                            // are authoritative, not editor-only array contents).
                            grabber.GetType().GetField("Replacements", BF).SetValue(grabber, Array.CreateInstance(T("CCL.Types.ResourceReplacement"), 0));
                            grabber.GetType().GetMethod("AfterImport").Invoke(grabber, null);
                            var rows = (IList)grabber.GetType().GetField("Replacements", BF).GetValue(grabber);
                            var expected = ControlSoundAliases(control);
                            check(rows.Count == expected.Length, control.name + " native JSON restores complete audio table");
                            foreach (var alias in expected)
                            {
                                bool found = rows.Cast<object>().Any(r => (string)r.GetType().GetField("FieldName").GetValue(r) == alias.field && (string)r.GetType().GetField("ReplacementName").GetValue(r) == alias.clip);
                                check(found, control.name + " resolves " + alias.field + " to " + alias.clip);
                            }
                            if (entry.exploded) explodedCount++; else count++;
                        }
                        // Invoke only the native sound stage. Unrelated mesh
                        // and material grabbers need a running game resource
                        // cache and are outside this sound fixture's scope.
                        processSounds.Invoke(null, new object[] { clone, cache });
                        foreach (var control in controls)
                        foreach (var alias in ControlSoundAliases(control))
                            check((Object)control.GetType().GetField(alias.field, BF).GetValue(control) == clips[alias.clip], control.name + " actual installed grabber fills " + alias.field);
                    }
                    finally { Object.DestroyImmediate(holder); }
                }
                check(count == 40, "all 40 primary physical controls / openables covered");
                check(explodedCount == 40, "all 40 exploded-copy physical controls / openables retain native sounds");
            }
            finally { cacheField.SetValue(cache, previousCache); }
        }
        catch (Exception e) { code = 1; report.AppendLine(e.ToString()); }
        finally {
            if (bundle) bundle.Unload(true);
            foreach (var clip in temporaryClips) Object.DestroyImmediate(clip);
            AppDomain.CurrentDomain.AssemblyResolve -= resolver;
        }
        report.AppendLine("Checks: " + checks + "; exit code: " + code);
        report.AppendLine("Native CCL alias hydration/replacement; no in-game listening, VR or volume acceptance claim.");
        File.WriteAllText(Path.Combine(output, "control-sound-checks.txt"), report.ToString());
        EditorApplication.Exit(code);
    }
}
