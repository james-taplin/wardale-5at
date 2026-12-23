// Editor-only report investigation. No asset saves, imports, builds or game edits.
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using CCL.Types;
using UnityEditor;
using UnityEngine;

public static partial class Proto5ATBuild
{
    public static void CheckBeginnerWater100()
    {
        string managed = @"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed";
        string ccl = @"B:\SteamLibrary\steamapps\common\Derail Valley\Mods\DVCustomCarLoader";
        string output = OutPath("reference/cp90_beginner_report/water");
        Directory.CreateDirectory(output);
        var report = new StringBuilder(); int count = 0, failures = 0;
        Action<bool,string> check = (ok,label) => { count++; if(!ok)failures++; report.AppendLine((ok?"PASS ":"FAIL ")+label); };
        ResolveEventHandler resolver = (sender,args) => {
            foreach(string dir in new[]{managed,ccl}) {
                string path=Path.Combine(dir,new AssemblyName(args.Name).Name+".dll");
                if(File.Exists(path))return Assembly.LoadFrom(path);
            }
            return null;
        };
        AppDomain.CurrentDomain.AssemblyResolve+=resolver;
        AssetBundle bundle=null;
        try {
            Assembly.LoadFrom(Path.Combine(managed,"Assembly-CSharp.dll"));
            Assembly.LoadFrom(Path.Combine(managed,"DV.Simulation.dll"));
            Assembly.LoadFrom(Path.Combine(ccl,"CCL.Importer.dll"));
            string path=OutPath("build_out/release099/Wardale 5AT/ccl_bundle");
            bundle=AssetBundle.LoadFromFile(path);
            var pack=bundle.LoadAllAssets<CustomCarPack>().Single();pack.AfterImport();
            var variant=pack.Cars.SelectMany(c=>c.liveries).Single(v=>v.id=="PROTO5AT");variant.AfterImport();
            var prefab=variant.prefab;var sim=prefab.transform.Find("[sim]");
            var conn=sim.GetComponent(T(SimPrefix+"SimConnectionsDefinitionProxy"));
            var refs=((IEnumerable)NativeField(conn,"portReferenceConnections")).Cast<object>()
                .ToDictionary(r=>(string)NativeField(r,"portReferenceId"),r=>(string)NativeField(r,"portId"));
            check(refs["boiler.INJECTOR"]=="injector.EXT_IN","exact released water feed reads injector, not main fuel wheel");
            check(refs["boiler.WATER"]=="tenderWater.AMOUNT","released injector reads coupled tender water amount");
            check(refs["boiler.WATER_CONSUMPTION"]=="tenderWater.CONSUME_EXT_IN","released water consumption routes to tender water debit");
            float max=Get<float>(Named(sim,"boiler","CCL.Types.Proxies.Simulation.Steam.BoilerDefinitionProxy"),"maxInjectorRate");
            check(Math.Abs(max-7.0833333f)<.0001f,"released full feed is 7.0833 kg/s nominal, 425 L/min");
            foreach(var scenario in new[]{
                ("cold-full-feed",1f,46000f,1f,0f),
                ("three-bar-gauge-full-feed",4f,46000f,1f,0f),
                ("working-pressure-full-feed",22f,46000f,1f,0f),
                ("working-pressure-feed-closed",22f,46000f,0f,0f),
                ("empty-or-disconnected-tender",22f,0f,1f,0f),
                ("full-feed-and-open-blowdown",22f,46000f,1f,1f)}) {
                var supplied=new Dictionary<string,float>();
                foreach(var row in refs.Where(r=>r.Key.StartsWith("boiler.")))supplied[row.Value]=0;
                supplied[refs["boiler.FEEDWATER_TEMPERATURE"]]=120;
                supplied[refs["boiler.INJECTOR"]]=scenario.Item4;
                supplied[refs["boiler.WATER"]]=scenario.Item3;
                supplied[refs["boiler.BLOWDOWN"]]=scenario.Item5;
                supplied[refs["boiler.FIREBOX_TEMPERATURE"]]=100;
                using(var g=new PhysicsGraph(prefab,new[]{"boiler"},supplied,(id,def)=>{
                    SetField(def,"spawnPressure",scenario.Item2);
                    SetField(def,"spawnWaterLevel",5000f*(1.04f+scenario.Item2*(.00943f-scenario.Item2*.000129f)));
                })) {
                    float before=g.Read("boiler.WATER_MASS");double consumed=0;
                    for(int tick=0;tick<300;tick++) {
                        g.Tick(.1f);consumed+=g.Read("tenderWater.CONSUME_EXT_IN");
                        NativeSet(g.ports["tenderWater.CONSUME_EXT_IN"],0);
                    }
                    float gain=g.Read("boiler.WATER_MASS")-before;
                    report.AppendLine(scenario.Item1+": water gain="+gain+" kg, tender debit="+consumed+
                        " L/30s, final pressure="+g.Read("boiler.PRESSURE")+" abs bar, level="+g.Read("boiler.WATER_LEVEL_NORMALIZED"));
                    bool feed=scenario.Item3>0&&scenario.Item4>0;
                    check(feed?Math.Abs(consumed-max*30)<.2:Math.Abs(consumed)<.001,
                        scenario.Item1+" correct metered feed debit");
                    if(scenario.Item5==0)check(feed?Math.Abs(gain-max*30)<.3:Math.Abs(gain)<.1,
                        scenario.Item1+" correct boiler water mass change");
                    else check(gain<0,"open blowdown can empty boiler despite feed at100percent");
                    check(g.Read("boiler.IS_BROKEN")==0,scenario.Item1+" no boiler failure during controlled short test");
                }
            }
            report.AppendLine("BOUNDARY: exact exported 0.9.9 bundle definitions and installed native boiler implementation. Isolated boiler with explicit tender-supply/control inputs; no actual coupled broadcast lifecycle, hand/HUD input, fire, service station, saves or full game reproduction.");
        } catch(Exception error){failures++;report.AppendLine(error.ToString());}
        finally {if(bundle)bundle.Unload(true);AppDomain.CurrentDomain.AssemblyResolve-=resolver;}
        report.AppendLine("Checks: "+count+"; failures: "+failures);
        File.WriteAllText(Path.Combine(output,"native-water100.txt"),report.ToString());
        EditorApplication.Exit(failures==0?0:1);
    }
}
