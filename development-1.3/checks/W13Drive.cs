using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using CCL.Types;
using UnityEngine;
using Object = UnityEngine.Object;

/// <summary>What is looked at once both vehicles are loaded: links, licence, paints, and a drive with the game's own simulation.</summary>
public static partial class W13Rehearsal
{
    static object flow;
    /// <summary>Stand-ins for what CCL borrows from the game's own steam locomotives: the sight glass and the exhaust sound player.</summary>
    static void Steam()
    {
        Cups();
        Lend("CCL.Importer.QuickAccess+Materials", "s_sightGlassS060", new Material(Shader.Find("Standard")) { name = "sight glass" }); var reader = T(game, "DV.ModularAudioCar.ChuffClipsSimReader"); var layered = Array.Find(AppDomain.CurrentDomain.GetAssemblies(), a => a.GetName().Name == "DV.LayeredAudio").GetType("LayeredAudio", true);
        LayeredAudioStub = layered; foreach (string who in new[] { "s_audioS282", "s_audioS060" })
        {
            var prefab = Dummy(who); var at = new GameObject("[sim] Engine").transform; at.SetParent(prefab.transform, false); var chuff = new GameObject("SteamChuff"); chuff.transform.SetParent(at, false); chuff.AddComponent(reader);
            Lend("CCL.Importer.Processing.ObjectInstancerProcessor", who, prefab); if (who == "s_audioS282") foreach (var v in Enum.GetValues(T(typeof(CustomCarPack).Assembly, "CCL.Types.Proxies.Audio.DVAudioMixerGroup"))) ((IDictionary)T(ccl, "CCL.Importer.AudioHelpers").GetField("s_mixerGroups", All).GetValue(null))[v] = null;
        }
    }
    /// <summary>The hooter as the game gets it: four layers, steam before the note, silence when shut, and a pitch that rises with the pull.</summary>
    static void Hooter()
    {
        var player = Loco.Sounds.GetComponentsInChildren(LayeredAudioStub, true).Single(c => c.name == "Original 5AT single bell hooter"); var layers = ((IEnumerable)Get(player, "layers")).Cast<object>().ToArray(); float At(int i, string curve, float x) => ((AnimationCurve)Get(layers[i], curve)).Evaluate(x);
        string clips = string.Join(" ", layers.Select(l => ((AudioSource)Get(l, "source")).clip.name)); Test(clips == "5at_hooter_note_loop 5at_hooter_overtone_loop 5at_hooter_steam_loop 5at_hooter_speak_loop" && layers.All(l => ((AudioSource)Get(l, "source")).loop) && layers.Select(l => Get(l, "source")).Distinct().Count() == 4, "the hooter has its four sounds, each on a player of its own", clips);
        Test(Enumerable.Range(0, 4).All(i => At(i, "volumeCurve", 0) == 0) && At(2, "volumeCurve", .015f) > .25f && At(0, "volumeCurve", .015f) < .06f && At(1, "volumeCurve", .85f) < .01f && At(1, "volumeCurve", 1) > .95f && layers.All(l => (float)Get(l, "inertia") == 0), "the hooter is silent when shut, steam comes before the note", "");
        var pitch = new List<float>(); foreach (float pull in new[] { .05f, .3f, .6f, 1 }) { In("whistle.EXT_IN", pull); Go(.5f); pitch.Add(V("fiveATHooterPitch.MUL_OUT") / 22); } var bend = pitch.Select(x => At(0, "pitchCurve", x)).ToArray();
        Test(bend.Zip(bend.Skip(1), (a, b) => b > a).All(x => x) && bend[0] > .87f && bend[3] > .985f && bend[3] <= 1, "the hooter's pitch rises with the pull", string.Join(", ", bend.Select(x => F(450 * x, "F0"))) + " Hz at " + F(Bar) + " bar"); var ports = player.GetComponents<MonoBehaviour>().Where(m => m.GetType().Name == "LayeredAudioPortReader").Select(m => (string)Get(m, "portId")).ToArray();
        Test(ports.SequenceEqual(new[] { "fiveATHooterPitch.MUL_OUT", "fiveATHooterDrive.MUL_OUT" }) && ports.All(port.ContainsKey), "the hooter reads pitch first and loudness second", string.Join(" ", ports)); In("whistle.EXT_IN", 0); Go(.5f); Test(V("fiveATHooterDrive.MUL_OUT") == 0, "the hooter falls silent when the handle is let go", "");
    }
    /// <summary>The editor cannot copy the settings of the game's own exhaust player, so the copy gets them here; in the game the copy keeps them.</summary>
    static void Exhaust(Component c)
    {
        var reader = c.GetType(); var layered = LayeredAudioStub; GameObject Child(string n) { var g = new GameObject(n); g.transform.SetParent(c.transform, false); return g; } var loop = reader.GetNestedType("ChuffLoop"); var config = reader.GetNestedType("IndividualChuffAudioSourceConfig"); var clips = reader.GetNestedType("OrderedChuffClips"); var line = AnimationCurve.Linear(0, 0, 1, 1);
        Array Loops(string kind, params int[] rates) { var a = Array.CreateInstance(loop, rates.Length); for (int i = 0; i < rates.Length; i++) { var l = Child(rates[i] + kind).AddComponent(layered); Set(l, "layers", Array.CreateInstance(layered.GetNestedType("Layer"), 0)); var o = Activator.CreateInstance(loop); Set(o, "chuffLoop", l); Set(o, "chuffFrequencyToMasterVolume", line); a.SetValue(o, i); } return a; }
        object Config(string n) { var o = Activator.CreateInstance(config); Set(o, "parent", Child(n).transform); Set(o, "chuffFrequencyToMasterVolume", line); Set(o, "spatialCurve", line); return o; } Array Bank() { var a = Array.CreateInstance(clips, 4); for (int i = 0; i < 4; i++) { var o = Activator.CreateInstance(clips); Set(o, "chuffVariations", new AudioClip[0]); a.SetValue(o, i); } return a; }
        foreach (string n in new[] { "lowPressureClips", "mediumPressureClips", "highPressureClips" }) Set(c, n, Bank()); foreach (string n in new[] { "waterChuffClips", "ashChuffClips" }) Set(c, n, new AudioClip[0]); Set(c, "regularChuffConfig", Config("regular")); Set(c, "waterChuffConfig", Config("water")); Set(c, "ashChuffConfig", Config("ash")); Set(c, "pressureToVolumeCurve", AnimationCurve.Linear(1, 0, 14, 1)); Set(c, "chuffLoops", Loops("ChuffsPerSecond", 3, 6)); Set(c, "waterChuffLoops", Loops("Water", 3)); Set(c, "ashChuffLoops", Loops("Ash", 3));
    }
    static Type LayeredAudioStub; static Type Anywhere(string n) => AppDomain.CurrentDomain.GetAssemblies().Select(a => a.GetType(n, false)).FirstOrDefault(t => t != null) ?? throw new Exception("no type " + n);
    static void Cups() { foreach (string n in new[] { "s_oilingPointCupOnly", "s_oilingPointCupPipe", "s_oilingPointCupWall" }) Lend("CCL.Importer.Processing.OilingPointsProcessor", n, Dummy(n, new[] { "DV.Util.PositionSyncConsumer", "DV.Simulation.Ports.InteractablePortFeeder", "DV.Simulation.Ports.OilingPointPortFeederReader", "DV.Simulation.Ports.IndicatorPortReader", "LayeredAudioPortReader" }.Select(t => T2(t)).ToArray())); }
    static Type T2(string n) { foreach (var a in AppDomain.CurrentDomain.GetAssemblies()) { Type[] all; try { all = a.GetTypes(); } catch (ReflectionTypeLoadException e) { all = e.Types; } var t = all.FirstOrDefault(x => x != null && x.Name == n.Split('.').Last() && typeof(Component).IsAssignableFrom(x)); if (t != null) return t; } throw new Exception("no part " + n); }
    /// <summary>The 5AT's own library does its work exactly as the mod manager would ask it to.</summary>
    static void Helper()
    {
        Exhaust(Loco.Sounds.GetComponentInChildren(T(game, "DV.ModularAudioCar.ChuffClipsSimReader"), true));
        helper = Assembly.Load(File.ReadAllBytes(Path.Combine(Mod, "Wardale5ATPaints.dll"))); var list = (IList)T(ccl, "CCL.Importer.CarManager").GetField("CustomCarTypes", All).GetValue(null); foreach (var v in vehicles) { Set(v.Type, "id", v.Car.id); Set(v.Type, "audioPrefab", v.Sounds); list.Add(v.Type); } foreach (var v in vehicles) { var p = v.Type.GetType().GetField("SimAudioPrefab", All); if (p != null) p.SetValue(v.Type, v.Sounds); }
        var entry = Entry("PROTO5AT", Mod); foreach (string n in new[] { "Burner", "OriginalAudio" }) { bool ok = (bool)T(helper, "Wardale5AT." + n).GetMethod("Install").Invoke(null, new[] { entry }); Test(ok, "the 5AT's own " + n + " part installs", ok ? "" : string.Join(" | ", story.Cast<string>().Where(x => x.Contains("5AT")).ToArray())); } Errors("nothing complains about the 5AT's own library");
    }

