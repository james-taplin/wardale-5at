using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    public static void ReviewNose()
    {
        string dir=Environment.GetEnvironmentVariable("PROTO_CHECK_OUT")??OutPath("renders/cp45_nose_baseline");Directory.CreateDirectory(dir);
        int code=0;
        try
        {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            string bundlePath=Environment.GetEnvironmentVariable("PROTO_REVIEW_BUNDLE");
            if(string.IsNullOrEmpty(bundlePath))bundlePath=OutPath("build_out/release022_base_liveries_final/Wardale 5AT/ccl_bundle");
            var bundle=AssetBundle.LoadFromFile(bundlePath);var pack=bundle.LoadAllAssets<CCL.Types.CustomCarPack>().Single();pack.AfterImport();
            var variant=pack.Cars.Single(t=>t.id=="PROTO5AT").liveries.Single(v=>v.id=="PROTO5AT");
            var root=Object.Instantiate(variant.prefab);root.name="Nose diagnostic";
            foreach(var group in root.GetComponentsInChildren<LODGroup>(true))group.ForceLOD(0);
            foreach(var ps in root.GetComponentsInChildren<ParticleSystem>(true))ps.gameObject.SetActive(false);
            foreach(var l in root.GetComponentsInChildren<Light>(true))l.enabled=false;
            var light=new GameObject("Nose neutral key").AddComponent<Light>();light.type=LightType.Directional;light.intensity=1.15f;light.transform.rotation=Quaternion.Euler(25,145,0);
            RenderSettings.ambientMode=UnityEngine.Rendering.AmbientMode.Flat;RenderSettings.ambientLight=new Color(.4f,.4f,.4f);
            var boiler=root.GetComponentsInChildren<MeshFilter>(true).Single(m=>m.name=="boiler");var mesh=boiler.sharedMesh;
            var vertices=mesh.vertices;var normals=mesh.normals;var tangents=mesh.tangents;var uv=mesh.uv;var rows=new List<NoseTriangle>();
            foreach(var child in new[]{boiler}.Concat(boiler.GetComponentsInChildren<MeshFilter>(true).Where(m=>m!=boiler)))
            {
                var m=child.sharedMesh;var v=m.vertices;var n=m.normals;var u=m.uv;var ts=m.triangles;
                for(int i=0;i<ts.Length;i+=3)
                {
                    var ids=new[]{ts[i],ts[i+1],ts[i+2]};var p=ids.Select(j=>child.transform.TransformPoint(v[j])).ToArray();
                    if(p.All(q=>q.z>6.48f && q.y>1.88f && q.y<3.36f && Mathf.Abs(q.x)<.73f))
                        rows.Add(new NoseTriangle{mesh=m.name,positions=p,normals=ids.Select(j=>child.transform.TransformDirection(n[j])).ToArray(),uv=ids.Select(j=>u[j]).ToArray()});
                }
            }
            File.WriteAllText(Path.Combine(dir,"nose_mesh.json"),JsonUtility.ToJson(new NoseTriangles{triangles=rows.ToArray()},true));
            var renderer=boiler.GetComponent<MeshRenderer>();var original=renderer.sharedMaterials;
            Action<string> shot=name=>Capture(Path.Combine(dir,name+".png"),new Vector3(.65f,1.55f,9.7f),new Vector3(0,2.617f,6.55f),.92f);
            shot("original");
            var flat=original.Select(m=>new Material(m)).ToArray();foreach(var m in flat)m.SetFloat("_BumpScale",0);renderer.sharedMaterials=flat;shot("no_normal_map");
            foreach(var m in flat){m.shader=Shader.Find("Unlit/Texture");}shot("albedo_only");
            foreach(var m in flat){m.shader=Shader.Find("Standard");m.color=Color.white;m.mainTexture=null;m.SetTexture("_BumpMap",null);m.SetTexture("_MetallicGlossMap",null);m.SetFloat("_Metallic",0);m.SetFloat("_Glossiness",0);m.DisableKeyword("_METALLICGLOSSMAP");m.DisableKeyword("_NORMALMAP");}shot("geometry_only");
            renderer.sharedMaterials=original;foreach(var m in flat)Object.DestroyImmediate(m);
            Object.DestroyImmediate(root);bundle.Unload(true);
        }
        catch(Exception e){code=1;File.WriteAllText(Path.Combine(dir,"error.txt"),e.ToString());}
        EditorApplication.Exit(code);
    }
    [Serializable]class NoseTriangle{public string mesh;public Vector3[] positions,normals;public Vector2[] uv;}
    [Serializable]class NoseTriangles{public NoseTriangle[] triangles;}
}
