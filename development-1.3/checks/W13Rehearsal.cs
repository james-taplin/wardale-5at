using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.Serialization;
using System.Text;
using CCL.Types;
using CCL.Types.Proxies.Ports;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object = UnityEngine.Object;

/// <summary>
/// Loading rehearsal for the Wardale 5AT (method taken from the Fell 10100). Takes the finished mod folder through the loading steps of the installed Custom Car Loader, lets the 5AT's own library
/// do its work, and then drives the locomotive with the installed game's own simulation code, all inside the editor. Derail Valley itself is never started and nothing is saved.
/// It needs a scratch Unity project holding the INSTALLED CCL.Types.dll, this file in Assets/Editor and the project's TagManager.asset (tools/w13.sh rehearse makes one).
/// W13_MOD: the mod folder with ccl_bundle and Wardale5ATPaints.dll.  W13_REPORT: report file.
/// </summary>
public static partial class W13Rehearsal
{
    const string Pending = "W13Rehearsal.Pending", Game = @"B:\SteamLibrary\steamapps\common\Derail Valley"; const BindingFlags All = BindingFlags.Static | BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;
    static readonly StringBuilder log = new StringBuilder(); static readonly List<string> errors = new List<string>(); static int good, bad, wait; static Assembly game, sim, ccl, helper; static ResolveEventHandler resolver; static GameObject host; static AssetBundle bundle; static CustomCarPack pack;
    /// <summary>One vehicle: what the pack says, and what the game gets.</summary>
    class Vehicle { public CustomCarType Car; public ScriptableObject Type, Variant; public GameObject[] Made; public GameObject Body => Made[0]; public GameObject Cab => Made[1]; public GameObject Outside => Made[2]; public GameObject Sounds => Made[3]; }
    static readonly List<Vehicle> vehicles = new List<Vehicle>(); static Vehicle Loco => vehicles.Single(v => v.Car.id == "PROTO5AT"); static Vehicle Tender => vehicles.Single(v => v.Car.id != "PROTO5AT");
    static string Mod => Environment.GetEnvironmentVariable("W13_MOD");
    static void Say(string s) => log.AppendLine(s);
    static void Test(bool ok, string what, string detail = "") { if (ok) good++; else bad++; Say((ok ? "pass  " : "FAIL  ") + what + (detail == "" ? "" : "   " + detail)); }

