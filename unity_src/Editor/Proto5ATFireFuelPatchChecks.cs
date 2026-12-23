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
    static void ImportMapComponent(Component proxy,Component native)
    {
        var mapper=T("CCL.Importer.Mapper").GetProperty("M").GetValue(null);
        mapper.GetType().GetMethod("Map",new[]{typeof(object),typeof(object),typeof(Type),typeof(Type)})
            .Invoke(mapper,new object[]{proxy,native,proxy.GetType(),native.GetType()});
    }
    static Component ImportedReader(Transform node,string indicatorType,object port,object fuse=null)
    {
        var indicator=node.gameObject.AddComponent(T(indicatorType));
        ImportMapComponent(node.GetComponent(T("CCL.Types.Proxies.Indicators."+indicatorType+"Proxy")),indicator);
        indicator.GetType().GetMethod("Awake",BF)?.Invoke(indicator,null);
        var reader=node.gameObject.AddComponent(T("DV.Simulation.Ports.IndicatorPortReader"));
        ImportMapComponent(node.GetComponent(T("CCL.Types.Proxies.Indicators.IndicatorPortReaderProxy")),reader);
        reader.GetType().GetMethod("Init").Invoke(reader,new[]{port,fuse,null});return reader;
    }
    public static void CheckFireFuelPatch()
    {
        string dir=Environment.GetEnvironmentVariable("PROTO_CHECK_OUT");Directory.CreateDirectory(dir);
        var report=new StringBuilder();int count=0,code=0;
        Action<bool,string> check=(ok,label)=>{count++;report.AppendLine((ok?"PASS ":"FAIL ")+label);if(!ok)code=1;};
        string managed=@"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed",ccl=@"B:\SteamLibrary\steamapps\common\Derail Valley\Mods\DVCustomCarLoader";
        ResolveEventHandler resolve=(s,e)=>{foreach(string f in new[]{managed,ccl,Path.Combine(managed,"UnityModManager")}){string p=Path.Combine(f,new AssemblyName(e.Name).Name+".dll");if(File.Exists(p))return Assembly.LoadFrom(p);}return null;};
        AppDomain.CurrentDomain.AssemblyResolve+=resolve;AssetBundle bundle=null;
        try {
            Assembly.LoadFrom(Path.Combine(managed,"Assembly-CSharp.dll"));Assembly.LoadFrom(Path.Combine(managed,"DV.Simulation.dll"));Assembly.LoadFrom(Path.Combine(ccl,"CCL.Importer.dll"));
            bundle=AssetBundle.LoadFromFile(Environment.GetEnvironmentVariable("PROTO_REVIEW_BUNDLE"));
            var pack=bundle.LoadAllAssets<CCL.Types.CustomCarPack>().Single();pack.AfterImport();
            foreach(string suffix in pack.Cars.Single(c=>c.id==Loco.Id).liveries.Select(v=>v.id.Substring(Loco.Id.Length))) {
                EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
                var variant=pack.Cars.Single(c=>c.id=="PROTO5AT").liveries.Single(v=>v.id=="PROTO5AT"+suffix);variant.AfterImport();
                var tenderVariant=pack.Cars.Single(c=>c.id=="PROTO5AT_tender").liveries.Single(v=>v.id=="PROTO5AT_tender"+suffix);tenderVariant.AfterImport();
                // Player bundles do not reliably hydrate simulation-proxy fields in
                // the old authoring Editor when the game's native DLLs are loaded.
                // Test synchronized authoring prefabs through the actual importer;
                // the separate UnityPy audit verifies the released serialized data.
                string prefix="Assets/_CCL_CARS/PROTO 5AT/PROTO5AT"+suffix;
                var sourceLoco=AssetDatabase.LoadAssetAtPath<GameObject>(prefix+"_template.prefab");
                var sourceCab=AssetDatabase.LoadAssetAtPath<GameObject>(prefix+"_interior.prefab");
                var sourceTender=AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_CCL_CARS/PROTO 5AT tender/PROTO5AT_tender"+suffix+"_template.prefab");
                var body=Object.Instantiate(sourceLoco);body.transform.Find("[interior LOD]").gameObject.SetActive(false);
                var cab=Object.Instantiate(sourceCab);cab.SetActive(false);
                foreach(var ps in Object.FindObjectsOfType<ParticleSystem>())ps.gameObject.SetActive(false);
                foreach(var lod in Object.FindObjectsOfType<LODGroup>())lod.ForceLOD(0);
                RenderSettings.ambientMode=UnityEngine.Rendering.AmbientMode.Flat;RenderSettings.ambientLight=Color.white*.1f;
                var lens=cab.transform.Find("Fuel cut warning/Red lens");var lit=lens.Find("Illuminated lens");
                check(!lit.gameObject.activeSelf,suffix+" warning lit model starts hidden");
                check(!lens.GetComponent(T("CCL.Types.Proxies.Indicators.IndicatorEmissionProxy")),suffix+" warning has no runtime emission writer");
                using(var tender=new PhysicsGraph(sourceTender,new[]{"fiveATOilMaster"},new Dictionary<string,float>(),null,true))
                using(var graph=new PhysicsGraph(sourceLoco,AuxiliaryNodes.Concat(new[]{"fiveATOilSupply"}),new Dictionary<string,float>{
                    {"boiler.PRESSURE",22},{"dynamoControl.EXT_IN",0},{"compressorControl.EXT_IN",0},{"lubricatorControl.EXT_IN",0},
                    {"compressor.ACTIVATION_SIGNAL_EXT_IN",0},{"compressor.MAIN_RES_PRESSURE_NORMALIZED",1},{"bellControl.EXT_IN",0},
                    {"fiveATLightSupply.TENDER_PRESENT",1},{"fiveATCabLight.EXT_IN",0},{"fiveATWipers.EXT_IN",0}},null,true)) {
                    var consumer=cab.AddComponent(T("DV.Simulation.Controllers.BroadcastPortValueConsumer"));
                    ImportMapComponent(sourceLoco.transform.Find("[sim]/fiveATOilSupply").GetComponent(T(SimPrefix+"BroadcastPortValueConsumerProxy")),consumer);
                    SetField(consumer,"consumerPort",graph.ports["fiveATOilSupply.MASTER"]);
                    check((bool)consumer.GetType().GetMethod("IsCompatible").Invoke(consumer,new[]{(object)"FIVE_AT_OIL_MASTER",NativeField(tender.ports["fiveATOilMaster.EXT_IN"],"valueType")}),suffix+" actual tender/engine broadcast tag and control units match");
                    consumer.GetType().GetMethod("Connect").Invoke(consumer,new[]{tender.ports["fiveATOilMaster.EXT_IN"]});
                    var reader=ImportedReader(lens,"IndicatorModelChanger",graph.ports[FuelCutStatePort],graph.fuses["fiveATFuse.MAIN"]);
                    graph.Fuse("fiveATFuse.LIGHTS",false);graph.Fuse("fiveATFuse.AUX",false);graph.Fuse("fiveATFuse.BUZZER",false);
                    cab.SetActive(true);
                    foreach(var state in new[]{("main_off",false,0f,false),("cut",true,0f,true),("open",true,1f,false),("cut_again",true,0f,true),("main_off_again",false,0f,false),("main_restored",true,0f,true)}) {
                        graph.Fuse("fiveATFuse.MAIN",state.Item2);NativeSet(tender.ports["fiveATOilMaster.EXT_IN"],state.Item3);RunAux(graph,1);
                        check(lit.gameObject.activeSelf==state.Item4,suffix+" "+state.Item1+" lit="+lit.gameObject.activeSelf);
                        check(Mathf.Abs(graph.Read("fiveATPower.OUTPUT")-(state.Item4?.5f:0f))<.0001f,suffix+" "+state.Item1+" warning demand="+graph.Read("fiveATPower.OUTPUT")+" W");
                        Capture(Path.Combine(dir,(suffix==""?"Wardale":"DVRT")+"_"+state.Item1+".png"),new Vector3(-.167f,2.855f,-3.4f),new Vector3(-.167f,2.855f,-2.8f),.06f);
                    }
                    consumer.GetType().GetMethod("Disconnect").Invoke(consumer,null);RunAux(graph,1);
                    check(lit.gameObject.activeSelf,suffix+" tender disconnected raises powered fuel-cut warning");
                    reader.GetType().GetMethod("Deinit").Invoke(reader,null);
                }
                var window=cab.transform.Find("Sealed fire viewing window");
                check(window && !cab.transform.Find("Controls/Control sight_hole"),suffix+" sealed window restored; broken lower hatch absent");
                check(window.GetComponentsInChildren<Collider>().Length==0,suffix+" window remains sealed without a new opening/collider");
                var flame=window.Find("Flame behind sealed glass");
                var nodes=sourceLoco.transform.Find("[sim]").Cast<Transform>().Where(t=>t.name.StartsWith("fiveATFireView")).Select(t=>t.name);
                using(var graph=new PhysicsGraph(sourceLoco,nodes,new Dictionary<string,float>{{"firebox.TEMPERATURE",1400},{"firebox.OXYGEN_AVAILABILITY",1},{"firebox.COMBUSTION_RATE_NORMALIZED",1},{"firebox.FIRE_ON",0}},null,true)) {
                    var reader=ImportedReader(flame,"IndicatorEmission",graph.ports[FireViewPort]);
                    foreach(var state in new[]{("off",1400f,1f,1f,0f,0f),("hot",1400f,1f,1f,1f,1f),("low_air",1400f,.1f,1f,1f,.145f),("low_fuel",1400f,1f,.1f,1f,.145f),("igniting",500f,1f,1f,1f,.05f),("extinguished",1400f,1f,1f,0f,0f)}) {
                        NativeSet(graph.ports["firebox.TEMPERATURE"],state.Item2);NativeSet(graph.ports["firebox.OXYGEN_AVAILABILITY"],state.Item3);NativeSet(graph.ports["firebox.COMBUSTION_RATE_NORMALIZED"],state.Item4);NativeSet(graph.ports["firebox.FIRE_ON"],state.Item5);RunAux(graph,.3f);
                        var block=new MaterialPropertyBlock();flame.GetComponent<Renderer>().GetPropertyBlock(block);
                        check(Mathf.Abs(graph.Read(FireViewPort)-state.Item6)<.0001f && Mathf.Abs(block.GetColor("_EmissionColor").r-state.Item6)<.0001f,suffix+" fire "+state.Item1+" -> native display "+graph.Read(FireViewPort));
                        block.SetFloat("_PreviewTime",1.2f);flame.GetComponent<Renderer>().SetPropertyBlock(block);
                        Capture(Path.Combine(dir,(suffix==""?"Wardale":"DVRT")+"_fire_"+state.Item1+".png"),FireWindowPosition+Vector3.back*1.2f,FireWindowPosition,.15f);
                        if(state.Item1=="hot") {
                            Capture(Path.Combine(dir,(suffix==""?"Wardale":"DVRT")+"_cab.png"),new Vector3(-.25f,2.85f,-4.55f),new Vector3(0,2.30f,-2.80f),0);
                            block.SetFloat("_PreviewTime",1.65f);flame.GetComponent<Renderer>().SetPropertyBlock(block);
                            string next=Path.Combine(dir,(suffix==""?"Wardale":"DVRT")+"_fire_hot_next.png");
                            Capture(next,FireWindowPosition+Vector3.back*1.2f,FireWindowPosition,.15f);
                            check(!File.ReadAllBytes(next).SequenceEqual(File.ReadAllBytes(Path.Combine(dir,(suffix==""?"Wardale":"DVRT")+"_fire_hot.png"))),suffix+" sealed flame animation changes between rendered times");
                        }
                    }
                    reader.GetType().GetMethod("Deinit").Invoke(reader,null);
                }
            }
        }catch(Exception e){code=1;report.AppendLine(e.ToString());}
        finally{if(bundle)bundle.Unload(true);AppDomain.CurrentDomain.AssemblyResolve-=resolve;}
        report.AppendLine("Checks: "+count+"; exit code: "+code+". Synchronized authoring variants; actual CCL AutoMapper, native broadcasts/fuses/readers/rendering. Released wiring checked separately by UnityPy; in-game symptom acceptance pending.");
        File.WriteAllText(Path.Combine(dir,"checks.txt"),report.ToString());EditorApplication.Exit(code);
    }
}
