// Editor-only native Skin Manager review of the staged artwork revision.
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.Serialization;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using Object=UnityEngine.Object;
using CCL.Types.Components;
using CCL.Types.Proxies.Headlights;

public static partial class Proto5ATBuild
{
    static readonly string Artwork106SkinWork=@"B:\GitHub repo\ccl_5AT\skins\Projects\5AT_Artwork_Concept_Liveries_4K_Work";
    static Texture2D Artwork106ImportSkin(string file,string theme)
    {
        string folder="Assets/5AT/Artwork106SkinReview/"+theme;Directory.CreateDirectory(folder);
        string target=folder+"/"+Path.GetFileName(file);bool normal=file.EndsWith("_normal.png",StringComparison.OrdinalIgnoreCase);
        int expected=Environment.GetEnvironmentVariable("PROTO_ARTWORK106_BUILTIN")=="1"?2048:4096;
        var existing=AssetImporter.GetAtPath(target)as TextureImporter;
        if(existing&&File.Exists(target)&&File.ReadAllBytes(file).SequenceEqual(File.ReadAllBytes(target))&&existing.textureType==(normal?TextureImporterType.NormalMap:TextureImporterType.Default)&&existing.sRGBTexture==!normal&&existing.maxTextureSize==4096&&existing.mipmapEnabled&&existing.textureCompression==TextureImporterCompression.CompressedHQ&&existing.compressionQuality==100) {
            var cached=AssetDatabase.LoadAssetAtPath<Texture2D>(target);if(cached&&cached.width==expected&&cached.height==expected)return cached;
        }
        File.Copy(file,target,true);AssetDatabase.ImportAsset(target,ImportAssetOptions.ForceUpdate);
        var importer=(TextureImporter)AssetImporter.GetAtPath(target);
        importer.textureType=normal?TextureImporterType.NormalMap:TextureImporterType.Default;importer.sRGBTexture=!normal;
        importer.maxTextureSize=4096;importer.mipmapEnabled=true;importer.wrapMode=TextureWrapMode.Clamp;importer.filterMode=FilterMode.Trilinear;
        importer.alphaSource=TextureImporterAlphaSource.FromInput;importer.alphaIsTransparency=false;importer.textureCompression=TextureImporterCompression.CompressedHQ;importer.compressionQuality=100;importer.SaveAndReimport();
        var texture=AssetDatabase.LoadAssetAtPath<Texture2D>(target);if(!texture||texture.width!=expected||texture.height!=expected)throw new Exception("Native paint import size failed "+file);return texture;
    }
    public static void ReviewArtwork106Skins()
    {
        string candidate=Environment.GetEnvironmentVariable("PROTO_ARTWORK106_BUNDLE");
        string dir=Environment.GetEnvironmentVariable("PROTO_ARTWORK106_SKIN_REVIEW")??OutPath("reference/cp106_artwork/skin_review");Directory.CreateDirectory(dir);
        var report=new AO100ReviewResult{status="running"};int code=0;AssetBundle bundle=null,support=null;GameObject root=null,cameraGO=null,keyGO=null,fillGO=null;Cubemap sky=null;
        string game=@"B:\SteamLibrary\steamapps\common\Derail Valley";
        ResolveEventHandler resolver=(s,e)=>{string file=new AssemblyName(e.Name).Name+".dll";foreach(string f in new[]{game+"/DerailValley_Data/Managed",game+"/Mods/SkinManagerMod",game+"/Mods/DVCustomCarLoader",game+"/DerailValley_Data/Managed/UnityModManager"}){string p=Path.Combine(f,file);if(File.Exists(p))return Assembly.LoadFrom(p);}return null;};
        AppDomain.CurrentDomain.AssemblyResolve+=resolver;
        var temporaryMaterials=new List<Material>();string oldFull=Environment.GetEnvironmentVariable("PROTO_AO_FULL"),oldPaint=Environment.GetEnvironmentVariable("PROTO_AO_PAINT");
        try
        {
            if(string.IsNullOrEmpty(candidate)||!File.Exists(candidate))throw new Exception("Set PROTO_ARTWORK106_BUNDLE to the exact staged candidate");
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);Environment.SetEnvironmentVariable("PROTO_AO_FULL","1");Environment.SetEnvironmentVariable("PROTO_AO_PAINT",null);
            support=AssetBundle.LoadFromFile(OutPath("reference/cp106_artwork/native_lenses/native_DM3_inspection_only"));if(!support)throw new Exception("Native review-only DM3 fixture missing");
            var nativeMaterials=support.LoadAllAssets<Material>().ToDictionary(m=>m.name);var nativeGlass=support.LoadAllAssets<Mesh>().Single(m=>m.name=="dm3_headlights_glass_red_F");
            var stock=support.LoadAllAssets<Shader>().Single(s=>s.name=="Standard");bundle=AssetBundle.LoadFromFile(candidate);if(!bundle)throw new Exception("Candidate failed native load");var pack=bundle.LoadAllAssets<CCL.Types.CustomCarPack>().Single();
            var asm=Assembly.LoadFrom(Path.Combine(game,"Mods/SkinManagerMod/SkinManagerMod.dll"));var skinType=asm.GetType("SkinManagerMod.Skin",true);var textureType=asm.GetType("SkinManagerMod.SkinTexture",true);var themeType=asm.GetType("SMShared.Json.BaseTheme",true);var pairType=asm.GetType("SkinManagerMod.TexturePropNamePair",true);var apply=asm.GetType("SkinManagerMod.TextureUtility",true).GetMethod("ApplySkinProvidedTexture",BF);if(apply==null)throw new Exception("Installed Skin Manager apply method missing");
            RenderSettings.ambientMode=AmbientMode.Flat;RenderSettings.ambientLight=new Color(.55f,.55f,.55f);
            sky=new Cubemap(64,TextureFormat.RGBA32,true);foreach(CubemapFace face in new[]{CubemapFace.PositiveX,CubemapFace.NegativeX,CubemapFace.PositiveY,CubemapFace.NegativeY,CubemapFace.PositiveZ,CubemapFace.NegativeZ}){var pixels=new Color[4096];for(int y=0;y<64;y++)for(int x=0;x<64;x++){float up=face==CubemapFace.PositiveY?1:face==CubemapFace.NegativeY?0:(y+.5f)/64;pixels[y*64+x]=Color.Lerp(new Color(.16f,.17f,.18f),new Color(.63f,.68f,.74f),up);}sky.SetPixels(pixels,face);}sky.Apply(true,false);RenderSettings.defaultReflectionMode=DefaultReflectionMode.Custom;RenderSettings.customReflection=sky;RenderSettings.reflectionIntensity=1;
            cameraGO=new GameObject("Artwork106 skin camera");var cam=cameraGO.AddComponent<Camera>();cam.cullingMask=1<<29;cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(.32f,.36f,.40f);cam.nearClipPlane=.025f;cam.farClipPlane=100;cam.allowHDR=true;cam.renderingPath=RenderingPath.DeferredShading;
            keyGO=new GameObject("Artwork106 skin key");var key=keyGO.AddComponent<Light>();key.type=LightType.Directional;key.cullingMask=1<<29;key.intensity=1.05f;key.transform.rotation=Quaternion.Euler(35,-50,0);key.shadows=LightShadows.Soft;
            fillGO=new GameObject("Artwork106 skin fill");var fill=fillGO.AddComponent<Light>();fill.type=LightType.Directional;fill.cullingMask=1<<29;fill.intensity=.32f;fill.transform.rotation=Quaternion.Euler(25,155,0);
            bool builtin=Environment.GetEnvironmentVariable("PROTO_ARTWORK106_BUILTIN")=="1";
            foreach(string theme in builtin?new[]{"DVRT","DVRT_New"}:new[]{"ConceptRoyalBlue","ConceptWhiteLine"})
            {
                string onlyTheme=Environment.GetEnvironmentVariable("PROTO_ARTWORK106_ONLY_THEME");if(!string.IsNullOrEmpty(onlyTheme)&&onlyTheme!=theme)continue;
                root=AO100Spawn(pack,stock,"ao_on");
                foreach(var g in root.GetComponentsInChildren<MaterialGrabber>(true)){g.AfterImport();if(!(g.ScriptToAffect is HeadlightProxy))continue;foreach(var q in g.Replacements)if(nativeMaterials.ContainsKey(q.ReplacementName))g.ScriptToAffect.GetType().GetField(q.FieldName).SetValue(g.ScriptToAffect,nativeMaterials[q.ReplacementName]);}
                foreach(var g in root.GetComponentsInChildren<MaterialGrabberRenderer>(true)){g.AfterImport();foreach(var r in g.RenderersToAffect){var a=r.sharedMaterials;foreach(var q in g.Replacements)if(nativeMaterials.ContainsKey(q.ReplacementName))a[q.RendererIndex]=nativeMaterials[q.ReplacementName];r.sharedMaterials=a;}}
                foreach(var g in root.GetComponentsInChildren<MeshGrabberFilter>(true))if(g.ReplacementName=="dm3_headlights_glass_red_F")g.Filter.sharedMesh=nativeGlass;
                var replacements=new Dictionary<Material,Material>();foreach(var r in root.GetComponentsInChildren<Renderer>(true))r.sharedMaterials=r.sharedMaterials.Select(m=>{if(!m)return m;Material copy;if(!replacements.TryGetValue(m,out copy)){copy=new Material(m);replacements[m]=copy;temporaryMaterials.Add(copy);}return copy;}).ToArray();
                var skins=new Dictionary<string,object>();var textures=new Dictionary<string,Texture2D>();
                foreach(string atlas in new[]{"engine","tender"})
                {
                    var skin=skinType.GetMethod("Custom",new[]{typeof(string),typeof(string),typeof(string),themeType,typeof(string[])})
                        .Invoke(null,new object[]{atlas=="engine"?"PROTO5AT":"PROTO5AT_tender",theme,"",Enum.Parse(themeType,"DVRT"),null});skins[atlas]=skin;
                    string skinPack=Environment.GetEnvironmentVariable("PROTO_ARTWORK106_SKIN_PACK")??Path.Combine(Artwork106SkinWork,"delivery/5AT_Artwork_Concept_Liveries_4K");
                    string folder=builtin?Path.Combine(Path.GetDirectoryName(candidate),"BuiltinPaints/"+theme+"_"+atlas):Path.Combine(skinPack,theme+"_"+atlas);
                    foreach(string file in Directory.GetFiles(folder,"*.png"))
                    {string name=Path.GetFileNameWithoutExtension(file);Texture2D tex;if(!textures.TryGetValue(name,out tex)){tex=Artwork106ImportSkin(file,theme);textures[name]=tex;}var st=FormatterServices.GetUninitializedObject(textureType);textureType.GetField("Name").SetValue(st,name);textureType.GetField("_textureData",BF).SetValue(st,tex);((IList)skinType.GetField("SkinTextures").GetValue(skin)).Add(st);}
                }
                int applied=0,privateMaps=0;
                foreach(var material in replacements.Values)
                {
                    Texture privateMap=material.HasProperty("_GeometryAOMap")?material.GetTexture("_GeometryAOMap"):null;float strength=material.HasProperty("_GeometryAOStrength")?material.GetFloat("_GeometryAOStrength"):0;
                    foreach(string prop in new[]{"_MainTex","_MetallicGlossMap","_BumpMap"})
                    {if(!material.HasProperty(prop))continue;var original=material.GetTexture(prop);if(!original||!textures.ContainsKey(original.name))continue;string name=original.name;apply.Invoke(null,new[]{(object)material,skins[name.StartsWith("5AT_tender_")?"tender":"engine"],Activator.CreateInstance(pairType,new object[]{name,prop})});if(material.GetTexture(prop)!=textures[name])throw new Exception("SkinManager did not apply "+name);applied++;}
                    if(privateMap){if(material.GetTexture("_GeometryAOMap")!=privateMap||material.GetFloat("_GeometryAOStrength")!=strength)throw new Exception("Repaint changed private AO");privateMaps++;}
                }
                if(applied<(builtin?6:9))throw new Exception("Too few actual texture-property replacements: "+applied);report.checks.Add(theme+": installed SkinManager ApplySkinProvidedTexture applied "+applied+" properties; "+privateMaps+" private AO maps retained; imported normal maps and sRGB metallic contract");
                var views=new[]{new AO100View("side_left",new Vector3(-30,2,-4),new Vector3(0,2,-4),3.55f),new AO100View("side_right",new Vector3(30,2,-4),new Vector3(0,2,-4),3.55f),new AO100View("threequarter",new Vector3(-18,8,12),new Vector3(0,1.9f,-3.5f),6.8f),new AO100View("front_steps",new Vector3(-5,2.6f,8.4f),new Vector3(-.4f,1.7f,5.2f),2.1f),new AO100View("casings",new Vector3(-3.5f,5.6f,7.1f),new Vector3(0,3.1f,3.8f),1.65f),new AO100View("tender_wordmark",new Vector3(-8,2.0f,-8.2f),new Vector3(0,2,-8.2f),1.65f)};
                foreach(string state in new[]{"ao_off","ao_on"})
                {
                    foreach(var pair in replacements)if(pair.Value.HasProperty("_GeometryAOStrength"))pair.Value.SetFloat("_GeometryAOStrength",state=="ao_off"?0:pair.Key.GetFloat("_GeometryAOStrength"));
                    foreach(var view in views){var image=AO100Capture(cam,view,view.name.StartsWith("side_")?2400:1800,view.name.StartsWith("side_")?700:900);string filename=theme+"_"+state+"_"+view.name+".png";File.WriteAllBytes(Path.Combine(dir,filename),image.EncodeToPNG());report.frames.Add(filename);Object.DestroyImmediate(image);}
                }
                if(Environment.GetEnvironmentVariable("PROTO_ARTWORK106_STRIPE_REVIEW")=="1") {
                    foreach(int lod in new[]{0,1,2}) {foreach(var group in root.GetComponentsInChildren<LODGroup>(true))group.ForceLOD(lod);
                        foreach(int side in new[]{-1,1}) {var view=new AO100View("stripe",new Vector3(side*10,1.85f,5.1f),new Vector3(0,1.65f,4.8f),1.02f);var image=AO100Capture(cam,view,2000,1300);string filename=theme+"_stripe_"+(side<0?"left":"right")+"_LOD"+lod+".png";File.WriteAllBytes(Path.Combine(dir,filename),image.EncodeToPNG());report.frames.Add(filename);Object.DestroyImmediate(image);}
                    }
                }
                Object.DestroyImmediate(root);root=null;foreach(var m in temporaryMaterials)Object.DestroyImmediate(m);temporaryMaterials.Clear();
            }
            report.status="native_skin_texture_application_and_static_exported_views_passed_visual_review_required";
            report.checks.Add("No full SkinManager lifecycle bootstrap, paint-can transaction, save/reload, rain, physical VR or in-game performance acceptance inferred");
        }
        catch(Exception e){code=1;report.status="failed";report.exception=e.ToString();Debug.LogException(e);}
        finally
        {if(root)Object.DestroyImmediate(root);foreach(var m in temporaryMaterials)Object.DestroyImmediate(m);if(cameraGO)Object.DestroyImmediate(cameraGO);if(keyGO)Object.DestroyImmediate(keyGO);if(fillGO)Object.DestroyImmediate(fillGO);if(sky)Object.DestroyImmediate(sky);if(bundle)bundle.Unload(true);if(support)support.Unload(true);Environment.SetEnvironmentVariable("PROTO_AO_FULL",oldFull);Environment.SetEnvironmentVariable("PROTO_AO_PAINT",oldPaint);AppDomain.CurrentDomain.AssemblyResolve-=resolver;File.WriteAllText(Path.Combine(dir,"native-skin-review.json"),JsonUtility.ToJson(report,true));EditorApplication.Exit(code);}
    }
}
