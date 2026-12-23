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
    // HISTORICAL pre-0.9.8 oil-primer prototype bench; its scaler and direct-prime
    // assumptions are superseded. Current water checks: CheckWaterGlass100.
    // Current full firing checks: reference/cp97_burner_water native fixtures.
    public static void CheckFiringAndWater()
    {
        string dir = Environment.GetEnvironmentVariable("PROTO_CHECK_OUT") ?? OutPath("build_out/firing-water-checks");
        bool baseline = Environment.GetEnvironmentVariable("PROTO_BASELINE") == "1";
        Directory.CreateDirectory(dir);
        var report = new StringBuilder(); var ledger = new StringBuilder("case,time_s,pressure_gauge,fire_C,air_kg_s,oxygen,buffer,heat_W,fuel_L,water_kg\n");
        int code = 0, count = 0;
        Action<bool,string> check = (ok,msg) => { report.AppendLine((ok ? "PASS " : "FAIL ")+msg); count++; if(!ok) code=1; };
        string managed = @"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed";
        string ccl = @"B:\SteamLibrary\steamapps\common\Derail Valley\Mods\DVCustomCarLoader";
        ResolveEventHandler resolve = (sender,e) => {
            foreach(string folder in new[]{managed,ccl}) { string p=Path.Combine(folder,new AssemblyName(e.Name).Name+".dll"); if(File.Exists(p)) return Assembly.LoadFrom(p); }
            return null;
        };
        AppDomain.CurrentDomain.AssemblyResolve += resolve;
        try {
            Assembly.LoadFrom(Path.Combine(managed,"Assembly-CSharp.dll"));
            Assembly.LoadFrom(Path.Combine(managed,"DV.Simulation.dll"));
            Assembly.LoadFrom(Path.Combine(ccl,"CCL.Importer.dll"));
            string folder="Assets/_CCL_CARS/PROTO 5AT/PROTO5AT";
            var prefab=AssetDatabase.LoadAssetAtPath<GameObject>(folder+"_template.prefab");
            foreach(var scenario in new[]{("cold-full",1f,1f,1f,1f), ("cold-half-atomiser",1f,.35f,1f,1f), ("cold-damper-closed",1f,1f,0f,1f)}) {
                var supplied=new Dictionary<string,float>{
                    {"coalDumpControl.EXT_IN",.5f},{"waterDetector.STATE_EXT_IN",0},{"traction.FORWARD_SPEED_EXT_IN",0},
                    {"oilValve.EXT_IN",scenario.Item2},{"fiveATOilSupply.MASTER",1},{"atomizerValve.EXT_IN",scenario.Item3},
                    {"tenderCoal.AMOUNT",FuelLitres},{"tenderCoal.CONSUME_EXT_IN",0},{"injector.EXT_IN",0},{"blowdown.EXT_IN",0},
                    {"tenderWater.AMOUNT",46000},{"tenderWater.CONSUME_EXT_IN",0},{"steamEngine.EXHAUST_FLOW",0},
                    {"steamEngine.MAX_FLOW",12},{"blower.EXT_IN",scenario.Item5},{"damper.EXT_IN",scenario.Item4},{"whistle.EXT_IN",0},
                    {"fiveATCylinderSteamMass.OUT",0},{"compressor.STEAM_CONSUMPTION",0},{"dynamo.STEAM_CONSUMPTION",0},{"fiveATBus.ZERO_STEAM",0}
                };
                var nodes=new[]{"oilValve","atomizerValve","atomizer","fiveATGatedOilFeed","oilBurner","firebox","boiler","fiveATPhysics","fiveATBoilerHeat","exhaust","steamConsumptionCalculator","fiveATBurnerAir","fiveATBurnerDamper","fiveATDampedBurnerAir","fiveATCombustionAir"};
                using(var g=new PhysicsGraph(prefab,nodes,supplied)) {
                    NativeSet(g.ports["firebox.COAL_CONTROL_EXT_IN"],.6f/BurnerMultiplier); NativeSet(g.ports["firebox.IGNITION_EXT_IN"],1);
                    if(baseline && g.sims.ContainsKey("fiveATCombustionAir")) {
                        var airReference=NativeField(g.sims["firebox"],"airFlow");
                        // Native references deliberately reject rebinding. Only this
                        // temporary test object is disconnected before restoring the old edge.
                        SetField(airReference,"port",null);
                        airReference.GetType().GetMethod("SetPortReference").Invoke(airReference,new[]{g.ports["exhaust.AIR_FLOW"]});
                        check(Object.ReferenceEquals(NativeField(airReference,"port"),g.ports["exhaust.AIR_FLOW"]),"reversed test really uses inherited exhaust air");
                    }
                    // Simulated operator maintains the original inventory; this is not
                    // an automatic feed controller in the shipped locomotive.
                    double fuel=0,tailFuel=0; const float dt=.1f; float fullAt=-1; bool feeding=false;
                    for(int i=0;i<12000;i++) {
                        float mass=g.Read("boiler.WATER_MASS"); if(mass<4950) feeding=true; if(mass>5000) feeding=false;
                        NativeSet(g.ports["injector.EXT_IN"],feeding ? 1f : 0f);
                        g.Tick(dt); fuel+=g.Read("tenderCoal.CONSUME_EXT_IN"); NativeSet(g.ports["tenderCoal.CONSUME_EXT_IN"],0); NativeSet(g.ports["tenderWater.CONSUME_EXT_IN"],0);
                        if(i==8999) tailFuel=fuel;
                        if(fullAt<0 && g.Read("boiler.PRESSURE")>=21.9f) fullAt=(i+1)*dt;
                        if(i%600==599) ledger.AppendLine(string.Join(",",new object[]{scenario.Item1,(i+1)*dt,g.Read("boiler.PRESSURE")-1,g.Read("firebox.TEMPERATURE"),g.Read(baseline ? "exhaust.AIR_FLOW" : "fiveATCombustionAir.OUT"),g.Read("firebox.OXYGEN_AVAILABILITY"),g.Read("firebox.COAL_LEVEL_NORMALIZED"),g.Read("fiveATBoilerHeat.OUT"),fuel,g.Read("boiler.WATER_MASS")}));
                    }
                    report.AppendLine(scenario.Item1+": 20 min; gauge="+(g.Read("boiler.PRESSURE")-1)+" bar; fire="+g.Read("firebox.TEMPERATURE")+" C; air="+g.Read(baseline ? "exhaust.AIR_FLOW" : "fiveATCombustionAir.OUT")+" kg/s; heat="+g.Read("fiveATBoilerHeat.OUT")+" W; fuel="+fuel+" L; time to 20.9 bar gauge="+fullAt+" s.");
                    check(g.Read("firebox.FIRE_ON")==1,"one prime sustains cold fire: "+scenario.Item1);
                    if(scenario.Item1=="cold-full" && baseline) check(g.Read("firebox.TEMPERATURE")<850 && fullAt>900,"restoring inherited draught reproduces weak stationary fire and slow pressure rise");
                    if(scenario.Item1=="cold-full" && !baseline) {
                        check(g.Read("firebox.OXYGEN_AVAILABILITY")>.95f,"full stationary firing has sufficient combustion air");
                        check(g.Read("firebox.TEMPERATURE")>1350,"full stationary fire reaches rated temperature");
                        check(fullAt>0 && fullAt<600,"cold native boiler reaches working pressure within ten minutes without repeated priming");
                        check(g.Read("boiler.PRESSURE")>21.9f && g.Read("boiler.IS_BROKEN")==0 && g.Read("boiler.WATER_MASS")>4900,"twenty-minute full-fire test stays pressurized with maintained water inventory");
                        check(Math.Abs((fuel-tailFuel)/300-RatedFuelLitresPerSecond)<.002,"stationary firing consumes the existing rated fuel flow, not extra heat");
                        NativeSet(g.ports["fiveATOilSupply.MASTER"],0);
                        for(int i=0;i<600;i++) { g.Tick(dt); NativeSet(g.ports["tenderCoal.CONSUME_EXT_IN"],0); }
                        check(g.Read("oilBurner.STOKING_NORMALIZED")<.0001f,"tender master closes both burner admission and its air allowance");
                        check(g.Read("fiveATBoilerHeat.OUT")<RatedFuelThermalWatts*.1f,"closing oil master allows residual buffer heat to wind down");
                    }
                }
            }
            CheckNativeWaterColumns(folder,dir,baseline,report,check);
        } catch(Exception e) { code=1; report.AppendLine(e.ToString()); }
        finally { AppDomain.CurrentDomain.AssemblyResolve-=resolve; }
        report.AppendLine("Checks: "+count+"; exit code: "+code+". Isolated native bench; no game/save changes.");
        File.WriteAllText(Path.Combine(dir,"checks.txt"),report.ToString()); File.WriteAllText(Path.Combine(dir,"ledger.csv"),ledger.ToString());
        EditorApplication.Exit(code);
    }

    static void CheckNativeWaterColumns(string folder,string dir,bool baseline,StringBuilder report,Action<bool,string> check)
    {
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
        var body=Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(folder+"_template.prefab")); body.transform.Find("[interior LOD]").gameObject.SetActive(false);
        var cab=Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(folder+"_interior.prefab"));
        foreach(var group in Object.FindObjectsOfType<LODGroup>()) group.ForceLOD(0);
        foreach(var ps in Object.FindObjectsOfType<ParticleSystem>()) ps.gameObject.SetActive(false);
        RenderSettings.ambientMode=UnityEngine.Rendering.AmbientMode.Flat; RenderSettings.ambientLight=Color.white*.7f;
        var key=new GameObject("Water glass review light").AddComponent<Light>(); key.type=LightType.Directional;key.transform.rotation=Quaternion.Euler(35,155,0);key.intensity=1.2f;
        var port=NativePort("boiler.WATER_LEVEL_NORMALIZED",0);
        var readers=new List<Component>();
        foreach(string name in new[]{"water_column_L","water_column_R"}) {
            var holder=cab.transform.Find("Indicator "+name);
            if(baseline) { var liquid=holder.Find(name);liquid.localScale=new Vector3(liquid.localScale.x,liquid.localScale.y,.6f); }
            var proxy=holder.GetComponent(T("CCL.Types.Proxies.Indicators.IndicatorScalerProxy"));
            var indicator=holder.gameObject.AddComponent(T("IndicatorScaler"));
            foreach(string field in new[]{"indicatorToScale","minValue","maxValue","startScale","endScale"}) SetField(indicator,field,NativeField(proxy,field));
            var proxyReader=holder.GetComponent(T("CCL.Types.Proxies.Indicators.IndicatorPortReaderProxy"));
            var reader=holder.gameObject.AddComponent(T("DV.Simulation.Ports.IndicatorPortReader"));
            foreach(string field in new[]{"portId","valueMultiplier","valueOffset","useAbsoluteValue","useZeroAsDefaultValue"}) SetField(reader,field,NativeField(proxyReader,field));
            reader.GetType().GetMethod("Init").Invoke(reader,new[]{port,null,null}); readers.Add(reader);
        }
        foreach(float value in new[]{.50f,.60f,.62f,.66f,.705f,.79f,.875f,.96f,.98f,.705f}) {
            NativeSet(port,value);
            foreach(string name in new[]{"water_column_L","water_column_R"}) {
                var holder=cab.transform.Find("Indicator "+name);var filter=holder.Find(name).GetComponent<MeshFilter>();
                var bounds=filter.GetComponent<MeshRenderer>().bounds;
                report.AppendLine(name+": input="+value+", visible height="+bounds.size.y+", bottom="+bounds.min.y+", top="+bounds.max.y);
                check(Mathf.Abs((float)holder.GetComponent(T("IndicatorScaler")).GetType().GetProperty("Value").GetValue(holder.GetComponent(T("IndicatorScaler")))-value)<.00001f,name+" native port reader follows level "+value);
                if(!baseline) { check(Mathf.Abs(bounds.size.y-.44f*Mathf.InverseLerp(.62f,.96f,value))<.001f,name+" visible height matches working-glass fraction at "+value); check(Mathf.Abs(bounds.min.y-2.52f)<.001f,name+" bottom stays at lower glass fitting"); }
            }
            if(value==.62f || value==.79f || value==.96f) Capture(Path.Combine(dir,"water_"+Mathf.RoundToInt(Mathf.InverseLerp(.62f,.96f,value)*100)+".png"),new Vector3(0,2.76f,-3.45f),new Vector3(0,2.76f,-2.75f),.51f);
        }
        foreach(var reader in readers) reader.GetType().GetMethod("Deinit").Invoke(reader,null);
    }
}

