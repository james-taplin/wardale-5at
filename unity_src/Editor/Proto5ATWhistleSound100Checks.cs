// Editor-only behavioral fixture. No production prefab or import-setting writes.
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using CCL.Types;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    const string WhistleFixtureKey100 = "5AT.pre4-whistle-fixture";

    [InitializeOnLoadMethod]
    static void RegisterWhistleFixture100()
    {
        EditorApplication.playModeStateChanged -= WhistleFixtureMode100;
        EditorApplication.playModeStateChanged += WhistleFixtureMode100;
    }

    // PROTO_REVIEW_BUNDLE must name the exact new exported ccl_bundle.
    // PROTO_CHECK_OUT supplies a separate audit output directory.
    public static void CheckWhistleSound100()
    {
        string bundle = Environment.GetEnvironmentVariable("PROTO_REVIEW_BUNDLE");
        if (string.IsNullOrEmpty(bundle) || !File.Exists(bundle))
            throw new InvalidOperationException("Set PROTO_REVIEW_BUNDLE to the exact candidate ccl_bundle.");
        SessionState.SetString(WhistleFixtureKey100 + ".bundle", bundle);
        SessionState.SetString(WhistleFixtureKey100 + ".out", Environment.GetEnvironmentVariable("PROTO_CHECK_OUT") ?? OutPath("reference/cp95_audio_controls/whistle"));
        SessionState.SetBool(WhistleFixtureKey100 + ".active", true);
        SessionState.SetBool(WhistleFixtureKey100 + ".done", false);
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        EditorApplication.isPlaying = true;
    }

    static void WhistleFixtureMode100(PlayModeStateChange state)
    {
        if (state == PlayModeStateChange.EnteredPlayMode && SessionState.GetBool(WhistleFixtureKey100 + ".active", false))
            EditorApplication.delayCall += RunWhistleSound100;
        if (state == PlayModeStateChange.EnteredEditMode && SessionState.GetBool(WhistleFixtureKey100 + ".done", false))
        {
            SessionState.SetBool(WhistleFixtureKey100 + ".done", false);
            int code = SessionState.GetInt(WhistleFixtureKey100 + ".code", 1);
            EditorApplication.delayCall += () => EditorApplication.Exit(code);
        }
    }

    static void RunWhistleSound100()
    {
        var report = new StringBuilder(); int checks = 0, failures = 0;
        Action<bool, string> check = (ok, message) => { checks++; report.AppendLine((ok ? "PASS " : "FAIL ") + message); if (!ok) failures++; };
        GameObject working = null, graph = null; AssetBundle bundle = null; Component controller = null;
        string game = @"B:\SteamLibrary\steamapps\common\Derail Valley";
        string managed = Path.Combine(game, "DerailValley_Data/Managed");
        ResolveEventHandler resolve = (s, e) => {
            foreach (string dir in new[] { managed, Path.Combine(game, "Mods/DVCustomCarLoader") })
            { string p = Path.Combine(dir, new AssemblyName(e.Name).Name + ".dll"); if (File.Exists(p)) return Assembly.LoadFrom(p); }
            return null;
        };
        AppDomain.CurrentDomain.AssemblyResolve += resolve;
        try
        {
            string candidatePath = SessionState.GetString(WhistleFixtureKey100 + ".bundle", "");
            using (var file = File.OpenRead(candidatePath)) using (var hash = System.Security.Cryptography.SHA256.Create())
                report.AppendLine("EXACT BUNDLE " + candidatePath + " SHA256 " + BitConverter.ToString(hash.ComputeHash(file)).Replace("-", "").ToLowerInvariant());
            foreach (string name in new[] { "Assembly-CSharp.dll", "DV.Simulation.dll", "DV.NAudio.dll", "DV.LayeredAudio.dll" }) Assembly.LoadFrom(Path.Combine(managed, name));
            bundle = AssetBundle.LoadFromFile(SessionState.GetString(WhistleFixtureKey100 + ".bundle", ""));
            check(bundle, "exact candidate bundle reopens in native Editor PlayMode");
            var pack = bundle.LoadAllAssets<CustomCarPack>().Single(); pack.AfterImport();
            var sound = pack.Cars.Single(c => c.id == "PROTO5AT").SimAudioPrefab;
            var authored = sound.transform.Find("[sim] Engine/" + OriginalWhistleRootName098);
            check(authored, "exact candidate contains the intended original whistle root");
            ValidateOriginalWhistlePre4(authored.gameObject);
            check(true, "exact candidate orders real-pressure SET_PITCH before independent SET_VOLUME");
            working = Object.Instantiate(authored.gameObject); working.SetActive(false);
            var proxies = working.GetComponentsInChildren(T("CCL.Types.Proxies.Audio.AudioLayerProxy"), true).Cast<Component>().ToArray();
            check(proxies.Length == 2 && proxies.All(p => (float)AudioField098(p, "inertia") == 0), "both body and harmonic use zero event-only audio inertia");
            check(proxies.All(p => ((AudioSource)AudioField098(p, "source")).GetComponent(T("CCL.Types.Proxies.Audio.DopplerProxy"))), "both exact-candidate sources retain native Doppler markers");
            // Explicit native construction, not CCL's unavailable global mapper.
            AudioConstructNative098(working);
            // Bypass moving-world Doppler in this stationary port-contract test;
            // pitch is read directly from AudioSource. Production markers remain.
            foreach (Component d in working.GetComponentsInChildren(T("DV.DopplerEffects.Doppler"), true)) Object.DestroyImmediate(d);
            controller = working.AddComponent(T("DV.Simulation.Controllers.LayeredAudioSimReadersController"));
            // CCL's RefreshChildren helper is an extension method, not a
            // method on the native controller; populate its actual entries
            // from the native component traversal in the same ordered form.
            AudioSet098(controller, "entries", AudioArray098(T("DV.ModularAudioCar.ALayeredAudioSimReader"),
                working.GetComponentsInChildren(T("DV.ModularAudioCar.ALayeredAudioSimReader"), true).Cast<object>().ToArray()));
            var readers = working.GetComponents(T("DV.Simulation.Ports.LayeredAudioPortReader"));
            check(readers.Length == 2 && (string)AudioField098(readers[0], "portId") == OriginalWhistlePressurePort098 && (string)AudioField098(readers[1], "portId") == OriginalWhistlePort098, "explicit native conversion preserves serialized reader order");
            var audio = working.GetComponent(T("LayeredAudio"));
            var layers = ((IEnumerable)AudioField098(audio, "layers")).Cast<object>().ToArray();
            var sources = layers.Select(l => (AudioSource)AudioField098(l, "source")).ToArray();
            graph = new GameObject("Whistle native port contract"); graph.SetActive(false);
            var conn = graph.AddComponent(T("LocoSim.Definitions.SimConnectionDefinition"));
            var definitions = new List<Component>();
            foreach (string id in new[] { "boiler", "exhaust" })
            {
                string name = id == "boiler" ? "PRESSURE" : "WHISTLE_FLOW_NORMALIZED";
                var def = graph.AddComponent(T("LocoSim.Definitions.ConfigurablePortsDefinition")); AudioSet098(def, "ID", id);
                AudioSet098(def, "ports", AudioArray098(T("LocoSim.Definitions.PortDefinition"), NativePortDef(name, "READONLY_OUT")));
                AudioSet098(def, "startingValues", new[] { id == "boiler" ? 22f : 1f }); definitions.Add(def);
            }
            AudioSet098(conn, "executionOrder", AudioArray098(T("LocoSim.Definitions.SimComponentDefinition"), definitions.Cast<object>().ToArray()));
            foreach (string field in new[] { "connections", "portReferenceConnections" })
            { var f = conn.GetType().GetField(field, BF); f.SetValue(conn, Array.CreateInstance(f.FieldType.GetElementType(), 0)); }
            var flow = Activator.CreateInstance(T("LocoSim.Implementations.SimulationFlow"), conn, Activator.CreateInstance(T("LocoSim.Implementations.SimGameParams"), false, false, false, 1f, 1f));
            var ports = ((IEnumerable)AudioField098(flow, "AllPorts")).Cast<object>().ToDictionary(p => (string)AudioField098(p, "id"));
            var init = controller.GetType().GetMethod("Init"); var deinit = controller.GetType().GetMethod("Deinit");
            new GameObject("Whistle fixture listener", typeof(AudioListener));
            working.SetActive(true);
            init.Invoke(controller, new object[] { null, flow });
            check(sources.All(s => Math.Abs(s.pitch - 1) < .0001f && Math.Abs(s.volume - 1) < .0001f), "real ordered native Init keeps an already-held full whistle audible at working pressure");
            foreach (float pressure in new[] { 16f, 11f, 6f, 4f, 2f })
            {
                NativeSet(ports[OriginalWhistlePressurePort098], pressure);
                float expected = OriginalWhistlePitchCurve098().Evaluate((pressure - 1) / 21);
                check(sources.All(s => Math.Abs(s.pitch - expected) < .0001f && Math.Abs(s.volume - 1) < .0001f), "held whistle pressure " + (pressure - 1) + "bar gauge changes only pitch, not pull volume");
            }
            NativeSet(ports[OriginalWhistlePressurePort098], 22f);
            foreach (float pull in new[] { .35f, .70f, .85f, .90f, .95f, 1f })
            {
                NativeSet(ports[OriginalWhistlePort098], pull);
                check(Math.Abs(sources[0].volume - OriginalWhistleVolumeCurve098(.67f).Evaluate(pull)) < .0001f && sources.All(s => Math.Abs(s.pitch - 1) < .0001f), "pull " + pull + " changes volume independently of pressure pitch");
                check(Math.Abs(sources[1].volume - OriginalWhistleOvertoneCurve098().Evaluate(pull)) < .0001f && (pull > .85f || sources[1].volume == 0), "pull " + pull + " obeys top-only harmonic bloom");
                if (pull <= .70f) check(Math.Abs(1.25f * sources[0].volume - .8f * Mathf.Pow(pull, .67f)) < .0002f, "low-pull effective body level remains equal to pre3 at " + pull);
            }
            NativeSet(ports[OriginalWhistlePressurePort098], 1f);
            NativeSet(ports[OriginalWhistlePort098], 0f); // Native exhaust also closes volume at zero steam pressure.
            check(sources.All(s => s.volume == 0 && Math.Abs(s.pitch - OriginalWhistleMinimumPitch098) < .0001f), "terminal zero-pressure/zero-flow event mutes both layers exactly and retains gentle low pitch");
            for (int i = 0; i < 20; i++) NativeSet(ports[OriginalWhistlePort098], 0f);
            check(sources.All(s => s.volume == 0), "unchanged terminal zero requires no more port events or smoothing clock");
            deinit.Invoke(controller, null);
            check(readers.All(r => AudioField098(r, "port") == null), "native Deinit releases both port subscriptions");
            NativeSet(ports[OriginalWhistlePressurePort098], 8f); NativeSet(ports[OriginalWhistlePort098], 1f);
            check(sources.All(s => s.volume == 0), "deinitialized readers do not react to changed simulation ports");
            init.Invoke(controller, new object[] { null, flow });
            float reloaded = OriginalWhistlePitchCurve098().Evaluate(7f / 21);
            check(sources.All(s => s.volume == 1 && Math.Abs(s.pitch - reloaded) < .0001f), "ordered native reinit restores an already-held whistle at its saved lower pressure");
            deinit.Invoke(controller, null);
            foreach (var r in readers.Reverse()) r.GetType().GetMethod("Init").Invoke(r, new object[] { null, flow });
            check(sources.All(s => s.volume == 0), "negative control: reversed Init order really reproduces held-whistle silence");
            foreach (var r in readers) r.GetType().GetMethod("Deinit").Invoke(r, null);
            init.Invoke(controller, new object[] { null, flow });
            check(sources.All(s => s.volume == 1), "correct controller order restores held whistle after the negative control");
            deinit.Invoke(controller, null);
        }
        catch (Exception e) { failures++; report.AppendLine("EXCEPTION " + e); }
        finally
        {
            if (working) Object.DestroyImmediate(working);
            if (graph) Object.DestroyImmediate(graph);
            if (bundle) bundle.Unload(true);
            AppDomain.CurrentDomain.AssemblyResolve -= resolve;
        }
        report.AppendLine("Checks: " + checks + "; failures: " + failures);
        report.AppendLine("Scope: exact exported whistle data, explicitly constructed installed native LayeredAudio/readers/controller/SimulationFlow in Editor PlayMode; ordered Init/Deinit/reinit and real changed/unchanged port events. Native global CCL mapper, moving Doppler, audible quality, full game bootstrap and automatic physics valve/pressure trajectory not claimed.");
        string output = SessionState.GetString(WhistleFixtureKey100 + ".out", ""); Directory.CreateDirectory(output);
        File.WriteAllText(Path.Combine(output, "whistle-native100-checks.txt"), report.ToString());
        SessionState.SetBool(WhistleFixtureKey100 + ".active", false);
        SessionState.SetInt(WhistleFixtureKey100 + ".code", failures == 0 ? 0 : 1);
        SessionState.SetBool(WhistleFixtureKey100 + ".done", true);
        EditorApplication.isPlaying = false;
    }
}
