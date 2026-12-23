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
    // Runs the installed native main/sub/headlight controllers, including optic
    // visibility. Decoder numbers alone did not reveal the original defect.
    sealed class NativeLampBench : IDisposable
    {
        public readonly GameObject root;
        readonly Component main, optimizer;
        readonly ScriptableObject gameParams;
        readonly bool front;
        readonly object control;
        readonly object powerFuse;
        readonly Dictionary<string, Component[]> heads = new Dictionary<string, Component[]>();
        readonly Dictionary<string, Light[]> spots = new Dictionary<string, Light[]>();
        public NativeLampBench(GameObject prefab, bool front)
        {
            this.front = front;
            root = Object.Instantiate(prefab); root.SetActive(false);
            var lighting = root.transform.Find("5AT lighting");
            optimizer = lighting.gameObject.AddComponent(T("DV.Simulation.Cars.CarLightsOptimizer"));
            SetField(optimizer, "headLightGlass", new[] { lighting.gameObject });
            optimizer.GetType().GetMethod("Initialize").Invoke(optimizer, null);
            foreach (string name in new[] { "GlaresOptimizationGroup", "BeamsOptimizationGroup", "HeadlightsOptimizationGroup" })
                SetField(optimizer.GetType().GetProperty(name).GetValue(optimizer), "enabled", true);
            gameParams = ScriptableObject.CreateInstance(T("GameParams"));
            gameParams.GetType().GetProperty("AutoHeadlightsDirectionAllowed").SetValue(gameParams, false);
            gameParams.GetType().GetProperty("AutoHeadlightsOnOffAllowed").SetValue(gameParams, false);
            main = lighting.gameObject.AddComponent(T("DV.Simulation.Cars.HeadlightsMainController"));
            var subMap = new Dictionary<Component, Component>();
            var nativeSubs = NativeField(main, "allSubControllers");
            foreach (Component proxy in lighting.GetComponentsInChildren(T(LightsPrefix + "HeadlightsSubControllerStandardProxy"), true))
            {
                var sub = proxy.gameObject.AddComponent(T("DV.Simulation.Cars.HeadlightsSubControllerStandard"));
                SetField(sub, "isFront", front); SetField(sub, "optimizer", optimizer);
                T("DV.Simulation.Cars.HeadlightsSubControllerBase").GetField("gameParams", BF).SetValue(sub, gameParams);
                var proxies = ((IEnumerable)NativeField(proxy, "headlights")).Cast<Component>().ToArray();
                var nativeHeads = new List<Component>();
                foreach (var hp in proxies)
                {
                    hp.GetType().GetMethod("AfterImport").Invoke(hp, null);
                    var h = hp.gameObject.AddComponent(T("DV.Simulation.Cars.Headlight"));
                    foreach (string field in new[] { "glare", "headlightRenderer", "emissionMaterialLit", "emissionMaterialUnlit" }) SetField(h, field, NativeField(hp, field));
                    var bd = Activator.CreateInstance(T("VolumetricBeamControllerBase+VolumetricBeamData"));
                    var source = NativeField(hp, "beamData"); var bp = (Component)NativeField(source, "beam");
                    if (bp)
                    {
                        var beam = bp.gameObject.AddComponent(T("VLB.VolumetricLightBeam"));
                        SetField(bd, "beam", beam);
                    }
                    foreach (string field in new[] { "intensityOutsideMax", "intensityInsideMax" }) SetField(bd, field, NativeField(source, field));
                    SetField(h, "beamData", bd); nativeHeads.Add(h);
                }
                var arr = Array.CreateInstance(T("DV.Simulation.Cars.Headlight"), nativeHeads.Count);
                for (int i = 0; i < nativeHeads.Count; i++) arr.SetValue(nativeHeads[i], i);
                SetField(sub, "headlights", arr);
                var lights = (Light[])NativeField(proxy, "lightSources"); SetField(sub, "lightSources", lights);
                heads.Add(proxy.name, nativeHeads.ToArray()); spots.Add(proxy.name, lights);
                subMap.Add(proxy, sub); nativeSubs.GetType().GetMethod("Add").Invoke(nativeSubs, new object[] { sub });
            }
            var mp = lighting.GetComponent(T(LightsPrefix + "HeadlightsMainControllerProxy"));
            Type setupType = T("DV.Simulation.Cars.HeadlightsMainController+HeadlightSetup");
            foreach (bool end in new[] { true, false })
            {
                string field = end ? "headlightSetupsFront" : "headlightSetupsRear";
                var rows = ((IEnumerable)NativeField(mp, field)).Cast<Component>().ToArray();
                var arr = Array.CreateInstance(setupType, rows.Length);
                for (int i = 0; i < rows.Length; i++)
                {
                    var list = ((IEnumerable)NativeField(rows[i], "subControllers")).Cast<Component>().ToArray();
                    var subs = Array.CreateInstance(T("DV.Simulation.Cars.HeadlightsSubControllerBase"), list.Length);
                    for (int j = 0; j < list.Length; j++) subs.SetValue(subMap[list[j]], j);
                    arr.SetValue(Activator.CreateInstance(setupType, Enum.ToObject(T("DV.Simulation.Cars.HeadlightsMainController+HeadlightSetting"), Convert.ToInt32(NativeField(rows[i], "setting"))), subs, (bool)NativeField(rows[i], "mainOffSetup")), i);
                }
                SetField(main, field, arr); SetField(main, end ? "mainOffSetupFront" : "mainOffSetupRear", arr.GetValue(0));
            }
            control = NativePort("lampControl", 0, "EXTERNAL_IN");
            SetField(main, "headlightControlFront", front ? control : NativePort("unusedFront",0,"EXTERNAL_IN"));
            SetField(main, "headlightControlRear", front ? NativePort("unusedRear",0,"EXTERNAL_IN") : control);
            var fuseDef = Activator.CreateInstance(T("LocoSim.Definitions.FuseDefinition"),"POWER",true,0f);
            powerFuse = Activator.CreateInstance(T("LocoSim.Implementations.Fuse"),"lampBench",fuseDef);
            main.GetType().GetProperty("PowerFuse").SetValue(main,powerFuse);
        }
        public void Set(float value)
        {
            NativeSet(control, value);
            // Use the actual control-change entry point, including its power gate.
            main.GetType().GetMethod("OnControlChanged", BF).Invoke(main, new object[] { value, front });
        }
        public void Power(bool on)
        {
            powerFuse.GetType().GetMethod("ChangeState").Invoke(powerFuse,new object[] { on });
            main.GetType().GetMethod("OnFuseChanged", BF).Invoke(main, new object[] { on });
        }
        public string VisibleGroup => string.Join(",", heads.Where(x => x.Value.Any(h => ((GameObject)NativeField(h, "glare")).activeSelf)).Select(x => x.Key));
        public void Check(string expected, Action<bool,string> check, string label)
        {
            check(VisibleGroup == expected, label + ": visible optic group " + (VisibleGroup == "" ? "Off" : VisibleGroup));
            foreach (var pair in heads)
            {
                bool on = pair.Key == expected;
                check(pair.Value.All(h => ((GameObject)NativeField(h, "glare")).activeSelf == on && ((Renderer)NativeField(h, "headlightRenderer")).sharedMaterial.name.StartsWith(on ? (pair.Key == "Red" ? "lens_red" : "lens_white") : "lens_unlit")), label + ": " + pair.Key + " visibility/emission agree");
                check(spots[pair.Key].All(l => l.enabled == on), label + ": " + pair.Key + " road lights agree");
                check(pair.Value.All(h => (bool)h.GetType().GetProperty("BeamsOn").GetValue(h) == (on && (pair.Key == "Dipped" || pair.Key == "Full") && NativeField(NativeField(h, "beamData"), "beam") != null)), label + ": " + pair.Key + " beam states agree");
            }
        }
        public void Dispose() { Object.DestroyImmediate(root); Object.DestroyImmediate(gameParams); }
    }
    public static void CheckLightsAndBuzzer()
    {
        string dir = Environment.GetEnvironmentVariable("PROTO_CHECK_OUT") ?? OutPath("build_out/cp30_lights"); Directory.CreateDirectory(dir);
        var report = new StringBuilder(); int code = 0, count = 0;
        Action<bool,string> check = (ok,msg) => { count++; report.AppendLine((ok ? "PASS " : "FAIL ") + msg); if (!ok) code = 1; };
        string managed = @"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed", ccl = @"B:\SteamLibrary\steamapps\common\Derail Valley\Mods\DVCustomCarLoader";
        ResolveEventHandler resolver = (sender,e) => { foreach (string folder in new[] { managed,ccl,Path.Combine(managed,"UnityModManager"),Path.Combine(Path.GetDirectoryName(ccl),"CommsRadioAPI") }) { string p = Path.Combine(folder,new AssemblyName(e.Name).Name+".dll"); if (File.Exists(p)) return Assembly.LoadFrom(p); } return null; };
        AppDomain.CurrentDomain.AssemblyResolve += resolver;
        try
        {
            foreach (string dll in new[] { "Assembly-CSharp.dll", "DV.Simulation.dll" }) Assembly.LoadFrom(Path.Combine(managed,dll));
            Assembly.LoadFrom(Path.Combine(ccl,"CCL.Importer.dll"));
            var loco = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_CCL_CARS/PROTO 5AT/PROTO5AT_template.prefab");
            var tender = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_CCL_CARS/PROTO 5AT tender/PROTO5AT_tender_template.prefab");
            CheckCoupledLampBroadcast(loco,tender,check);
            using (var graph = new PhysicsGraph(loco,new[] { "fiveATLightSelector" },new Dictionary<string,float>()))
            using (var f = new NativeLampBench(loco,true))
            using (var r = new NativeLampBench(tender,false))
            {
                string[] expectedF = { "Red","Red","Red","","Markers","Dipped","Full" };
                string[] expectedR = { "Full","Dipped","Markers","","Red","Red","Red" };
                // Traverse both directions, so repeated native enum values cannot
                // conceal a failure to switch optic groups.
                foreach (int i in Enumerable.Range(0,7).Concat(Enumerable.Range(0,7).Reverse()))
                {
                    NativeSet(graph.ports["fiveATLightSelector.HEADLIGHTS_EXT_IN"],i/6f); graph.Tick(.1f);
                    f.Set(graph.Read("fiveATLightSelector.FRONT_HEADLIGHTS_EXT_IN")); r.Set(graph.Read("fiveATLightSelector.REAR_HEADLIGHTS_EXT_IN"));
                    f.Check(expectedF[i],check,"position "+i+" front"); r.Check(expectedR[i],check,"position "+i+" rear");
                }
                f.Power(false); r.Power(false); f.Check("",check,"power cut front"); r.Check("",check,"power cut rear");
                f.Power(true); r.Power(true); f.Check("Red",check,"power restored front"); r.Check("Full",check,"power restored rear");
            }
            var interior = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_CCL_CARS/PROTO 5AT/PROTO5AT_interior.prefab");
            var buzzer = interior.transform.Find("Controls/Control warning_buzzer");
            check(buzzer.GetComponent(T("CCL.Types.Proxies.Controls.ToggleSwitchProxy")) && !buzzer.GetComponent(T("CCL.Types.Proxies.Controls.LeverProxy")),"buzzer has a native latching toggle instead of an axis");
            check(buzzer.GetComponent(T("CCL.Types.Proxies.Controls.ToggleSwitchUseKeyboardInputProxy")),"buzzer keyboard uses the native toggle action");
            check(Get<string>(buzzer.GetComponent(T("CCL.Types.Proxies.Controls.InteractablePortFeederProxy")),"portId")=="bellControl.EXT_IN","buzzer toggle still drives the electric buzzer");
            var holder = new GameObject("Native buzzer toggle"); holder.SetActive(false);
            try
            {
                var toggle = holder.AddComponent(T("DV.CabControls.NonVR.ToggleSwitchNonVR"));
                for (int i=0;i<6;i++)
                {
                    T("DV.CabControls.ToggleSwitchBase").GetMethod("Use").Invoke(toggle,null);
                    check((float)toggle.GetType().GetProperty("Value").GetValue(toggle)==(i%2==0?1:0),"buzzer click "+(i+1)+" latches at exact "+(i%2==0?1:0));
                }
            } finally { Object.DestroyImmediate(holder); }
            // Run the installed assistant's own curves against our working glass.
            string fireman = Path.Combine(Path.GetDirectoryName(ccl), "FiremanAssistant", "FiremanAssistant.dll");
            if (File.Exists(fireman))
            {
                var asm = Assembly.LoadFrom(fireman);
                var water = interior.GetComponentInChildren(T("CCL.Types.Proxies.Controls.LocoIndicatorReaderProxy"));
                var scale = (Component)NativeField(water,"locoWaterLevel");
                var boiler = loco.transform.Find("[sim]/boiler").GetComponent(T("CCL.Types.Proxies.Simulation.Steam.BoilerDefinitionProxy"));
                float lo = Get<float>(scale,"minValue"), hi = Get<float>(scale,"maxValue");
                float crown = Get<float>(boiler,"crownSheetNormalizedWaterLevel"), outlet = Get<float>(boiler,"steamOutletNormalizedWaterLevel");
                var method = asm.GetType("FireManAssist.WaterMonitor").GetMethod("CalculateInjectorTargetCurve");
                check(lo>crown && hi<outlet,"glass bottom above crown and top below steam outlet");
                var result = new StringBuilder("Working glass="+lo+".."+hi+", crown="+crown+", outlet="+outlet+"\n");
                foreach(string curveName in new[]{"Startup","LowPressure","HighPressure","Default"}) {
                    var curve=Enum.Parse(asm.GetType("FireManAssist.WaterCurve"),curveName);
                    foreach(float level in new[]{crown-.1f,crown,lo}) {
                        float feed=(float)method.Invoke(null,new object[]{level,curve,lo,hi});
                        check(feed==1f,"Fireman "+curveName+" demands full feed at water "+level);
                        result.AppendLine(curveName+" level="+level+" feed="+feed);
                    }
                    float top=(float)method.Invoke(null,new object[]{hi,curve,lo,hi});
                    check(top==0f,"Fireman "+curveName+" stops feed at glass top");
                    result.AppendLine(curveName+" level="+hi+" feed="+top);
                }
                result.AppendLine("Water threshold incompatibility corrected. Oil firing and live feed performance remain separate acceptance work. No assistant settings or code changed.");
                File.WriteAllText(Path.Combine(dir,"fireman-water-range.txt"),result.ToString());
            }
        }
        catch(Exception e) { code=1; report.AppendLine(e.ToString()); }
        finally { AppDomain.CurrentDomain.AssemblyResolve -= resolver; }
        report.AppendLine("Checks: "+count+"; exit code: "+code+". Isolated native controllers; in-game acceptance pending.");
        File.WriteAllText(Path.Combine(dir,"checks.txt"),report.ToString()); EditorApplication.Exit(code);
    }

    static void CheckCoupledLampBroadcast(GameObject loco,GameObject tender,Action<bool,string> check)
    {
        using(var engine=AuxGraph(loco))
        using(var rear=new PhysicsGraph(tender,new[]{"fiveATLights","fiveATLightFuse","fiveATLightFuseControl"},new Dictionary<string,float>()))
        using(var lamps=new NativeLampBench(tender,false))
        {
            var holder=new GameObject("Native coupled lamp broadcast");holder.SetActive(false);
            var consumers=new List<Component>();
            try
            {
                foreach(var row in new[]{("fiveATLightSelector.REAR_HEADLIGHTS_EXT_IN","fiveATLights.REAR","FIVE_AT_REAR_LAMPS"),("fiveATLightSignal.OUTPUT","fiveATLights.POWER","FIVE_AT_LAMP_POWER")})
                {
                    var c=holder.AddComponent(T("DV.Simulation.Controllers.BroadcastPortValueConsumer"));
                    SetField(c,"consumerPort",rear.ports[row.Item2]);SetField(c,"connectionTag",row.Item3);
                    var type=NativeField(engine.ports[row.Item1],"valueType");
                    bool compatible=(bool)c.GetType().GetMethod("IsCompatible").Invoke(c,new[]{(object)row.Item3,type});
                    check(compatible,"coupled lamps native broadcast accepts "+row.Item3+" with "+type);
                    if(!compatible)throw new InvalidOperationException("Lamp broadcast type mismatch "+row.Item3);
                    c.GetType().GetMethod("Connect").Invoke(c,new[]{engine.ports[row.Item1]});consumers.Add(c);
                }
                string[] expected={"Full","Dipped","Markers","","Red","Red","Red"};
                foreach(int i in Enumerable.Range(0,7).Concat(Enumerable.Range(0,7).Reverse()))
                {
                    NativeSet(engine.ports["fiveATLightSelector.HEADLIGHTS_EXT_IN"],i/6f);engine.Tick(.1f);rear.Tick(.1f);
                    check(rear.FuseState("fiveATLightFuse.POWER"),"coupled lamps tender power closes at selector "+i);
                    lamps.Power(rear.FuseState("fiveATLightFuse.POWER"));lamps.Set(rear.Read("fiveATLights.REAR"));
                    lamps.Check(expected[i],check,"broadcast selector "+i);
                }
                foreach(bool on in new[]{false,true})
                {
                    engine.Fuse("fiveATFuse.MAIN",on);engine.Tick(.1f);rear.Tick(.1f);
                    check(rear.FuseState("fiveATLightFuse.POWER")==on,"broadcast MAIN "+on+" reaches tender fuse");
                    lamps.Power(rear.FuseState("fiveATLightFuse.POWER"));lamps.Set(rear.Read("fiveATLights.REAR"));lamps.Check(on?"Full":"",check,"broadcast MAIN "+on);
                }
                foreach(var c in consumers)c.GetType().GetMethod("Disconnect").Invoke(c,null);
                rear.Tick(.1f);check(!rear.FuseState("fiveATLightFuse.POWER")&&rear.Read("fiveATLights.REAR")==0,"uncoupled tender loses lamp power and selection");
                // Reversal proof: native consumer rejects the previous STATE-typed power port.
                var bad=NativePort("oldPower",0,"EXTERNAL_IN");SetField(bad,"valueType",Enum.ToObject(T("LocoSim.Definitions.PortValueType"),51));
                var probe=holder.AddComponent(T("DV.Simulation.Controllers.BroadcastPortValueConsumer"));SetField(probe,"consumerPort",bad);SetField(probe,"connectionTag","FIVE_AT_LAMP_POWER");
                check(!(bool)probe.GetType().GetMethod("IsCompatible").Invoke(probe,new[]{(object)"FIVE_AT_LAMP_POWER",NativeField(engine.ports["fiveATLightSignal.OUTPUT"],"valueType")}),"old STATE power consumer reproduces silent native rejection");
            }
            finally{foreach(var c in consumers)c.GetType().GetMethod("Disconnect").Invoke(c,null);Object.DestroyImmediate(holder);}
        }
    }
}
