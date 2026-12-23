// Editor-only native water display regression and explicitly representative review.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using CCL.Types;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    sealed class WaterGlassBench100
    {
        public Transform holder;
        public MeshRenderer renderer;
        public Component generator,indicator,reader;
        public object port;
        public Matrix4x4 matrix;
        public Bounds bounds;
    }
    public static void CheckWaterGlass100()
    {
        string output=Environment.GetEnvironmentVariable("PROTO_CHECK_OUT")??OutPath("reference/cp97_burner_water/water-native/native-check");
        Directory.CreateDirectory(output);
        var report=new StringBuilder();int count=0,failures=0;
        Action<bool,string> check=(ok,msg)=>{count++;if(!ok)failures++;report.AppendLine((ok?"PASS ":"FAIL ")+msg);};
        string managed=@"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed",ccl=@"B:\SteamLibrary\steamapps\common\Derail Valley\Mods\DVCustomCarLoader";
        ResolveEventHandler resolve=(s,e)=>{foreach(string dir in new[]{managed,ccl,Path.Combine(managed,"UnityModManager")}){string p=Path.Combine(dir,new AssemblyName(e.Name).Name+".dll");if(File.Exists(p))return Assembly.LoadFrom(p);}return null;};
        AssetBundle bundle=null;GameObject bench=null,preview=null;Material seed=null;
        var generatedMats=new HashSet<Material>();var textures=new List<Texture2D>();var benches=new List<WaterGlassBench100>();
        FieldInfo donorField=null,cacheField=null;object oldDonor=null,oldCache=null;
        AppDomain.CurrentDomain.AssemblyResolve+=resolve;
        try {
            foreach(string dll in new[]{"Assembly-CSharp.dll","DV.Simulation.dll"})Assembly.LoadFrom(Path.Combine(managed,dll));
            Assembly.LoadFrom(Path.Combine(ccl,"CCL.Importer.dll"));
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            string file=Environment.GetEnvironmentVariable("PROTO_REVIEW_BUNDLE");
            if(string.IsNullOrEmpty(file))throw new InvalidOperationException("PROTO_REVIEW_BUNDLE must identify the exact candidate");
            using(var f=File.OpenRead(file))using(var sha=SHA256.Create())report.AppendLine("BUNDLE "+file+" SHA256="+BitConverter.ToString(sha.ComputeHash(f)).Replace("-","").ToLowerInvariant());
            bundle=AssetBundle.LoadFromFile(file);if(!bundle)throw new InvalidOperationException("Cannot load exact candidate bundle");
            var pack=bundle.LoadAllAssets<CustomCarPack>().Single();pack.AfterImport();
            var variant=pack.Cars.SelectMany(x=>x.liveries).Single(x=>x.id=="PROTO5AT");variant.AfterImport();
            bench=new GameObject("Native water display unit bench");bench.SetActive(false);
            var normal=Object.Instantiate(variant.interiorPrefab,bench.transform);
            var explodedPrefab=(GameObject)NativeField(variant,"explodedInteriorPrefab");
            check(explodedPrefab,"exploded interior prefab exists");
            var exploded=Object.Instantiate(explodedPrefab,bench.transform);
            foreach(var cab in new[]{normal,exploded}) {
                var hud=cab.GetComponentInChildren(T("CCL.Types.Proxies.Controls.LocoIndicatorReaderProxy"),true);
                foreach(string suffix in new[]{"L","R"}) {
                    string name="water_column_"+suffix;var holder=cab.transform.Find("Indicator "+name);
                    check(holder,"local "+cab.name+" "+name+" holder exists");if(!holder)continue;
                    var proxy=holder.GetComponent(T("CCL.Types.Proxies.Indicators.IndicatorShaderValueProxy"));
                    var generator=holder.GetComponent(T("CCL.Types.Components.Materials.GenerateSightGlass"));
                    var portProxy=holder.GetComponent(T("CCL.Types.Proxies.Indicators.IndicatorPortReaderProxy"));
                    check(proxy&&generator&&portProxy,cab.name+" "+name+" has shader indicator, native material generation and port reader");
                    if(!proxy||!generator||!portProxy)continue;
                    var renderer=holder.Find(name).GetComponent<MeshRenderer>();
                    check((MeshRenderer)NativeField(proxy,"renderer")==renderer,cab.name+" "+name+" indicator resolves to its own glass renderer");
                    var assigned=(Renderer[])NativeField(generator,"RenderersToAssign");
                    check(assigned.Length==1&&assigned[0]==renderer,cab.name+" "+name+" generator assigns only the glass, preserving housing materials");
                    check(!holder.GetComponent(T("CCL.Types.Proxies.Indicators.IndicatorScalerProxy")),cab.name+" "+name+" has no obsolete scaled-fluid indicator");
                    check(Mathf.Abs(Get<float>(proxy,"minValue")-.62f)<1e-6f&&Mathf.Abs(Get<float>(proxy,"maxValue")-.96f)<1e-6f,cab.name+" "+name+" preserves working range .62..96");
                    check(Get<string>(portProxy,"portId")=="boiler.WATER_LEVEL_NORMALIZED"&&string.IsNullOrEmpty(Get<string>(portProxy,"fuseId"))&&string.IsNullOrEmpty(Get<string>(portProxy,"indicatorRangeScalerPortId")),cab.name+" "+name+" reads raw boiler level directly without an electrical fuse or double scaling");
                    if(suffix=="L")check(Object.ReferenceEquals(NativeField(hud,"locoWaterLevel"),proxy),cab.name+" F4/assistant water reference points to the left calibrated shader indicator");
                    var mesh=renderer.GetComponent<MeshFilter>().sharedMesh;
                    check(mesh&&mesh.vertexCount==16&&Vector3.Distance(mesh.bounds.min,Vector3.zero)<1e-5f&&Vector3.Distance(mesh.bounds.max,Vector3.one)<1e-5f&&mesh.HasVertexAttribute(UnityEngine.Rendering.VertexAttribute.TexCoord0),cab.name+" "+name+" retains CCL's unit-height 16-vertex UV shell");
                    if(mesh.isReadable) {
                        var v=mesh.vertices;var uv=mesh.uv;
                        check(uv.Length==v.Length&&v.Select((p,i)=>Mathf.Abs(p.y-uv[i].y)<1e-5f).All(x=>x),cab.name+" "+name+" UV v follows physical bottom-to-top height");
                    } else report.AppendLine("BOUNDARY "+cab.name+" "+name+" bundle mesh is not CPU-readable; UV orientation is independently decoded in water-native/demo-mesh.json and must be checked by serialized export inspection");
                    var bounds=renderer.bounds;
                    check(Mathf.Abs(bounds.size.x-.034f)<.0001f&&Mathf.Abs(bounds.size.y-.44f)<.0001f&&Mathf.Abs(bounds.size.z-.034f)<.0001f&&Mathf.Abs(bounds.min.y-2.52f)<.0001f,cab.name+" "+name+" shell is fixed 34x440x34 mm with calibrated bottom");
                    var native=holder.gameObject.AddComponent(T("IndicatorShaderValue"));
                    SetField(native,"renderer",renderer);SetField(native,"minValue",Get<float>(proxy,"minValue"));SetField(native,"maxValue",Get<float>(proxy,"maxValue"));
                    var reader=holder.gameObject.AddComponent(T("DV.Simulation.Ports.IndicatorPortReader"));
                    foreach(string field in new[]{"portId","valueMultiplier","valueOffset","useAbsoluteValue","useZeroAsDefaultValue"})SetField(reader,field,NativeField(portProxy,field));
                    var port=NativePort("boiler.WATER_LEVEL_NORMALIZED",0);
                    reader.GetType().GetMethod("Init").Invoke(reader,new[]{port,null,null});
                    benches.Add(new WaterGlassBench100{holder=holder,renderer=renderer,generator=generator,indicator=native,reader=reader,port=port,matrix=renderer.localToWorldMatrix,bounds=bounds});
                }
            }
            check(benches.Count==4,"both water glasses exist in normal and exploded interiors");
            foreach(float value in new[]{.60f,.62f,.705f,.79f,.875f,.96f,.98f})foreach(var item in benches) {
                NativeSet(item.port,value);var block=new MaterialPropertyBlock();item.renderer.GetPropertyBlock(block);
                float expected=Mathf.Clamp01((value-.62f)/.34f),actual=block.GetFloat("_IndicatorValue");
                check(Mathf.Abs(actual-expected)<.00001f,item.holder.parent.name+" "+item.holder.name+" native port to MPB level "+value+" gives "+actual+" expected "+expected);
                check(Vector3.Distance(item.renderer.bounds.center,item.bounds.center)<1e-6f&&Vector3.Distance(item.renderer.bounds.size,item.bounds.size)<1e-6f&&WaterMatrixEqual100(item.renderer.localToWorldMatrix,item.matrix),item.holder.name+" full shell transform and bounds stay fixed at level "+value);
            }
            NativeSet(benches[0].port,.62f);NativeSet(benches[1].port,.96f);
            var leftBlock=new MaterialPropertyBlock();var rightBlock=new MaterialPropertyBlock();benches[0].renderer.GetPropertyBlock(leftBlock);benches[1].renderer.GetPropertyBlock(rightBlock);
            check(leftBlock.GetFloat("_IndicatorValue")==0&&rightBlock.GetFloat("_IndicatorValue")==1,"per-renderer MPBs allow independent glass levels without mutating a shared material");
            // Exercise the real CCL generator/Assign with an isolated surrogate
            // donor. This proves conversion behavior, not the stock shader image.
            var shader=Shader.Find("5AT/Water Glass Preview");
            check(shader,"test-only representative shader is staged for the isolated material generator unit test");
            if(shader) {
                seed=new Material(shader){name="TEST ONLY surrogate S060 material"};
                string textureDir=OutPath("reference/cp97_burner_water/water-native/preview-only");
                foreach(var entry in new[]{("_MainTex","S060_background.png"),("_GlassDetail","S060_glass_detail.png")}) {
                    string textureFile=Path.Combine(textureDir,entry.Item2);
                    if(File.Exists(textureFile)){var texture=new Texture2D(2,2,TextureFormat.RGBA32,false);texture.LoadImage(File.ReadAllBytes(textureFile));texture.wrapMode=TextureWrapMode.Repeat;textures.Add(texture);seed.SetTexture(entry.Item1,texture);}else seed.SetTexture(entry.Item1,Texture2D.whiteTexture);
                }
                seed.SetFloat("_PipeThickness",.123f);seed.SetColor("_WaterTint",Color.magenta);seed.SetColor("_GlassTint",Color.cyan);seed.SetFloat("_IndicatorValue",.5f);
                donorField=T("CCL.Importer.QuickAccess+Materials").GetField("s_sightGlassS060",BF);oldDonor=donorField.GetValue(null);donorField.SetValue(null,seed);
                cacheField=benches[0].generator.GetType().BaseType.GetField("s_cache",BF);oldCache=cacheField.GetValue(null);cacheField.SetValue(null,Activator.CreateInstance(cacheField.FieldType));
                var generate=T("CCL.Importer.ProceduralMaterialGenerator").GetMethod("GenerateSightGlassMat",BF);
                foreach(var item in benches) {
                    var mat=(Material)generate.Invoke(null,new object[]{item.generator});generatedMats.Add(mat);item.generator.GetType().GetMethod("Assign").Invoke(item.generator,null);
                    check(mat&&mat!=seed&&item.renderer.sharedMaterial==mat,"actual CCL GenerateSightGlassMat/Assign clones donor and assigns the intended local renderer");
                    check(mat.shader==shader&&Mathf.Abs(mat.GetFloat("_PipeThickness")-Get<float>(item.generator,"PipeThickness"))<1e-6f&&Vector2.Distance(mat.GetTextureScale("_MainTex"),(Vector2)NativeField(item.generator,"BackgroundTextureTiling"))<1e-6f&&Vector2.Distance(mat.GetTextureScale("_GlassDetail"),(Vector2)NativeField(item.generator,"GlassTextureTiling"))<1e-6f,"actual CCL generator preserves donor shader and applies thickness/texture tiling");
                    check(Vector4.Distance(mat.GetVector("_WaterTint"),(Color)NativeField(item.generator,"LiquidTint"))<1e-5f&&Vector4.Distance(mat.GetVector("_GlassTint"),(Color)NativeField(item.generator,"GlassTint"))<1e-5f,"actual CCL generator applies authored water and glass tints");
                }
                check(seed.GetFloat("_PipeThickness")==.123f&&seed.GetColor("_WaterTint")==Color.magenta&&seed.GetColor("_GlassTint")==Color.cyan,"native material generation leaves its donor unchanged");
                report.AppendLine("MATERIAL UNIT BOUNDARY: actual installed GenerateSightGlassMat/Cache/Assign code with test-only QuickAccess donor/cache injection, restored in finally. Donor uses an authored representative preview shader, optionally installed stock textures read only for local review. This is not a native Globals/S060 registry bootstrap and does not prove exact DV/SightGlass rendering. Production uses CCL's normal S060 donor path; no test shader/textures are release dependencies.");
                preview=WaterPreview100(variant.prefab,normal,benches.Take(2).ToArray(),output,report);
            }
        }catch(Exception e){failures++;report.AppendLine("EXCEPTION "+e);}
        finally {
            foreach(var item in benches)try{item.reader.GetType().GetMethod("Deinit").Invoke(item.reader,null);}catch(Exception e){failures++;report.AppendLine("CLEANUP "+e.Message);}
            if(cacheField!=null)cacheField.SetValue(null,oldCache);if(donorField!=null)donorField.SetValue(null,oldDonor);
            if(preview)Object.DestroyImmediate(preview);if(bench)Object.DestroyImmediate(bench);foreach(var mat in generatedMats)if(mat)Object.DestroyImmediate(mat);if(seed)Object.DestroyImmediate(seed);foreach(var texture in textures)Object.DestroyImmediate(texture);
            if(bundle)bundle.Unload(true);AppDomain.CurrentDomain.AssemblyResolve-=resolve;
        }
        report.AppendLine("BOUNDARY: exact exported native proxy references and fixed geometry; explicit installed IndicatorShaderValue plus IndicatorPortReader; real MPB reads and isolated CCL material conversion. No game/save mutation, live shader/lighting/VR or full game bootstrap certification.");
        report.AppendLine("Checks: "+count+"; failures: "+failures);
        File.WriteAllText(Path.Combine(output,"water-glass100.txt"),report.ToString());EditorApplication.Exit(failures==0?0:1);
    }
    static bool WaterMatrixEqual100(Matrix4x4 a,Matrix4x4 b){for(int i=0;i<16;i++)if(Mathf.Abs(a[i]-b[i])>1e-6f)return false;return true;}
    static GameObject WaterPreview100(GameObject bodyPrefab,GameObject cab,WaterGlassBench100[] glasses,string output,StringBuilder report)
    {
        var root=new GameObject("Representative water glass review only");var source=Object.Instantiate(bodyPrefab);source.SetActive(false);
        var glassCopies=new Dictionary<MeshRenderer,MeshRenderer>();
        Action<MeshRenderer> copy=original=>{
            var filter=original.GetComponent<MeshFilter>();if(!filter||!filter.sharedMesh)return;
            var go=new GameObject(original.name);go.transform.SetParent(root.transform,false);go.transform.position=original.transform.position;go.transform.rotation=original.transform.rotation;go.transform.localScale=original.transform.lossyScale;
            go.AddComponent<MeshFilter>().sharedMesh=filter.sharedMesh;var mr=go.AddComponent<MeshRenderer>();mr.sharedMaterials=original.sharedMaterials;
            if(glasses.Any(x=>x.renderer==original))glassCopies[original]=mr;
        };
        foreach(var mr in source.GetComponentsInChildren<MeshRenderer>(true)) {
            var ancestors=mr.GetComponentsInParent<Transform>(true);
            if(!ancestors.Any(x=>x.name.Contains("Visual LOD"))&&ancestors.Any(x=>x.name.Contains("cab_fittings")||x.name.Contains("backhead")||x.name.StartsWith("Water glass enclosure")))copy(mr);
        }
        foreach(var mr in cab.GetComponentsInChildren<MeshRenderer>(true))if(!mr.GetComponentsInParent<Transform>(true).Any(x=>x.name.Contains("Visual LOD")))copy(mr);
        Object.DestroyImmediate(source);
        var cameraGo=new GameObject("Water review camera");cameraGo.transform.SetParent(root.transform,false);var camera=cameraGo.AddComponent<Camera>();camera.orthographic=true;camera.orthographicSize=.34f;camera.clearFlags=CameraClearFlags.SolidColor;camera.backgroundColor=new Color(.055f,.065f,.075f);camera.nearClipPlane=.03f;camera.farClipPlane=8f;
        var lightGo=new GameObject("Water review light");lightGo.transform.SetParent(root.transform,false);var light=lightGo.AddComponent<Light>();light.type=LightType.Directional;light.transform.rotation=Quaternion.Euler(30,170,0);
        var oldAmbientMode=RenderSettings.ambientMode;var oldAmbient=RenderSettings.ambientLight;
        try {
            foreach(bool dim in new[]{false,true})foreach(float raw in new[]{.62f,.79f,.96f})foreach(bool oblique in new[]{false,true}) {
                foreach(var item in glasses){NativeSet(item.port,raw);var block=new MaterialPropertyBlock();item.renderer.GetPropertyBlock(block);glassCopies[item.renderer].SetPropertyBlock(block);}
                RenderSettings.ambientMode=UnityEngine.Rendering.AmbientMode.Flat;RenderSettings.ambientLight=Color.white*(dim?.10f:.65f);light.intensity=dim?.18f:1.05f;
                camera.transform.position=oblique?new Vector3(.87f,2.82f,-3.50f):new Vector3(0,2.74f,-3.65f);camera.transform.LookAt(new Vector3(0,2.74f,-2.782f));
                var rt=new RenderTexture(1200,900,24,RenderTextureFormat.ARGB32);camera.targetTexture=rt;var old=RenderTexture.active;RenderTexture.active=rt;
                var texture=new Texture2D(1200,900,TextureFormat.RGB24,false);camera.Render();texture.ReadPixels(new Rect(0,0,1200,900),0,0);texture.Apply();
                string path=Path.Combine(output,"representative_"+(dim?"dim":"day")+"_"+(oblique?"oblique":"front")+"_"+Mathf.RoundToInt(Mathf.InverseLerp(.62f,.96f,raw)*100)+".png");File.WriteAllBytes(path,texture.EncodeToPNG());
                camera.targetTexture=null;RenderTexture.active=old;Object.DestroyImmediate(texture);Object.DestroyImmediate(rt);
            }
        }finally{RenderSettings.ambientMode=oldAmbientMode;RenderSettings.ambientLight=oldAmbient;}
        report.AppendLine("PREVIEW: twelve representative Editor geometry/level images, front/oblique and day/dim at empty/half/full. They use the authored test shader plus actual native MPB output; they are not images of the vanilla DV/SightGlass shader and must be labelled accordingly.");
        return root;
    }
}

