// Actual exported linear BC7 data/selector GPU checks. Editor only.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using Object=UnityEngine.Object;
public static partial class Proto5ATBuild
{
    [Serializable] class AO100DataPoint{public string texture_name;public int layer;public float u,v,expected,target;}
    [Serializable] class AO100DataPoints{public List<AO100DataPoint> points;}
    static void AO100ExportedData(Camera camera,GameObject root,Shader shader,AO100ReviewResult report,string dir)
    {
        var textures=root.GetComponentsInChildren<Renderer>(true).SelectMany(r=>r.sharedMaterials).Where(m=>m&&m.HasProperty("_GeometryAOMap")).Select(m=>m.GetTexture("_GeometryAOMap")).Where(t=>t).Distinct().ToDictionary(t=>t.name);
        var points=JsonUtility.FromJson<AO100DataPoints>(File.ReadAllText(Environment.GetEnvironmentVariable("PROTO_AO_GPU_POINTS")??OutPath(AO100Dir+"/full/gpu-sample-points.json"))).points;
        AO100Require(points!=null&&points.Count>0,"Exported scalar GPU controls are nonempty",report);
        if(Environment.GetEnvironmentVariable("PROTO_AO_REVIEW128")=="1")foreach(string domain in new[]{"engine","hardware","cab","tender"})foreach(int layer in new[]{1,2,3})
            AO100Require(points.Count(p=>p.texture_name=="5AT128_geometry_AO_"+domain+"_linear_G_R_B_LODs"&&p.layer==layer)>=3,"Three scalar controls cover "+domain+" layer"+layer,report);
        var obj=GameObject.CreatePrimitive(PrimitiveType.Quad);obj.layer=29;var mesh=Object.Instantiate(obj.GetComponent<MeshFilter>().sharedMesh);obj.GetComponent<MeshFilter>().sharedMesh=mesh;var mat=new Material(shader);obj.GetComponent<Renderer>().sharedMaterial=mat;
        mat.SetColor("_Color",Color.white);mat.SetFloat("_Metallic",0);mat.SetFloat("_Glossiness",0);mat.SetFloat("_GeometryAOStrength",1);var view=new AO100View("exported_data",new Vector3(0,0,-2),Vector3.zero,.5f);var readings=new List<string>();
        RenderSettings.ambientMode=AmbientMode.Flat;RenderSettings.ambientLight=new Color(.55f,.55f,.55f);RenderSettings.reflectionIntensity=0;camera.renderingPath=RenderingPath.Forward;mesh.SetUVs(2,Enumerable.Repeat(Vector3.zero,mesh.vertexCount).ToList());
        var white=AO100Capture(camera,view,64,64,true);float reference=white.GetPixel(32,32).r;Object.DestroyImmediate(white);AO100Require(reference>.02f,"Exported BC7 data white indirect reference renders",report);
        foreach(var point in points)
        {
            AO100Require(textures.ContainsKey(point.texture_name),"Actual exported private map found "+point.texture_name,report);mat.SetTexture("_GeometryAOMap",textures[point.texture_name]);mesh.SetUVs(2,Enumerable.Repeat(new Vector3(point.u,point.v,point.layer),mesh.vertexCount).ToList());
            var sample=AO100Capture(camera,view,64,64,true);float actual=sample.GetPixel(32,32).r/reference;Object.DestroyImmediate(sample);readings.Add(point.texture_name+" layer="+point.layer+" expected="+point.expected.ToString("F6")+" GPU="+actual.ToString("F6"));
            AO100Require(Mathf.Abs(actual-point.expected)<.04f,"Exported BC7 scalar matches linear bake within compression tolerance "+point.texture_name+" layer"+point.layer,report);
        }
        File.WriteAllLines(Path.Combine(dir,"exported-bc7-gpu-readings.txt"),readings);Object.DestroyImmediate(obj);Object.DestroyImmediate(mesh);Object.DestroyImmediate(mat);
    }
}
