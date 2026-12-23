// Optional native exported Dry/Matte shader calibration. Editor evidence only.
// Called by the contract runner under REVIEW128; never modifies the bundle.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    static float AO128RGBDelta(Color a,Color b)
    {return Mathf.Max(Mathf.Abs(a.r-b.r),Mathf.Max(Mathf.Abs(a.g-b.g),Mathf.Abs(a.b-b.b)));}

    static Texture2D AO128ConstantLinear(Color value,string name)
    {
        var texture=new Texture2D(2,2,TextureFormat.RGBA32,false,true)
            {name=name,filterMode=FilterMode.Point,wrapMode=TextureWrapMode.Clamp};
        texture.SetPixels(Enumerable.Repeat(value,4).ToArray());texture.Apply(false,false);return texture;
    }

    static Color AO128ShaderSample(Camera camera,AO100View view,RenderingPath path,
        string label,List<string> readings,AO100ReviewResult report)
    {
        var image=AO100Capture(camera,view,96,96,true);
        try
        {
            AO100Require(AO100LastActualPath==path,"Variant calibration actual rendering path "+label+" = "+path,report);
            Color value=Color.clear;
            for(int y=46;y<50;y++)for(int x=46;x<50;x++)value+=image.GetPixel(x,y);
            value/=16;
            AO100Require(!float.IsNaN(value.r)&&!float.IsNaN(value.g)&&!float.IsNaN(value.b)&&
                !float.IsInfinity(value.r)&&!float.IsInfinity(value.g)&&!float.IsInfinity(value.b),
                "Variant calibration finite linear RGB "+label,report);
            readings.Add(label+" RGB "+value.r.ToString("R",CultureInfo.InvariantCulture)+" "+
                value.g.ToString("R",CultureInfo.InvariantCulture)+" "+value.b.ToString("R",CultureInfo.InvariantCulture));
            return value;
        }
        finally{Object.DestroyImmediate(image);}
    }

    static void AO128ShaderVariants(Camera camera,GameObject root,AO100ReviewResult report,string dir)
    {
        // Use actual exported materials/shaders, not Shader.Find or a newly
        // compiled stand-in. Public Standard AO properties are not assumed.
        var sources=root.GetComponentsInChildren<Renderer>(true).SelectMany(r=>r.sharedMaterials)
            .Where(m=>m&&m.shader).Distinct().ToArray();
        var renderers=root.GetComponentsInChildren<Renderer>(true);
        var rendererEnabled=renderers.Select(r=>r.enabled).ToArray();
        var lights=Object.FindObjectsOfType<Light>();var lightEnabled=lights.Select(l=>l.enabled).ToArray();
        AmbientMode ambientMode=RenderSettings.ambientMode;Color ambient=RenderSettings.ambientLight;
        float ambientIntensity=RenderSettings.ambientIntensity,reflectionIntensity=RenderSettings.reflectionIntensity;
        bool fog=RenderSettings.fog;int cameraMask=camera.cullingMask;
        RenderingPath cameraPath=camera.renderingPath;bool cameraHDR=camera.allowHDR,cameraMSAA=camera.allowMSAA;
        CameraClearFlags clear=camera.clearFlags;Color background=camera.backgroundColor;
        float near=camera.nearClipPlane,far=camera.farClipPlane,fov=camera.fieldOfView,size=camera.orthographicSize;
        bool orthographic=camera.orthographic;Vector3 position=camera.transform.position;Quaternion rotation=camera.transform.rotation;
        GameObject probe=null,keyGO=null;Mesh mesh=null;Material material=null;
        Texture2D ao=null,metal=null;var readings=new List<string>();
        try
        {
            Directory.CreateDirectory(dir);
            AO100Require(QualitySettings.activeColorSpace==ColorSpace.Linear,
                "Variant calibration uses the actual project's Linear colour space",report);
            foreach(var renderer in renderers)renderer.enabled=false;
            foreach(var light in lights)light.enabled=false;
            RenderSettings.ambientMode=AmbientMode.Flat;RenderSettings.reflectionIntensity=0;RenderSettings.fog=false;
            camera.cullingMask=1<<29;camera.clearFlags=CameraClearFlags.SolidColor;camera.backgroundColor=Color.black;
            camera.nearClipPlane=.005f;camera.farClipPlane=20;camera.allowHDR=true;camera.allowMSAA=false;
            probe=GameObject.CreatePrimitive(PrimitiveType.Quad);probe.name="Actual exported Dry Matte AO calibration";probe.layer=29;
            mesh=Object.Instantiate(probe.GetComponent<MeshFilter>().sharedMesh);
            probe.GetComponent<MeshFilter>().sharedMesh=mesh;
            var receiver=probe.GetComponent<Renderer>();receiver.shadowCastingMode=ShadowCastingMode.Off;
            receiver.receiveShadows=false;receiver.reflectionProbeUsage=ReflectionProbeUsage.Off;receiver.lightProbeUsage=LightProbeUsage.Off;
            ao=AO128ConstantLinear(new Color(.1f,1,.9f,1),"Linear known R0.1 Gvariable B0.9");
            metal=AO128ConstantLinear(new Color(0,0,0,.08f),"Constant nonmetal low smoothness");
            keyGO=new GameObject("AO128 direct-only key");var key=keyGO.AddComponent<Light>();
            key.type=LightType.Directional;key.color=Color.white;key.intensity=1;key.shadows=LightShadows.None;
            key.cullingMask=1<<29;key.transform.rotation=Quaternion.identity;key.enabled=false;
            var view=new AO100View("shader_variant_probe",new Vector3(0,0,-2),Vector3.zero,.7f,true,45);
            foreach(string shaderName in new[]{"5AT/Dry Interior Geometry AO","5AT/Matte Underframe Geometry AO"})
            {
                var source=sources.FirstOrDefault(m=>m.shader.name==shaderName);
                AO100Require(source!=null,"Actual exported material found for "+shaderName,report);
                material=new Material(source);receiver.sharedMaterial=material;
                AO100Require(material.shader==source.shader&&material.shader.isSupported,
                    "Calibration retains supported exported shader object "+shaderName,report);
                AO100Require(material.HasProperty("_GeometryAOMap")&&material.HasProperty("_GeometryAOStrength"),
                    "Variant exposes its private geometry AO contract "+shaderName,report);
                material.SetTexture("_GeometryAOMap",ao);material.SetFloat("_GeometryAOStrength",1);
                if(material.HasProperty("_Color"))material.SetColor("_Color",Color.white);
                if(material.HasProperty("_MainTex"))material.SetTexture("_MainTex",Texture2D.whiteTexture);
                if(material.HasProperty("_MetallicGlossMap"))material.SetTexture("_MetallicGlossMap",metal);
                foreach(string prop in new[]{"_BumpScale","_CabDetailStrength","_Metallic","_RustAmount"})
                    if(material.HasProperty(prop))material.SetFloat(prop,0);
                foreach(string prop in new[]{"_Glossiness","_SmoothnessLimit"})
                    if(material.HasProperty(prop))material.SetFloat(prop,.08f);
                if(material.HasProperty("_CabDetailMask"))material.SetTexture("_CabDetailMask",Texture2D.blackTexture);
                readings.Add("SOURCE "+source.name+" SHADER "+source.shader.name+" public AO properties untouched");
                foreach(RenderingPath path in new[]{RenderingPath.Forward,RenderingPath.DeferredShading})
                {
                    camera.renderingPath=path;key.enabled=false;
                    RenderSettings.ambientLight=new Color(.55f,.55f,.55f);RenderSettings.ambientIntensity=1;
                    mesh.SetUVs(2,Enumerable.Repeat(new Vector3(.5f,.5f,1),mesh.vertexCount).ToList());
                    material.SetFloat("_GeometryAOStrength",1);var indirect=new List<Color>();
                    string prefix=shaderName+"/"+path;
                    foreach(float green in new[]{1f,.5f,0f})
                    {
                        ao.SetPixels(Enumerable.Repeat(new Color(.1f,green,.9f,1),4).ToArray());ao.Apply(false,false);
                        indirect.Add(AO128ShaderSample(camera,view,path,prefix+"/ambient/G="+green,readings,report));
                    }
                    Color white=indirect[0],half=indirect[1],black=indirect[2];
                    AO100Require(Mathf.Min(white.r,Mathf.Min(white.g,white.b))>.02f,
                        prefix+" exposed-white indirect positive control",report);
                    AO100Require(Mathf.Abs(half.r/white.r-.5f)<.035f&&Mathf.Abs(half.g/white.g-.5f)<.035f&&Mathf.Abs(half.b/white.b-.5f)<.035f,
                        prefix+" private layer1 samples linear green half, not R/B or sRGB-decoded half",report);
                    AO100Require(black.maxColorComponent<white.maxColorComponent*.025f,
                        prefix+" green-zero indirect occlusion control",report);
                    mesh.SetUVs(2,Enumerable.Repeat(new Vector3(.5f,.5f,0),mesh.vertexCount).ToList());
                    foreach(float green in new[]{1f,.5f,0f})
                    {
                        ao.SetPixels(Enumerable.Repeat(new Color(.1f,green,.9f,1),4).ToArray());ao.Apply(false,false);
                        Color neutral=AO128ShaderSample(camera,view,path,prefix+"/selector0/G="+green,readings,report);
                        AO100Require(AO128RGBDelta(white,neutral)<.001f,prefix+" selector0 is neutral at G="+green,report);
                    }
                    mesh.SetUVs(2,Enumerable.Repeat(new Vector3(.5f,.5f,1),mesh.vertexCount).ToList());
                    RenderSettings.ambientLight=Color.black;RenderSettings.ambientIntensity=0;key.enabled=true;
                    material.SetFloat("_GeometryAOStrength",0);
                    Color directOff=AO128ShaderSample(camera,view,path,prefix+"/direct/strength0/G0",readings,report);
                    material.SetFloat("_GeometryAOStrength",1);
                    Color directOn=AO128ShaderSample(camera,view,path,prefix+"/direct/strength1/G0",readings,report);
                    AO100Require(directOff.maxColorComponent>.02f&&directOn.maxColorComponent>.02f,
                        prefix+" direct-light positive controls render",report);
                    AO100Require(AO128RGBDelta(directOff,directOn)<.001f,
                        prefix+" black private AO affects indirect lighting only; direct OFF/ON identical",report);
                }
                receiver.sharedMaterial=null;Object.DestroyImmediate(material);material=null;
            }
            report.checks.Add("Dry/Matte exported-shader calibration covers linear channel selection, exposed white, selector0 and indirect-only AO in Forward/Deferred; not full native rain, VR, persistence or continuous-motion acceptance");
        }
        finally
        {
            if(probe)Object.DestroyImmediate(probe);if(mesh)Object.DestroyImmediate(mesh);
            if(material)Object.DestroyImmediate(material);if(ao)Object.DestroyImmediate(ao);if(metal)Object.DestroyImmediate(metal);if(keyGO)Object.DestroyImmediate(keyGO);
            for(int i=0;i<renderers.Length;i++)if(renderers[i])renderers[i].enabled=rendererEnabled[i];
            for(int i=0;i<lights.Length;i++)if(lights[i])lights[i].enabled=lightEnabled[i];
            RenderSettings.ambientMode=ambientMode;RenderSettings.ambientLight=ambient;RenderSettings.ambientIntensity=ambientIntensity;
            RenderSettings.reflectionIntensity=reflectionIntensity;RenderSettings.fog=fog;
            camera.cullingMask=cameraMask;camera.renderingPath=cameraPath;camera.allowHDR=cameraHDR;camera.allowMSAA=cameraMSAA;
            camera.clearFlags=clear;camera.backgroundColor=background;camera.nearClipPlane=near;camera.farClipPlane=far;
            camera.orthographic=orthographic;camera.orthographicSize=size;camera.fieldOfView=fov;camera.transform.SetPositionAndRotation(position,rotation);
            File.WriteAllLines(Path.Combine(dir,"shader-variant-linear-readings.txt"),readings);
        }
    }
}
