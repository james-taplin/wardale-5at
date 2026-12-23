// Exported-candidate checks only. No authoring rebuild and no runtime component.
using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEditor;
using UnityEditor.SceneManagement;
using Object=UnityEngine.Object;
public static partial class Proto5ATBuild
{
    [Serializable] class Polish129CostRow { public int lod,renderers,materials,uniqueMeshes,triangles,submittedVertices,uniqueMeshVertices; }
    [Serializable] class Polish129Costs { public string scope="Native review normal active mesh renderers; each LOD selected explicitly. Counts include optical surfaces, exclude hidden fallback/damage/preview branches. Submitted vertices count repeated mesh instances. No measured frame-time claim.";public Polish129CostRow[] rows; }
    static void Polish129RecordCosts(GameObject root,string dir,string state)
    {
        var groups=root.GetComponentsInChildren<LODGroup>(true);var allMembers=new HashSet<Renderer>(groups.SelectMany(g=>g.GetLODs()).SelectMany(l=>l.renderers));var rows=new List<Polish129CostRow>();
        for(int level=0;level<3;level++)
        {
            var selected=new HashSet<Renderer>(groups.SelectMany(g=>{var lods=g.GetLODs();return lods.Length==0?new Renderer[0]:lods[Math.Min(level,lods.Length-1)].renderers;}));
            var renderers=root.GetComponentsInChildren<MeshRenderer>(true).Where(r=>r.enabled&&r.gameObject.activeInHierarchy&&(!allMembers.Contains(r)||selected.Contains(r))&&r.GetComponent<MeshFilter>()&&r.GetComponent<MeshFilter>().sharedMesh).ToArray();
            var meshes=renderers.Select(r=>r.GetComponent<MeshFilter>().sharedMesh).ToArray();var unique=meshes.Distinct().ToArray();
            rows.Add(new Polish129CostRow{lod=level,renderers=renderers.Length,materials=renderers.SelectMany(r=>r.sharedMaterials).Where(m=>m).Distinct().Count(),uniqueMeshes=unique.Length,triangles=meshes.Sum(m=>m.triangles.Length/3),submittedVertices=meshes.Sum(m=>m.vertexCount),uniqueMeshVertices=unique.Sum(m=>m.vertexCount)});
        }
        File.WriteAllText(Path.Combine(dir,"geometry-costs-"+state+".json"),JsonUtility.ToJson(new Polish129Costs{rows=rows.ToArray()},true));
    }
    public static void CheckPolish129()
    {
        string dir=Environment.GetEnvironmentVariable("PROTO_POLISH_CHECKS");Directory.CreateDirectory(dir);
        var result=new AO100ReviewResult{status="running"};int code=0;AssetBundle bundle=null,native=null;GameObject root=null;
        string managed=@"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed",ccl=@"B:\SteamLibrary\steamapps\common\Derail Valley\Mods\DVCustomCarLoader";
        ResolveEventHandler resolver=(s,e)=>{string n=new AssemblyName(e.Name).Name+".dll";foreach(string p in new[]{managed,ccl})if(File.Exists(Path.Combine(p,n)))return Assembly.LoadFrom(Path.Combine(p,n));return null;};
        AppDomain.CurrentDomain.AssemblyResolve+=resolver;
        try
        {
            Assembly.LoadFrom(Path.Combine(managed,"Assembly-CSharp.dll"));Assembly.LoadFrom(Path.Combine(managed,"DV.Simulation.dll"));Assembly.LoadFrom(Path.Combine(ccl,"CCL.Importer.dll"));
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            var receipt=JsonUtility.FromJson<AO100Receipt>(File.ReadAllText(Environment.GetEnvironmentVariable("PROTO_AO_RECEIPT")));
            native=AssetBundle.LoadFromFile(OutPath("reference/cp106_artwork/native_lenses/native_DM3_inspection_only"));var stock=native.LoadAllAssets<Shader>().Single(s=>s.name=="Standard");
            bundle=AssetBundle.LoadFromFile(receipt.candidate,receipt.candidate_crc);AO100Require(bundle,"Exact exported candidate loads with CRC",result);
            Environment.SetEnvironmentVariable("PROTO_AO_FULL","1");var pack=bundle.LoadAllAssets<CCL.Types.CustomCarPack>().Single();root=AO100Spawn(pack,stock,"ao_on");
            foreach(var lod in root.GetComponentsInChildren<LODGroup>(true))lod.ForceLOD(0);
            RenderSettings.ambientMode=AmbientMode.Flat;RenderSettings.ambientLight=Color.white*.55f;
            var light=new GameObject("Polish129 review light").AddComponent<Light>();light.type=LightType.Directional;light.cullingMask=1<<29;light.transform.rotation=Quaternion.Euler(35,150,0);light.intensity=1.1f;
            var camera=new GameObject("Polish129 review camera").AddComponent<Camera>();camera.cullingMask=1<<29;camera.clearFlags=CameraClearFlags.SolidColor;camera.backgroundColor=new Color(.12f,.14f,.16f);camera.nearClipPlane=.01f;camera.farClipPlane=80;camera.renderingPath=RenderingPath.DeferredShading;
            var views=new[]{new AO100View("controls",new Vector3(.05f,2.65f,-4.65f),new Vector3(0,2.5f,-2.75f),1,true,65),new AO100View("cabinet",new Vector3(.1f,2.85f,-3.7f),new Vector3(-.86f,2.8f,-4.85f),1,true,55),new AO100View("door_windows",new Vector3(.65f,2.7f,-3.4f),new Vector3(-1.25f,2.5f,-4.1f),1,true,65),new AO100View("tender_openings",new Vector3(-4,2.4f,-9.2f),new Vector3(-1.1f,1,-9.2f),1,true,60),new AO100View("door_windows_right",new Vector3(-.65f,2.7f,-3.4f),new Vector3(1.25f,2.5f,-4.1f),1,true,65),new AO100View("rear_door",new Vector3(0,2.7f,-3.6f),new Vector3(0,2.4f,-4.95f),1,true,60),new AO100View("roof_hatch_inside",new Vector3(.25f,2.8f,-4.4f),new Vector3(0,3.8f,-3.6f),1,true,65),new AO100View("roof_hatch_outside",new Vector3(3,5,-5.5f),new Vector3(0,3.75f,-3.6f),1,true,40),new AO100View("tender_openings_right",new Vector3(4,2.4f,-9.2f),new Vector3(1.1f,1,-9.2f),1,true,60)};
            var levers=root.GetComponentsInChildren<Component>(true).Where(c=>c && (c.GetType().FullName=="CCL.Types.Proxies.Controls.LeverProxy"||c.GetType().FullName=="CCL.Types.Proxies.Controls.ToggleSwitchProxy")).ToArray();
            var sliders=root.GetComponentsInChildren<Component>(true).Where(c=>c&&c.GetType().FullName=="CCL.Types.Proxies.Controls.PullerProxy").ToArray();
            var rotations=levers.ToDictionary(c=>c,c=>c.transform.localRotation);var positions=sliders.ToDictionary(c=>c,c=>c.transform.localPosition);
            foreach(float fraction in new[]{0f,.5f,1f})
            {
                foreach(var c in levers){var axis=Get<Vector3>(c,"jointAxis");float low=Get<float>(c,"jointLimitMin"),high=Get<float>(c,"jointLimitMax");c.transform.localRotation=rotations[c]*Quaternion.AngleAxis(Mathf.Lerp(low,high,fraction),axis);AO100Require(!float.IsNaN(c.transform.localRotation.x),"Finite exported lever/opening pose "+c.name+" fraction="+fraction,result);}
                foreach(var c in sliders)c.transform.localPosition=positions[c]+Vector3.down*(2*Get<float>(c,"linearLimit")*fraction);
                Physics.SyncTransforms();if(Environment.GetEnvironmentVariable("PROTO_POLISH_HEADLESS")!="1")foreach(var view in views)AO100ReviewFrame(camera,view,dir,"pose_"+fraction.ToString("0.0",System.Globalization.CultureInfo.InvariantCulture)+"_"+view.name+".png",result);
            }
            foreach(var c in levers)c.transform.localRotation=rotations[c];foreach(var c in sliders)c.transform.localPosition=positions[c];
            foreach(var proxy in root.GetComponentsInChildren<Component>(true).Where(c=>c&&c.GetType().FullName=="CCL.Types.Proxies.Indicators.IndicatorGaugeProxy").ToArray())
            {
                var holder=new GameObject("Native gauge129");holder.SetActive(false);var gauge=holder.AddComponent(T("IndicatorGauge"));var needle=(Transform)NativeField(proxy,"needle");Quaternion rest=needle.localRotation;
                foreach(string field in new[]{"needle","minValue","maxValue","minAngle","maxAngle","rotationAxis"})SetField(gauge,field,NativeField(proxy,field));
                for(int i=0;i<3;i++){float f=i*.5f;float value=Mathf.Lerp(Get<float>(proxy,"minValue"),Get<float>(proxy,"maxValue"),f);gauge.GetType().GetProperty("Value",BF).SetValue(gauge,value,null);var expected=Quaternion.AngleAxis(Mathf.Lerp(Get<float>(proxy,"minAngle"),Get<float>(proxy,"maxAngle"),f),Get<Vector3>(proxy,"rotationAxis"));AO100Require(Quaternion.Angle(needle.localRotation,expected)<.02f,"Native gauge zero/middle/full "+proxy.name+" = "+value,result);}
                needle.localRotation=rest;Object.DestroyImmediate(holder);
            }
            var cab=root.transform.Find("PROTO5AT_interior(Clone)");
            foreach(var proxy in cab.GetComponentsInChildren<Component>(true).Where(c=>c&&c.GetType().FullName=="CCL.Types.Proxies.Indicators.IndicatorEmissionProxy").ToArray())
            {
                var writer=proxy.gameObject.AddComponent(T("IndicatorEmission"));foreach(string field in new[]{"minValue","maxValue","binary","valueThreshold","lag","emissionColor","renderers"})SetField(writer,field,NativeField(proxy,field));writer.GetType().GetMethod("Awake",BF).Invoke(writer,null);
                // Static endpoints: disable lag only on the disposable native writer;
                // the exported proxy and runtime timing remain unchanged.
                SetField(writer,"lag",0f);var targets=(Renderer[])NativeField(writer,"renderers");
                AO100Require(targets.Length>0&&targets.All(r=>r),"Native emission has resolved target renderers "+proxy.name,result);
                foreach(float fraction in new[]{0f,1f})
                {
                    float value=Mathf.Lerp(Get<float>(proxy,"minValue"),Get<float>(proxy,"maxValue"),fraction);
                    writer.GetType().GetProperty("Value",BF).SetValue(writer,value,null);var block=new MaterialPropertyBlock();
                    Color expected=((Color)NativeField(proxy,"emissionColor"))*fraction;
                    foreach(var renderer in targets)
                    {
                        renderer.GetPropertyBlock(block);Color color=block.GetColor("_EmissionColor");
                        float error=Vector3.Distance(new Vector3(color.r,color.g,color.b),new Vector3(expected.r,expected.g,expected.b));
                        AO100Require(error<.0001f&&(fraction==0||color.maxColorComponent>0),"Native steady-state emission off/on writer "+proxy.name+" value="+value,result);
                    }
                }
                Object.DestroyImmediate(writer);
            }
            var loco=pack.Cars.SelectMany(c=>c.liveries).Single(v=>v.id=="PROTO5AT").prefab;
            var tender=pack.Cars.SelectMany(c=>c.liveries).Single(v=>v.id=="PROTO5AT_tender").prefab;
            CheckCoupledLampBroadcast(loco,tender,(ok,msg)=>AO100Require(ok,msg,result));
            using(var graph=AuxGraph(loco,2,22,0))
            {
                NativeSet(graph.ports["fiveATOilSupply.MASTER"],0);
                foreach(bool on in new[]{true,false,true})
                {
                    graph.Fuse("fiveATFuse.MAIN",on);RunAux(graph,1);
                    AO100Require(graph.Read(FuelCutPort)==(on?1:0),"Exported native MAIN gates fuel warning: "+on,result);
                }
            }
            var children=root.transform.Cast<Transform>().ToArray();
            var childPositions=children.ToDictionary(t=>t,t=>t.position);
            var engineRoot=children.Single(t=>t.name=="PROTO5AT_template(Clone)");
            var tenderRoot=children.Single(t=>t.name=="PROTO5AT_tender_template(Clone)");
            // AO presentation uses a spaced preview. Native drawbar coupling aligns
            // the exported rig connection planes, each 0.25 m beyond its rig.
            Vector3 coupledDelta=engineRoot.Find("[coupler_rig_rear]").position-tenderRoot.Find("[coupler_rig_front]").position+Vector3.back*.5f;
            foreach(var child in children.Where(t=>t.name.StartsWith("PROTO5AT_tender")))child.position+=coupledDelta;
            AO100Require(Vector3.Distance(tenderRoot.position,Tender.Origin+Vector3.back*TenderStandOff)<.001f,"Exported drawbar rig alignment agrees with native assembled placement",result);
            try{foreach(var child in children)child.SetParent(null,true);CheckAssemblyFit(dir);}
            finally{foreach(var child in children){child.SetParent(root.transform,true);child.position=childPositions[child];}}
            // Retain existing native explosion/repair tests in a separate fixture.
            result.status="passed_exported_pose_gauge_emission_checks_requires_visual_review";
            result.checks.Add("Pose snapshots use exported travel values. Native gauge/emission writers exercised. Native MAIN gating, coupled/disconnected lamp broadcast and 15 articulated drawbar/gangway poses exercised. Continuous gameplay, VR and performance are not established by this Editor fixture.");
        }
        catch(Exception e){code=1;result.status="failed";result.exception=e.ToString();Debug.LogException(e);}
        finally{if(root)Object.DestroyImmediate(root);if(bundle)bundle.Unload(true);if(native)native.Unload(true);AppDomain.CurrentDomain.AssemblyResolve-=resolver;File.WriteAllText(Path.Combine(dir,"checks.json"),JsonUtility.ToJson(result,true));EditorApplication.Exit(code);}
    }
}




