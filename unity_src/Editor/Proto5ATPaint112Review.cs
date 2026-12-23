// Part2 paint-transfer pilot: saved bundle, real base paints, controlled checker.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using CCL.Types.Components;
using CCL.Types.Proxies.Headlights;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEditor;
using UnityEditor.SceneManagement;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    [Serializable] class Paint112Report {public string status,bundle,exception,scope;public List<string> checks=new List<string>();public List<string> frames=new List<string>();}
    public static void ReviewPaint112Pilot()
    {
        string output=Environment.GetEnvironmentVariable("PROTO_PAINT112_OUTPUT")??OutPath("reference/cp112_part2/native_paint_pilot");Directory.CreateDirectory(output);int code=0;
        bool casingsOnly=Environment.GetEnvironmentVariable("PROTO_PAINT112_KIND")=="boiler";
        bool allNew=Environment.GetEnvironmentVariable("PROTO_PAINT112_KIND")=="all";
        var report=new Paint112Report{status="running",scope="Actual exported LOD0 paint-transfer pilot. Existing base textures, no new skin art/AO. Static Editor rendering and native paint substitution data; not a game radio transaction or public-release acceptance."};
        AssetBundle bundle=null,native=null;GameObject root=null,cameraGO=null,keyGO=null;Texture2D checker=null;var temporary=new List<Material>();
        string oldFull=Environment.GetEnvironmentVariable("PROTO_AO_FULL"),oldPaint=Environment.GetEnvironmentVariable("PROTO_AO_PAINT");
        try {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            native=AssetBundle.LoadFromFile(OutPath("reference/cp106_artwork/native_lenses/native_DM3_inspection_only"));if(!native)throw new Exception("Native reference fixture missing");
            var stock=native.LoadAllAssets<Shader>().Single(s=>s.name=="Standard");var materials=native.LoadAllAssets<Material>().ToDictionary(m=>m.name);var glass=native.LoadAllAssets<Mesh>().Single(m=>m.name=="dm3_headlights_glass_red_F");
            report.bundle=Environment.GetEnvironmentVariable("PROTO_PAINT112_BUNDLE")??OutPath("build_out/artwork112_paint_uv_pilot_LOD0/Wardale 5AT/ccl_bundle");bundle=AssetBundle.LoadFromFile(report.bundle);if(!bundle)throw new Exception("Paint pilot failed exported load");var pack=bundle.LoadAllAssets<CCL.Types.CustomCarPack>().Single();pack.AfterImport();
            if(!pack.PaintSubstitutions.Any(p=>p.Paint=="DVRT")||!pack.PaintSubstitutions.Any(p=>p.Paint=="DVRT_New"))throw new Exception("Main package lost a built-in paint");
            Environment.SetEnvironmentVariable("PROTO_AO_FULL","1");
            RenderSettings.ambientMode=AmbientMode.Flat;RenderSettings.ambientLight=new Color(.28f,.30f,.34f);
            keyGO=new GameObject("Paint112 neutral key");var key=keyGO.AddComponent<Light>();key.type=LightType.Directional;key.intensity=1.1f;key.cullingMask=1<<29;key.transform.rotation=Quaternion.Euler(42,132,0);
            cameraGO=new GameObject("Paint112 pilot camera");var camera=cameraGO.AddComponent<Camera>();camera.cullingMask=1<<29;camera.clearFlags=CameraClearFlags.SolidColor;camera.backgroundColor=new Color(.10f,.12f,.15f);camera.nearClipPlane=.025f;camera.farClipPlane=100;camera.renderingPath=RenderingPath.DeferredShading;
            checker=new Texture2D(512,512,TextureFormat.RGBA32,true,false){name="Paint112 distinct diagnostic checker",wrapMode=TextureWrapMode.Clamp,filterMode=FilterMode.Point};var pixels=new Color32[512*512];
            for(int y=0;y<512;y++)for(int x=0;x<512;x++)pixels[y*512+x]=((x/8+y/8)%2==0)?new Color32(240,235,220,255):new Color32((byte)(30+x/4),40,(byte)(80+y/4),255);checker.SetPixels32(pixels);checker.Apply();
            foreach(string mode in new[]{"DVRT","DVRT_New","checker"}) {
                Environment.SetEnvironmentVariable("PROTO_AO_PAINT",mode=="checker"?"DVRT_New":mode);root=AO100Spawn(pack,stock,"ao_off");
                foreach(var g in root.GetComponentsInChildren<MaterialGrabber>(true)){g.AfterImport();if(!(g.ScriptToAffect is HeadlightProxy))continue;foreach(var r in g.Replacements)if(materials.ContainsKey(r.ReplacementName))g.ScriptToAffect.GetType().GetField(r.FieldName).SetValue(g.ScriptToAffect,materials[r.ReplacementName]);}
                foreach(var g in root.GetComponentsInChildren<MaterialGrabberRenderer>(true)){g.AfterImport();foreach(var r in g.RenderersToAffect){var a=r.sharedMaterials;foreach(var q in g.Replacements)if(materials.ContainsKey(q.ReplacementName))a[q.RendererIndex]=materials[q.ReplacementName];r.sharedMaterials=a;}}
                foreach(var g in root.GetComponentsInChildren<MeshGrabberFilter>(true))if(g.ReplacementName=="dm3_headlights_glass_red_F")g.Filter.sharedMesh=glass;
                foreach(var r in root.GetComponentsInChildren<MeshRenderer>(true).Where(r=>r.name.StartsWith("5AT dark silver reflector"))) {
                    report.checks.Add("Reflector "+r.name+" active="+r.gameObject.activeInHierarchy+" enabled="+r.enabled+" position="+r.transform.position+" scale="+r.transform.lossyScale+" material="+r.sharedMaterial.name);
                    if(Environment.GetEnvironmentVariable("PROTO_REFLECTOR_DIAGNOSTIC")=="1") {var m=new Material(stock);temporary.Add(m);m.color=Color.magenta;r.sharedMaterial=m;r.transform.position+=new Vector3(0,0,.03f);}
                }
                var targets=root.GetComponentsInChildren<MeshRenderer>(true).Where(r=>r.name.EndsWith("LOD0")&&(r.name.StartsWith("Artwork106 heater casings")||(!casingsOnly&&r.name.StartsWith("Artwork106_front_shell_")))).ToArray();if(targets.Length!=(casingsOnly?1:2))throw new Exception("Unexpected new LOD0 paint pilot target count");
                var body=targets.SelectMany(r=>r.sharedMaterials).Where(m=>m&&m.mainTexture&&m.mainTexture.name.Contains("5AT_engine")).Distinct().Single();if(!body.mainTexture||!body.mainTexture.name.Contains("5AT_engine"))throw new Exception("New surfaces not bound to existing engine paint");
                foreach(string property in new[]{"_MainTex","_BumpMap","_MetallicGlossMap","_DetailAlbedoMap","_DetailNormalMap","_DetailMask"})if(!body.GetTexture(property))throw new Exception("Lost rich PBR binding "+property);
                report.checks.Add(mode+": "+targets.Length+" new LOD0 renderers use built-in body paint with full normal/metal/detail maps; source colour map "+body.mainTexture.width+"px");
                string dump=Environment.GetEnvironmentVariable("PROTO_PAINT114_DUMP");if(mode=="DVRT"&&!string.IsNullOrEmpty(dump)){ExportPaintKit114(root,dump);report.checks.Add("Exact normal-prefab LOD0 engine/cab/tender paint snapshot exported");}
                if(mode=="checker") {
                    var replacement=new Material(body);temporary.Add(replacement);replacement.mainTexture=checker;
                    foreach(var renderer in root.GetComponentsInChildren<Renderer>(true))renderer.sharedMaterials=renderer.sharedMaterials.Select(m=>m==body?replacement:m).ToArray();
                    if(targets.Any(r=>r.sharedMaterial.mainTexture!=checker))throw new Exception("Distinct repaint control did not reach both new surfaces");report.checks.Add("Distinct checker replacement actually reached both new surfaces without editing existing paint files");
                }
                foreach(var view in new[]{new AO100View("front",new Vector3(-4.0f,2.9f,10.3f),new Vector3(0,1.85f,6.15f),1.8f),new AO100View("casings",new Vector3(-3.5f,5.6f,7.1f),new Vector3(0,3.1f,3.8f),1.65f),new AO100View("side",new Vector3(-26,3,0),new Vector3(0,2,0),3.4f)}) {
                    var image=AO100Capture(camera,view,1600,1000);string file=mode+"_"+view.name+".png";File.WriteAllBytes(Path.Combine(output,file),image.EncodeToPNG());Object.DestroyImmediate(image);report.frames.Add(file);
                }
                if(casingsOnly||allNew)for(int lod=1;lod<=2;lod++) {
                    foreach(var group in root.GetComponentsInChildren<LODGroup>(true))group.ForceLOD(lod);
                    var image=AO100Capture(camera,new AO100View("casings",new Vector3(-3.5f,5.6f,7.1f),new Vector3(0,3.1f,3.8f),1.65f),1600,1000);string file=mode+"_casings_LOD"+lod+".png";File.WriteAllBytes(Path.Combine(output,file),image.EncodeToPNG());Object.DestroyImmediate(image);report.frames.Add(file);
                    if(allNew){image=AO100Capture(camera,new AO100View("front",new Vector3(-4.0f,2.9f,10.3f),new Vector3(0,1.85f,6.15f),1.8f),1600,1000);file=mode+"_front_LOD"+lod+".png";File.WriteAllBytes(Path.Combine(output,file),image.EncodeToPNG());Object.DestroyImmediate(image);report.frames.Add(file);}
                }
                if((casingsOnly||allNew)&&mode=="DVRT_New")for(int lod=0;lod<=2;lod++) {
                    foreach(var group in root.GetComponentsInChildren<LODGroup>(true))group.ForceLOD(lod);
                    foreach(var view in new[]{new AO100View("cover_L",new Vector3(-1.8f,4.4f,5.1f),new Vector3(-.53f,3.4f,3.98f),.22f),new AO100View("cover_R",new Vector3(1.8f,4.4f,5.1f),new Vector3(.53f,3.4f,3.98f),.22f),new AO100View("saddle_L",new Vector3(-1.8f,5.0f,4.7f),new Vector3(-.43f,3.3f,3.8f),.43f)}) {
                        var image=AO100Capture(camera,view,1600,1000);string file=view.name+"_LOD"+lod+".png";File.WriteAllBytes(Path.Combine(output,file),image.EncodeToPNG());Object.DestroyImmediate(image);report.frames.Add(file);
                    }
                }
                if(allNew&&mode=="DVRT_New") {
                    foreach(var group in root.GetComponentsInChildren<LODGroup>(true))group.ForceLOD(0);
                    foreach(var view in new[]{new AO100View("front_side_boundary",new Vector3(-7,2.7f,6.8f),new Vector3(0,1.65f,5.55f),1.65f),new AO100View("inner_well",new Vector3(0,3.1f,8.7f),new Vector3(0,1.8f,6.25f),.95f),new AO100View("tread_edge",new Vector3(-2.1f,2.16f,6.8f),new Vector3(-.90f,1.94f,6.13f),.30f),new AO100View("tread_right",new Vector3(2.5f,3.5f,8),new Vector3(.9f,1.9f,6.1f),.8f),new AO100View("former_pipe_right",new Vector3(2.3f,4.5f,.2f),new Vector3(.55f,3.3f,1.7f),.70f),new AO100View("plastic_treads",new Vector3(-2.5f,3.5f,8),new Vector3(-.9f,1.9f,6.1f),.8f),new AO100View("deflector_openings",new Vector3(-5,2.6f,6.7f),new Vector3(-1.18f,2.55f,6.55f),.65f),new AO100View("former_pipe_area",new Vector3(-2.3f,4.5f,.2f),new Vector3(-.55f,3.3f,1.7f),.70f)}) {
                        var image=AO100Capture(camera,view,2000,1300);string file="DVRT_New_"+view.name+".png";File.WriteAllBytes(Path.Combine(output,file),image.EncodeToPNG());Object.DestroyImmediate(image);report.frames.Add(file);
                    }
                    var front=targets.Single(r=>r.name.StartsWith("Artwork106_front_shell_"));var previous=front.sharedMaterial;var diagnostic=new Material(previous);temporary.Add(diagnostic);front.sharedMaterial=diagnostic;
                    diagnostic.DisableKeyword("_NORMALMAP");diagnostic.DisableKeyword("_METALLICGLOSSMAP");diagnostic.DisableKeyword("_DETAIL_MULX2");diagnostic.SetFloat("_BumpScale",0);diagnostic.SetFloat("_DetailNormalMapScale",0);diagnostic.SetFloat("_Metallic",0);diagnostic.SetFloat("_Glossiness",.4f);
                    foreach(string state in new[]{"no_bakedMaps","solid"}) {if(state=="solid"){diagnostic.mainTexture=Texture2D.whiteTexture;diagnostic.color=new Color(214/255f,148/255f,14/255f);}var image=AO100Capture(camera,new AO100View("front",new Vector3(-4,2.9f,10.3f),new Vector3(0,1.85f,6.15f),1.8f),1600,1000);string file="DIAGNOSTIC_front_"+state+".png";File.WriteAllBytes(Path.Combine(output,file),image.EncodeToPNG());Object.DestroyImmediate(image);report.frames.Add(file);}front.sharedMaterial=previous;
                }
                Object.DestroyImmediate(root);root=null;foreach(var m in temporary)Object.DestroyImmediate(m);temporary.Clear();
            }
            report.status="native_LOD0_paint_and_PBR_bindings_pass_visual_and_density_acceptance_pending";
        }
        catch(Exception e){code=1;report.status="failed";report.exception=e.ToString();Debug.LogException(e);}
        finally {
            if(root)Object.DestroyImmediate(root);foreach(var m in temporary)Object.DestroyImmediate(m);if(checker)Object.DestroyImmediate(checker);if(cameraGO)Object.DestroyImmediate(cameraGO);if(keyGO)Object.DestroyImmediate(keyGO);if(bundle)bundle.Unload(true);if(native)native.Unload(true);Environment.SetEnvironmentVariable("PROTO_AO_FULL",oldFull);Environment.SetEnvironmentVariable("PROTO_AO_PAINT",oldPaint);File.WriteAllText(Path.Combine(output,"review.json"),JsonUtility.ToJson(report,true));EditorApplication.Exit(code);
        }
    }
}