    public static void Run() { EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single); SessionState.SetBool(Pending, true); EditorApplication.EnterPlaymode(); }

    [InitializeOnLoadMethod]
    static void Resume() { if (SessionState.GetBool(Pending, false)) EditorApplication.playModeStateChanged += Started; }

    static void Started(PlayModeStateChange state)
    {
        if (state != PlayModeStateChange.EnteredPlayMode) return; SessionState.EraseBool(Pending); EditorApplication.playModeStateChanged -= Started;
        string managed = Path.Combine(Game, "DerailValley_Data/Managed"), mod = Path.Combine(Game, "Mods/DVCustomCarLoader"); string[] search = { managed, mod, Path.Combine(managed, "UnityModManager"), Path.Combine(Game, "Mods/DVLangHelper"), Path.Combine(Game, "Mods/DVCustomLicences"), Path.Combine(Game, "Mods/SkinManagerMod") };
        resolver = (_, a) => { string p = search.Select(d => Path.Combine(d, new AssemblyName(a.Name).Name + ".dll")).FirstOrDefault(File.Exists); return p == null ? null : Assembly.LoadFrom(p); }; AppDomain.CurrentDomain.AssemblyResolve += resolver; Application.logMessageReceived += Caught;
        try { game = Assembly.LoadFrom(Path.Combine(managed, "Assembly-CSharp.dll")); sim = Assembly.LoadFrom(Path.Combine(managed, "DV.Simulation.dll")); ccl = Assembly.LoadFrom(Path.Combine(mod, "CCL.Importer.dll")); Say("Custom Car Loader " + ccl.GetName().Version + ", game code from " + managed + "\n"); Convert(); EditorApplication.update += Later; }
        catch (Exception e) { Stop(e); }
    }
    static void Caught(string message, string stack, LogType type) { if (type == LogType.Error || type == LogType.Exception || type == LogType.Assert) errors.Add(message + (type == LogType.Exception ? " " + stack.Split('\n')[0] : "")); }
    static void Later() { if (++wait < 3) return; EditorApplication.update -= Later; string only = Environment.GetEnvironmentVariable("W13_ONLY") ?? ""; foreach (var step in new Action[] { Helper, Inspect, Extras, Paints, Drive, Care }) if (only == "" || step == Inspect || only.Split(',').Contains(step.Method.Name)) try { step(); } catch (Exception e) { bad++; Say("STOPPED in " + step.Method.Name + ": " + e); } Stop(null); }
    static void Stop(Exception e)
    {
        if (e != null) { bad++; Say("STOPPED: " + e); } Say("\n" + good + " passed, " + bad + " failed"); File.WriteAllText(Environment.GetEnvironmentVariable("W13_REPORT"), log.ToString()); Application.logMessageReceived -= Caught; Debug.Log("W13REHEARSAL " + good + " passed, " + bad + " failed");
        if (host) Object.DestroyImmediate(host); if (shelf) Object.DestroyImmediate(shelf); if (bundle) bundle.Unload(true); AppDomain.CurrentDomain.AssemblyResolve -= resolver; EditorApplication.Exit(bad == 0 ? 0 : 1);
    }

    static Type T(Assembly a, string n) => a.GetType(n, true);
    static object Call(Type t, string n, object on, params object[] args) { var m = t.GetMethods(All).First(x => x.Name == n && x.GetParameters().Length == args.Length && !x.IsGenericMethod); try { return m.Invoke(on, args); } catch (TargetInvocationException e) { throw new Exception(t.Name + "." + n + ": " + e.InnerException, e.InnerException); } }
    static object Get(object o, string n) { for (var t = o.GetType(); t != null; t = t.BaseType) { var f = t.GetField(n, All | BindingFlags.DeclaredOnly); if (f != null) return f.GetValue(o); var p = t.GetProperty(n, All | BindingFlags.DeclaredOnly); if (p != null) return p.GetValue(o); } throw new MissingFieldException(o.GetType().Name, n); }
    static FieldInfo Field(Type t, string n) { for (; t != null; t = t.BaseType) { var f = t.GetField(n, All | BindingFlags.DeclaredOnly); if (f != null) return f; } throw new MissingFieldException(n); }
    static void Set(object o, string n, object v) { for (var t = o.GetType(); t != null; t = t.BaseType) { var f = t.GetField(n, All | BindingFlags.DeclaredOnly); if (f != null) { f.SetValue(o, v); return; } } throw new MissingFieldException(o.GetType().Name, n); }

    // ------------------------------------------------------------------ plain stand-ins for everything CCL borrows from the game's own vehicles
    static GameObject shelf; static readonly List<Object> kept = new List<Object>();
    static GameObject Dummy(string n, params Type[] parts) { var g = new GameObject(n); g.transform.SetParent(shelf.transform, false); foreach (var t in parts) g.AddComponent(t); return g; }
    static void Lend(string type, string field, object what) => T(ccl, type).GetField(field, All).SetValue(null, what);
    static void Stock()
    {
        shelf = new GameObject("stand-ins"); shelf.SetActive(false); Object.DontDestroyOnLoad(shelf); host = new GameObject("holder"); host.SetActive(false); Object.DontDestroyOnLoad(host); Lend("CCL.Importer.ObjectHelper", "s_holder", host.transform);
        var stock = new Dictionary<string, object>(); foreach (string set in new[] { "Locomotives", "Wagons" }) foreach (var f in T(ccl, "CCL.Importer.QuickAccess+" + set).GetFields(All).Where(f => f.Name.StartsWith("s_"))) { var l = ScriptableObject.CreateInstance(f.FieldType); foreach (string n in new[] { "prefab", "interiorPrefab", "externalInteractablesPrefab" }) Set(l, n, Dummy(f.Name + " " + n)); var kind = ScriptableObject.CreateInstance(Field(f.FieldType, "parentType").FieldType); var brakes = Activator.CreateInstance(Field(kind.GetType(), "brakes").FieldType); foreach (string n in new[] { "trainBrakeCurveData", "indBrakeCurveData" }) Set(brakes, n, ScriptableObject.CreateInstance(Field(brakes.GetType(), n).FieldType)); Set(kind, "brakes", brakes); Set(l, "parentType", kind); f.SetValue(null, l); stock[f.Name.Substring(2)] = l; }
        GameObject Put(string who, string prefab, string path, params Type[] parts) { var at = ((GameObject)Get(stock[who], prefab)).transform; foreach (string n in path.Split('/')) { var next = at.Find(n); if (!next) { next = new GameObject(n).transform; next.SetParent(at, false); } at = next; } foreach (var t in parts) at.gameObject.AddComponent(t); return at.gameObject; }
        const string Body = "prefab", In = "interiorPrefab", Out = "externalInteractablesPrefab"; var wheel = T(game, "DV.Simulation.Brake.HandbrakeFeeder");
        Put("flatbed", Out, "HandbrakeSmall", wheel); Put("flatbed", Out, "BrakeCylinderRelease"); Put("hopperBrown", Out, "HandbrakeLargeEU", wheel); Put("s060", In, "Back/Handbrake", wheel); Put("s282b", Out, "HandbrakeEU3-TenderOverride", wheel); Put("de2", In, "Handbrake", wheel); Put("dm3", In, "Handbrake_04", wheel); Put("dh4", In, "RearCluster/HandbrakeLargeEU", wheel); Put("microshunter", In, "HandbrakeLargeEU", wheel); Put("dm1u", In, "RightCluster/HandbrakeEU3", wheel); Put("utilityFlatbed", Out, "HandbrakeEU3", wheel); Put("s282a", Out, "Interactables/BrakeCylinderRelease-OverrideSteamer"); Put("dm1u", Out, "BrakeCylinderRelease"); Put("de2", Body, "[fuel tank cap]/FuelTankCap"); Put("microshunter", Body, "[battery charge port]/BatteryChargePort");
        foreach (var (rig, z) in new[] { ("BuffersAndChainRig", 6f), ("BuffersAndChainRig 1", -6f) }) { Put("flatbed", Body, "[buffers]/" + rig, T(game, "TrainBufferController")).transform.localPosition = new Vector3(0, 1.05f, z); foreach (string n in new[] { "buffer anchor left", "buffer anchor right", "ChainCoupler", "hoses/CouplingHoseRig" }) Put("flatbed", Body, "[buffers]/" + rig + "/" + n); }
        foreach (string n in new[] { "HookPlate_F", "HookPlate_R", "BufferStems", "Buffer_FL", "Buffer_FR", "Buffer_RL", "Buffer_RR" }) Put("flatbed", Body, "[buffers]/" + n); Put("flatbed", Body, "[coupler front]"); Put("flatbed", Body, "[coupler rear]"); Put("flatbed", Body, "[colliders]/[bogies]", typeof(CapsuleCollider), typeof(CapsuleCollider));
        var words = AppDomain.CurrentDomain.GetAssemblies().Select(a => a.GetType("DV.Localization.Localize", false)).FirstOrDefault(t => t != null); foreach (string n in new[] { "BrakeTrain/Label_RM_1", "Regulator/Label_RM_2" }) { var g = Put("s282a", In, "LocoS282A_Interior_Labels/" + n + "/Label"); if (words != null) g.AddComponent(words); }
        Put("de2", Body, "AORectangleBlobPrefab"); Type[] drawn = { typeof(MeshFilter), typeof(MeshRenderer) }; Lend("CCL.Importer.Proxies.MiscReplacer", "s_cabHightlightGlow", Dummy("Quad", drawn)); Lend("CCL.Importer.Proxies.VFX.VFXProxyReplacer", "s_grabPassHack", Dummy("[grabpass hack]", drawn));
        foreach (var f in T(ccl, "CCL.Importer.QuickAccess+Explosions").GetFields(All).Where(f => f.FieldType == typeof(GameObject))) f.SetValue(null, Dummy("explosion " + f.Name));
        var wiper = T(game, "DV.Rain.WiperAudio"); foreach (string n in new[] { "s_wiperAudioDE6", "s_wiperAudioS060" }) { var w = Dummy(n, wiper).GetComponent(wiper); foreach (string part in new[] { "slideAudioSource", "motorAudioSource", "endAudio" }) Set(w, part, Dummy(part, typeof(AudioSource)).GetComponent<AudioSource>()); Lend("CCL.Importer.Proxies.Weather.WeatherReplacer", n, w); }
        var glow = ScriptableObject.CreateInstance(T(game, "DV.Simulation.Brake.BrakesOverheatingColorGradient")); glow.name = "BrakeShoeOverheatColorGradient"; Set(glow, "colorGradient", new Gradient()); kept.Add(glow);
        // every sound, material and mesh name CCL knows, so a misspelt or missing name in the loco shows up
        foreach (string n in CCL.Types.Components.SoundGrabber.SoundNames) kept.Add(AudioClip.Create(n, 8, 1, 8000, false)); foreach (string n in CCL.Types.Components.MaterialGrabber.MaterialNames) kept.Add(new Material(Shader.Find("Standard")) { name = n }); foreach (string n in CCL.Types.Components.MeshGrabber.MeshNames) kept.Add(new Mesh { name = n });
        foreach (string n in new[] { "s_particles", "s_audioSystems" }) { var f = T(ccl, "CCL.Importer.Processing.ObjectInstancerProcessor").GetField(n, All); var types = f.FieldType.GetGenericArguments(); var d = (IDictionary)f.GetValue(null); foreach (var v in Enum.GetValues(types[0])) { var c = Dummy(v.ToString(), types[1]).GetComponent(types[1]); if (n == "s_audioSystems") Set(c, "layers", Array.CreateInstance(T(types[1].Assembly, types[1].FullName + "+Layer"), 0)); d[v] = c; } }
    }

    // ------------------------------------------------------------------ settings, before and after
    static bool Ours(Type t) => t.Assembly == typeof(CustomCarPack).Assembly; static bool Modded(Type t) => Ours(t) || t.Assembly.GetName().Name.StartsWith("DVLangHelper");
    static MonoBehaviour[] Parts(GameObject p) => p.GetComponentsInChildren<MonoBehaviour>(true).Where(m => m && Ours(m.GetType())).ToArray();
    /// <summary>A part's settings as text: links only as set or not set, numbers to five digits. The one thing left out is the kind of port on CCL's own multiplier part, a label CCL does not read back and the simulation does not use.</summary>
    static string Text(Object o)
    {
        string t = System.Text.RegularExpressions.Regex.Replace(JsonUtility.ToJson(o), "\"instanceID\":\\s*-?\\d+", m => m.Value.EndsWith(":0") ? "\"instanceID\":0" : "\"instanceID\":1"); if (o.GetType().Name == "ConstantMultiplierOffsetDefinition") t = System.Text.RegularExpressions.Regex.Replace(t, "\"valueType\":\\d+", "");
        return System.Text.RegularExpressions.Regex.Replace(t, @"-?\d+\.\d+(e[-+]?\d+)?", m => float.Parse(m.Value, System.Globalization.CultureInfo.InvariantCulture).ToString("G5"));
    }
    static void Same(string what, Object[] now, string[] before) { var lost = new List<string>(); if (now.Length != before.Length) lost.Add(before.Length + " parts -> " + now.Length); else for (int i = 0; i < now.Length; i++) { string a = before[i], b = Text(now[i]); if (a == b) continue; int k = 0; while (k < a.Length && k < b.Length && a[k] == b[k]) k++; k = Math.Max(0, k - 60); lost.Add(now[i].GetType().Name + " " + now[i].name + ": " + a.Substring(k, Math.Min(150, a.Length - k)) + "  ->  " + b.Substring(k, Math.Min(150, b.Length - k))); } Test(lost.Count == 0, what + ": all settings of " + before.Length + " parts survive loading", string.Join("\n        ", lost.Take(12).ToArray())); }

    /// <summary>Unity inside the game cannot restore data classes that come from a mod's own library, so those fields arrive empty there and CCL refills them from text. In the editor they would arrive filled, hiding any setting that gets lost.</summary>
    static void Forget(Object o)
    {
        if (!o || !Ours(o.GetType())) return; object fresh = null; foreach (var f in Fields(o.GetType()))
        {
            var t = f.FieldType; if (t.IsArray) t = t.GetElementType(); else if (t.IsGenericType) t = t.GetGenericArguments()[0]; if (!Modded(t) || t.IsEnum || typeof(Object).IsAssignableFrom(t)) continue;
            if (fresh == null) try { fresh = o is ScriptableObject ? ScriptableObject.CreateInstance(o.GetType()) : Activator.CreateInstance(o.GetType()); } catch { fresh = FormatterServices.GetUninitializedObject(o.GetType()); } f.SetValue(o, f.GetValue(fresh)); forgot.Add(o.GetType().Name + "." + f.Name);
        }
    }
    static readonly HashSet<string> forgot = new HashSet<string>(); static IList story; static readonly List<(Component from, Component to)> pairs = new List<(Component, Component)>();
    static IEnumerable<FieldInfo> Fields(Type t) { for (; t != null && t != typeof(MonoBehaviour); t = t.BaseType) foreach (var f in t.GetFields(BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.DeclaredOnly)) if (f.IsPublic || f.GetCustomAttribute<SerializeField>() != null) yield return f; }
    static void Errors(string during)
    {
        // OnValidate only exists in the editor; the game never calls it, so its note about unsorted lists says nothing
        var e = errors.Where(x => !x.StartsWith("Refresh controller")).Where(x => !(x.Contains("Error loading audio") && x.Contains("Object reference not set")) && !x.Contains("(Shader: W13 stand-in)") && !x.Contains("doesn't have a")).Concat(story == null ? new string[0] : story.Cast<string>().Where(x => !(x.Contains("Error loading audio") && x.Contains("Object reference not set"))).Where(x => x.Contains("[Error]") || x.Contains("[Exception]") || x.Contains("[Warning]"))).Distinct().ToArray(); errors.Clear(); story?.Clear(); Test(e.Length == 0, during, string.Join("\n        ", e.Take(12).ToArray()));
    }

    /// <summary>Everything CCL does with the file when the game starts, with its own code and in its own order.</summary>
    static void Convert()
    {
        var plugin = T(ccl, "CCL.Importer.CCLPlugin"); plugin.GetField("Settings", All).SetValue(null, Activator.CreateInstance(plugin.GetField("Settings", All).FieldType)); plugin.GetField("Instance", All).SetValue(null, Entry("rehearsal", Path.GetTempPath())); story = (IList)UMM("Logger").GetField("history", All).GetValue(null);
        Stock(); Steam(); Call(T(ccl, "CCL.Importer.Processing.GrabberProcessor"), "BuildAllCaches", null); Errors("stand-ins ready, CCL has listed the game's sounds, materials and meshes"); foreach (string n in new[] { "DVRT", "DVRT_New", "Null" }) Themes()[n.ToLower()] = Paint(T(game, "DV.Customization.Paint.PaintTheme"), n);
        bundle = AssetBundle.LoadFromFile(Path.Combine(Mod, "ccl_bundle")); var all = bundle.LoadAllAssets(); pack = all.OfType<CustomCarPack>().Single(); Say(pack.PackName + " " + pack.Version + ", " + string.Join(" + ", pack.Cars.Select(c => c.id).ToArray()) + ", made with CCL " + pack.ExporterVersion);
        var data = new List<Object> { pack }; foreach (var c in pack.Cars) { data.Add(c); data.Add(c.HUDLayout); foreach (var l in c.liveries) { data.Add(l); data.Add(l.CatalogPage); } } data.AddRange(pack.PaintSubstitutions); data = data.Where(o => o).ToList(); var facts = data.Select(Text).ToArray();
        var before = pack.Cars.Select(c => Sources(c).Select(p => p ? Parts(p).Select(Text).ToArray() : new string[0]).ToArray()).ToArray(); foreach (var o in data) Forget(o); foreach (var c in pack.Cars) foreach (var p in Sources(c).Where(p => p)) foreach (var m in Parts(p)) Forget(m);
        pack.AfterImport(); foreach (var c in pack.Cars) { c.AfterImport(); if (c.HUDLayout) c.HUDLayout.AfterImport(); foreach (var l in c.liveries) if (l.CatalogPage) l.CatalogPage.AfterImport(); } Same("pack, vehicles, liveries, display and page (" + data.Count + ")", data.ToArray(), facts); Errors("the file opens"); Call(T(ccl, "CCL.Importer.PaintLoader"), "LoadSubstitutions", null, new object[] { pack.PaintSubstitutions }); Errors("CCL finds the " + pack.PaintSubstitutions.Length + " paints");
        for (int i = 0; i < pack.Cars.Length; i++) vehicles.Add(ConvertCar(pack.Cars[i], before[i]));
        var poor = new List<string>(); int asked = 0; foreach (var c in pack.Cars) foreach (var p in Sources(c).Where(p => p)) foreach (var v in p.GetComponentsInChildren<ISelfValidation>()) { asked++; var r = v.Validate(out string why, out string _); if (r > SelfValidationResult.Info) poor.Add(r + ": " + v.GetType().Name + " on " + ((Component)v).name + " " + why); }
        Test(poor.Count == 0, "CCL's own check of " + asked + " parts at load", string.Join("\n        ", poor.Take(20).ToArray())); Say("      fields CCL has to refill from text: " + string.Join(", ", forgot.OrderBy(x => x).ToArray()));
    }
    static Type UMM(string n) => T(ccl, "CCL.Importer.CCLPlugin").GetField("Instance", All).FieldType.Assembly.GetType("UnityModManagerNet.UnityModManager+" + n, true);
    static object Entry(string id, string path) { var info = Activator.CreateInstance(UMM("ModInfo")); Set(info, "Id", id); Set(info, "Version", "1.0.0"); return Activator.CreateInstance(UMM("ModEntry"), info, path); }
    static GameObject[] Sources(CustomCarType c) => new[] { c.liveries.Single().prefab, c.liveries.Single().interiorPrefab, c.liveries.Single().externalInteractablesPrefab, c.SimAudioPrefab };

    static Vehicle ConvertCar(CustomCarType car, string[][] before)
    {
        var mapper = T(ccl, "CCL.Importer.Mapper"); const string Step = "CCL.Importer.Processing."; var model = T(ccl, Step + "ModelProcessor"); string who = car.id;
        var type = type_(car); var variant = ((IEnumerable)Get(type, "liveries")).Cast<ScriptableObject>().Single(); Set(variant, "parentType", type); Errors(who + ": the vehicle type converts");
        var work = Activator.CreateInstance(model, new object[] { variant }); Call(model, "CreateModifiablePrefabs", work); var made = new[] { "prefab", "interiorPrefab", "externalInteractablesPrefab" }.Select(n => (GameObject)Get(variant, n)).ToArray(); var real = made.Where(p => p).ToArray();
        var every = ((IEnumerable)Get(variant, "AllPrefabs")).Cast<GameObject>().Where(p => p).Distinct().ToArray(); foreach (var p in every) foreach (var m in Parts(p)) Forget(m); foreach (var p in every) Call(model, "HandleCustomSerialization", null, p); string[] called = { "body", "cab", "outside controls", "sounds" }; for (int i = 0; i < 3; i++) if (made[i]) Same(who + " " + called[i], Parts(made[i]), before[i]); Errors(who + ": saved settings unpack");
        var steps = ((IEnumerable)Get(work, "SortedSteps")).Cast<object>().ToArray(); foreach (var step in steps) { string n = step.GetType().Name; Call(step.GetType(), "ExecuteStep", step, work); ((IList)Get(work, "_completedSteps")).Add(step); if (n == "ProxyScriptProcessor") Links(who); Errors(who + ": CCL step " + n); } Call(mapper, "ClearComponentCache", null);
        GameObject audio = null; if (car.SimAudioPrefab)
        {
            audio = (GameObject)Call(T(ccl, "CCL.Importer.ObjectHelper"), "CreateModifiablePrefab", null, car.SimAudioPrefab); foreach (var m in Parts(audio)) Forget(m); Call(model, "HandleCustomSerialization", null, audio); Same(who + " " + called[3], Parts(audio), before[3]);
            foreach (var (t, n) in new[] { ("GrabberProcessor", "ProcessGrabbersOnPrefab"), ("ShaderProcessor", "ReplaceShaderGrabbers"), ("ObjectInstancerProcessor", "ProcessAll"), ("MaterialProcessor", "ProcessAll") }) Call(T(ccl, Step + t), n, null, audio); Call(mapper, "ProcessConfigs", null, audio); Links(who + " sounds"); Call(mapper, "ClearComponentCache", null); Errors(who + ": the sounds convert");
        }
        return new Vehicle { Car = car, Type = type, Variant = variant, Made = made.Concat(new[] { audio }).ToArray() };
    }
    static ScriptableObject type_(CustomCarType car)
    {
        var type = ScriptableObject.CreateInstance(T(ccl, "CCL.Importer.Types.CCL_CarType")); var map = T(ccl, "CCL.Importer.Mapper").GetProperty("M", All).GetValue(null); var into = AppDomain.CurrentDomain.GetAssemblies().First(a => a.GetName().Name == "AutoMapper").GetType("AutoMapper.IMapperBase", true).GetMethods().First(m => m.Name == "Map" && !m.IsGenericMethod && m.GetParameters().Length == 4 && m.GetParameters()[1].ParameterType == typeof(object));
        try { into.Invoke(map, new object[] { car, type, car.GetType(), type.GetType() }); } catch (TargetInvocationException e) { throw new Exception("vehicle type: " + e.InnerException); } return type;
    }
    static Type PaintPart => T(game, "DV.Customization.Paint.TrainCarPaint"); static IDictionary Themes() => (IDictionary)T(game, "DV.Customization.Paint.PaintTheme").GetField("loadedThemes", All).GetValue(null);
    static ScriptableObject Paint(Type t, string n) { var p = ScriptableObject.CreateInstance(t); p.name = n; Set(p, "assetName", n); kept.Add(p); return p; }

    /// <summary>Whatever a CCL part pointed at, the game's part must point at too.</summary>
    static void Links(string whose)
    {
        pairs.Clear(); foreach (DictionaryEntry e in (IDictionary)T(ccl, "CCL.Importer.Mapper").GetField("s_componentMapCache", All).GetValue(null)) pairs.Add(((Component)e.Key, (Component)e.Value)); var lost = new List<string>(); int links = 0;
        foreach (var (from, to) in pairs) foreach (var f in Fields(from.GetType()))
        {
            var g = Fields(to.GetType()).FirstOrDefault(x => x.Name == f.Name); if (g == null) continue; object a = f.GetValue(from), b = g.GetValue(to); if (a is Object o) { if (!o || !typeof(Object).IsAssignableFrom(g.FieldType)) continue; links++; if (!(b as Object)) lost.Add(from.GetType().Name + " on " + from.name + ": " + f.Name + " -> " + o.name + " (" + o.GetType().Name + ")"); }
            else if (a is IList l && l.Count > 0 && l[0] is Object) { links += l.Count; int want = l.Cast<object>().Count(x => x != null), have = b is IList m ? m.Cast<object>().Count(x => x is Object y ? y : x != null) : 0; if (have != want) lost.Add(from.GetType().Name + " on " + from.name + ": " + f.Name + " " + want + " -> " + have); }
        }
        Test(lost.Count == 0, whose + ": " + pairs.Count + " parts become the game's own, all " + links + " links between them kept", string.Join("\n        ", lost.Take(40).ToArray()));
    }
}
