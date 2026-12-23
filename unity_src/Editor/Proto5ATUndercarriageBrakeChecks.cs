// Isolated Editor regression against installed CCL and native DV code.
// This is not a spawned-car, full-game, coroutine-scheduling or handbrake test.
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using CCL.Types;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    [Serializable] class StockBrakeColourKey { public Color color = Color.black; public float time = 0f; }
    [Serializable] class StockBrakeAlphaKey { public float alpha = 1f; public float time = 0f; }
    [Serializable] class StockBrakeGradientEvidence
    {
        public string asset_file = "", asset_sha256 = "", name = "";
        public int mode = 0;
        public StockBrakeColourKey[] colourKeys = null;
        public StockBrakeAlphaKey[] alphaKeys = null;
    }

    public static void CheckUndercarriageBrakePresentation()
    {
        string output = Environment.GetEnvironmentVariable("PROTO_CHECK_OUT") ?? OutPath("renders/cp54_undercarriage_native");
        Directory.CreateDirectory(output);
        string game = @"B:\SteamLibrary\steamapps\common\Derail Valley";
        string managed = Path.Combine(game, "DerailValley_Data/Managed");
        var report = new StringBuilder(); int count = 0, code = 0;
        var disposable = new List<Object>();
        Action<bool, string> check = (ok, label) => { count++; report.AppendLine((ok ? "PASS " : "FAIL ") + label); if (!ok) code = 1; };
        ResolveEventHandler resolver = (sender, e) =>
        {
            string name = new AssemblyName(e.Name).Name + ".dll";
            foreach (string dir in new[] { managed, Path.Combine(game, "Mods/DVCustomCarLoader"), Path.Combine(game, "Mods/DVLangHelper"), Path.Combine(managed, "UnityModManager") })
            {
                string path = Path.Combine(dir, name);
                if (File.Exists(path)) return Assembly.LoadFrom(path);
            }
            return null;
        };
        AppDomain.CurrentDomain.AssemblyResolve += resolver;
        FieldInfo cachedGradient = null; object previousCachedGradient = null;
        FieldInfo pluginSettings = null; object previousPluginSettings = null;
        AssetBundle bundle = null;
        try
        {
            string bundlePath = Environment.GetEnvironmentVariable("PROTO_REVIEW_BUNDLE");
            using (var sha = SHA256.Create())
            using (var stream = File.OpenRead(bundlePath))
                report.AppendLine("BundleSHA256: " + BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", "").ToLowerInvariant());
            report.AppendLine("BundlePath: " + Path.GetFullPath(bundlePath));
            Assembly.LoadFrom(Path.Combine(managed, "DV.BrakeSystem.dll"));
            Assembly.LoadFrom(Path.Combine(managed, "Assembly-CSharp.dll"));
            var importer = Assembly.LoadFrom(Path.Combine(game, "Mods/DVCustomCarLoader/CCL.Importer.dll"));
            // A unit bench does not start UMM or call CCLPlugin.Load. Supply the
            // installed settings type with its supported quiet logging gate;
            // no settings file is read/written and no game logger is invoked.
            var plugin = importer.GetType("CCL.Importer.CCLPlugin", true);
            pluginSettings = plugin.GetField("Settings", BF);
            previousPluginSettings = pluginSettings.GetValue(null);
            var quietSettings = Activator.CreateInstance(pluginSettings.FieldType);
            SetField(quietSettings, "UseVerboseLogging", false);
            pluginSettings.SetValue(null, quietSettings);
            check(!(bool)NativeField(quietSettings, "UseVerboseLogging"), "isolated loader uses installed CCL settings with verbose logging disabled");
            var bogieProcessor = importer.GetType("CCL.Importer.Processing.BogieProcessor", true);
            var setupGlows = bogieProcessor.GetMethod("SetupBrakeGlows", BF);
            cachedGradient = bogieProcessor.GetField("_defaultBrakeGradient", BF);
            previousCachedGradient = cachedGradient.GetValue(null);

            var evidence = JsonUtility.FromJson<StockBrakeGradientEvidence>(File.ReadAllText(OutPath("reference/cp54_undercarriage/native_brakes/stock_brake_gradient.json")));
            string hash;
            using (var sha = SHA256.Create())
            using (var stream = File.OpenRead(evidence.asset_file)) hash = BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", "").ToLowerInvariant();
            check(hash == evidence.asset_sha256, "stock brake-gradient evidence matches current game resources.assets");
            check(evidence.name == "BrakeShoeOverheatColorGradient" && evidence.colourKeys.Length == 8 && evidence.alphaKeys.Length == 2,
                "stock HDR gradient has its recorded native name and key counts");
            var gradient = new Gradient();
            gradient.SetKeys(evidence.colourKeys.Select(k => new GradientColorKey(k.color, k.time)).ToArray(),
                evidence.alphaKeys.Select(k => new GradientAlphaKey(k.alpha, k.time)).ToArray());
            gradient.mode = (GradientMode)evidence.mode;
            var nativeGradient = ScriptableObject.CreateInstance(T("DV.Simulation.Brake.BrakesOverheatingColorGradient"));
            disposable.Add(nativeGradient); nativeGradient.name = evidence.name;
            SetField(nativeGradient, "colorGradient", gradient);
            cachedGradient.SetValue(null, nativeGradient);

            bundle = AssetBundle.LoadFromFile(bundlePath);
            var pack = bundle.LoadAllAssets<CustomCarPack>().Single(); pack.AfterImport();
            var brakeType = T("DV.Simulation.Brake.BrakeSystem");
            var nativeSliderType = T("IndicatorSlider");
            var nativeReaderType = T("DV.Indicators.IndicatorBrakeCylinderReader");
            var readerUpdate = nativeReaderType.BaseType.GetMethod("Update", BF);
            var nativeValue = nativeSliderType.GetProperty("Value", BF);
            var glowType = T("DV.Simulation.Brake.BrakesOverheatingController");
            var heatTick = brakeType.GetNestedType("HeatController").GetMethod("UpdateTemperature");

            foreach (var car in pack.Cars)
            {
                var root = Object.Instantiate(car.liveries.Single().prefab); root.SetActive(false); disposable.Add(root);
                int expected = car.id == Loco.Id ? 18 : 16;
                var extras = root.GetComponents(T("CCL.Types.Components.ExtraBrakeRenderers"));
                check(extras.Length == 1, car.id + " exactly one root extra-brake-renderer registration");
                var shoes = (Renderer[])NativeField(extras.Single(), "Renderers");
                check(shoes.Length == expected && shoes.Distinct().Count() == expected && shoes.All(r => r && r.name.EndsWith("brake blocks")),
                    car.id + " all " + expected + " native heat targets resolve uniquely to shoe blocks");
                check(!root.GetComponentsInChildren(T("CCL.Types.Components.CustomBrakeGlow"), true).Any(), car.id + " no custom heat gradient overrides stock DV colour");
                foreach (var shoe in shoes)
                {
                    var holder = shoe.transform.parent.parent;
                    var visualLod = holder.GetComponent<LODGroup>();
                    check(visualLod != null, car.id + " " + shoe.name + " native shoe holder has local visual culling");
                    var levels = visualLod.GetLODs();
                    check(levels.Length == 3 && levels[0].renderers.Length == 3 && levels[1].renderers.Length == 2 && levels[2].renderers.Length == 1 &&
                        levels.All(l => l.renderers.Contains(shoe)) && levels[0].renderers.Distinct().Count() == 3,
                        car.id + " " + shoe.name + " reuses shoe/carrier/anchor through decreasing visual stages");
                    check(Mathf.Abs(levels[0].screenRelativeTransitionHeight - .04f) < .000001f &&
                        Mathf.Abs(levels[1].screenRelativeTransitionHeight - .015f) < .000001f &&
                        Mathf.Abs(levels[2].screenRelativeTransitionHeight - .0035f) < .000001f && visualLod.fadeMode == LODFadeMode.None && visualLod.size > 0,
                        car.id + " " + shoe.name + " conservative local stages and final cull are authored");
                    var mat = shoe.sharedMaterial;
                    check(mat.name == "5AT_brake_shoe_native" && mat.IsKeywordEnabled("_EMISSION") && mat.HasProperty("_EmissionColor") &&
                        mat.GetColor("_EmissionColor").maxColorComponent == 0f, car.id + " " + shoe.name + " supports native emission and starts cold");
                    check(mat.GetFloat("_Glossiness") <= .08f && mat.GetFloat("_Metallic") == 0f, car.id + " " + shoe.name + " cold surface stays matte");
                    var mesh = shoe.GetComponent<MeshFilter>().sharedMesh; bool uvFree = true;
                    for (int channel = 0; channel < 8; channel++) { var uv = new List<Vector2>(); mesh.GetUVs(channel, uv); uvFree &= uv.Count == 0; }
                    check(uvFree, car.id + " " + shoe.name + " has no authored UV channels");
                    var bounds = mesh.bounds;
                    check(Mathf.Abs(Mathf.Abs(bounds.center.x) - .7675f) < .0001f && Mathf.Abs(bounds.size.x - .085f) < .0001f,
                        car.id + " " + shoe.name + " occupies the 85 mm tread band clear of the flange");
                }
                var pullRods = root.GetComponentsInChildren<Renderer>(true).Where(r => r.name.Contains("compensated double pull rods")).ToArray();
                check(pullRods.Length == 2, car.id + " two fixed pull-rod assemblies");
                foreach (var rod in pullRods)
                {
                    var group = rod.GetComponent<LODGroup>();
                    check(group && group.GetLODs().Length == 3 && group.GetLODs().All(l => l.renderers.Length == 1 && l.renderers[0] == rod) &&
                        Mathf.Abs(group.GetLODs()[2].screenRelativeTransitionHeight - .008f) < .000001f,
                        car.id + " " + rod.name + " retains one renderer and culls before distant body detail");
                }

                var bench = new GameObject(car.id + " native air-brake presentation bench"); bench.SetActive(false); disposable.Add(bench);
                var nativeBrake = bench.AddComponent(brakeType);
                var nativeTrain = bench.AddComponent(T("TrainCar")); SetField(nativeTrain, "brakeSystem", nativeBrake);
                var sliders = root.GetComponentsInChildren(T("CCL.Types.Proxies.Indicators.IndicatorSliderProxy"), true)
                    .Where(c => c.name.Contains(" axle") || c.name.Contains("coupled axle")).ToArray();
                // All new shoe holder names contain axle; ordinary speed/water indicators are excluded.
                check(sliders.Length == expected, car.id + " one native pressure-driven slider per shoe carrier");
                foreach (var proxy in sliders)
                {
                    var pointer = (Transform)NativeField(proxy, "pointer");
                    var nativeSlider = proxy.gameObject.AddComponent(nativeSliderType);
                    foreach (string field in new[] { "pointer", "startPosition", "endPosition", "minValue", "maxValue" })
                        SetField(nativeSlider, field, NativeField(proxy, field));
                    var reader = proxy.gameObject.AddComponent(nativeReaderType);
                    SetField(reader, "train", nativeTrain); SetField(reader, "indicator", nativeSlider);
                    SetField(reader, "fuseId", "");
                    var start = (Vector3)NativeField(proxy, "startPosition");
                    var end = (Vector3)NativeField(proxy, "endPosition");
                    check(Mathf.Abs((end - start).magnitude - UnderBrakeSlack) < .000001f &&
                        (float)NativeField(proxy, "minValue") == 1f && (float)NativeField(proxy, "maxValue") == 1.5f,
                        car.id + " " + proxy.name + " authored slack and absolute-pressure range");
                    foreach (float pressure in new[] { .5f, 1f, 1.25f, 1.5f, 4.5f, 1f, 1.5f })
                    {
                        SetField(nativeBrake, "brakeCylinderPressure", pressure);
                        float read = (float)nativeReaderType.GetProperty("GetPressureValue").GetValue(reader);
                        readerUpdate.Invoke(reader, null);
                        Vector3 target = Vector3.Lerp(start, end, Mathf.InverseLerp(1f, 1.5f, pressure));
                        check(Mathf.Abs(read - pressure) < .000001f && (pointer.localPosition - target).sqrMagnitude < 1e-12f &&
                            Math.Abs((float)nativeValue.GetValue(nativeSlider) - pressure) < .000001f,
                            car.id + " " + proxy.name + " actual native cylinder reader and slider at " + pressure + " bar");
                    }
                    // Leave the exported instance in the released pose for the remaining checks.
                    SetField(nativeBrake, "brakeCylinderPressure", 1f); readerUpdate.Invoke(reader, null);
                }

                var frontHolder = new GameObject("native glow front bogie fixture"); frontHolder.SetActive(false); disposable.Add(frontHolder);
                var rearHolder = new GameObject("native glow rear bogie fixture"); rearHolder.SetActive(false); disposable.Add(rearHolder);
                setupGlows.Invoke(null, new object[] { root, frontHolder.AddComponent(T("Bogie")), rearHolder.AddComponent(T("Bogie")) });
                var glows = root.GetComponents(glowType);
                check(glows.Length == 1, car.id + " actual CCL loader creates one native overheat controller");
                var controller = glows.Single();
                disposable.Add((Object)NativeField(controller, "overheatColor"));
                var importedShoes = (Renderer[])NativeField(controller, "brakeRenderers");
                check(importedShoes.Length == expected && importedShoes.SequenceEqual(shoes), car.id + " actual CCL loader forwards every registered shoe");
                var importedGradient = (Gradient)NativeField(NativeField(controller, "overheatColor"), "colorGradient");
                foreach (float t in new[] { 0f, .1f, .3f, .5f, 1f })
                    check(UnderBrakeColourDelta(importedGradient.Evaluate(t), gradient.Evaluate(t)) < .00001f, car.id + " loader copies stock HDR gradient at " + t);

                glowType.GetMethod("Awake", BF).Invoke(controller, null);
                SetField(controller, "bs", nativeBrake);
                var iterator = (IEnumerator)glowType.GetMethod("OverheatUpdate", BF).Invoke(controller, null);
                var heat = NativeField(nativeBrake, "heatController");
                foreach (float temperature in new[] { 25f, 599f, 600f, 601f, 800f, 1000f })
                {
                    SetField(heat, "temperature", temperature); heatTick.Invoke(heat, new object[] { 0f, 0f });
                    float percent = (float)NativeField(heat, "overheatPercentage");
                    check(Mathf.Abs(percent - Mathf.InverseLerp(600f, 1000f, temperature)) < .00001f, car.id + " native heat normalization at " + temperature + " C");
                    iterator.MoveNext();
                    Color wanted = importedGradient.Evaluate(percent); bool all = true;
                    foreach (var shoe in shoes)
                    {
                        var block = new MaterialPropertyBlock(); shoe.GetPropertyBlock(block);
                        all &= UnderBrakeColourDelta(block.GetColor("_EmissionColor"), wanted) < .00001f;
                    }
                    check(all, car.id + " actual native overheat iterator writes stock colour to all shoes at " + temperature + " C");
                }
                SetField(heat, "temperature", 25f); heatTick.Invoke(heat, new object[] { 0f, 0f });
                // This is the native action called by the cooling transition. The
                // Editor bench does not create or schedule a real game coroutine.
                glowType.GetMethod("SetOverheatPropertyBlockToAllRenderers", BF).Invoke(controller, new object[] { null });
                bool cleared = true;
                foreach (var shoe in shoes) { var block = new MaterialPropertyBlock(); shoe.GetPropertyBlock(block); cleared &= block.isEmpty; }
                check(cleared && (float)NativeField(heat, "overheatPercentage") == 0f, car.id + " native cooling action clears every shoe emission block");
                var nonShoes = root.GetComponentsInChildren<Renderer>(true).Except(shoes).Where(r => r.name.Contains("hanger and carrier") || r.name.Contains("pull rods"));
                check(nonShoes.All(r => { var block = new MaterialPropertyBlock(); r.GetPropertyBlock(block); return block.isEmpty; }), car.id + " hangers and pull rods never receive brake heat emission");
            }
        }
        catch (Exception e) { code = 1; report.AppendLine(e.ToString()); }
        finally
        {
            if (cachedGradient != null) cachedGradient.SetValue(null, previousCachedGradient);
            if (pluginSettings != null) pluginSettings.SetValue(null, previousPluginSettings);
            foreach (var item in disposable.AsEnumerable().Reverse()) if (item) Object.DestroyImmediate(item);
            if (bundle) bundle.Unload(true);
            AppDomain.CurrentDomain.AssemblyResolve -= resolver;
        }
        report.AppendLine("Checks: " + count + "; exit code: " + code + ". Isolated installed-code presentation fixture; full-game timing, live copied-bogie presentation and handbrake-only motion are not tested.");
        File.WriteAllText(Path.Combine(output, "native_brake_presentation_checks.txt"), report.ToString());
        EditorApplication.Exit(code);
    }

    static float UnderBrakeColourDelta(Color a, Color b) => Mathf.Max(Mathf.Abs(a.r - b.r), Mathf.Abs(a.g - b.g), Mathf.Abs(a.b - b.b), Mathf.Abs(a.a - b.a));
}