    static string Where(Component c) { var s = c.name; for (var t = c.transform.parent; t; t = t.parent) s = t.name + "/" + s; return s; }
    static void Inspect()
    {
        foreach (var v in vehicles) { var left = v.Made.Where(p => p).SelectMany(p => p.GetComponentsInChildren<MonoBehaviour>(true)).Where(m => m && m.GetType().Assembly == typeof(CustomCarPack).Assembly).GroupBy(m => m.GetType().Name).Select(g => g.Key + " x" + g.Count()).OrderBy(x => x).ToArray(); Say("      " + v.Car.id + " parts that stay CCL's own: " + string.Join(", ", left)); }
        var controller = Loco.Body.GetComponentInChildren(T(game, "DV.Simulation.Cars.SimController"), true); Test(controller, "the game's simulation controller is there"); Say("      not used by this loco: " + string.Join(", ", Fields(controller.GetType()).Where(f => typeof(Object).IsAssignableFrom(f.FieldType) && !(f.GetValue(controller) as Object)).Select(f => f.Name).ToArray()));
        var controls = (Component)Get(controller, "controlsOverrider"); Say("      controls this loco does not have: " + string.Join(", ", Fields(controls.GetType()).Where(f => typeof(Component).IsAssignableFrom(f.FieldType) && !(f.GetValue(controls) as Object)).Select(f => f.Name).ToArray()));
        foreach (var v in vehicles) foreach (var p in v.Made.Where(p => p)) foreach (var c in p.GetComponents<MonoBehaviour>()) { var f = Fields(c.GetType()).FirstOrDefault(x => x.Name == "entries"); if (f != null && f.GetValue(c) is IList l) { int gone = l.Cast<object>().Count(x => !(x as Object)); if (gone > 0) Test(false, c.GetType().Name + " has " + gone + " lost entries"); else Say("      " + p.name.Replace("(Clone)", "") + ": " + c.GetType().Name + " " + l.Count); } }
        foreach (var v in vehicles)
        {
            var made = v.Made.Where(p => p).ToArray(); var c = v.Body.GetComponentInChildren(T(game, "DV.Simulation.Cars.SimController"), true); if (!c) { Say("      " + v.Car.id + " has no simulation"); continue; } var definition = (Component)Get(c, "connectionsDefinition"); if (!definition) { Say("      " + v.Car.id + " has no simulation"); continue; }
            var order = ((Array)Get(definition, "executionOrder")).Cast<object>().ToArray(); int twice = order.Length - order.Distinct().Count(); Test(order.All(x => x as Object) && twice == 0, v.Car.id + ": " + order.Length + " simulation parts in order", twice > 0 ? twice + " listed twice" : ""); errors.Clear(); var f = Flow(definition); Errors(v.Car.id + ": the game builds the simulation"); if (v == Loco) flow = f;
            var ports = new HashSet<string>(((IEnumerable)Get(f, "AllPorts")).Cast<object>().Select(p => (string)Get(p, "id"))); var fuses = new HashSet<string>(((IEnumerable)Get(f, "AllFuses")).Cast<object>().Select(p => (string)Get(p, "id"))); int used = 0; var unknown = new List<string>();
            foreach (var m in made.SelectMany(p => p.GetComponentsInChildren<MonoBehaviour>(true)).Where(m => m)) foreach (var g in Fields(m.GetType())) { string kind = g.GetCustomAttributes().Select(a => a.GetType().Name).FirstOrDefault(n => n == "PortIdAttribute" || n == "FuseIdAttribute"); if (kind == null) continue; var x = g.GetValue(m); foreach (string id in x is string s ? new[] { s } : x as IEnumerable<string> ?? new string[0]) { if (string.IsNullOrEmpty(id)) continue; used++; if (!(kind == "PortIdAttribute" ? ports : fuses).Contains(id)) unknown.Add(m.GetType().Name + " on " + Where(m) + ": " + id); } }
            Test(unknown.Count == 0, v.Car.id + ": " + used + " addresses used by the converted parts all exist (" + ports.Count + " ports, " + fuses.Count + " fuses)", string.Join("\n        ", unknown.Take(20).ToArray())); Dump(v.Car.id, definition, f);
        }
    }
    static object Flow(Component definition) => Activator.CreateInstance(T(sim, "LocoSim.Implementations.SimulationFlow"), definition, Activator.CreateInstance(T(sim, "LocoSim.Implementations.SimGameParams"), true, true, true, 1f, 1f));
    /// <summary>The whole simulation as text: every part with its settings, ports, and what feeds it.</summary>
    static void Dump(string who, Component definition, object f)
    {
        var s = new System.Text.StringBuilder(); foreach (Component d in (Array)Get(definition, "executionOrder")) s.AppendLine(Get(d, "ID") + "\t" + d.GetType().Name + "\t" + System.Text.RegularExpressions.Regex.Replace(JsonUtility.ToJson(d), "\"instanceID\":\\s*-?\\d+", "\"link\":1"));
        s.AppendLine("== connections"); foreach (var c in (Array)Get(definition, "connections")) s.AppendLine(Get(c, "fullPortIdOut") + " -> " + Get(c, "fullPortIdIn")); s.AppendLine("== references"); foreach (var c in (Array)Get(definition, "portReferenceConnections")) s.AppendLine(Get(c, "portReferenceId") + " <- " + Get(c, "portId"));
        s.AppendLine("== ports"); foreach (var p in (IEnumerable)Get(f, "AllPorts")) s.AppendLine(Get(p, "id") + "\t" + Get(p, "type") + "\t" + Get(p, "valueType") + "\t" + Get(p, "Value")); s.AppendLine("== fuses"); foreach (var p in (IEnumerable)Get(f, "AllFuses")) s.AppendLine(Get(p, "id") + "\t" + Get(p, "State")); File.WriteAllText(Environment.GetEnvironmentVariable("W13_REPORT") + "." + who + ".txt", s.ToString());
    }

