// Exported-bundle/native-method inspection only. Never installs anything.
using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Collections.Generic;
using CCL.Types.Components;
using CCL.Types.Proxies.Headlights;
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    [Serializable] class Lens106Report {
        public string status,exception,bundle,scope;
        public int fieldGrabbers,rendererGrabbers,meshGrabbers,nativeEmissionTransitions;
        public List<string> checks=new List<string>();
    }
    public static void ReviewNativeLens106()
    {
        int code=0; AssetBundle bundle=null,native=null; GameObject root=null,cameraGO=null,keyGO=null;
        string dir=Environment.GetEnvironmentVariable("PROTO_ARTWORK106_LENS_REVIEW")??OutPath("reference/cp106_artwork/native_lenses/fixture_review");
        Directory.CreateDirectory(dir);var report=new Lens106Report {status="running",scope="Exported CCL bundle; native resource-binding data and actual DV Headlight.ToggleEmission methods. Isolated Editor fixture. Not live game, weather, save or VR acceptance."};
        string full=Environment.GetEnvironmentVariable("PROTO_AO_FULL");
        try {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            report.bundle=Environment.GetEnvironmentVariable("PROTO_ARTWORK106_LENS_BUNDLE")??OutPath("build_out/artwork106_lens_fixture/Wardale 5AT/ccl_bundle");
            native=AssetBundle.LoadFromFile(OutPath("reference/cp106_artwork/native_lenses/native_DM3_inspection_only"));
            if(!native)throw new Exception("Native DM3 inspection fixture failed to load");
            var stock=native.LoadAllAssets<Shader>().Single(s=>s.name=="Standard");
            var mats=native.LoadAllAssets<Material>().ToDictionary(m=>m.name);
            var meshes=native.LoadAllAssets<Mesh>().ToDictionary(m=>m.name);
            string crcValue=Environment.GetEnvironmentVariable("PROTO_ARTWORK106_LENS_CRC");
            bundle=AssetBundle.LoadFromFile(report.bundle,string.IsNullOrEmpty(crcValue)?0:uint.Parse(crcValue));if(!bundle)throw new Exception("Staged bundle failed native load/CRC");
            Environment.SetEnvironmentVariable("PROTO_AO_FULL","1");root=AO100Spawn(bundle.LoadAllAssets<CCL.Types.CustomCarPack>().Single(),stock,"ao_off");root.SetActive(false);
            var beams=root.GetComponentsInChildren<VolumetricLightBeamProxy>(true).ToDictionary(b=>b,b=>b.transform.localRotation);
            foreach(var grab in root.GetComponentsInChildren<MaterialGrabber>(true)) {
                grab.Replacements=new CCL.Types.ResourceReplacement[0];grab.AfterImport();
                if(grab.ScriptToAffect is HeadlightProxy) {
                    if(grab.Replacements.Length!=2)throw new Exception("Missing serialized Headlight replacement JSON");
                    foreach(var item in grab.Replacements) {
                        if(!mats.ContainsKey(item.ReplacementName))throw new Exception("Unknown native material "+item.ReplacementName);
                        grab.ScriptToAffect.GetType().GetField(item.FieldName).SetValue(grab.ScriptToAffect,mats[item.ReplacementName]);
                    }
                    report.fieldGrabbers++;
                }
            }
            foreach(var grab in root.GetComponentsInChildren<MaterialGrabberRenderer>(true)) {
                grab.AfterImport();
                if(!grab.Replacements.Any(r=>r.ReplacementName.StartsWith("headlights",StringComparison.Ordinal)))continue;
                foreach(var target in grab.RenderersToAffect) {
                    var values=target.sharedMaterials;
                    foreach(var item in grab.Replacements) values[item.RendererIndex]=mats[item.ReplacementName];
                    target.sharedMaterials=values;
                }
                report.rendererGrabbers++;
            }
            foreach(var grab in root.GetComponentsInChildren<MeshGrabberFilter>(true)) {
                if(grab.ReplacementName!="dm3_headlights_glass_red_F")continue;
                grab.Filter.sharedMesh=meshes[grab.ReplacementName];report.meshGrabbers++;
                var node=grab.transform;bool front=false;
                while(node!=null){if(node.name.Contains("lamp_F_"))front=true;node=node.parent;}
                if(grab.Filter.transform.forward.z*(front?1:-1)<.5f)throw new Exception("Native lens facing into the vehicle: "+grab.name);
            }
            int authored=root.GetComponentsInChildren<MeshFilter>(true).Count(f=>f.sharedMesh&&f.sharedMesh.name.StartsWith("5AT authored flush glass ",StringComparison.Ordinal));
            if(report.fieldGrabbers<20||report.rendererGrabbers<30||report.meshGrabbers+authored!=report.rendererGrabbers)throw new Exception("Incomplete native material / native-or-authored lens mesh coverage");
            report.checks.Add(authored+" authored conforming front glass meshes retain native DM3 material bindings; "+report.meshGrabbers+" rear meshes retain native mesh grabbers");
            if(beams.Any(p=>p.Key.transform.localRotation!=p.Value))throw new Exception("Lens import changed beam aim");
            report.checks.Add("Native DM3 glass/materials bind independently of unchanged beam rotations");
            report.checks.Add("Every native glass Z-facing surface points out of its vehicle end");
            string managed=@"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed";
            AppDomain.CurrentDomain.AssemblyResolve+=(s,e)=>{string path=Path.Combine(managed,new AssemblyName(e.Name).Name+".dll");return File.Exists(path)?Assembly.LoadFrom(path):null;};
            Assembly.LoadFrom(Path.Combine(managed,"DV.Simulation.dll"));Assembly.LoadFrom(Path.Combine(managed,"Assembly-CSharp.dll"));
            Type nativeHead=AppDomain.CurrentDomain.GetAssemblies().Select(a=>a.GetType("DV.Simulation.Cars.Headlight",false)).First(t=>t!=null);
            var flags=BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic;
            foreach(var h in root.GetComponentsInChildren<HeadlightProxy>(true)) {
                if(h.emissionMaterialLit==null||!mats.Values.Contains(h.emissionMaterialLit))throw new Exception("Unbound native lit field on "+h.name);
                var runtime=h.gameObject.AddComponent(nativeHead);
                foreach(string name in new[]{"headlightRenderer","emissionMaterialLit","emissionMaterialUnlit"})nativeHead.GetField(name,flags).SetValue(runtime,typeof(HeadlightProxy).GetField(name).GetValue(h));
                foreach(bool on in new[]{false,true,false}) {
                    nativeHead.GetMethod("ToggleEmission").Invoke(runtime,new object[]{on});
                    if(h.headlightRenderer.sharedMaterial!=(on?h.emissionMaterialLit:h.emissionMaterialUnlit))throw new Exception("Native emission selection mismatch "+h.name);
                    report.nativeEmissionTransitions++;
                }
                Object.DestroyImmediate(runtime);
            }
            report.checks.Add("Actual installed DV Headlight.ToggleEmission chooses native lit/unlit materials on every optic");
            root.SetActive(true);
            var frontShell=root.GetComponentsInChildren<MeshFilter>(true).SingleOrDefault(f=>f.name=="Artwork106_front_shell_LOD0");
            if(frontShell) {
                var colliders=root.GetComponentsInChildren<MeshCollider>(true).Where(c=>c.name.StartsWith("Artwork106 front shell ",StringComparison.Ordinal)).ToArray();
                if(colliders.Length!=2||colliders.Any(c=>c.sharedMesh!=frontShell.sharedMesh||c.convex||c.isTrigger))throw new Exception("New front shell lacks matching native walk/items collision geometry");
                if(colliders.Any(c=>Vector3.Distance(c.transform.position,frontShell.transform.position)>.00001f||Quaternion.Angle(c.transform.rotation,frontShell.transform.rotation)>.001f))throw new Exception("Front collider/render transform mismatch");
                Physics.SyncTransforms();var vertices=frontShell.sharedMesh.vertices;var indices=frontShell.sharedMesh.triangles;
                foreach(var collider in colliders) {
                    int hits=0;
                    for(int k=0;k<Math.Min(indices.Length,180)&&hits<8;k+=3) {
                        var a=frontShell.transform.TransformPoint(vertices[indices[k]]);var b=frontShell.transform.TransformPoint(vertices[indices[k+1]]);var c=frontShell.transform.TransformPoint(vertices[indices[k+2]]);
                        var normal=Vector3.Cross(b-a,c-a);if(normal.sqrMagnitude<1e-14f)continue;normal.Normalize();var centre=(a+b+c)/3f;RaycastHit hit;
                        if(collider.Raycast(new Ray(centre+normal*.10f,-normal),out hit,.12f)&&Vector3.Distance(hit.point,centre)<.0001f)hits++;
                    }
                    if(hits<8)throw new Exception("Front shell native collision sampling failed "+collider.name+" hits="+hits);
                }
                report.checks.Add("Final front shell shares exact walk/items collision mesh and eight native ray hits per category");
            }
            RenderSettings.ambientMode=UnityEngine.Rendering.AmbientMode.Flat;RenderSettings.ambientLight=new Color(.27f,.29f,.33f);
            keyGO=new GameObject("Lens106 studio key");var key=keyGO.AddComponent<Light>();key.type=LightType.Directional;key.intensity=1.05f;key.cullingMask=1<<29;key.transform.rotation=Quaternion.Euler(45,130,0);
            cameraGO=new GameObject("Lens106 native lens camera");var camera=cameraGO.AddComponent<Camera>();camera.cullingMask=1<<29;camera.clearFlags=CameraClearFlags.SolidColor;camera.backgroundColor=new Color(.07f,.08f,.10f);camera.nearClipPlane=.03f;camera.farClipPlane=60;camera.renderingPath=RenderingPath.DeferredShading;
            var views=new[]{new AO100View("front",new Vector3(3.7f,2.7f,10.5f),new Vector3(0,1.9f,6.3f),1.65f),new AO100View("rear",new Vector3(3,2.7f,-18.5f),new Vector3(0,1.7f,-14.5f),1.8f)};
            foreach(var view in views) {
                var image=AO100Capture(camera,view,1600,1100);File.WriteAllBytes(Path.Combine(dir,"native_DM3_"+view.name+"_off.png"),image.EncodeToPNG());Object.DestroyImmediate(image);
            }
            report.status="passed_native_binding_and_emission_fixture_visual_review_pending";
        }
        catch(Exception e){code=1;report.status="failed";report.exception=e.ToString();Debug.LogException(e);}
        finally {
            Environment.SetEnvironmentVariable("PROTO_AO_FULL",full);
            File.WriteAllText(Path.Combine(dir,"native-result.json"),JsonUtility.ToJson(report,true));
            if(cameraGO)Object.DestroyImmediate(cameraGO);if(keyGO)Object.DestroyImmediate(keyGO);if(root)Object.DestroyImmediate(root);if(bundle)bundle.Unload(true);if(native)native.Unload(true);
            EditorApplication.Exit(code);
        }
    }
}
