// Native exported bundle GPU/visual pilot gates. Editor only.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using CCL.Types.Components;
using CCL.Types.Proxies.Headlights;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    [Serializable] class AO100Receipt{public string candidate,candidate_sha256,baseline;public uint candidate_crc,baseline_crc;}
    [Serializable] class AO100ReviewResult
    {public string status,exception;public List<string> checks=new List<string>();public List<string> frames=new List<string>();public List<float> linear_green_samples=new List<float>();}
    class AO100View
    {public string name;public Vector3 camera,target;public float size,fov;public bool perspective;public AO100View(string n,Vector3 c,Vector3 t,float s,bool p=false,float f=65){name=n;camera=c;target=t;size=s;perspective=p;fov=f;}}
    static void AO100Require(bool value,string message,AO100ReviewResult report){if(!value)throw new Exception(message);report.checks.Add(message);}
    static RenderingPath AO100LastActualPath;
    static Texture2D AO100Capture(Camera camera,AO100View view,int w=1200,int h=900,bool hdr=false)
    {
        camera.transform.position=view.camera;camera.transform.LookAt(view.target);bool forcePerspective=Environment.GetEnvironmentVariable("PROTO_AO_PERSPECTIVE")=="1";camera.orthographic=!(view.perspective||forcePerspective);camera.orthographicSize=view.size;
        camera.fieldOfView=view.perspective?view.fov:2*Mathf.Atan(view.size/Vector3.Distance(view.camera,view.target))*Mathf.Rad2Deg;
        var rt=new RenderTexture(w,h,24,hdr?RenderTextureFormat.ARGBFloat:RenderTextureFormat.ARGB32,hdr?RenderTextureReadWrite.Linear:RenderTextureReadWrite.sRGB){antiAliasing=1};
        var tex=new Texture2D(w,h,hdr?TextureFormat.RGBAFloat:TextureFormat.RGB24,false,hdr);var old=camera.targetTexture;var active=RenderTexture.active;
        try{camera.targetTexture=rt;camera.Render();AO100LastActualPath=camera.actualRenderingPath;RenderTexture.active=rt;tex.ReadPixels(new Rect(0,0,w,h),0,0);tex.Apply();}
        finally{camera.targetTexture=old;RenderTexture.active=active;Object.DestroyImmediate(rt);}
        return tex;
    }
    static void AO100ReviewFrame(Camera camera,AO100View view,string dir,string filename,AO100ReviewResult report)
    {
        var image=AO100Capture(camera,view);
        try
        {
            File.WriteAllBytes(Path.Combine(dir,filename),image.EncodeToPNG());report.frames.Add(filename);
            report.checks.Add(filename+" actual rendering path="+AO100LastActualPath+" perspective="+!camera.orthographic);
            if(Environment.GetEnvironmentVariable("PROTO_AO_REVIEW128")=="1")
                AO100Require(!camera.orthographic&&AO100LastActualPath==camera.renderingPath,"Review128 requested/actual rendering path matches "+filename,report);
        }
        finally{Object.DestroyImmediate(image);}
    }
    static List<AO100View> AO100Review128Views(bool full)
    {
        var views=new List<AO100View>{
            new AO100View("body",new Vector3(-17,7,14),new Vector3(0,1.9f,full?-1.5f:.4f),8,true,42),
            new AO100View("front_sweep",new Vector3(-3.5f,2.75f,10),new Vector3(0,1.6f,6),2,true,42),
            new AO100View("front_side_contour",new Vector3(-4.8f,2.2f,7.3f),new Vector3(-.5f,1.5f,5.3f),2,true,40),
            new AO100View("boiler_casings",new Vector3(-5.5f,4.1f,4.5f),new Vector3(0,2.8f,2.7f),2,true,45),
            new AO100View("rod_frame",new Vector3(-5,1.15f,1.2f),new Vector3(-.8f,.9f,1.2f),1.55f,true,42),
            new AO100View("cab_exterior",new Vector3(-5.8f,3.3f,-4),new Vector3(0,2.2f,-3.7f),2.1f,true,42),
            new AO100View("cab_inside",new Vector3(.15f,2.65f,-4.75f),new Vector3(0,2.4f,-1.65f),1,true),
            new AO100View("cab_rear",new Vector3(.65f,2.65f,-3.1f),new Vector3(-.45f,2.35f,-4.8f),1,true),
            new AO100View("cab_wall",new Vector3(.5f,2.6f,-3.45f),new Vector3(-1.2f,2.5f,-3.45f),.8f,true)};
        if(full)views.AddRange(new[]{
            new AO100View("cubby",new Vector3(0,2.70f,-5.45f),new Vector3(0,2.45f,-6.44f),1,true,85),
            new AO100View("tender",new Vector3(-9,4.8f,-14),new Vector3(0,1.9f,-10.5f),5,true,45),
            new AO100View("tender_vestibule",new Vector3(-4,3.3f,-6),new Vector3(0,2,-5.5f),1,true,50),
            new AO100View("distant",new Vector3(-30,11,25),new Vector3(0,1.8f,-5.2f),12,true,45)});
        return views;
    }
    static void AO100Review128Optics(GameObject root,AssetBundle native,AO100ReviewResult report)
    {
        // Match Viewer127's configured native replacements. The tender source
        // preview lenses retain DM3 offsets and otherwise appear below track.
        // No renderer is hidden and no exported model/transform is changed.
        var materials=native.LoadAllAssets<Material>().ToDictionary(m=>m.name);
        var glass=native.LoadAllAssets<Mesh>().Single(m=>m.name=="dm3_headlights_glass_red_F");int replacements=0;
        foreach(var grabber in root.GetComponentsInChildren<MaterialGrabber>(true))
        {
            grabber.AfterImport();if(!(grabber.ScriptToAffect is HeadlightProxy))continue;
            foreach(var pair in grabber.Replacements)if(materials.ContainsKey(pair.ReplacementName))grabber.ScriptToAffect.GetType().GetField(pair.FieldName).SetValue(grabber.ScriptToAffect,materials[pair.ReplacementName]);
        }
        foreach(var grabber in root.GetComponentsInChildren<MaterialGrabberRenderer>(true))
        {
            grabber.AfterImport();foreach(var renderer in grabber.RenderersToAffect){var mats=renderer.sharedMaterials;foreach(var pair in grabber.Replacements)if(materials.ContainsKey(pair.ReplacementName))mats[pair.RendererIndex]=materials[pair.ReplacementName];renderer.sharedMaterials=mats;}
        }
        foreach(var grabber in root.GetComponentsInChildren<MeshGrabberFilter>(true))
            if(grabber.ReplacementName=="dm3_headlights_glass_red_F"){grabber.Filter.sharedMesh=glass;replacements++;}
        AO100Require(replacements>0,"Review128 applied Viewer127 native DM3 optical mesh replacements: "+replacements,report);
        var below=root.GetComponentsInChildren<MeshRenderer>(true).Where(r=>r.enabled&&r.gameObject.activeInHierarchy&&r.name.Contains("lamp_T_")&&r.bounds.center.y<0).ToArray();
        AO100Require(below.Length==0,"Review128 no below-track tender lamp preview stand-ins remain; no renderers hidden",report);
    }
    static GameObject AO100Spawn(CCL.Types.CustomCarPack pack,Shader nativeStandard,string state)
    {
        pack.AfterImport();var variant=pack.Cars.SelectMany(c=>c.liveries).Single(x=>x.id=="PROTO5AT");variant.AfterImport();
        var holder=new GameObject("AO100 "+state);holder.SetActive(false);
        foreach(var p in new[]{variant.prefab,variant.interiorPrefab,variant.externalInteractablesPrefab})if(p)Object.Instantiate(p,holder.transform,false);
        if(Environment.GetEnvironmentVariable("PROTO_AO_FULL")=="1")
        {
            var tender=pack.Cars.SelectMany(c=>c.liveries).Single(x=>x.id=="PROTO5AT_tender");tender.AfterImport();
            foreach(var p in new[]{tender.prefab,tender.interiorPrefab,tender.externalInteractablesPrefab})if(p){var instance=Object.Instantiate(p,holder.transform,false);instance.transform.localPosition+=new Vector3(0,0,-9.8f);}
        }
        string paintName=Environment.GetEnvironmentVariable("PROTO_AO_PAINT");
        if(!string.IsNullOrEmpty(paintName))
        {
            var paint=pack.PaintSubstitutions.Single(p=>p.Paint==paintName);
            foreach(var renderer in holder.GetComponentsInChildren<Renderer>(true))renderer.sharedMaterials=renderer.sharedMaterials.Select(m=>paint.Substitutions.Where(s=>s.Original==m).Select(s=>s.Substitute).FirstOrDefault()??m).ToArray();
        }
        foreach(var tr in holder.GetComponentsInChildren<Transform>(true))
        {
            tr.gameObject.layer=29;
            if(tr.name=="[interior LOD]"||tr.name.StartsWith("[car plate anchor",StringComparison.Ordinal))tr.gameObject.SetActive(false);
        }
        foreach(var ps in holder.GetComponentsInChildren<ParticleSystem>(true))ps.gameObject.SetActive(false);
        foreach(var light in holder.GetComponentsInChildren<Light>(true))light.enabled=false;
        foreach(var lod in holder.GetComponentsInChildren<LODGroup>(true))lod.ForceLOD(0);
        var materials=holder.GetComponentsInChildren<Renderer>(true).SelectMany(r=>r.sharedMaterials).Where(m=>m).Distinct();
        foreach(var material in materials)
        {
            // Execute CCL's documented opaque Standard substitution with the
            // actual installed DE2 body shader, not the Editor Shader.Find copy.
            if(material.shader.name=="Standard"&&material.GetFloat("_Mode")==0)material.shader=nativeStandard;
            if((state=="ao_off"||(state=="baseline"&&Environment.GetEnvironmentVariable("PROTO_AO_BASELINE_OFF")=="1"))&&material.HasProperty("_GeometryAOStrength"))material.SetFloat("_GeometryAOStrength",0);
            if(Environment.GetEnvironmentVariable("PROTO_AO_NO_NORMALS")=="1")
            {material.DisableKeyword("_NORMALMAP");if(material.HasProperty("_BumpScale"))material.SetFloat("_BumpScale",0);if(material.HasProperty("_DetailNormalMapScale"))material.SetFloat("_DetailNormalMapScale",0);}
        }
        if(Environment.GetEnvironmentVariable("PROTO_POLISH129_CLAY")=="1")
        {
            var clayShader=materials.Select(m=>m.shader).First(s=>s.name=="5AT/Standard Geometry AO");
            foreach(var material in materials)
            {
                if(material.renderQueue>=2500 || (material.HasProperty("_Mode")&&material.GetFloat("_Mode")!=0))continue;
                material.shader=clayShader;material.shaderKeywords=new string[0];
                foreach(string prop in new[]{"_MainTex","_MetallicGlossMap","_BumpMap","_OcclusionMap","_DetailAlbedoMap","_DetailNormalMap","_EmissionMap"})if(material.HasProperty(prop))material.SetTexture(prop,null);
                material.SetColor("_Color",new Color(.55f,.59f,.64f,1));material.SetColor("_EmissionColor",Color.black);material.SetFloat("_Metallic",0);material.SetFloat("_Glossiness",.32f);
            }
        }
        holder.SetActive(true);return holder;
    }
    static void AO100Calibration(Camera cam,Shader shader,AO100ReviewResult report)
    {
        var obj=GameObject.CreatePrimitive(PrimitiveType.Quad);obj.layer=29;var mesh=Object.Instantiate(obj.GetComponent<MeshFilter>().sharedMesh);mesh.SetUVs(2,Enumerable.Repeat(new Vector3(.5f,.5f,1),mesh.vertexCount).ToList());obj.GetComponent<MeshFilter>().sharedMesh=mesh;
        var mat=new Material(shader);obj.GetComponent<Renderer>().sharedMaterial=mat;mat.SetColor("_Color",Color.white);mat.SetFloat("_Metallic",0);mat.SetFloat("_Glossiness",0);mat.SetFloat("_GeometryAOStrength",1);mat.SetFloat("_OcclusionStrength",1);
        var view=new AO100View("calibration",new Vector3(0,0,-2),Vector3.zero,.5f);var tex=new Texture2D(2,2,TextureFormat.RGBA32,false,true);
        float original=0;
        foreach(float green in new[]{1f,.5f,0f})
        {
            tex.SetPixels(Enumerable.Repeat(new Color(.1f,green,.9f,1),4).ToArray());tex.Apply();mat.SetTexture("_GeometryAOMap",tex);var image=AO100Capture(cam,view,64,64,true);float v=image.GetPixel(32,32).r;Object.DestroyImmediate(image);if(green==1)original=v;report.linear_green_samples.Add(v);
        }
        float ratio=report.linear_green_samples[1]/original;
        AO100Require(original>.02f&&Mathf.Abs(ratio-.5f)<.025f,"GPU linear green 0.5 produces half indirect light; R/B deliberately differ",report);
        AO100Require(report.linear_green_samples[2]<original*.025f,"Black AO removes indirect light; exposed white remains neutral",report);
        foreach(int layer in new[]{0,1,2,3})
        {
            mesh.SetUVs(2,Enumerable.Repeat(new Vector3(.5f,.5f,layer),mesh.vertexCount).ToList());
            var values=new List<float>();
            foreach(float value in new[]{1f,.5f,0f})
            {
                Color c=new Color(.15f,.85f,.3f,1);if(layer==1)c.g=value;else if(layer==2)c.r=value;else if(layer==3)c.b=value;
                tex.SetPixels(Enumerable.Repeat(c,4).ToArray());tex.Apply();var sample=AO100Capture(cam,view,64,64,true);values.Add(sample.GetPixel(32,32).r);Object.DestroyImmediate(sample);
            }
            AO100Require(layer==0?Mathf.Abs(values[0]-values[2])<.0001f:Mathf.Abs(values[1]/values[0]-.5f)<.025f&&values[2]<values[0]*.025f,"GPU private layer "+layer+" selects independent scalar channel with linear mid-grey and neutral layer0",report);
        }
        mesh.SetUVs(2,Enumerable.Repeat(Vector3.zero,mesh.vertexCount).ToList());mesh.uv=Enumerable.Repeat(new Vector2(.125f,.5f),mesh.vertexCount).ToArray();
        var stripe=new Texture2D(4,1,TextureFormat.RGBA32,false,true){filterMode=FilterMode.Point,wrapMode=TextureWrapMode.Clamp};stripe.SetPixels(new[]{new Color(.2f,1,.9f),new Color(.2f,.75f,.9f),new Color(.2f,.5f,.9f),new Color(.2f,.25f,.9f)});stripe.Apply();mat.SetTexture("_OcclusionMap",stripe);var transformed=new List<float>();
        foreach(float offset in new[]{0f,.5f}){mat.SetTextureOffset("_MainTex",new Vector2(offset,0));mat.SetFloat("_UVSec",offset==0?0:1);var sample=AO100Capture(cam,view,64,64,true);transformed.Add(sample.GetPixel(32,32).r);Object.DestroyImmediate(sample);}
        AO100Require(Mathf.Abs(transformed[1]/transformed[0]-.5f)<.025f,"Public AO still uses green on transformed primary UV; UVSec detail selection does not redirect AO",report);Object.DestroyImmediate(stripe);
        Object.DestroyImmediate(obj);Object.DestroyImmediate(mesh);Object.DestroyImmediate(mat);Object.DestroyImmediate(tex);
    }
    public static void ReviewAO100Pilot()
    {
        string dir=Environment.GetEnvironmentVariable("PROTO_AO_REVIEW_DIR")??OutPath("build_out/ao100_pilot/review");Directory.CreateDirectory(dir);var report=new AO100ReviewResult{status="running"};int code=0;AssetBundle native=null;GameObject cameraGO=null,keyGO=null,fillGO=null;Cubemap sky=null;bool review128=Environment.GetEnvironmentVariable("PROTO_AO_REVIEW128")=="1";
        try
        {
            AO100Require(PlayerSettings.colorSpace==ColorSpace.Linear,"Project remains Linear",report);EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            // The DM3 inspection fixture already contains the complete AO100
            // shader support. Load it once: both bundles share serialized files.
            native=AssetBundle.LoadFromFile(OutPath(review128?"reference/cp106_artwork/native_lenses/native_DM3_inspection_only":AO100Dir+"/support/ao100_native_review_only"));AO100Require(native,review128?"Review128 combined native shader and DM3 optical inspection assets load":"Original native review shaders load",report);
            var stock=native.LoadAllAssets<Shader>().Single(s=>s.name=="Standard");var custom=native.LoadAllAssets<Shader>().Single(s=>s.name=="5AT/Standard Geometry AO");
            var receipt=JsonUtility.FromJson<AO100Receipt>(File.ReadAllText(Environment.GetEnvironmentVariable("PROTO_AO_RECEIPT")??OutPath("build_out/ao100_pilot/pilot-receipt.json")));
            var crcBundle=AssetBundle.LoadFromFile(receipt.candidate,receipt.candidate_crc);AO100Require(crcBundle,"Actual staged CCL bundle loads with native CRC",report);crcBundle.Unload(true);
            var wrong=AssetBundle.LoadFromFile(receipt.candidate,receipt.candidate_crc^1u);if(wrong){wrong.Unload(true);throw new Exception("Wrong CRC unexpectedly accepted");}report.checks.Add("Native wrong CRC negative control rejected");
            RenderSettings.ambientMode=AmbientMode.Flat;RenderSettings.ambientLight=new Color(.55f,.55f,.55f);RenderSettings.reflectionIntensity=0;
            cameraGO=new GameObject("AO100 camera");var cam=cameraGO.AddComponent<Camera>();cam.cullingMask=1<<29;cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(.32f,.36f,.40f);cam.nearClipPlane=.025f;cam.farClipPlane=100;cam.allowHDR=true;cam.fieldOfView=65;cam.renderingPath=RenderingPath.Forward;
            AO100Calibration(cam,custom,report);
            keyGO=new GameObject("AO100 key");var key=keyGO.AddComponent<Light>();key.type=LightType.Directional;key.cullingMask=1<<29;key.transform.rotation=Quaternion.Euler(35,-50,0);key.intensity=1.05f;key.shadows=Environment.GetEnvironmentVariable("PROTO_AO_NO_SHADOWS")=="1"?LightShadows.None:LightShadows.Soft;
            if(Environment.GetEnvironmentVariable("PROTO_AO_STUDIO")=="1")
            {
                fillGO=new GameObject("AO100 sky fill");var fill=fillGO.AddComponent<Light>();fill.type=LightType.Directional;fill.cullingMask=1<<29;fill.intensity=.32f;fill.transform.rotation=Quaternion.Euler(25,155,0);
                sky=new Cubemap(64,TextureFormat.RGBA32,true);
                foreach(CubemapFace face in new[]{CubemapFace.PositiveX,CubemapFace.NegativeX,CubemapFace.PositiveY,CubemapFace.NegativeY,CubemapFace.PositiveZ,CubemapFace.NegativeZ})
                {var pixels=new Color[4096];for(int y=0;y<64;y++)for(int x=0;x<64;x++){float up=face==CubemapFace.PositiveY?1:face==CubemapFace.NegativeY?0:(y+.5f)/64;pixels[y*64+x]=Color.Lerp(new Color(.16f,.17f,.18f),new Color(.63f,.68f,.74f),up);}sky.SetPixels(pixels,face);}
                sky.Apply(true,false);RenderSettings.defaultReflectionMode=DefaultReflectionMode.Custom;RenderSettings.customReflection=sky;RenderSettings.reflectionIntensity=1;report.checks.Add("Matched controlled studio cubemap provides positive indirect specular environment");
            }
            var views=new List<AO100View>{new AO100View("body",new Vector3(-13,6,10),new Vector3(0,1.8f,.6f),6.8f),new AO100View("cab_exterior",new Vector3(-7,3,-4),new Vector3(0,2.1f,-3.4f),2.1f),new AO100View("cab_inside",new Vector3(.15f,2.65f,-4.75f),new Vector3(0,2.4f,-1.65f),1,true),new AO100View("rod_frame",new Vector3(-5,1.15f,1.2f),new Vector3(-.8f,.9f,1.2f),1.55f)};
            bool full=Environment.GetEnvironmentVariable("PROTO_AO_FULL")=="1";
            if(full)views.AddRange(new[]{new AO100View("cab_rear",new Vector3(.65f,2.65f,-3.1f),new Vector3(-.45f,2.35f,-4.8f),1,true),new AO100View("cab_wall",new Vector3(.5f,2.6f,-3.45f),new Vector3(-1.2f,2.5f,-3.45f),.8f,true),new AO100View("tender",new Vector3(-8,5,-15),new Vector3(0,2,-9.8f),5),new AO100View("tender_vestibule",new Vector3(-1,3,-5.5f),new Vector3(0,2,-5.8f),1,true),new AO100View("distant",new Vector3(-30,10,15),new Vector3(0,2,-4),12)});
            if(review128){views=AO100Review128Views(full);AO100Require(views.All(v=>v.perspective),"Review128 all review cameras are perspective",report);}
            if(Environment.GetEnvironmentVariable("PROTO_POLISH129")=="1")views.AddRange(new[]{
                new AO100View("polish_drain_right",new Vector3(.65f,2.3f,-3.65f),new Vector3(.40f,2.3f,-2.78f),1,true,45),new AO100View("polish_drain_left",new Vector3(-.7f,2.3f,-3.65f),new Vector3(-.42f,2.3f,-2.78f),1,true,45),new AO100View("polish_gauges",new Vector3(-.1f,2.95f,-3.7f),new Vector3(-.1f,2.95f,-2.77f),.5f,true,55),
                new AO100View("polish_cabinet",new Vector3(-.12f,2.85f,-3.95f),new Vector3(-.86f,2.81f,-4.86f),.5f,true,45),
                new AO100View("polish_seat",new Vector3(-.1f,2.5f,-4.1f),new Vector3(.99f,2.12f,-3.4f),.5f,true,48),
                new AO100View("polish_tender_spring",new Vector3(-2.8f,1.1f,-6.9f),new Vector3(-.95f,.8f,-7.1f),.5f,true,42),
                new AO100View("polish_spring_detail",new Vector3(-2f,.95f,-5.9f),new Vector3(-.95f,.75f,-6.18f),1,true,40),new AO100View("polish_louver",new Vector3(-3.2f,1.25f,-9.4f),new Vector3(-1.3f,.67f,-9.4f),.5f,true,40),
                new AO100View("polish_swoosh",new Vector3(-4.2f,2.4f,6.2f),new Vector3(-1.3f,1.6f,5.1f),.5f,true,42)});
            if(Environment.GetEnvironmentVariable("PROTO_ZFIGHT130")=="1")
            {
                views.Add(new AO100View("rear_lights",new Vector3(0,1.7f,-16.2f),new Vector3(0,1.5f,-14.6f),1,true,60));
                views.Add(new AO100View("rear_head_close",new Vector3(-.72f,1.8f,-15.35f),new Vector3(-.52f,1.65f,-14.6f),1,true,35));
                views.Add(new AO100View("rear_markers_close",new Vector3(.8f,1.5f,-15.25f),new Vector3(.73f,1.33f,-14.6f),1,true,35));
                for(int i=-1;i<=1;i++)
                {
                    views.Add(new AO100View("water_contact_"+(i+1),new Vector3(i*.14f,2.55f,-3.65f),new Vector3(0,2.51f,-2.73f),1,true,58));
                    views.Add(new AO100View("floor_rear_"+(i+1),new Vector3(i*.18f,2.65f,-3.12f),new Vector3(0,1.4f,-4.35f),1,true,64));
                    views.Add(new AO100View("floor_front_"+(i+1),new Vector3(.5f+i*.12f,2.55f,-4.2f),new Vector3(.85f,1.4f,-3.1f),1,true,64));
                }
            }
            if(Environment.GetEnvironmentVariable("PROTO_TENDER132")=="1")views.AddRange(new[]{
                new AO100View("tender132_side",new Vector3(-3.3f,1.13f,-7.1035f),new Vector3(-.55f,1.04f,-7.1035f),1,true,45),
                new AO100View("tender132_quarter",new Vector3(-3.7f,1.8f,-4.6f),new Vector3(0,1.02f,-7.15f),1,true,48),
                new AO100View("tender132_bearing",new Vector3(-1.65f,.92f,-6.2f),new Vector3(-.10f,1.04f,-7.1035f),1,true,50),
                new AO100View("tender132_rear",new Vector3(3.2f,1.5f,-14.3f),new Vector3(.35f,1.04f,-12.4965f),1,true,50)});
            if(Environment.GetEnvironmentVariable("PROTO_TENDER132_INSPECT")=="1")
            {
                var inspection=cameraGO.AddComponent<Light>();inspection.type=LightType.Spot;inspection.range=12;inspection.spotAngle=100;inspection.intensity=1.8f;inspection.cullingMask=1<<29;inspection.shadows=LightShadows.Soft;
                report.checks.Add("Tender132 matched camera-mounted inspection fill; materials and exposure unchanged");
            }
            string cameraSubset=review128?Environment.GetEnvironmentVariable("PROTO_AO_REVIEW_VIEWS"):null;
            HashSet<string> requestedViews=string.IsNullOrEmpty(cameraSubset)?null:new HashSet<string>(cameraSubset.Split(',').Select(s=>s.Trim()).Where(s=>s.Length>0));
            if(requestedViews!=null)AO100Require(requestedViews.Count>0&&requestedViews.All(n=>views.Any(v=>v.name==n)),"Review128 bounded camera framing probe: "+cameraSubset+"; pose/opening suites skipped",report);
            foreach(var rendering in new[]{RenderingPath.Forward,RenderingPath.DeferredShading})
            foreach(string state in new[]{"baseline","ao_off","ao_on"})
            {
                cam.renderingPath=rendering;string file=state=="baseline"?receipt.baseline:receipt.candidate;var bundle=AssetBundle.LoadFromFile(file);AO100Require(bundle,"Reload actual "+state+" exported CCL bundle",report);GameObject root=null;
                try
                {
                    root=AO100Spawn(bundle.LoadAllAssets<CCL.Types.CustomCarPack>().Single(),stock,state);
                    string expectedStrength=Environment.GetEnvironmentVariable("PROTO_AO_EXPECT_STRENGTH");
                    if(state=="ao_on"&&!string.IsNullOrEmpty(expectedStrength))
                    {
                        float expected=float.Parse(expectedStrength,System.Globalization.CultureInfo.InvariantCulture);
                        var aoMaterials=root.GetComponentsInChildren<Renderer>(true).SelectMany(r=>r.sharedMaterials).Where(m=>m&&m.HasProperty("_GeometryAOStrength")&&m.GetTexture("_GeometryAOMap")).Distinct().ToArray();
                        AO100Require(aoMaterials.Length>0&&aoMaterials.All(m=>Mathf.Abs(m.GetFloat("_GeometryAOStrength")-expected)<.00001f),"Actual exported AO materials retain requested strength "+expectedStrength+" after native import ("+aoMaterials.Length+" materials)",report);
                    }
                    if(review128)AO100Review128Optics(root,native,report);
                    if(Environment.GetEnvironmentVariable("PROTO_TENDER132")=="1")
                    {
                        string lodText=Environment.GetEnvironmentVariable("PROTO_TENDER132_LOD");
                        if(!string.IsNullOrEmpty(lodText))foreach(var group in root.GetComponentsInChildren<LODGroup>(true))group.ForceLOD(int.Parse(lodText));
                        string yawText=Environment.GetEnvironmentVariable("PROTO_TENDER132_YAW");
                        if(!string.IsNullOrEmpty(yawText))
                        {
                            float yaw=float.Parse(yawText,System.Globalization.CultureInfo.InvariantCulture);
                            var bogies=root.GetComponentsInChildren<Transform>(true).Where(t=>(t.name=="BogieF"||t.name=="BogieR")&&t.GetComponentsInParent<Transform>(true).Any(p=>p.name.Contains("PROTO5AT_tender"))).ToArray();
                            AO100Require(bogies.Length==2,"Tender132 exact native front and rear bogie roots available",report);
                            foreach(var bogie in bogies)bogie.localRotation*=Quaternion.AngleAxis(yaw,Vector3.up);
                            report.checks.Add("Tender132 static native-parent yaw pose "+yaw+" degrees; not a live dynamics test");
                        }
                    }
                    if(Environment.GetEnvironmentVariable("PROTO_REAR130")=="1"&&state!="baseline")
                    {
                        var all=root.GetComponentsInChildren<MeshRenderer>(true);
                        var rear=all.Where(r=>r.name.StartsWith("5AT dark silver reflector lamp_T_")).ToArray();
                        var front=all.First(r=>r.name.StartsWith("5AT dark silver reflector lamp_F_"));
                        AO100Require(rear.Length==6,"All six rear lamps have permanent dark backing",report);
                        foreach(var backing in rear)
                        {
                            var lens=all.Single(r=>r.name==backing.name.Replace("5AT dark silver reflector ",""));
                            AO100Require(backing.sharedMaterial==front.sharedMaterial&&backing.sharedMaterial.name=="Polish_steel_dark","Rear backing uses exact existing front material: "+backing.name,report);
                            AO100Require(backing.enabled&&backing.gameObject.activeInHierarchy,"Rear backing stays visible after native optics import: "+backing.name,report);
                            AO100Require(backing.GetComponent<MeshFilter>().sharedMesh==lens.GetComponent<MeshFilter>().sharedMesh,"Supported native mesh replacement resolved for backing: "+backing.name,report);
                            AO100Require(Vector3.Distance(backing.bounds.center-lens.bounds.center,new Vector3(0,0,.002f))<.00001f,"Backing is2mm behind corresponding rear lens: "+backing.name,report);
                        }
                    }
                    if(Environment.GetEnvironmentVariable("PROTO_POLISH129")=="1")Polish129RecordCosts(root,dir,state);
                    foreach(var view in views.Where(v=>requestedViews==null||requestedViews.Contains(v.name)))
                    {
                        string fn=rendering+"_"+view.name+"_"+state+".png";AO100ReviewFrame(cam,view,dir,fn,report);
                    }
                    if(full&&rendering==RenderingPath.DeferredShading&&requestedViews==null)
                    {
                        foreach(int lod in new[]{0,1,2})foreach(string pose in new[]{"forward","reverse"})
                        {
                            foreach(var group in root.GetComponentsInChildren<LODGroup>(true))group.ForceLOD(lod);
                            var beforePose=root.GetComponentsInChildren<Transform>(true).ToDictionary(t=>t,t=>t.localToWorldMatrix);int wheelClips=0;
                            foreach(var animator in root.GetComponentsInChildren<Animator>(true))
                            {
                                var clips=animator.runtimeAnimatorController.animationClips;var wheel=clips.FirstOrDefault(c=>c.name=="wheel_"+(pose=="forward"?"fwd100":"rev100"));var reverse=clips.FirstOrDefault(c=>c.name=="reverser");
                                if(wheel){wheel.SampleAnimation(animator.gameObject,wheel.length*(pose=="forward"?.19f:.41f));wheelClips++;}if(reverse)reverse.SampleAnimation(animator.gameObject,reverse.length*(pose=="forward"?1:0));
                            }
                            AO100Require(wheelClips>0&&beforePose.Any(pair=>pair.Key.localToWorldMatrix!=pair.Value),"Exported native animation clips change "+pose+" pose LOD"+lod,report);
                            foreach(string targetView in new[]{"rod_frame","tender_vestibule","cab_rear"})
                            {string fn="DeferredShading_pose_"+targetView+"_"+pose+"_LOD"+lod+"_"+state+".png";AO100ReviewFrame(cam,views.Single(v=>v.name==targetView),dir,fn,report);}
                            if(Environment.GetEnvironmentVariable("PROTO_POLISH129")=="1"&&pose=="forward")
                                foreach(string targetView in new[]{"body","polish_spring_detail","polish_louver","polish_gauges","polish_swoosh"})
                                {string fn="DeferredShading_detail_"+targetView+"_LOD"+lod+"_"+state+".png";AO100ReviewFrame(cam,views.Single(v=>v.name==targetView),dir,fn,report);}
                        }
                        foreach(var group in root.GetComponentsInChildren<LODGroup>(true))group.ForceLOD(0);
                        var realInterior=root.GetComponentsInChildren<Transform>(true).Single(t=>t.name=="PROTO5AT_interior(Clone)");var proxies=root.GetComponentsInChildren<Transform>(true).Where(t=>t.name=="[interior LOD]").ToArray();realInterior.gameObject.SetActive(false);foreach(var proxy in proxies)proxy.gameObject.SetActive(true);
                        foreach(var view in views.Where(v=>v.name=="cab_inside"||v.name=="cab_wall"||v.name=="cab_rear"))
                        {string fn="DeferredShading_proxy_"+view.name+"_"+state+".png";AO100ReviewFrame(cam,view,dir,fn,report);}
                        foreach(var proxy in proxies)proxy.gameObject.SetActive(false);realInterior.gameObject.SetActive(true);
                        int openingCount=0;
                        foreach(var component in root.GetComponentsInChildren<Component>(true).Where(c=>c&&c.GetComponentsInParent<Transform>(true).Any(t=>t.name.StartsWith("Openable "))))
                        {
                            if(component.GetType().FullName=="CCL.Types.Proxies.Controls.LeverProxy")
                            {float angle=Get<bool>(component,"invertDirection")?Get<float>(component,"jointLimitMin"):Get<float>(component,"jointLimitMax");component.transform.localRotation*=Quaternion.AngleAxis(angle,Get<Vector3>(component,"jointAxis"));openingCount++;}
                            if(component.GetType().FullName=="CCL.Types.Proxies.Controls.PullerProxy")
                            {component.transform.localPosition+=Vector3.down*(2*Get<float>(component,"linearLimit"));openingCount++;}
                        }
                        AO100Require(openingCount>0,"Opening views use exported native hinge/slider limits ("+openingCount+" controls)",report);
                        foreach(var view in views.Where(v=>v.name=="cab_wall"||v.name=="cab_rear"||v.name=="cab_exterior"))
                        {string fn="DeferredShading_open_"+view.name+"_"+state+".png";AO100ReviewFrame(cam,view,dir,fn,report);}
                    }
                }
                finally{if(root)Object.DestroyImmediate(root);bundle.Unload(true);}
            }
            report.status=requestedViews==null?"captured_pilot_requires_pixel_diffs_weather_repaint_emission_and_visual_review":"captured_camera_framing_probe_only_requires_visual_review";
        }
        catch(Exception e){code=1;report.status="failed";report.exception=e.ToString();Debug.LogException(e);}
        finally{if(cameraGO)Object.DestroyImmediate(cameraGO);if(keyGO)Object.DestroyImmediate(keyGO);if(fillGO)Object.DestroyImmediate(fillGO);if(sky){RenderSettings.customReflection=null;Object.DestroyImmediate(sky);}if(native)native.Unload(true);File.WriteAllText(Path.Combine(dir,"native-pilot.json"),JsonUtility.ToJson(report,true));EditorApplication.Exit(code);}
    }
}




