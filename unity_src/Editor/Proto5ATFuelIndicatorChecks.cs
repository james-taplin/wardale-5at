using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    public static void CheckFuelIndicators()
    {
        string dir = Environment.GetEnvironmentVariable("PROTO_CHECK_OUT") ?? OutPath("build_out/fuel-indicator-checks");
        Directory.CreateDirectory(dir);
        var report = new StringBuilder(); int count = 0, code = 0;
        Action<bool,string> check = (ok,msg) => { count++; report.AppendLine((ok ? "PASS " : "FAIL ") + msg); if (!ok) code = 1; };
        string managed = @"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed";
        string ccl = @"B:\SteamLibrary\steamapps\common\Derail Valley\Mods\DVCustomCarLoader";
        ResolveEventHandler resolve = (sender,e) => {
            foreach (string folder in new[] { managed, ccl }) { string p = Path.Combine(folder, new AssemblyName(e.Name).Name + ".dll"); if (File.Exists(p)) return Assembly.LoadFrom(p); }
            return null;
        };
        AppDomain.CurrentDomain.AssemblyResolve += resolve;
        try {
            Assembly.LoadFrom(Path.Combine(managed, "Assembly-CSharp.dll"));
            Assembly.LoadFrom(Path.Combine(managed, "DV.Simulation.dll"));
            Assembly.LoadFrom(Path.Combine(ccl, "CCL.Importer.dll"));
            const string folder = "Assets/_CCL_CARS/PROTO 5AT/PROTO5AT";
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(folder + "_template.prefab");
            using(var g=AuxGraph(prefab,2,22,0))
            {
                for(int mask=0;mask<8;mask++)
                {
                    for(int i=0;i<3;i++)NativeSet(g.ports[AncillaryControls[i]],(mask>>i)&1);
                    RunAux(g,.3f);
                    for(int i=0;i<3;i++)check(g.Read(AncillaryPort(i))==((mask>>i)&1),AncillaryNames[i]+" follows independent switch in combination "+mask);
                }
                g.Fuse("fiveATFuse.MAIN",false);RunAux(g,.3f);
                for(int i=0;i<3;i++)check(g.Read(AncillaryPort(i))==0,AncillaryNames[i]+" dark with MAIN disconnected");
            }
            var sound=AssetDatabase.LoadAssetAtPath<GameObject>(folder+"_Sound.prefab");
            check(!sound.transform.Find("[sim] Engine/Lubricator") && !sound.transform.Find("[sim] Engine/PrimingCrank"),"lubricator and priming squeak audio systems omitted");
            check(sound.transform.Find("[sim] Engine/ValveGearNoOil") && sound.transform.Find("[sim] Engine/ValveGearDamaged"),"low-oil and damaged valve-gear audio warnings retained");
            var sand=prefab.transform.Find("[sim]/sand").GetComponents<Component>().Single(x=>x.GetType().Name=="ResourceContainerProxy");
            check(Get<float>(sand,"capacity")==900 && Get<float>(sand,"defaultValue")==900,"sand capacity and fresh-spawn fill are 900 (previously 600)");
            var nodes = new[] { "oilValve", "atomizerValve", "atomizer", "fiveATGatedOilFeed", "oilBurner", "fiveATFuelCutState", "fiveATFuelMeter", "fiveATFuelAvailable", "fiveATFuelAvailableLimit", "fiveATFuelAvailablePositive", "fiveATFuelMeterRate", "fiveATFuelFlow" };
            foreach (float dt in new[] { .02f, .1f, .5f }) {
                using (var g = new PhysicsGraph(prefab, nodes, new Dictionary<string,float> {
                    { "oilValve.EXT_IN", 1 }, { "atomizerValve.EXT_IN", 1 }, { "fiveATOilSupply.MASTER", 1 },
                    { "tenderCoal.AMOUNT", FuelLitres }, { "tenderCoal.CONSUME_EXT_IN", 0 },
                    { "firebox.COAL_LEVEL", 0 }, { "firebox.COAL_CAPACITY", BurnerBufferKg }, { "firebox.COAL_CONTROL_EXT_IN", 0 }
                })) {
                    foreach (float feed in new[] { 0f, .5f, 1f }) {
                        NativeSet(g.ports["oilValve.EXT_IN"], feed); RunAux(g, 30, dt);
                        float rate = g.Read(FuelFlowPort), expected = RatedFuelLitresPerSecond * 60 * feed;
                        check(Mathf.Abs(rate - expected) < .002f, "metered feed " + feed + " -> " + rate + " L/min at step " + dt);
                    }
                    check(g.Read("fiveATFuelCutState.OUT") == 0, "open tender shutoff has no cut warning at step " + dt);
                    NativeSet(g.ports["tenderCoal.AMOUNT"], 0); g.Tick(dt);
                    check(g.Read(FuelFlowPort) == 0, "empty/disconnected fuel supply reads zero at step " + dt);
                    NativeSet(g.ports["tenderCoal.AMOUNT"], FuelLitres); g.Tick(dt);
                    check(g.Read(FuelFlowPort) > 27, "fuel supply restoration restores metered reading at step " + dt);
                    NativeSet(g.ports["fiveATOilSupply.MASTER"], 0); g.Tick(dt);
                    check(g.Read("fiveATFuelCutState.OUT") == 1, "closed/disconnected tender shutoff immediately signals cut at step " + dt);
                    RunAux(g, 30, dt);
                    check(g.Read(FuelFlowPort) < .0001f, "master shutoff winds metered flow down to zero at step " + dt);
                }
            }
            using (var g = AuxGraph(prefab, 2, 22, 0)) {
                g.Fuse("fiveATFuse.LIGHTS", false); g.Fuse("fiveATFuse.AUX", false); g.Fuse("fiveATFuse.BUZZER", false);
                RunAux(g, 2);
                check(g.Read(FuelCutPort) == 0 && g.Read("fiveATPower.OUTPUT") == 0, "open tender master: cut lamp dark and no warning load");
                NativeSet(g.ports["fiveATOilSupply.MASTER"], 0); RunAux(g, 1);
                check(g.Read(FuelCutPort) == 1 && Mathf.Abs(g.Read("fiveATPower.OUTPUT") - .5f) < .0001f, "MAIN on / branch fuses off: red cut lamp on, native demand 0.5 W");
                g.Fuse("fiveATFuse.MAIN", false); RunAux(g, 1);
                check(g.Read(FuelCutPort) == 0 && g.Read("fiveATPower.OUTPUT") == 0, "MAIN off: cut lamp and its battery demand both off");
                g.Fuse("fiveATFuse.MAIN", true); RunAux(g, 1);
                check(g.Read(FuelCutPort) == 1, "MAIN restoration relights warning while tender master stays closed");
                NativeSet(g.ports["fiveATOilSupply.MASTER"], 1); RunAux(g, 1);
                check(g.Read(FuelCutPort) == 0 && g.Read("fiveATPower.OUTPUT") == 0, "opening tender master extinguishes warning and load");
            }
            using (var g = AuxGraph(prefab, 0, 22, 0)) {
                NativeSet(g.ports["fiveATOilSupply.MASTER"], 0); RunAux(g, 2);
                check(!g.FuseState("fiveATFuse.MAIN") && g.Read(FuelCutPort) == 0, "flat battery trips MAIN and extinguishes warning");
            }
            var toggleHolder = new GameObject("Native lubricator toggle bench"); toggleHolder.SetActive(false);
            try {
                var toggle = toggleHolder.AddComponent(T("DV.CabControls.NonVR.ToggleSwitchNonVR"));
                var use = T("DV.CabControls.ToggleSwitchBase").GetMethod("Use");
                for (int i = 0; i < 6; i++) {
                    use.Invoke(toggle, null);
                    float value = (float)toggle.GetType().GetProperty("Value").GetValue(toggle);
                    check(value == (i % 2 == 0 ? 1 : 0), "native lubricator Use produces exact " + value + " on click " + (i + 1));
                }
            } finally { Object.DestroyImmediate(toggleHolder); }
            CheckFuelInstrumentPresentation(folder, dir, check);
        } catch (Exception e) { code = 1; report.AppendLine(e.ToString()); }
        finally { AppDomain.CurrentDomain.AssemblyResolve -= resolve; }
        report.AppendLine("Checks: " + count + "; exit code: " + code + ". Isolated native bench; full game acceptance pending.");
        File.WriteAllText(Path.Combine(dir, "checks.txt"), report.ToString()); EditorApplication.Exit(code);
    }
    static Component NativeFuelReader(Transform holder, object port, string indicatorType, params string[] fields)
    {
        var proxy = holder.GetComponent(T("CCL.Types.Proxies.Indicators." + indicatorType + "Proxy"));
        var native = holder.gameObject.AddComponent(T(indicatorType));
        foreach (string field in fields) SetField(native, field, NativeField(proxy, field));
        if (indicatorType == "IndicatorEmission" || indicatorType == "IndicatorModelChanger") native.GetType().GetMethod("Awake", BF).Invoke(native, null);
        var rp = holder.GetComponent(T("CCL.Types.Proxies.Indicators.IndicatorPortReaderProxy"));
        var reader = holder.gameObject.AddComponent(T("DV.Simulation.Ports.IndicatorPortReader"));
        foreach (string field in new[] { "portId", "valueMultiplier", "valueOffset", "useAbsoluteValue", "useZeroAsDefaultValue" }) SetField(reader, field, NativeField(rp, field));
        reader.GetType().GetMethod("Init").Invoke(reader, new[] { port, null, null }); return reader;
    }
    static void CheckFuelInstrumentPresentation(string folder, string dir, Action<bool,string> check)
    {
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        var body = Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(folder + "_template.prefab")); body.transform.Find("[interior LOD]").gameObject.SetActive(false);
        var cab = Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(folder + "_interior.prefab"));
        foreach (var group in Object.FindObjectsOfType<LODGroup>()) group.ForceLOD(0);
        foreach (var ps in Object.FindObjectsOfType<ParticleSystem>()) ps.gameObject.SetActive(false);
        RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat; RenderSettings.ambientLight = Color.white * .7f;
        var key = new GameObject("Fuel instruments review light").AddComponent<Light>(); key.type = LightType.Directional; key.transform.rotation = Quaternion.Euler(35, 155, 0); key.intensity = 1.2f;
        var dial = cab.transform.Find("Fuel flow gauge"); var lens = cab.transform.Find("Fuel cut warning/Red lens");
        var seatMeshes=body.GetComponentsInChildren<MeshFilter>(true).Concat(cab.GetComponentsInChildren<MeshFilter>(true)).Where(x=>x.sharedMesh.name.StartsWith("cab_fittings") && !x.sharedMesh.name.Contains("extra")).ToArray();
        check(seatMeshes.Length>=3,"cab fittings checked at all three LODs");
        foreach(var mesh in seatMeshes)
        {
            var vertices=mesh.sharedMesh.vertices;
            var seat=mesh.sharedMesh.triangles.Select(i=>mesh.transform.TransformPoint(vertices[i])).Where(p=>Mathf.Abs(p.x)>=.7899f && Mathf.Abs(p.x)<=1.2751f && p.y>=1.6999f && p.y<=2.4501f && p.z>=-3.5601f && p.z<=-3.1799f).ToArray();
            check(seat.Length==0,"seat faces removed: "+mesh.sharedMesh.name);
        }
        check(lens.GetComponent<Renderer>().sharedMaterial.shader.name=="5AT/Warning Lens", "warning lens avoids CCL opaque Standard shader replacement");
        var flow = NativePort(FuelFlowPort, 0); var cut = NativePort(FuelCutPort, 0);
        var dialReader = NativeFuelReader(dial, flow, "IndicatorGauge", "needle", "minValue", "maxValue", "minAngle", "maxAngle", "rotationAxis");
        var lensReader = NativeFuelReader(lens, cut, "IndicatorModelChanger", "minValue", "maxValue", "indicatorModels", "switchPercentage");
        foreach (float value in new[] { 0f, 15f, 30f, 0f }) {
            NativeSet(flow, value);
            var expected = Quaternion.AngleAxis(-135 + value * 9, Vector3.back);
            check(Quaternion.Angle(dial.Find("Needle").localRotation, expected) < .01f, "native port reader positions needle at " + value + " L/min");
        }
        foreach (float value in new[] { 0f, 1f, 0f }) {
            NativeSet(cut, value);
            var lit=lens.Find("Illuminated lens");
            check(lit.gameObject.activeSelf==(value>0) && Mathf.Abs(lit.GetComponent<Renderer>().sharedMaterial.GetColor("_EmissionColor").r-3)<.0001f, "native warning model follows " + value + " with static HDR emission");
        }
        foreach (var state in new[] { ("fuel_cut", 1f, 0f), ("full_feed", 0f, RatedFuelLitresPerSecond * 60) }) {
            NativeSet(cut, state.Item2); NativeSet(flow, state.Item3);
            Capture(Path.Combine(dir, state.Item1 + ".png"), new Vector3(-.05f, 2.86f, -3.50f), new Vector3(-.05f, 2.86f, -2.8f), .26f);
        }
        Capture(Path.Combine(dir, "backhead_context.png"), new Vector3(0, 2.9f, -4.0f), new Vector3(0, 2.9f, -2.8f), .64f);
        Capture(Path.Combine(dir,"seat_window.png"),new Vector3(.50f,2.95f,-3.15f),new Vector3(-1.10f,2.30f,-3.766f),0);
        var ancillaryPorts=new List<object>();var ancillaryReaders=new List<Component>();
        for(int i=0;i<3;i++)
        {
            var node=cab.transform.Find("Ancillary status/"+AncillaryNames[i]+"/Lens");
            check(Get<string>(node.GetComponent(T("CCL.Types.Proxies.Indicators.IndicatorPortReaderProxy")),"portId")==AncillaryPort(i),AncillaryNames[i]+" lens wired to correct gated signal");
            var p=NativePort(AncillaryPort(i),0);ancillaryPorts.Add(p);
            ancillaryReaders.Add(NativeFuelReader(node,p,"IndicatorEmission","minValue","maxValue","binary","valueThreshold","lag","emissionColor","renderers"));
            foreach(float state in new[]{1f,0f})
            {
                NativeSet(p,state);var block=new MaterialPropertyBlock();node.GetComponent<Renderer>().GetPropertyBlock(block);
                check(Mathf.Abs(block.GetColor("_EmissionColor").g-state*2)<.001f,AncillaryNames[i]+" native emission state "+state);
            }
        }
        foreach(float state in new[]{0f,1f})
        {
            foreach(var p in ancillaryPorts)NativeSet(p,state);
            Capture(Path.Combine(dir,"ancillaries_"+(state>0?"on":"off")+".png"),new Vector3(.60f,2.13f,-3.55f),new Vector3(.60f,2.13f,-2.80f),.25f);
        }
        foreach(var r in ancillaryReaders)r.GetType().GetMethod("Deinit").Invoke(r,null);
        dialReader.GetType().GetMethod("Deinit").Invoke(dialReader, null); lensReader.GetType().GetMethod("Deinit").Invoke(lensReader, null);
    }
}
