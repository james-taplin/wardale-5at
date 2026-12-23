using System;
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
    public static void CheckPrimer()
    {
        string dir = Environment.GetEnvironmentVariable("PROTO_CHECK_OUT"); Directory.CreateDirectory(dir);
        var report = new StringBuilder(); int count = 0, failures = 0;
        Action<bool,string> check = (ok,msg) => { count++; if (!ok) failures++; report.AppendLine((ok ? "PASS " : "FAIL ") + msg); };
        string game = @"B:\SteamLibrary\steamapps\common\Derail Valley";
        ResolveEventHandler resolve = (s,e) => {
            string name = new AssemblyName(e.Name).Name + ".dll";
            foreach (string folder in new[] { "DerailValley_Data/Managed", "Mods/DVCustomCarLoader" }) {
                string path = Path.Combine(game, folder, name); if (File.Exists(path)) return Assembly.LoadFrom(path);
            } return null;
        };
        AppDomain.CurrentDomain.AssemblyResolve += resolve;
        GameObject holder = null;
        try {
            Assembly.LoadFrom(Path.Combine(game,"DerailValley_Data/Managed/Assembly-CSharp.dll"));
            Assembly.LoadFrom(Path.Combine(game,"DerailValley_Data/Managed/DV.Simulation.dll"));
            Assembly.LoadFrom(Path.Combine(game,"Mods/DVCustomCarLoader/CCL.Importer.dll"));
            holder = new GameObject("Inactive primer bench"); holder.SetActive(false);
            var source = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_CCL_CARS/PROTO 5AT/PROTO5AT_template.prefab");
            var prefab = Object.Instantiate(source, holder.transform);
            // Also allows a pre-build investigation on the unchanged 0.9.4 source prefab.
            if (!prefab.transform.Find("[sim]/fiveATPrimeFuel")) BuildPhysicalPrimer(prefab.transform.Find("[sim]"));
            var selected = prefab.transform.Find("[sim]").Cast<Transform>().Where(t=>t.name.StartsWith("fiveATPrime")).Select(t=>t.name)
                .Concat(new[]{"firebox","fiveATFuse","fiveATCharge","fiveATBus","fiveATPowerSum","fiveATPower","fiveATBattery","fiveATDynamoCharger"}).ToArray();
            foreach (float dt in new[]{.001f,.005f,.02f,.1f,1f})
            foreach (var scenario in new[]{"open","closed","closed-buffer","off","flat","empty","partial","top-up","generator-closed"}) {
                var supplied = new Dictionary<string,float> {
                    {"fiveATOilSupply.MASTER",scenario.StartsWith("closed")||scenario=="generator-closed"?0:1},
                    {"fiveATCharge.NORMALIZED",scenario=="flat"?0:1}, {"fiveATCharge.AMOUNT",scenario=="flat"?0:1},
                    {"tenderCoal.AMOUNT",scenario=="empty"?0:scenario=="partial"?.4f:FuelLitres}, {"tenderCoal.CONSUME_EXT_IN",0},
                    {"coalDumpControl.EXT_IN",.5f},{"waterDetector.STATE_EXT_IN",0},{"traction.FORWARD_SPEED_EXT_IN",0},
                    {"boiler.PRESSURE",1},{"boiler.TEMPERATURE",20},{"boiler.IS_BROKEN",0},{"fiveATCombustionAir.OUT",0},
                    {"fiveATPoweredLampLoad.OUTPUT",0},{"fiveATPoweredAuxLoad.OUTPUT",0},{"fiveATBuzzerLoad.OUT",0},{"fiveATFuelCutLoad.OUT",0},
                    {"dynamo.DYNAMO_FLOW_NORMALIZED",scenario=="generator-closed"?1:0}
                };
                using (var g = new PhysicsGraph(prefab,selected,supplied)) {
                    var fuse = g.fuses["fiveATFuse.MAIN"]; fuse.GetType().GetMethod("ChangeState").Invoke(fuse,new object[]{scenario!="off"});
                    if (scenario=="top-up"||scenario=="closed-buffer") NativeSet(g.ports["firebox.COAL_CONTROL_EXT_IN"],BurnerBufferKg*.5f);
                    var buttonGO = new GameObject("Native primer button"); buttonGO.transform.SetParent(holder.transform,false);
                    var button = buttonGO.AddComponent(T("DV.CabControls.NonVR.ButtonNonVR"));
                    var feeder = buttonGO.AddComponent(T("DV.Simulation.Ports.InteractablePortFeeder"));
                    feeder.GetType().GetField("portId").SetValue(feeder,"firebox.IGNITION_EXT_IN");
                    feeder.GetType().GetMethod("Init").Invoke(feeder,new[]{g.ports["firebox.IGNITION_EXT_IN"],null});
                    feeder.GetType().GetMethod("SetupControlChangedListeners").Invoke(feeder,null);
                    double drawn = 0;
                    Action<float> chargeEvent = v=>{if(v>0)drawn+=v;};
                    g.ports["fiveATCharge.CONSUME_EXT_IN"].GetType().GetEvent("ValueUpdatedInternally").AddEventHandler(g.ports["fiveATCharge.CONSUME_EXT_IN"],chargeEvent);
                    button.GetType().GetMethod("SetValue").Invoke(button,new object[]{1f,Enum.ToObject(T("DV.CabControls.ControlImplBase+SetValueSource"),0)});
                    g.Tick(dt);
                    bool allowed = !new[]{"closed","closed-buffer","off","flat","generator-closed"}.Contains(scenario);
                    float expected = scenario=="closed-buffer"?BurnerBufferKg*.5f:!allowed||scenario=="empty"?0:scenario=="partial"?.4f/BurnerMultiplier:BurnerBufferKg;
                    string label = scenario+" dt="+dt;
                    check(Math.Abs(g.Read("firebox.COAL_LEVEL")-expected)<.0001f,label+": bounded fuel inventory");
                    // The native firebox clears FIRE_ON again if there is no fuel.
                    check(g.Read("firebox.FIRE_ON")== (allowed&&scenario!="empty"?1:0),label+": ignition supply/power interlock");
                    check(g.Read("firebox.IGNITION_EXT_IN")==0 && (float)button.GetType().GetProperty("Value").GetValue(button)==0,label+": native request/button reset");
                    float expectedFuel = expected*BurnerMultiplier-(scenario=="top-up"||scenario=="closed-buffer"?BurnerBufferKg*.5f*BurnerMultiplier:0);
                    check(Math.Abs(g.Read("tenderCoal.CONSUME_EXT_IN")-expectedFuel)<.0001f,label+": real tender fuel cost");
                    bool powered = scenario!="off" && scenario!="flat";
                    check(Math.Abs(drawn-(powered?150d*dt/1000000d:0))<.00000001d,label+": electrical cost including closed supply and running generator");
                    NativeSet(g.ports["tenderCoal.CONSUME_EXT_IN"],0);
                    for(int i=0;i<10;i++)g.Tick(dt);
                    check(g.Read("tenderCoal.CONSUME_EXT_IN")==0 && g.Read("fiveATPrimeLoad.OUT")==0,label+": no extra fuel/load after one press");
                    feeder.GetType().GetMethod("Deinit").Invoke(feeder,null); Object.DestroyImmediate(buttonGO);
                }
            }
        } catch(Exception e) { failures++; report.AppendLine(e.ToString()); }
        finally { if(holder)Object.DestroyImmediate(holder); AppDomain.CurrentDomain.AssemblyResolve-=resolve; }
        report.AppendLine("Checks: "+count+"; failures: "+failures+". Installed native simulators and feeder; inactive native button SetValue event path, not live grabbing/VR/HUD.");
        File.WriteAllText(Path.Combine(dir,"primer-checks.txt"),report.ToString()); EditorApplication.Exit(failures==0?0:1);
    }
}
