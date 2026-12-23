// Editor-only livery preview and native Skin Manager texture-substitution checks.
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.Serialization;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    public static void ReviewExteriorLiveries()
    {
        string dir=Environment.GetEnvironmentVariable("PROTO_CHECK_OUT")??OutPath("renders/exterior_liveries_v1/unity_previews");Directory.CreateDirectory(dir);
        var report=new StringBuilder();int checks=0,code=0;
        Action<bool,string> check=(ok,msg)=>{checks++;report.AppendLine((ok?"PASS ":"FAIL ")+msg);if(!ok)throw new Exception(msg);};
        try
        {
            check(PlayerSettings.colorSpace==ColorSpace.Linear,"Review uses Derail Valley Linear colour space");
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            foreach(var car in new[]{Loco,Tender})foreach(string suffix in new[]{"_template","_interior","_interactables"})
            {
                var prefab=AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_CCL_CARS/"+car.Name+"/"+car.Id+suffix+".prefab");
                if(!prefab)continue;var root=Object.Instantiate(prefab);
                root.transform.position=car.Origin+(car.Tender?Vector3.back*TenderStandOff:Vector3.zero);
                // CCL editor anchors are green guide meshes, not the game ID plates.
                foreach(var tr in root.GetComponentsInChildren<Transform>(true))
                    if(tr.name.StartsWith("[car plate anchor"))foreach(var r in tr.GetComponentsInChildren<Renderer>(true))r.enabled=false;
                if(suffix=="_template"&&!car.Tender){var dummy=root.transform.Find("[interior LOD]");if(dummy)dummy.gameObject.SetActive(false);}
            }
            foreach(var ps in Object.FindObjectsOfType<ParticleSystem>())ps.gameObject.SetActive(false);
            foreach(var light in Object.FindObjectsOfType<Light>())light.enabled=false;
            foreach(var lod in Object.FindObjectsOfType<LODGroup>())lod.ForceLOD(0);
            var renderers=Object.FindObjectsOfType<MeshRenderer>();
            var snapshots=renderers.ToDictionary(r=>r,r=>r.sharedMaterials);
            var key=new GameObject("Neutral daylight").AddComponent<Light>();key.type=LightType.Directional;
            key.intensity=1.18f;key.transform.rotation=Quaternion.Euler(40,-35,0);
            var fill=new GameObject("Sky fill").AddComponent<Light>();fill.type=LightType.Directional;
            fill.intensity=.32f;fill.transform.rotation=Quaternion.Euler(25,155,0);
            RenderSettings.ambientMode=UnityEngine.Rendering.AmbientMode.Flat;RenderSettings.ambientLight=new Color(.43f,.46f,.50f);
            // An untextured studio has no skybox reflections: supply a neutral
            // sky/ground environment so bare running metal is visible as metal.
            var sky=new Cubemap(64,TextureFormat.RGBA32,true);
            foreach(CubemapFace face in new[]{CubemapFace.PositiveX,CubemapFace.NegativeX,CubemapFace.PositiveY,CubemapFace.NegativeY,CubemapFace.PositiveZ,CubemapFace.NegativeZ})
            {
                var px=new Color[64*64];for(int y=0;y<64;y++)for(int x=0;x<64;x++)
                {
                    float up=face==CubemapFace.PositiveY?1:face==CubemapFace.NegativeY?0:(y+.5f)/64;
                    px[y*64+x]=Color.Lerp(new Color(.16f,.17f,.18f),new Color(.63f,.68f,.74f),up);
                }sky.SetPixels(px,face);
            }
            sky.Apply(true,false);RenderSettings.defaultReflectionMode=UnityEngine.Rendering.DefaultReflectionMode.Custom;RenderSettings.customReflection=sky;
            string managed=@"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed";
            string skinDir=@"B:\SteamLibrary\steamapps\common\Derail Valley\Mods\SkinManagerMod";
            AppDomain.CurrentDomain.AssemblyResolve+=(s,e)=>{
                string name=new AssemblyName(e.Name).Name+".dll";
                foreach(string folder in new[]{managed,skinDir,Path.Combine(managed,"UnityModManager")})
                {string p=Path.Combine(folder,name);if(File.Exists(p))return Assembly.LoadFrom(p);}return null;};
            var asm=Assembly.LoadFrom(Path.Combine(skinDir,"SkinManagerMod.dll"));
            var skinType=asm.GetType("SkinManagerMod.Skin",true);
            var texType=asm.GetType("SkinManagerMod.SkinTexture",true);
            var themeType=asm.GetType("SMShared.Json.BaseTheme",true);
            var pairType=asm.GetType("SkinManagerMod.TexturePropNamePair",true);
            var apply=asm.GetType("SkinManagerMod.TextureUtility",true).GetMethod("ApplySkinProvidedTexture",BindingFlags.Static|BindingFlags.NonPublic);
            check(apply!=null,"Installed Skin Manager native texture application found");
            var originalTextures=new Dictionary<string,Texture>();
            foreach(var v in new[]{"Wardale","DVRT"})
            {
                var replacements=new Dictionary<Material,Material>();
                foreach(string atlas in new[]{"engine","tender"})
                {
                    var original=PaintAtlas(atlas);var material=new Material(original);
                    replacements[original]=material;
                    var skin=skinType.GetMethod("Custom",new[]{typeof(string),typeof(string),typeof(string),themeType,typeof(string[])})
                        .Invoke(null,new object[]{atlas=="engine"?Loco.Id:Tender.Id,v,"",Enum.Parse(themeType,"DVRT"),null});
                    foreach(string channel in new[]{"albedo","metallic","normal"})
                    {
                        string prop=channel=="albedo"?"_MainTex":channel=="metallic"?"_MetallicGlossMap":"_BumpMap";
                        string name="5AT_"+atlas+"_"+channel;
                        check(original.GetTexture(prop).name==name,v+"/"+atlas+"/"+channel+" exact exported name match");
                        string path="Assets/5AT/ExteriorReview/"+v+"/"+name+".png";
                        var importer=(TextureImporter)AssetImporter.GetAtPath(path);
                        bool changed=importer.textureType!=(channel=="normal"?TextureImporterType.NormalMap:TextureImporterType.Default)||
                            importer.sRGBTexture!=(channel!="normal")||importer.maxTextureSize!=4096||!importer.mipmapEnabled||
                            importer.wrapMode!=TextureWrapMode.Clamp||importer.filterMode!=FilterMode.Trilinear||
                            importer.alphaSource!=TextureImporterAlphaSource.FromInput||importer.alphaIsTransparency||
                            importer.textureCompression!=TextureImporterCompression.CompressedHQ||importer.compressionQuality!=100;
                        importer.textureType=channel=="normal"?TextureImporterType.NormalMap:TextureImporterType.Default;
                        importer.sRGBTexture=channel!="normal";importer.maxTextureSize=4096;
                        importer.mipmapEnabled=true;importer.wrapMode=TextureWrapMode.Clamp;importer.filterMode=FilterMode.Trilinear;
                        importer.alphaSource=TextureImporterAlphaSource.FromInput;importer.alphaIsTransparency=false;
                        importer.textureCompression=TextureImporterCompression.CompressedHQ;importer.compressionQuality=100;
                        if(changed)importer.SaveAndReimport();
                        var tex=AssetDatabase.LoadAssetAtPath<Texture2D>(path);
                        check(tex.width==4096&&tex.height==4096,v+"/"+atlas+"/"+channel+" native 4K import");
                        // Populate in-memory SkinTexture directly; avoid the file
                        // cache/global mod settings during this editor-only test.
                        var st=FormatterServices.GetUninitializedObject(texType);
                        texType.GetField("Name").SetValue(st,name);
                        texType.GetField("_textureData",BindingFlags.Instance|BindingFlags.NonPublic).SetValue(st,tex);
                        ((IList)skinType.GetField("SkinTextures").GetValue(skin)).Add(st);
                        var pair=Activator.CreateInstance(pairType,new object[]{name,prop});
                        apply.Invoke(null,new[]{(object)material,skin,pair});
                        check(material.GetTexture(prop)==tex,v+"/"+atlas+"/"+channel+" actual Skin Manager substitution");
                    }
                    check(material.GetTexture("_OcclusionMap")==material.GetTexture("_MetallicGlossMap"),v+"/"+atlas+" native metallic-to-AO fallback exercised");
                    check(material.IsKeywordEnabled("_METALLICGLOSSMAP")&&material.IsKeywordEnabled("_NORMALMAP"),v+"/"+atlas+" PBR keywords retained");
                }
                int slots=0;
                foreach(var entry in snapshots)
                {
                    var materials=entry.Value.Select(m=>replacements.ContainsKey(m)?replacements[m]:m).ToArray();
                    slots+=materials.Count(m=>replacements.Values.Contains(m));entry.Key.sharedMaterials=materials;
                    for(int i=0;i<materials.Length;i++)if(!replacements.ContainsKey(entry.Value[i]))
                        check(materials[i]==entry.Value[i],v+" protected "+entry.Key.name+" slot "+i);
                }
                check(slots>30,v+" exterior replacement includes all LOD material slots: "+slots);
                Capture(Path.Combine(dir,v+"_train.png"),new Vector3(22,10,23),new Vector3(0,1.8f,-3.4f),8.3f);
                Capture(Path.Combine(dir,v+"_profile.png"),new Vector3(30,5,-3.6f),new Vector3(0,1.8f,-3.6f),8.2f);
                Capture(Path.Combine(dir,v+"_left_profile.png"),new Vector3(-30,5,-3.6f),new Vector3(0,1.8f,-3.6f),8.2f);
                Capture(Path.Combine(dir,v+"_roof.png"),new Vector3(-4,8,-4.6f),new Vector3(0,3.1f,-3.5f),2.0f);
                Capture(Path.Combine(dir,v+"_nose.png"),new Vector3(9,5,13),new Vector3(0,2.1f,3.4f),3.6f);
                Capture(Path.Combine(dir,v+"_gear.png"),new Vector3(5,1.8f,1.5f),new Vector3(0,1.3f,1.2f),1.7f);
                Capture(Path.Combine(dir,v+"_tender.png"),new Vector3(9,4.5f,-18),new Vector3(0,1.9f,-11),4.0f);
                Capture(Path.Combine(dir,v+"_cab.png"),new Vector3(0,2.9f,-4.65f),new Vector3(0,2.6f,-2.8f),1.2f);
                foreach(var m in replacements.Values)m.SetFloat("_BumpScale",0);
                Capture(Path.Combine(dir,v+"_diagnostic_no_normal.png"),new Vector3(9,5,13),new Vector3(0,2.1f,3.4f),3.6f);
                foreach(var m in replacements.Values)m.SetFloat("_BumpScale",1);
                foreach(int level in new[]{1,2})
                {
                    foreach(var lod in Object.FindObjectsOfType<LODGroup>())lod.ForceLOD(level);
                    Capture(Path.Combine(dir,v+"_LOD"+level+".png"),new Vector3(22,10,23),new Vector3(0,1.8f,-3.4f),8.3f);
                }
                foreach(var lod in Object.FindObjectsOfType<LODGroup>())lod.ForceLOD(0);
                foreach(var entry in snapshots)entry.Key.sharedMaterials=entry.Value;
                foreach(var m in replacements.Values)Object.DestroyImmediate(m);
            }
            report.AppendLine("Native Skin Manager texture replacement exercised; file-loader and in-game theme selection remain acceptance tests.");
        }
        catch(Exception e){code=1;report.AppendLine(e.ToString());}
        report.AppendLine("Checks: "+checks+"; exit code: "+code);File.WriteAllText(Path.Combine(dir,"checks.txt"),report.ToString());EditorApplication.Exit(code);
    }
}
