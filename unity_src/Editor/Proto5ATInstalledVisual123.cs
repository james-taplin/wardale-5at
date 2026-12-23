// Evidence-only render of installed geometry. Does not edit or rebuild bundles.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Security.Cryptography;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEditor;
using UnityEditor.SceneManagement;
using CCL.Types.Components;
using CCL.Types.Proxies.Headlights;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    public static void ReviewInstalledVisual123()
    {
        string installed=@"B:\SteamLibrary\steamapps\common\Derail Valley\Mods\PROTO 5AT\ccl_bundle";
        string output=OutPath("reference/cp123_installed_visuals_v2");Directory.CreateDirectory(output);
        var report=new AO100ReviewResult{status="running"};int code=0;
        AssetBundle native=null,bundle=null;GameObject root=null,cameraGO=null,keyGO=null,fillGO=null,rimGO=null;Cubemap sky=null;
        var temporary=new List<Material>();string oldFull=Environment.GetEnvironmentVariable("PROTO_AO_FULL"),oldPaint=Environment.GetEnvironmentVariable("PROTO_AO_PAINT");
        try {
            using(var sha=SHA256.Create()){string hash=BitConverter.ToString(sha.ComputeHash(File.ReadAllBytes(installed))).Replace("-","").ToLowerInvariant();if(hash!="872df17d1e3b63ec2281c5c3393a9623ae66974f505e9f95e1893ae88b44f95b")throw new Exception("Installed model differs from requested candidate: "+hash);report.checks.Add("Actual installed bundle SHA256="+hash);}
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            native=AssetBundle.LoadFromFile(OutPath("reference/cp106_artwork/native_lenses/native_DM3_inspection_only"));
            var stock=native.LoadAllAssets<Shader>().Single(s=>s.name=="Standard");var materials=native.LoadAllAssets<Material>().ToDictionary(m=>m.name);var glass=native.LoadAllAssets<Mesh>().Single(m=>m.name=="dm3_headlights_glass_red_F");
            Environment.SetEnvironmentVariable("PROTO_AO_FULL","1");Environment.SetEnvironmentVariable("PROTO_AO_PAINT","DVRT_New");
            RenderSettings.ambientMode=AmbientMode.Flat;RenderSettings.ambientLight=new Color(.44f,.46f,.48f);
            sky=new Cubemap(64,TextureFormat.RGBA32,true);foreach(CubemapFace face in new[]{CubemapFace.PositiveX,CubemapFace.NegativeX,CubemapFace.PositiveY,CubemapFace.NegativeY,CubemapFace.PositiveZ,CubemapFace.NegativeZ}){var pixels=new Color[4096];for(int y=0;y<64;y++)for(int x=0;x<64;x++){float up=face==CubemapFace.PositiveY?1:face==CubemapFace.NegativeY?0:(y+.5f)/64;pixels[y*64+x]=Color.Lerp(new Color(.18f,.19f,.20f),new Color(.52f,.55f,.59f),up);}sky.SetPixels(pixels,face);}sky.Apply(true,false);RenderSettings.defaultReflectionMode=DefaultReflectionMode.Custom;RenderSettings.customReflection=sky;RenderSettings.reflectionIntensity=.7f;
            cameraGO=new GameObject("Installed123 review camera");var camera=cameraGO.AddComponent<Camera>();camera.cullingMask=1<<29;camera.clearFlags=CameraClearFlags.SolidColor;camera.backgroundColor=new Color(.23f,.25f,.28f);camera.nearClipPlane=.02f;camera.farClipPlane=150;camera.renderingPath=RenderingPath.DeferredShading;
            keyGO=new GameObject("Installed123 key");var key=keyGO.AddComponent<Light>();key.type=LightType.Directional;key.cullingMask=1<<29;key.intensity=1.3f;key.transform.rotation=Quaternion.Euler(38,132,0);key.shadows=LightShadows.Soft;
            fillGO=new GameObject("Installed123 fill");var fill=fillGO.AddComponent<Light>();fill.type=LightType.Directional;fill.cullingMask=1<<29;fill.intensity=.55f;fill.transform.rotation=Quaternion.Euler(18,-40,0);
            rimGO=new GameObject("Installed123 rim");var rim=rimGO.AddComponent<Light>();rim.type=LightType.Directional;rim.cullingMask=1<<29;rim.intensity=.25f;rim.transform.rotation=Quaternion.Euler(55,42,0);
            var views=new[]{
                new AO100View("01_whole_front_threequarter",new Vector3(-18,8,14),new Vector3(0,2,-3.5f),6.8f),
                new AO100View("02_left_profile",new Vector3(-36,2.2f,-3.8f),new Vector3(0,2.2f,-3.8f),4.1f),
                new AO100View("03_front_sweep_and_lamps",new Vector3(-4,2.9f,10.3f),new Vector3(0,1.85f,6.15f),1.8f),
                new AO100View("04_front_side_contour",new Vector3(-7,2.7f,6.8f),new Vector3(0,1.65f,5.55f),1.65f),
                new AO100View("05_boiler_casings",new Vector3(-3.5f,5.6f,7.1f),new Vector3(0,3.1f,3.8f),1.65f),
                new AO100View("06_casing_side_join",new Vector3(-5,3.8f,3.4f),new Vector3(-.45f,3.4f,3.9f),.85f),
                new AO100View("07_covers_and_straps",new Vector3(-1.8f,4.4f,5.1f),new Vector3(-.53f,3.4f,3.98f),.32f),
                new AO100View("08_rear_threequarter",new Vector3(16,7,-24),new Vector3(0,2,-4.5f),6.8f)};
            Action<string,AO100View>capture=(state,view)=>{int width=view.name.Contains("profile")?3200:2400;int height=view.name.Contains("profile")?1000:1500;var im=AO100Capture(camera,view,width,height);string file=state+"_"+view.name+".png";File.WriteAllBytes(Path.Combine(output,file),im.EncodeToPNG());Object.DestroyImmediate(im);report.frames.Add(file);};
            foreach(string mode in new[]{"installed_textured_AO_on","installed_textured_AO_off","installed_clay","previous_101_clay"}) {
                bool previous=mode.StartsWith("previous");bundle=AssetBundle.LoadFromFile(previous?OutPath("build_out/release101_beta/Wardale 5AT/ccl_bundle"):installed);if(!bundle)throw new Exception("Bundle load failed");root=AO100Spawn(bundle.LoadAllAssets<CCL.Types.CustomCarPack>().Single(),stock,mode.EndsWith("AO_on")?"ao_on":"ao_off");
                foreach(var g in root.GetComponentsInChildren<MaterialGrabber>(true)){g.AfterImport();if(!(g.ScriptToAffect is HeadlightProxy))continue;foreach(var r in g.Replacements)if(materials.ContainsKey(r.ReplacementName))g.ScriptToAffect.GetType().GetField(r.FieldName).SetValue(g.ScriptToAffect,materials[r.ReplacementName]);}
                foreach(var g in root.GetComponentsInChildren<MaterialGrabberRenderer>(true)){g.AfterImport();foreach(var r in g.RenderersToAffect){var a=r.sharedMaterials;foreach(var q in g.Replacements)if(materials.ContainsKey(q.ReplacementName))a[q.RendererIndex]=materials[q.ReplacementName];r.sharedMaterials=a;}}
                foreach(var g in root.GetComponentsInChildren<MeshGrabberFilter>(true))if(g.ReplacementName=="dm3_headlights_glass_red_F")g.Filter.sharedMesh=glass;
                if(mode.EndsWith("clay")){var clay=new Material(stock);temporary.Add(clay);clay.color=new Color(.46f,.49f,.52f);clay.SetFloat("_Metallic",.05f);clay.SetFloat("_Glossiness",.24f);foreach(var r in root.GetComponentsInChildren<Renderer>(true))r.sharedMaterials=r.sharedMaterials.Select(m=>m&&m.HasProperty("_Mode")&&m.GetFloat("_Mode")>=2?m:clay).ToArray();}
                foreach(var view in views)if(!mode.EndsWith("AO_off")||view.name.StartsWith("03_")||view.name.StartsWith("05_"))capture(mode,view);
                if(mode=="installed_clay") {
                    foreach(var group in root.GetComponentsInChildren<LODGroup>(true))group.ForceLOD(2);
                    capture("installed_clay_LOD2",views[4]);capture("installed_clay_LOD2",views[2]);
                }
                Object.DestroyImmediate(root);root=null;bundle.Unload(true);bundle=null;foreach(var m in temporary)Object.DestroyImmediate(m);temporary.Clear();
            }
            report.status="actual_installed_visual_evidence_rendered_requires_human_judgement";
            report.checks.Add("Studio key Euler38/132/0 intensity1.3; fill Euler18/-40/0 intensity0.55; rim Euler55/42/0 intensity0.25; ambient0.44/0.46/0.48. Same settings for baseline/current.");
            report.checks.Add("All geometry from actual installed CCL bundle; no model/textures/install edits. Current AO retained in on views; off/clay states are review-only.");
            report.checks.Add("Previous101 and installed clay use identical camera/light settings; no AI image generation, geometry beautification, bloom or image retouching. Static Editor renders, not gameplay.");
        }catch(Exception e){code=1;report.status="failed";report.exception=e.ToString();Debug.LogException(e);}
        finally{if(root)Object.DestroyImmediate(root);foreach(var m in temporary)Object.DestroyImmediate(m);if(bundle)bundle.Unload(true);if(native)native.Unload(true);if(cameraGO)Object.DestroyImmediate(cameraGO);if(keyGO)Object.DestroyImmediate(keyGO);if(fillGO)Object.DestroyImmediate(fillGO);if(rimGO)Object.DestroyImmediate(rimGO);if(sky)Object.DestroyImmediate(sky);Environment.SetEnvironmentVariable("PROTO_AO_FULL",oldFull);Environment.SetEnvironmentVariable("PROTO_AO_PAINT",oldPaint);File.WriteAllText(Path.Combine(output,"render-receipt.json"),JsonUtility.ToJson(report,true));EditorApplication.Exit(code);}
    }
}