    // ------------------------------------------------------------------ driving, with the game's own simulation
    static Dictionary<string, object> port, fuse; static MethodInfo tick; static float clock, speed, wheel, load, bank, drain; static bool rolling, coupled = true; static float Bank; const float Radius = .94f;
    static float climb; static bool wet;
    /// <summary>What the three driven axles of five can hold, by the game's own rule: grip falls with the gradient, and on soaked rails to half, which the sander brings back to three quarters. Dry rails are without sand.</summary>
    static float Grip(float grade, bool soaked) => 80300 * 9.81f * 3 / 5 * .31005773f * (1 - 5 * Mathf.Atan(grade) * Mathf.Rad2Deg / 90) * (soaked ? .75f : 1);
    /// <summary>What the tender holds. In the game its own simulation passes this on to the engine.</summary>
    static readonly Dictionary<string, float> supply = new Dictionary<string, float>();
    static float V(string id) => (float)Get(port[id], "Value");
    static void In(string id, float v) => Call(port[id].GetType(), "ExternalValueUpdate", port[id], v);
    static void Fuse(string id, bool on) => Call(fuse[id].GetType(), "ChangeState", fuse[id], on);
    static bool Lit(string id) => (bool)Get(fuse[id], "State");
    static void Begin(object saved = null)
    {
        var c = Loco.Body.GetComponentInChildren(T(game, "DV.Simulation.Cars.SimController"), true); flow = Flow((Component)Get(c, "connectionsDefinition")); port = ((IEnumerable)Get(flow, "AllPorts")).Cast<object>().ToDictionary(p => (string)Get(p, "id")); fuse = ((IEnumerable)Get(flow, "AllFuses")).Cast<object>().ToDictionary(p => (string)Get(p, "id")); tick = flow.GetType().GetMethod("Tick", All); clock = speed = wheel = load = 0; rolling = false; foreach (string t in new[] { "tenderCoal", "tenderWater" }) supply[t] = V(t + ".CAPACITY"); drain = 0; if (Bank == 0) { var own = Tender.Body.GetComponentInChildren(T(game, "DV.Simulation.Cars.SimController"), true); var f = Flow((Component)Get(own, "connectionsDefinition")); foreach (var p in (IEnumerable)Get(f, "AllPorts")) if ((string)Get(p, "id") == "fiveATCharge.CAPACITY") Bank = (float)Get(p, "Value"); } bank = Bank;
        if (saved != null) Call(flow.GetType(), "SetSaveStateData", flow, saved); In("fiveATLightSupply.TENDER_PRESENT", 1);
    }
    /// <summary>Lets the simulation run, with a train on level track if one is given, feeding speed and supplies back the way the game does.</summary>
    static bool Go(float seconds, Func<bool> until = null, float step = .02f)
    {
        for (float t = 0; t < seconds; t += step)
        {
            if (until != null && until()) return true; if (rolling) { float weight = 159800, grip = Grip(climb, wet), force = Mathf.Clamp(V("traction.TORQUE_IN") / Radius, -grip, grip), mass = weight + load, drag = mass * 9.81f * (.0018f + climb) + 7 * speed * speed; speed = Mathf.Max(0, speed + (force - (speed > 0 || force > drag ? drag : force)) / mass * step); }
            foreach (string s in new[] { "tenderCoal", "tenderWater" }) { float left = supply[s] = Mathf.Max(0, supply[s] - V(s + ".CONSUME_EXT_IN")); In(s + ".CONSUME_EXT_IN", 0); Set(port[s + ".AMOUNT"], "value", left); Set(port[s + ".NORMALIZED"], "value", left / V(s + ".CAPACITY")); }
            if (coupled) { float a = V("fiveATCharge.AMOUNT"), ca = V("fiveATCharge.CAPACITY"), move = (bank / Bank - a / ca) * ca * Bank / (ca + Bank); move = Mathf.Sign(move) * Mathf.Min(Mathf.Abs(move), Mathf.Lerp(.02f, .1f, Mathf.Abs(bank / Bank - a / ca)) * step); bank -= move; if (move > 0) In("fiveATCharge.REFILL_EXT_IN", move); else In("fiveATCharge.CONSUME_EXT_IN", -move); if (drain > 0) In("fiveATCharge.CONSUME_EXT_IN", drain * step / 1e6f); }
            wheel = speed; In("traction.FORWARD_SPEED_EXT_IN", speed); In("traction.WHEEL_RPM_EXT_IN", wheel / (2 * Mathf.PI * Radius) * 60); In("traction.WHEEL_SPEED_KMH_EXT_IN", wheel * 3.6f); tick.Invoke(flow, new object[] { step }); clock += step;
        }
        var odd = port.Where(p => float.IsNaN(V(p.Key)) || float.IsInfinity(V(p.Key))).Select(p => p.Key).ToArray(); if (odd.Length > 0) Test(false, "impossible values", string.Join(", ", odd)); return until != null && until();
    }
    static string F(float v, string f = "F1") => v.ToString(f, System.Globalization.CultureInfo.InvariantCulture); static string State => ((int)V("oilValve.STATE")) + (V("firebox.FIRE_ON") > .5f ? " lit" : " out") + (V("oilValve.MAIN_ENABLE") > .5f ? " main" : ""); static float Bar => V("boiler.PRESSURE") - 1;
    static void Burner() { In("firebox.IGNITION_EXT_IN", 1); }

