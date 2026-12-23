// Real installed repaint/property-block/native rain shader pilot controls.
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

public static partial class Proto5ATBuild
{
    static void AO100SkinManager(Material material,AO100ReviewResult report)
    {
        const string game=@"B:\SteamLibrary\steamapps\common\Derail Valley";
        var asm=Assembly.LoadFrom(Path.Combine(game,"Mods/SkinManagerMod/SkinManagerMod.dll"));
        var skinType=asm.GetType("SkinManagerMod.Skin",true);var textureType=asm.GetType("SkinManagerMod.SkinTexture",true);var themeType=asm.GetType("SMShared.Json.BaseTheme",true);var pairType=asm.GetType("SkinManagerMod.TexturePropNamePair",true);
        var apply=asm.GetType("SkinManagerMod.TextureUtility",true).GetMethod("ApplySkinProvidedTexture",BF);
        var skin=skinType.GetMethod("Custom",new[]{typeof(string),typeof(string),typeof(string),themeType,typeof(string[])})
            .Invoke(null,new object[]{"PROTO5AT","AO contract distinct cyan","",Enum.Parse(themeType,"DVRT"),null});
        Texture geometry=material.GetTexture("_GeometryAOMap");float strength=material.GetFloat("_GeometryAOStrength");var old=material.GetTexture("_MainTex");
        foreach(string prop in new[]{"_MainTex","_MetallicGlossMap","_BumpMap"})
        {
            string name=material.GetTexture(prop).name;var texture=new Texture2D(8,8,TextureFormat.RGBA32,true,prop!="_MainTex");texture.name=name;
            var pixels=new Color[64];for(int i=0;i<64;i++)pixels[i]=prop=="_MainTex"?new Color(i%2==0?.05f:.2f,.85f,.8f):prop=="_MetallicGlossMap"?new Color(.3f,.5f,.8f,.65f):new Color(.5f,.5f,1,.5f);
            texture.SetPixels(pixels);texture.Apply();
            var st=FormatterServices.GetUninitializedObject(textureType);textureType.GetField("Name").SetValue(st,name);textureType.GetField("_textureData",BF).SetValue(st,texture);((IList)skinType.GetField("SkinTextures").GetValue(skin)).Add(st);
            apply.Invoke(null,new[]{(object)material,skin,Activator.CreateInstance(pairType,new object[]{name,prop})});
            AO100Require(material.GetTexture(prop)==texture,"Actual SkinManager texture application "+prop,report);
        }
        AO100Require(material.GetTexture("_MainTex")!=old,"Repaint uses a distinct cyan replacement, not baseline",report);
        AO100Require(material.GetTexture("_OcclusionMap")==material.GetTexture("_MetallicGlossMap"),"Real SM metallic-to-public-AO fallback remains intact",report);
        AO100Require(material.GetTexture("_GeometryAOMap")==geometry&&material.GetFloat("_GeometryAOStrength")==strength,"Private geometry AO survives rich repaint",report);
        AO100Require(material.IsKeywordEnabled("_NORMALMAP")&&material.IsKeywordEnabled("_METALLICGLOSSMAP"),"Rich repaint PBR keywords remain enabled",report);
    }
    static void AO100Heat(Renderer shoe,Camera camera,AO100ReviewResult report)
    {
        var bench=new GameObject("Native brake HDR fixture");bench.SetActive(false);var bs=bench.AddComponent(T("DV.Simulation.Brake.BrakeSystem"));var controller=bench.AddComponent(T("DV.Simulation.Brake.BrakesOverheatingController"));
        var evidence=JsonUtility.FromJson<StockBrakeGradientEvidence>(File.ReadAllText(OutPath("reference/cp54_undercarriage/native_brakes/stock_brake_gradient.json")));
        var gradient=new Gradient();gradient.SetKeys(evidence.colourKeys.Select(k=>new GradientColorKey(k.color,k.time)).ToArray(),evidence.alphaKeys.Select(k=>new GradientAlphaKey(k.alpha,k.time)).ToArray());gradient.mode=(GradientMode)evidence.mode;
        var wrapper=ScriptableObject.CreateInstance(T("DV.Simulation.Brake.BrakesOverheatingColorGradient"));SetField(wrapper,"colorGradient",gradient);SetField(controller,"overheatColor",wrapper);SetField(controller,"brakeRenderers",new[]{shoe});
        controller.GetType().GetMethod("Awake",BF).Invoke(controller,null);SetField(controller,"bs",bs);var iterator=(IEnumerator)controller.GetType().GetMethod("OverheatUpdate",BF).Invoke(controller,null);var heat=NativeField(bs,"heatController");var tick=heat.GetType().GetMethod("UpdateTemperature",BF);
        var actualMesh=shoe.GetComponent<MeshFilter>().sharedMesh;var mesh=Object.Instantiate(actualMesh);mesh.SetUVs(2,Enumerable.Repeat(new Vector3(.5f,.5f,1),mesh.vertexCount).ToList());shoe.GetComponent<MeshFilter>().sharedMesh=mesh;
        var black=new Texture2D(2,2,TextureFormat.RGBA32,false,true);black.SetPixels(Enumerable.Repeat(Color.black,4).ToArray());black.Apply();var material=shoe.sharedMaterial;material.SetTexture("_GeometryAOMap",black);
        var centre=shoe.bounds.center;var view=new AO100View("native_shoe",centre+Vector3.left*.5f,centre,.045f);var readings=new List<Color>();
        foreach(int phase in new[]{0,1,2})
        {
            float temp=phase==0?25:1000;SetField(heat,"temperature",temp);tick.Invoke(heat,new object[]{0f,0f});iterator.MoveNext();var block=new MaterialPropertyBlock();shoe.GetPropertyBlock(block);var written=block.GetColor("_EmissionColor");
            AO100Require(phase==0?written.maxColorComponent==0:written.maxColorComponent>1,"Native overheat iterator writes "+(phase==0?"dark":"positive HDR")+" renderer property block",report);
            material.SetFloat("_GeometryAOStrength",phase==2?1:0);var image=AO100Capture(camera,view,128,128,true);var color=image.GetPixel(64,64);readings.Add(color);Object.DestroyImmediate(image);
        }
        AO100Require(readings[0].maxColorComponent<.001f&&readings[1].maxColorComponent>1,"GPU dark/positive HDR controls actually render",report);
        var delta=readings[1]-readings[2];AO100Require(Mathf.Max(Mathf.Abs(delta.r),Mathf.Max(Mathf.Abs(delta.g),Mathf.Abs(delta.b)))<.001f,"Black geometry AO does not attenuate native HDR emission",report);
        Object.DestroyImmediate(bench);Object.DestroyImmediate(wrapper);Object.DestroyImmediate(mesh);Object.DestroyImmediate(black);
    }
    static CommandBuffer AO100Wet(Camera camera,Shader wet,Shader blit,Mesh quad,Material modifier,Material copy,float saturation)
    {
        var cb=new CommandBuffer{name="Actual native wet shader controlled saturation"};int a=Shader.PropertyToID("_GBufferDiffuseCopy"),b=Shader.PropertyToID("_GBufferSpecularCopy");
        cb.SetGlobalTexture("_WetDecalSaturationMask",saturation>0?Texture2D.whiteTexture:Texture2D.blackTexture);
        cb.GetTemporaryRT(a,-1,-1,0,FilterMode.Point,RenderTextureFormat.ARGB32);cb.GetTemporaryRT(b,-1,-1,0,FilterMode.Point,RenderTextureFormat.ARGB32);
        cb.Blit(BuiltinRenderTextureType.GBuffer0,a,copy);cb.Blit(BuiltinRenderTextureType.GBuffer1,b,copy);
        cb.SetRenderTarget(new RenderTargetIdentifier[]{BuiltinRenderTextureType.GBuffer0,BuiltinRenderTextureType.GBuffer1,BuiltinRenderTextureType.CameraTarget},BuiltinRenderTextureType.CameraTarget);
        cb.DrawMesh(quad,Matrix4x4.identity,modifier,0,0);cb.ReleaseTemporaryRT(a);cb.ReleaseTemporaryRT(b);return cb;
    }
    static void AO100Weather(Camera camera,Shader stock,Shader geometry,Shader wet,Shader blit,AO100ReviewResult report,string dir)
    {
        var probe=GameObject.CreatePrimitive(PrimitiveType.Quad);probe.layer=29;var mesh=Object.Instantiate(probe.GetComponent<MeshFilter>().sharedMesh);mesh.SetUVs(2,Enumerable.Repeat(new Vector3(.5f,.5f,1),mesh.vertexCount).ToList());probe.GetComponent<MeshFilter>().sharedMesh=mesh;
        var ao=new Texture2D(2,2,TextureFormat.RGBA32,false,true);ao.SetPixels(Enumerable.Repeat(new Color(.1f,.5f,.9f,1),4).ToArray());ao.Apply();
        var modifier=new Material(wet);modifier.SetFloat("_AmbientDarken",.35f);var copy=new Material(blit);var quad=new Mesh();quad.vertices=new[]{new Vector3(-1,-1,0),new Vector3(-1,1,0),new Vector3(1,1,0),new Vector3(1,-1,0)};quad.uv=new[]{new Vector2(0,1),new Vector2(0,0),new Vector2(1,0),new Vector2(1,1)};quad.triangles=new[]{0,1,2,2,3,0};
        // Controlled native shader values, not a claim to reproduce a saved
        // game's weather/volume/quality settings. Stencil/normal blur are outside this probe.
        var values=new Dictionary<string,float>{{"wallWetnessEffect",1},{"aoThreshold",.1f},{"aoTransition",.5f},{"aoEffect",.7f},{"smoothThreshold",.1f},{"smoothTransition",.2f},{"smoothEffect",1}};
        var previous=values.ToDictionary(x=>x.Key,x=>Shader.GetGlobalFloat(x.Key));foreach(var pair in values)Shader.SetGlobalFloat(pair.Key,pair.Value);
        var oldMask=Shader.GetGlobalTexture("_WetDecalSaturationMask");var lamp=new GameObject("Native rain probe key").AddComponent<Light>();lamp.type=LightType.Directional;lamp.cullingMask=1<<29;lamp.intensity=1.05f;lamp.transform.rotation=Quaternion.Euler(35,-50,0);lamp.shadows=LightShadows.None;
        RenderSettings.ambientLight=new Color(.6f,.6f,.6f);camera.renderingPath=RenderingPath.DeferredShading;var view=new AO100View("native_wet",new Vector3(-.7f,.3f,-2),Vector3.zero,.7f,true);var results=new Dictionary<string,Color>();
        try
        {
            foreach(string state in new[]{"baseline","ao_off","ao_on"})
            {
                var material=new Material(state=="baseline"?stock:geometry);material.SetColor("_Color",new Color(.45f,.38f,.3f));material.SetFloat("_Metallic",.1f);material.SetFloat("_Glossiness",.2f);
                if(state!="baseline"){material.SetTexture("_GeometryAOMap",ao);material.SetFloat("_GeometryAOStrength",state=="ao_on"?1:0);}probe.GetComponent<Renderer>().sharedMaterial=material;
                foreach(float saturation in new[]{0f,1f})
                {
                    var cb=AO100Wet(camera,wet,blit,quad,modifier,copy,saturation);camera.AddCommandBuffer(CameraEvent.BeforeReflections,cb);
                    try{var image=AO100Capture(camera,view,128,128,true);AO100Require(AO100LastActualPath==RenderingPath.DeferredShading,"Wet native shader probe actually uses DeferredShading",report);results[state+"/"+saturation]=image.GetPixel(64,64);Object.DestroyImmediate(image);}
                    finally{camera.RemoveCommandBuffer(CameraEvent.BeforeReflections,cb);cb.Dispose();}
                }
                Object.DestroyImmediate(material);
            }
            Func<Color,Color,float> delta=(a,b)=>Mathf.Max(Mathf.Abs(a.r-b.r),Mathf.Max(Mathf.Abs(a.g-b.g),Mathf.Abs(a.b-b.b)));
            AO100Require(delta(results["baseline/0"],results["baseline/1"])>.005f,"Native dry/wet positive control visibly changes response",report);
            AO100Require(delta(results["baseline/0"],results["ao_off/0"])<.001f&&delta(results["baseline/1"],results["ao_off/1"])<.001f,"AO-off preserves actual native dry and wet shader output",report);
            AO100Require(delta(results["ao_on/0"],results["ao_on/1"])>.005f,"Native wet response remains active with geometry AO on",report);
            report.checks.Add("Native WetSurfaceModifier/StereoBlit command-buffer path; saturation0/1; no full rain volumes, blur, persistence, VR or live weather acceptance");
            File.WriteAllLines(Path.Combine(dir,"wet-hdr-readings.txt"),results.Select(x=>x.Key+" "+x.Value.ToString("F6")));
        }
        finally{foreach(var pair in previous)Shader.SetGlobalFloat(pair.Key,pair.Value);Shader.SetGlobalTexture("_WetDecalSaturationMask",oldMask);Object.DestroyImmediate(probe);Object.DestroyImmediate(mesh);Object.DestroyImmediate(ao);Object.DestroyImmediate(modifier);Object.DestroyImmediate(copy);Object.DestroyImmediate(quad);Object.DestroyImmediate(lamp.gameObject);}
    }
    public static void CheckAO100Contracts()
    {
        string dir=Environment.GetEnvironmentVariable("PROTO_AO_CONTRACT_DIR")??OutPath(AO100Dir+"/contracts");Directory.CreateDirectory(dir);var report=new AO100ReviewResult{status="running"};int code=0;AssetBundle support=null,bundle=null;GameObject root=null,cameraGO=null,keyGO=null;
        string game=@"B:\SteamLibrary\steamapps\common\Derail Valley";string managed=Path.Combine(game,"DerailValley_Data/Managed");
        ResolveEventHandler resolver=(s,e)=>{string name=new AssemblyName(e.Name).Name+".dll";foreach(string folder in new[]{managed,Path.Combine(game,"Mods/SkinManagerMod"),Path.Combine(managed,"UnityModManager")}){string p=Path.Combine(folder,name);if(File.Exists(p))return Assembly.LoadFrom(p);}return null;};AppDomain.CurrentDomain.AssemblyResolve+=resolver;
        try
        {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);Assembly.LoadFrom(Path.Combine(managed,"Assembly-CSharp.dll"));Assembly.LoadFrom(Path.Combine(managed,"DV.BrakeSystem.dll"));
            support=AssetBundle.LoadFromFile(OutPath(AO100Dir+"/support/ao100_native_review_only"));var shaders=support.LoadAllAssets<Shader>();var stock=shaders.Single(s=>s.name=="Standard");
            var receipt=JsonUtility.FromJson<AO100Receipt>(File.ReadAllText(Environment.GetEnvironmentVariable("PROTO_AO_RECEIPT")??OutPath("build_out/ao100_pilot/pilot-receipt.json")));bundle=AssetBundle.LoadFromFile(receipt.candidate);var pack=bundle.LoadAllAssets<CCL.Types.CustomCarPack>().Single();root=AO100Spawn(pack,stock,"ao_on");
            foreach(var paint in pack.PaintSubstitutions)foreach(var substitution in paint.Substitutions)
            {AO100Require(substitution.Original.GetTexture("_GeometryAOMap")==substitution.Substitute.GetTexture("_GeometryAOMap"),"Native "+paint.Paint+" substitution preserves original surface AO domain "+substitution.Substitute.name,report);}
            var renderer=root.GetComponentsInChildren<Renderer>(true).First(r=>r.sharedMaterial&&r.sharedMaterial.name=="5AT_engine_surface");AO100SkinManager(renderer.sharedMaterial,report);
            RenderSettings.ambientMode=AmbientMode.Flat;RenderSettings.ambientLight=Color.black;RenderSettings.reflectionIntensity=0;
            cameraGO=new GameObject("AO contract camera");var camera=cameraGO.AddComponent<Camera>();camera.cullingMask=1<<29;camera.clearFlags=CameraClearFlags.SolidColor;camera.backgroundColor=Color.black;camera.nearClipPlane=.001f;camera.farClipPlane=100;camera.allowHDR=true;
            if(Environment.GetEnvironmentVariable("PROTO_AO_FULL")=="1")
            {
                RenderSettings.ambientLight=new Color(.6f,.6f,.6f);camera.renderingPath=RenderingPath.DeferredShading;keyGO=new GameObject("Repaint proof key");var key=keyGO.AddComponent<Light>();key.type=LightType.Directional;key.cullingMask=1<<29;key.intensity=1;key.transform.rotation=Quaternion.Euler(35,-50,0);
                var materials=root.GetComponentsInChildren<Renderer>(true).SelectMany(r=>r.sharedMaterials).Where(m=>m&&m.HasProperty("_GeometryAOStrength")).Distinct().ToArray();var originalShaders=materials.Select(m=>m.shader).ToArray();var originalStrengths=materials.Select(m=>m.GetFloat("_GeometryAOStrength")).ToArray();
                foreach(string state in new[]{"baseline","ao_off","ao_on"})
                {
                    for(int i=0;i<materials.Length;i++){materials[i].shader=originalShaders[i];materials[i].SetFloat("_GeometryAOStrength",state=="ao_on"?originalStrengths[i]:0);if(state=="baseline"&&originalShaders[i].name=="5AT/Standard Geometry AO")materials[i].shader=stock;}
                    var image=AO100Capture(camera,new AO100View("distinct_repaint",new Vector3(-8,4,7),new Vector3(0,1.8f,1),4.4f));string filename="distinct_rich_repaint_"+state+".png";File.WriteAllBytes(Path.Combine(dir,filename),image.EncodeToPNG());report.frames.Add(filename);Object.DestroyImmediate(image);
                }
                for(int i=0;i<materials.Length;i++){materials[i].shader=originalShaders[i];materials[i].SetFloat("_GeometryAOStrength",originalStrengths[i]);}Object.DestroyImmediate(keyGO);keyGO=null;RenderSettings.ambientLight=Color.black;
            }
            var shoes=root.GetComponentsInChildren<Renderer>(true).Where(r=>r.sharedMaterial&&r.sharedMaterial.name=="5AT_brake_shoe_native").ToArray();AO100Require(shoes.Length>0,"Actual exported shoe renderers found",report);
            foreach(var rr in root.GetComponentsInChildren<Renderer>(true))rr.enabled=false;
            if(Environment.GetEnvironmentVariable("PROTO_AO_FULL")=="1")AO100ExportedData(camera,root,shaders.Single(s=>s.name=="5AT/Standard Geometry AO"),report,dir);
            RenderSettings.ambientLight=Color.black;shoes[0].enabled=true;AO100Heat(shoes[0],camera,report);shoes[0].enabled=false;
            if(Environment.GetEnvironmentVariable("PROTO_AO_REVIEW128")=="1")AO128ShaderVariants(camera,root,report,dir);
            AO100Weather(camera,stock,shaders.Single(s=>s.name=="5AT/Standard Geometry AO"),shaders.Single(s=>s.name=="Hidden/WetSurfaceModifier"),shaders.Single(s=>s.name=="Hidden/StereoBlit"),report,dir);
            report.status="passed_rich_repaint_native_HDR_and_native_wet_shader_controls_requires_full_motion_review";
        }
        catch(Exception e){code=1;report.status="failed";report.exception=e.ToString();Debug.LogException(e);}
        finally{if(root)Object.DestroyImmediate(root);if(cameraGO)Object.DestroyImmediate(cameraGO);if(keyGO)Object.DestroyImmediate(keyGO);if(bundle)bundle.Unload(true);if(support)support.Unload(true);AppDomain.CurrentDomain.AssemblyResolve-=resolver;File.WriteAllText(Path.Combine(dir,"native-contracts.json"),JsonUtility.ToJson(report,true));EditorApplication.Exit(code);}
    }
}
