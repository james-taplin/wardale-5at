// Editor-only exact-export fan response fixture. Does not change any asset.
using System;
using System.Collections;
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
    const string FanFixtureKey100 = "5AT.pre4-fan-fixture";

    [InitializeOnLoadMethod]
    static void RegisterFanFixture100()
    {
        EditorApplication.playModeStateChanged -= FanFixtureMode100;
        EditorApplication.playModeStateChanged += FanFixtureMode100;
    }

    public static void CheckFanSound100()
    {
        string bundle = Environment.GetEnvironmentVariable("PROTO_REVIEW_BUNDLE");
        if (string.IsNullOrEmpty(bundle) || !File.Exists(bundle))
            throw new InvalidOperationException("Set PROTO_REVIEW_BUNDLE to the exact candidate ccl_bundle.");
        SessionState.SetString(FanFixtureKey100 + ".bundle", bundle);
        SessionState.SetString(FanFixtureKey100 + ".out", Environment.GetEnvironmentVariable("PROTO_CHECK_OUT") ?? OutPath("reference/cp95_audio_controls/fan"));
        SessionState.SetBool(FanFixtureKey100 + ".active", true);
        SessionState.SetBool(FanFixtureKey100 + ".done", false);
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        EditorApplication.isPlaying = true;
    }

    static void FanFixtureMode100(PlayModeStateChange state)
    {
        if (state == PlayModeStateChange.EnteredPlayMode && SessionState.GetBool(FanFixtureKey100 + ".active", false))
            EditorApplication.delayCall += RunFanSound100;
        if (state == PlayModeStateChange.EnteredEditMode && SessionState.GetBool(FanFixtureKey100 + ".done", false))
        {
            SessionState.SetBool(FanFixtureKey100 + ".done", false);
            int code = SessionState.GetInt(FanFixtureKey100 + ".code", 1);
            EditorApplication.delayCall += () => EditorApplication.Exit(code);
        }
    }

    static void RunFanSound100()
    {
        var report = new StringBuilder(); int checks = 0, failures = 0;
        Action<bool, string> check = (ok, text) => { checks++; report.AppendLine((ok ? "PASS " : "FAIL ") + text); if (!ok) failures++; };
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
            string candidatePath = SessionState.GetString(FanFixtureKey100 + ".bundle", "");
            using (var file = File.OpenRead(candidatePath)) using (var hash = System.Security.Cryptography.SHA256.Create())
                report.AppendLine("EXACT BUNDLE " + candidatePath + " SHA256 " + BitConverter.ToString(hash.ComputeHash(file)).Replace("-", "").ToLowerInvariant());
            foreach (string name in new[] { "Assembly-CSharp.dll", "DV.Simulation.dll", "DV.NAudio.dll", "DV.LayeredAudio.dll" }) Assembly.LoadFrom(Path.Combine(managed, name));
            bundle = AssetBundle.LoadFromFile(SessionState.GetString(FanFixtureKey100 + ".bundle", ""));
            check(bundle, "exact candidate bundle opens");
            var pack = bundle.LoadAllAssets<CustomCarPack>().Single(); pack.AfterImport();
            var sound = pack.Cars.Single(c => c.id == "PROTO5AT").SimAudioPrefab;
            var authored = sound.transform.Find("[sim] Engine/Electric draught fan");
            check(authored, "candidate has one powered draught-fan sound root");
            var proxy = authored.GetComponent(T("CCL.Types.Proxies.Audio.LayeredAudioProxy"));
            check(Math.Abs((float)AudioField098(proxy, "masterVolume") - .30f) < .0001f && Convert.ToInt32(AudioField098(proxy, "audioMixGroup")) == 7, "maximum master gain remains .30 on native Engine mixer");
            var layer = authored.GetComponentInChildren(T("CCL.Types.Proxies.Audio.AudioLayerProxy"));
            var source = (AudioSource)AudioField098(layer, "source");
            check(source.clip && source.clip.channels == 1 && source.clip.frequency == 22050 && source.clip.samples == 88200 && source.loop && !source.playOnAwake && source.volume == 0, "accepted four-second mono22050 source remains silent-at-rest looping data");
            check((float)AudioField098(layer, "inertia") == 0 && !(bool)AudioField098(layer, "inertialPitch"), "no event-only layer inertia or volume-derived pitch");
            var volume = (AnimationCurve)AudioField098(layer, "volumeCurve");
            var pitch = (AnimationCurve)AudioField098(layer, "pitchCurve");
            foreach (var point in new[] { new Vector2(0, 0), new Vector2(.1f, .28f), new Vector2(.3f, .62f), new Vector2(.6f, .84f), new Vector2(1, 1) })
                check(Math.Abs(volume.Evaluate(point.x) - point.y) < .0001f, "candidate low-speed volume anchor " + point.x + " -> " + point.y);
            bool monotonic = true; float previousV = -1, previousP = -1;
            for (int i = 0; i <= 1000; i++)
            {
                float input = i / 1000f, v = volume.Evaluate(input), p = pitch.Evaluate(input);
                monotonic &= v >= 0 && v <= 1.0001f && v >= previousV && p >= previousP && Math.Abs(p - (.88f + .27f * input)) < .0001f;
                previousV = v; previousP = p;
            }
            check(monotonic, "complete fan response is monotonic with .88..1.15 pitch and no hard60percent switch");
            working = Object.Instantiate(authored.gameObject); working.SetActive(false);
            AudioConstructNative098(working); // Explicit native construction, not the global CCL mapper.
            foreach (Component d in working.GetComponentsInChildren(T("DV.DopplerEffects.Doppler"), true)) Object.DestroyImmediate(d);
            controller = working.AddComponent(T("DV.Simulation.Controllers.LayeredAudioSimReadersController"));
            AudioSet098(controller, "entries", AudioArray098(T("DV.ModularAudioCar.ALayeredAudioSimReader"),
                working.GetComponentsInChildren(T("DV.ModularAudioCar.ALayeredAudioSimReader"), true).Cast<object>().ToArray()));
            var readers = working.GetComponents(T("DV.Simulation.Ports.LayeredAudioPortReader"));
            check(readers.Length == 1 && (string)AudioField098(readers[0], "portId") == "fiveATFanSpeed.OUT" && Convert.ToInt32(AudioField098(readers[0], "updateType")) == 0, "actual native reader uses powered speed, SET_VOLUME_AND_PITCH");
            source = working.GetComponentInChildren<AudioSource>(true);
            graph = new GameObject("Native fan powered-speed contract"); graph.SetActive(false);
            var conn = graph.AddComponent(T("LocoSim.Definitions.SimConnectionDefinition"));
            var def = graph.AddComponent(T("LocoSim.Definitions.ConfigurablePortsDefinition")); AudioSet098(def, "ID", "fiveATFanSpeed");
            AudioSet098(def, "ports", AudioArray098(T("LocoSim.Definitions.PortDefinition"), NativePortDef("OUT", "READONLY_OUT")));
            AudioSet098(def, "startingValues", new[] { 0f });
            AudioSet098(conn, "executionOrder", AudioArray098(T("LocoSim.Definitions.SimComponentDefinition"), def));
            foreach (string field in new[] { "connections", "portReferenceConnections" })
            { var f = conn.GetType().GetField(field, BF); f.SetValue(conn, Array.CreateInstance(f.FieldType.GetElementType(), 0)); }
            var flow = Activator.CreateInstance(T("LocoSim.Implementations.SimulationFlow"), conn, Activator.CreateInstance(T("LocoSim.Implementations.SimGameParams"), false, false, false, 1f, 1f));
            var port = ((IEnumerable)AudioField098(flow, "AllPorts")).Cast<object>().Single(p => (string)AudioField098(p, "id") == "fiveATFanSpeed.OUT");
            new GameObject("Fan fixture listener", typeof(AudioListener)); working.SetActive(true);
            var init = controller.GetType().GetMethod("Init"); var deinit = controller.GetType().GetMethod("Deinit");
            init.Invoke(controller, new object[] { null, flow });
            check(source.volume == 0 && Math.Abs(source.pitch - .88f) < .0001f, "native Init is silent with the powered-speed port atzero");
            foreach (float speed in new[] { .1f, .25f, .3f, .6f, 1f, .3f })
            {
                NativeSet(port, speed);
                float expected = .3f * volume.Evaluate(speed);
                check(Math.Abs(source.volume - expected) < .0001f && Math.Abs(source.pitch - pitch.Evaluate(speed)) < .0001f, "native powered speed " + speed + " yields calibrated gain/pitch immediately");
                check(source.volume >= .01f, "native source is above its .01 playback threshold already at " + speed);
            }
            check(source.volume < .3f, "returning below full speed also reduces native volume");
            NativeSet(port, 0f);
            check(source.volume == 0 && !source.enabled && !source.isPlaying, "one terminalzero event stops and disables the native source exactly");
            for (int i = 0; i < 20; i++) NativeSet(port, 0f);
            check(source.volume == 0 && !source.enabled, "unchangedzero stays silent without follow-up events");
            deinit.Invoke(controller, null);
            check(AudioField098(readers[0], "port") == null, "native Deinit releases powered-speed subscription");
            NativeSet(port, .3f);
            check(source.volume == 0, "deinitialized sound ignores later powered-speed changes");
            init.Invoke(controller, new object[] { null, flow });
            check(Math.Abs(source.volume - .186f) < .0001f && Math.Abs(source.pitch - .961f) < .0001f, "native reinit at held30percent restores louder low-speed response without a60percent threshold");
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
        report.AppendLine("Scope: exact-export fan definitions and explicitly constructed installed native LayeredAudio/readers/controller/SimulationFlow in Editor PlayMode. Powered-speed response, start/stop and subscription lifecycle tested. No global CCL mapper, audible/cab mix, moving Doppler, true electrical fan simulation trajectory or listening verdict claimed. Raw clip identity is checked separately by the parent exact-bundle audit.");
        string output = SessionState.GetString(FanFixtureKey100 + ".out", ""); Directory.CreateDirectory(output);
        File.WriteAllText(Path.Combine(output, "fan-native100-checks.txt"), report.ToString());
        SessionState.SetBool(FanFixtureKey100 + ".active", false);
        SessionState.SetInt(FanFixtureKey100 + ".code", failures == 0 ? 0 : 1);
        SessionState.SetBool(FanFixtureKey100 + ".done", true);
        EditorApplication.isPlaying = false;
    }
}