    /// <summary>The printed starting procedure, from cold to a proved main flame.</summary>
    static bool Start(bool talk)
    {
        Fuse("fiveATFuse.MAIN", true); In("fiveATOilSupply.MASTER", 1); In("damper.EXT_IN", 1); In("blower.EXT_IN", .5f); Go(2); Burner(); Go(1); bool purge = V("oilValve.STATE") == 1; bool ran = Go(20, () => V("oilValve.STATE") == 3); float lit = clock;
        bool three = Go(900, () => Bar >= 3); float at3 = clock; if (talk) { Test(purge && ran, "cold start: purge, ignition and a proved starter flame", F(lit) + " s, " + State); Test(three && at3 < 420, "steam to 3 bar on the starter", F(at3) + " s, battery " + F(V("fiveATCharge.NORMALIZED") * 100) + "%"); }
        In("atomizerValve.EXT_IN", 1); In("oilValve.EXT_IN", .3f); bool main = Go(30, () => V("oilValve.MAIN_ENABLE") > .5f && V("oilBurner.STOKING_NORMALIZED") > 0); Go(12); Burner(); Go(3); bool alone = V("oilValve.STATE") == 0 && V("firebox.FIRE_ON") > .5f && V("oilValve.MAIN_ENABLE") > .5f;
        if (talk) Test(main && alone, "the main burner lights, and stays lit when the starter is switched off", State); In("dynamoControl.EXT_IN", 1); return main && alone;
    }
    /// <summary>What it can pull: at a held speed with the best cut-off, and up a hill or along the level with a train, firing and feeding as a driver would. For the catalogue page.</summary>
    static void Pull(string part)
    {
        void Hot() { Begin(); rolling = false; speed = load = climb = 0; wet = false; Start(false); In("oilValve.EXT_IN", .75f); In("blower.EXT_IN", 1); Go(900, () => Bar > 20.5f, .04f); In("lubricatorControl.EXT_IN", 1); }
        Say("      grip: " + F(Grip(0, false) / 1000) + " kN on the level, " + F(Grip(.02f, false) / 1000) + " on 2 percent, " + F(Grip(.02f, true) / 1000) + " on 2 percent in heavy rain with the sander on"); var row = new List<string>();
        if (part == "speeds") { Hot(); foreach (float kmh in new[] { 3f, 10f, 20f, 40f, 60f, 80f, 100f, 120f, 160f, 180f }) { float best = 0, at = 0; foreach (float cut in new[] { 1f, .9f, .8f, .7f, .6f }) { speed = kmh / 3.6f; In("throttle.EXT_IN", 0); In("reverser.CONTROL_EXT_IN", .7f); Go(20, () => Bar > 20, .04f); In("reverser.CONTROL_EXT_IN", cut); In("throttle.EXT_IN", 1); Go(2); float sum = 0; int n = 0; for (; n < 100; n++) { Go(.02f); sum += V("traction.TORQUE_IN") / Radius; } if (sum / n > best) { best = sum / n; at = cut; } } row.Add(F(kmh, "F0") + ": " + F(best / 1000, "F0") + " (" + F(at) + ")"); }
        Say("      pull in kN by km/h, regulator full, best reverser: " + string.Join(", ", row.ToArray())); }
        foreach (var trial in part == "hill" ? new[] { new[] { .02f, 400f, 0f }, new[] { .02f, 450f, 0f }, new[] { .02f, 500f, 0f } } : part == "rain" ? new[] { new[] { .02f, 300f, 1f }, new[] { .02f, 350f, 1f } } : part == "level" ? new[] { new[] { 0f, 1500f, 0f }, new[] { 0f, 2000f, 0f }, new[] { 0f, 2500f, 0f } } : new float[0][])
        {
            Hot(); climb = trial[0]; load = trial[1] * 1000; wet = trial[2] > 0; rolling = true; speed = 0; In("oilValve.EXT_IN", 1); float slip = 0, all = 0, low = 99;
            for (float t = 0; t < 900; t += 1) { float k = speed * 3.6f, hold = Grip(climb, wet) * .97f; In("reverser.CONTROL_EXT_IN", k < 15 ? 1 : k < 35 ? .85f : k < 70 ? .75f : .7f); float pull = V("traction.TORQUE_IN") / Radius, th = V("throttle.EXT_IN"); In("throttle.EXT_IN", Mathf.Clamp(th + (pull > hold ? -.04f : .02f), .1f, 1)); In("injector.EXT_IN", V("boiler.WATER_LEVEL_NORMALIZED") < .75f ? .6f : 0); Go(1, null, .04f); if (t % 150 == 0 || t == 5) Say("        " + F(t, "F0") + " s: " + F(k) + " km/h, " + F(pull / 1000, "F0") + " kN, regulator " + F(V("throttle.EXT_IN"), "F2") + ", " + F(Bar) + " bar, water " + F(V("boiler.WATER_LEVEL_NORMALIZED") * 100) + "%, injector " + F(V("boiler.INJECTOR_FLOW_NORMALIZED"), "F2") + ", steam " + F(V("fiveATSteamTotal.OUT"), "F2") + " kg/s, tender " + F(supply["tenderWater"], "F0") + ", " + State);
                all++; if (pull > Grip(climb, wet)) slip++; low = Mathf.Min(low, Bar); }
            Say("      " + trial[1] + " t " + (climb > 0 ? "up 2 percent" : "on the level") + (wet ? " in heavy rain" : "") + ": " + F(speed * 3.6f) + " km/h after 15 minutes, " + F(Bar) + " bar (lowest " + F(low) + "), water " + F(V("boiler.WATER_LEVEL_NORMALIZED") * 100) + "%, over the grip limit " + F(slip / all * 100, "F0") + "% of the time");
        }
        rolling = false; climb = 0; wet = false;
    }
    static void Drive()
    {
        string part = Environment.GetEnvironmentVariable("W13_PULL"); if (part != null) { Pull(part); return; }
        errors.Clear(); Begin(); Test(!Lit("fiveATFuse.MAIN") && V("firebox.FIRE_ON") < .5f && Bar < .1f, "a new loco stands cold and switched off"); Start(true); float start = V("fiveATCharge.NORMALIZED");
        bool full = Go(900, () => Bar >= 20.5f); Test(full, "working pressure", F(clock) + " s from cold; battery " + F(start * 100) + "% after the start, " + F(V("fiveATCharge.NORMALIZED") * 100) + "% now with the dynamo running"); Go(120); Test(Bar < 22.5f && V("boiler.IS_BROKEN") < .5f, "the safety valves hold", F(Bar) + " bar"); Errors("nothing complains during a start");

        // injector: water in, from the tender, and only with something in the tender
        In("oilValve.EXT_IN", .6f); float w = V("boiler.WATER_LEVEL_NORMALIZED"), w0t = supply["tenderWater"]; In("injector.EXT_IN", 1); Go(30); float w2 = V("boiler.WATER_LEVEL_NORMALIZED"), use = w0t - supply["tenderWater"]; In("injector.EXT_IN", 0); Go(1); Test(w2 > w + .01f && use > 0 && V("boiler.INJECTOR_FLOW_NORMALIZED") == 0, "injector fills the boiler and stops", F(w * 100) + "% to " + F(w2 * 100) + "% in 30 s");

        // save and reload, hot and running: the tender's signals can come at once or a little after the engine starts ticking
        var saved = Call(flow.GetType(), "GetSaveStateData", flow); string text = saved.ToString(); float bar = Bar, water = V("boiler.WATER_LEVEL_NORMALIZED"), charge = V("fiveATCharge.NORMALIZED"); foreach (float late in new[] { 0, .5f })
        {
            Begin(saved.GetType().GetMethod("Parse", new[] { typeof(string) }).Invoke(null, new object[] { text })); In("blower.EXT_IN", 0); if (late > 0) { In("fiveATLightSupply.TENDER_PRESENT", 0); Go(late); In("fiveATLightSupply.TENDER_PRESENT", 1); } In("fiveATOilSupply.MASTER", 1); Go(10);
            Test(V("firebox.FIRE_ON") > .5f && V("oilValve.MAIN_ENABLE") > .5f && Mathf.Abs(Bar - bar) < 1.5f && Mathf.Abs(V("boiler.WATER_LEVEL_NORMALIZED") - water) < .02f && Mathf.Abs(V("fiveATCharge.NORMALIZED") - charge) < .05f && Lit("fiveATFuse.MAIN"), "save and reload with a hot main flame" + (late > 0 ? ", tender joining half a second later" : ""), "pressure " + F(bar) + " -> " + F(Bar) + ", water " + F(water * 100) + "% -> " + F(V("boiler.WATER_LEVEL_NORMALIZED") * 100) + "%, " + State);
        }
        if (V("firebox.FIRE_ON") < .5f) { if (V("oilValve.STATE") == 4) { Burner(); Go(1); } In("blower.EXT_IN", .5f); Go(2); Burner(); Go(20); Burner(); Go(2); }

        // breakers, power loss, damper, fuel, low water
        In("fiveATLightSelector.HEADLIGHTS_EXT_IN", 1); In("fiveATCabLight.EXT_IN", 1); In("fiveATWipers.EXT_IN", 1); In("bellControl.EXT_IN", 1); In("blower.EXT_IN", .5f); Go(3); bool On(string id) => V(id) > .01f; bool all = On("fiveATLightSignal.OUTPUT") && On("fiveATPoweredAuxLoad.OUTPUT") && On("bell.BELL_NORMALIZED") && On("oilValve.FAN_SPEED"); float watts = V("fiveATPower.OUTPUT");
        Fuse("fiveATFuse.MAIN", false); Go(5); bool dead = !On("fiveATLightSignal.OUTPUT") && !On("bell.BELL_NORMALIZED") && V("oilValve.FAN_SPEED") < .02f && V("fiveATPower.OUTPUT") == 0; string after = State; Test(all && dead, "MAIN, the only switched breaker, cuts every electrical load", F(watts, "F0") + " W with everything on"); Test(V("firebox.FIRE_ON") > .5f && V("oilValve.MAIN_ENABLE") > .5f, "a proved main flame does not need the battery", after); Fuse("fiveATFuse.MAIN", true); Go(3);
        if (V("firebox.FIRE_ON") < .5f) { Burner(); Go(2); if (V("oilValve.STATE") == 0) Burner(); Go(20); } In("damper.EXT_IN", 0); Go(8); Test(V("firebox.FIRE_ON") < .5f, "a shut damper puts the fire out", State); In("damper.EXT_IN", 1); Go(5); bool stays = V("firebox.FIRE_ON") < .5f; In("atomizerValve.EXT_IN", 1); In("oilValve.EXT_IN", .3f); if (V("oilValve.STATE") == 4) { Burner(); Go(1); } Burner(); bool again = Go(20, () => V("firebox.FIRE_ON") > .5f); Go(5); Test(stays && again, "it stays out, and a fresh start lights it again", State);
        In("fiveATOilSupply.MASTER", 0); Go(5); Test(V("firebox.FIRE_ON") < .5f && V("fiveATFuelCutSignal.OUTPUT") > .5f, "the tender fuel master shuts everything off", State); In("fiveATOilSupply.MASTER", 1); Errors("nothing complains about breakers, fuel and air");

        Begin(); Start(false); In("oilValve.EXT_IN", .6f); In("blowdown.EXT_IN", 1); Go(1200, () => V("boiler.WATER_LEVEL_NORMALIZED") < .59f || V("firebox.FIRE_ON") < .5f); In("blowdown.EXT_IN", 0); Go(2); string low = F(V("boiler.WATER_LEVEL_NORMALIZED") * 100) + "% water, " + State; bool safe = V("oilValve.STATE") == 4 && V("firebox.FIRE_ON") < .5f; Test(safe, "low water shuts the burner down", low);

        // battery: how long each load lasts without the dynamo
        string note = "";
        float Last(Action set) { Begin(); Fuse("fiveATFuse.MAIN", true); In("fiveATOilSupply.MASTER", 1); Go(1); set(); Go(3); note = F(V("fiveATPower.OUTPUT"), "F0") + " W"; float c0 = V("fiveATCharge.AMOUNT") + bank; Go(60, null, .1f); return (V("fiveATCharge.CAPACITY") + Bank) / (c0 - V("fiveATCharge.AMOUNT") - bank); }
        float head = Last(() => { In("fiveATLightSelector.FRONT_HEADLIGHTS_EXT_IN", 1); In("fiveATLightSelector.REAR_HEADLIGHTS_EXT_IN", 1); }); string n1 = note; float fan = Last(() => In("blower.EXT_IN", 1)); string n2 = note; float idle = Last(() => { }); Test(head >= 360 && fan >= 120, "the batteries last a long shift of lights and two hours of fans", "engine and tender hold " + F((V("fiveATCharge.CAPACITY") + Bank) * 277.78f, "F0") + " Wh: lights at both ends " + F(head, "F0") + " min (" + n1 + "), fans on full " + F(fan, "F0") + " min (" + n2 + "), MAIN on and nothing else " + F(idle / 60) + " h (" + note + ")");
        Begin(); Start(false); Go(300, () => Bar > 15); In("oilValve.EXT_IN", .6f); In("dynamoControl.EXT_IN", 1); Go(60); drain = 6000; float s0 = V("fiveATCharge.AMOUNT") + bank; Go(300, null, .05f); float s1 = V("fiveATCharge.AMOUNT") + bank; drain = 0; float flat = s1 >= s0 - .001f ? 99 : s0 / (s0 - s1) * 5 / 60; Say("      for information, not a fault of the 5AT: Solar Gadgets 1.1.0 bills this battery four times over, about 6 kW at its default setting; with the dynamo running that leaves it " + (flat > 90 ? "charging" : "flat in " + F(flat) + " h"));
        Begin(); Start(false); Go(300, () => Bar > 15); In("oilValve.EXT_IN", .6f); In("fiveATLightSelector.HEADLIGHTS_EXT_IN", 1); In("blower.EXT_IN", 1); In("dynamoControl.EXT_IN", 1); Go(5); float k = V("fiveATCharge.AMOUNT"); In("fiveATCharge.CONSUME_EXT_IN", k * .3f); Go(1); k = V("fiveATCharge.AMOUNT"); Go(60); Test(V("fiveATCharge.AMOUNT") > k, "the dynamo carries lights and fans and still charges", "+" + F((V("fiveATCharge.AMOUNT") - k) * 1e6f / 60, "F0") + " W over");

        // the road: the same drive on every version, so a change in feel shows
        Begin(); Start(false); In("oilValve.EXT_IN", .75f); In("blower.EXT_IN", 1); Go(900, () => Bar > 20.5f); rolling = true; load = 350000; speed = 0; In("lubricatorControl.EXT_IN", 1); In("reverser.CONTROL_EXT_IN", 1); In("cylinderCock.EXT_IN", 1); In("throttle.EXT_IN", .4f); float t0 = clock; var at = new List<string>(); var steam = new List<string>(); float top = 0; In("injector.EXT_IN", .3f);
        foreach (float kmh in new[] { 10f, 30f, 60f, 90f, 120f }) { bool there = Go(400, () => speed * 3.6f >= kmh); if (kmh == 10) { In("cylinderCock.EXT_IN", 0); In("throttle.EXT_IN", 1); } if (kmh == 30) In("reverser.CONTROL_EXT_IN", .8f); if (kmh == 60) In("reverser.CONTROL_EXT_IN", .7f); if (!there) break; at.Add(F(kmh, "F0") + " km/h at " + F(clock - t0) + " s"); steam.Add(F(kmh, "F0") + ": " + F(V("steamEngine.EXHAUST_PRESSURE"))); top = kmh; } Go(120); Test(top >= 90, "350 tonnes on the level: " + string.Join(", ", at.ToArray()), "then " + F(speed * 3.6f) + " km/h, " + F(Bar) + " bar, exhaust " + F(V("steamEngine.EXHAUST_PRESSURE")) + ", " + F(V("steamEngine.CHUFF_FREQUENCY")) + " beats/s, water " + F(V("boiler.WATER_LEVEL_NORMALIZED") * 100) + "%, " + State); Errors("nothing complains on the road");
        foreach (float t in new[] { .5f, .25f, 0 }) { In("throttle.EXT_IN", t); Go(5); steam.Add("regulator " + F(t * 100, "F0") + "%: " + F(V("steamEngine.EXHAUST_PRESSURE"), "F2")); } Go(20); steam.Add("coasting: " + F(V("steamEngine.EXHAUST_PRESSURE"), "F2") + " at " + F(V("steamEngine.CHUFF_FREQUENCY")) + " beats/s"); Say("      exhaust pressure, bar absolute, at full regulator by km/h, then " + string.Join(", ", steam.ToArray()));
        In("oilValve.EXT_IN", .1f); In("throttle.EXT_IN", .6f); Go(300, () => Bar < 12, .1f); In("throttle.EXT_IN", 0); In("whistle.EXT_IN", 1); Go(.5f); float hooterBar = Bar; string drive = port.ContainsKey("fiveATHooterDrive.MUL_OUT") ? "fiveATHooterDrive.MUL_OUT" : "exhaust.WHISTLE_FLOW_NORMALIZED"; float below = V(drive); In("whistle.EXT_IN", 0); In("blower.EXT_IN", .7f); In("oilValve.EXT_IN", .6f); Go(400, () => Bar > 14.2f, .1f);
        In("whistle.EXT_IN", .8f); Go(.5f); float light = V(drive); In("whistle.EXT_IN", 1); Go(.5f); Test(hooterBar < 13 && below < .89f && light < .89f && V(drive) > .96f, "the hooter breaks into its overtone only at full pull with 14 bar or more on the gauge", "full pull at " + F(hooterBar) + " bar " + F(below, "F2") + ", most of a pull at " + F(Bar) + " bar " + F(light, "F2") + ", full pull " + F(V(drive), "F2") + " (overtone from .89)"); Hooter(); In("whistle.EXT_IN", 0);
    }
}
