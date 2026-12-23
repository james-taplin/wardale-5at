// Editor-only cold-start regression fixture. Uses installed native implementations
// on the current generated prefabs; exported wiring is audited independently.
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
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    public static void CheckColdCabLighting()
    {
        // Do not create a scene from executeMethod during Editor startup.
        EditorApplication.update-=ColdCabLightingReady;
        EditorApplication.update+=ColdCabLightingReady;
    }
    static void ColdCabLightingReady()
    {
        if(EditorApplication.isCompiling||EditorApplication.isUpdating)return;
        EditorApplication.update-=ColdCabLightingReady;
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
        string dir=Environment.GetEnvironmentVariable("PROTO_CHECK_OUT")??OutPath("build_out/cold-lighting-checks");
        Directory.CreateDirectory(dir);
        bool baseline=Environment.GetEnvironmentVariable("PROTO_BASELINE")=="1";
        var report=new StringBuilder();var failed=new List<string>();int count=0,code=0;
        Action<bool,string> check=(ok,label)=>{count++;report.AppendLine((ok?"PASS ":"FAIL ")+label);if(!ok)failed.Add(label);};
        string game=@"B:\SteamLibrary\steamapps\common\Derail Valley",managed=Path.Combine(game,"DerailValley_Data/Managed"),ccl=Path.Combine(game,"Mods/DVCustomCarLoader");
        ResolveEventHandler resolver=(s,e)=>{
            foreach(string folder in new[]{managed,ccl,Path.Combine(managed,"UnityModManager")}){
                string p=Path.Combine(folder,new AssemblyName(e.Name).Name+".dll");if(File.Exists(p))return Assembly.LoadFrom(p);
            }
            string mod=Directory.GetFiles(Path.Combine(game,"Mods"),new AssemblyName(e.Name).Name+".dll",SearchOption.AllDirectories).FirstOrDefault();
            return mod==null?null:Assembly.LoadFrom(mod);
        };
        AppDomain.CurrentDomain.AssemblyResolve+=resolver;
        try {
            Assembly.LoadFrom(Path.Combine(managed,"Assembly-CSharp.dll"));Assembly.LoadFrom(Path.Combine(ccl,"CCL.Importer.dll"));
            var variants=AssetDatabase.FindAssets("t:CustomCarVariant",new[]{"Assets/_CCL_CARS"})
                .Select(AssetDatabase.GUIDToAssetPath).Select(AssetDatabase.LoadAssetAtPath<CCL.Types.CustomCarVariant>).ToArray();
            var engineVariant=variants.Single(v=>v.id==Loco.Id);var tenderVariant=variants.Single(v=>v.id==Tender.Id);
            var source=engineVariant.prefab;var tenderSource=tenderVariant.prefab;
            var body=Object.Instantiate(source);body.SetActive(false);body.transform.Find("[interior LOD]").gameObject.SetActive(false);
            var cab=Object.Instantiate(engineVariant.interiorPrefab);cab.SetActive(false);
            var proxy=body.GetComponentInChildren(T("CCL.Types.Proxies.Controllers.CabLightsControllerProxy"),true);
            var light=(GameObject)((IList)NativeField(proxy,"lights"))[0];
            var optimizer=body.GetComponentInChildren(T("CCL.Types.Proxies.Headlights.CarLightsOptimizerProxy"),true);
            var gates=((IList)NativeField(optimizer,"cabLights")).Cast<GameObject>().ToArray();
            check(gates.Length==1 && gates[0]!=light && light.transform.IsChildOf(gates[0].transform),"distance gate is a separate ancestor of the switched cab lamp");
            var nativeLight=proxy.gameObject.AddComponent(T("DV.Simulation.Cars.CabLightsController"));ImportMapComponent(proxy,nativeLight);
            var update=nativeLight.GetType().GetMethod("UpdateLightState",BF);
            var warning=cab.transform.Find("Fuel cut warning/Red lens");var lit=warning.Find("Illuminated lens");
            using(var tender=new PhysicsGraph(tenderSource,new[]{"fiveATOilMaster"},new Dictionary<string,float>(),null,true))
            using(var graph=new PhysicsGraph(source,AuxiliaryNodes.Concat(new[]{"fiveATOilSupply"}),new Dictionary<string,float>{
                {"boiler.PRESSURE",22},{"dynamoControl.EXT_IN",0},{"compressorControl.EXT_IN",0},{"lubricatorControl.EXT_IN",0},
                {"compressor.ACTIVATION_SIGNAL_EXT_IN",0},{"compressor.MAIN_RES_PRESSURE_NORMALIZED",1},{"bellControl.EXT_IN",0},
                {"fiveATLightSupply.TENDER_PRESENT",1}},null,true)) {
                check(tender.Read("fiveATOilMaster.EXT_IN")==0,"cold tender native default is shut without overriding its initial port");
                var consumer=cab.AddComponent(T("DV.Simulation.Controllers.BroadcastPortValueConsumer"));
                ImportMapComponent(source.transform.Find("[sim]/fiveATOilSupply").GetComponent(T(SimPrefix+"BroadcastPortValueConsumerProxy")),consumer);
                SetField(consumer,"consumerPort",graph.ports["fiveATOilSupply.MASTER"]);
                check((bool)consumer.GetType().GetMethod("IsCompatible").Invoke(consumer,new[]{(object)"FIVE_AT_OIL_MASTER",NativeField(tender.ports["fiveATOilMaster.EXT_IN"],"valueType")}),"native tender master broadcast is compatible");
                consumer.GetType().GetMethod("Connect").Invoke(consumer,new[]{tender.ports["fiveATOilMaster.EXT_IN"]});
                var reader=ImportedReader(warning,"IndicatorModelChanger",graph.ports[FuelCutStatePort],graph.fuses["fiveATFuse.MAIN"]);
                SetField(nativeLight,"controlPort",graph.ports["fiveATCabLight.EXT_IN"]);SetField(nativeLight,"powerFuse",graph.fuses["fiveATLighting.OUT"]);
                graph.Fuse("fiveATFuse.LIGHTS",false);graph.Fuse("fiveATFuse.AUX",false);graph.Fuse("fiveATFuse.BUZZER",false);
                RunAux(graph,.3f);update.Invoke(nativeLight,null);
                check(!graph.FuseState("fiveATFuse.MAIN")&&!lit.gameObject.activeSelf,"cold MAIN-off warning starts dark");
                // Native optimizer's proximity contract is SetActive on its
                // targets. Exercise that contract while native power state is off.
                var group=Activator.CreateInstance(T("DV.Simulation.Cars.CarLightsOptimizer+FixedOptimizationGroup"),new object[]{gates,2500f});
                Action<bool> proximity=near=>{foreach(GameObject go in (IEnumerable)group.GetType().GetProperty("OptimizingGameObjects").GetValue(group))go.SetActive(near);};
                body.SetActive(true);cab.SetActive(true);proximity(true);
                check(!light.activeInHierarchy,"approaching the cold cab does not activate the unpowered lamp");
                RenderSettings.ambientMode=UnityEngine.Rendering.AmbientMode.Flat;RenderSettings.ambientLight=Color.white*.10f;
                Capture(Path.Combine(dir,"cold_ceiling.png"),new Vector3(.35f,3.1f,-3.9f),new Vector3(0,3.68f,-4.45f),.30f);
                graph.Fuse("fiveATFuse.MAIN",true);RunAux(graph,.3f);update.Invoke(nativeLight,null);
                check(lit.gameObject.activeSelf,"MAIN alone illuminates FUEL CUT from the tender's actual cold default");
                Capture(Path.Combine(dir,"main_only_warning.png"),new Vector3(-.167f,2.855f,-4.0f),new Vector3(-.167f,2.855f,-2.8f),.17f);
                // Explicit shut/open and persisted-open states remain valid.
                foreach(var state in new[]{("shut",0f,true),("open",1f,false),("shut_again",0f,true)}) {
                    NativeSet(tender.ports["fiveATOilMaster.EXT_IN"],state.Item2);RunAux(graph,.3f);
                    check(lit.gameObject.activeSelf==state.Item3,"tender "+state.Item1+" warning follows actual native port");
                    check(Mathf.Abs(graph.Read("fiveATPower.OUTPUT")-(state.Item3?.5f:0f))<.0001f,"tender "+state.Item1+" warning electrical demand");
                }
                NativeSet(tender.ports["fiveATOilMaster.EXT_IN"],1);var saved=tender.sims["fiveATOilMaster"].GetType().GetMethod("GetSaveStateData").Invoke(tender.sims["fiveATOilMaster"],null);
                NativeSet(tender.ports["fiveATOilMaster.EXT_IN"],0);
                tender.sims["fiveATOilMaster"].GetType().GetMethod("SetSaveStateData").Invoke(tender.sims["fiveATOilMaster"],new[]{saved});RunAux(graph,.3f);
                check(tender.Read("fiveATOilMaster.EXT_IN")==1&&!lit.gameObject.activeSelf,"explicitly saved open master restores and extinguishes warning");
                consumer.GetType().GetMethod("Disconnect").Invoke(consumer,null);RunAux(graph,.3f);
                check(graph.Read("fiveATOilSupply.MASTER")==0&&lit.gameObject.activeSelf,"disconnected tender master raises warning");
                graph.Fuse("fiveATFuse.MAIN",false);RunAux(graph,.3f);update.Invoke(nativeLight,null);
                check(!lit.gameObject.activeSelf,"MAIN off extinguishes disconnected-tender warning");
                graph.Fuse("fiveATFuse.MAIN",true);graph.Fuse("fiveATFuse.LIGHTS",true);RunAux(graph,.3f);update.Invoke(nativeLight,null);
                check(!light.activeInHierarchy,"MAIN and LIGHTS alone do not switch on the cab lamp");
                NativeSet(graph.ports["fiveATCabLight.EXT_IN"],1);RunAux(graph,.3f);update.Invoke(nativeLight,null);
                check(light.activeInHierarchy,"cab switch lights the powered lamp");
                proximity(false);check(!light.activeInHierarchy&&light.activeSelf,"far distance hides gate without overwriting on switch state");
                proximity(true);check(light.activeInHierarchy,"near distance restores the switched-on lamp");
                graph.Fuse("fiveATFuse.MAIN",false);RunAux(graph,.3f);update.Invoke(nativeLight,null);proximity(false);proximity(true);
                check(!light.activeInHierarchy,"distance cycles cannot relight lamp after MAIN opens");
                graph.Fuse("fiveATFuse.MAIN",true);RunAux(graph,.3f);update.Invoke(nativeLight,null);
                check(light.activeInHierarchy,"MAIN restoration respects the still-on cab switch");
                Capture(Path.Combine(dir,"powered_ceiling.png"),new Vector3(.35f,3.1f,-3.9f),new Vector3(0,3.68f,-4.45f),.30f);
                NativeSet(graph.ports["fiveATCabLight.EXT_IN"],0);RunAux(graph,.3f);update.Invoke(nativeLight,null);proximity(false);proximity(true);
                check(!light.activeInHierarchy,"cab switch off remains dark through distance cycles");
                reader.GetType().GetMethod("Deinit").Invoke(reader,null);
            }
            // Baseline verifies the two specific cold-default and topology defects;
            // unrelated assertions must still pass.
            var expected=new HashSet<string>{"distance gate is a separate ancestor of the switched cab lamp","cold tender native default is shut without overriding its initial port",
                "approaching the cold cab does not activate the unpowered lamp","MAIN alone illuminates FUEL CUT from the tender's actual cold default",
                "far distance hides gate without overwriting on switch state","distance cycles cannot relight lamp after MAIN opens","cab switch off remains dark through distance cycles"};
            if(baseline)check(failed.Count>=4&&failed.All(expected.Contains),"baseline reproduces only the expected cold-start/distance-binding defects");
            code=baseline?(failed.All(expected.Contains)?0:1):(failed.Count==0?0:1);
        }catch(Exception e){code=1;report.AppendLine(e.ToString());}
        finally{AppDomain.CurrentDomain.AssemblyResolve-=resolver;}
        report.AppendLine("Checks: "+count+"; failed assertions: "+failed.Count+"; baseline="+baseline+"; exit code: "+code);
        report.AppendLine("Actual CCL mapping/native control, broadcast, saved-state and indicator behavior; proximity SetActive contract driven explicitly. Game acceptance pending.");
        File.WriteAllText(Path.Combine(dir,"checks.txt"),report.ToString());EditorApplication.Exit(code);
    }
}
