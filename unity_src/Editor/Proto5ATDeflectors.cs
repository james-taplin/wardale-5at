using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    // World metres: lower plate stays upright; upper plate rolls towards the
    // boiler. Extend the same deformation along stays so their ends still meet.
    const float DeflectorCurveStart=2.45f, DeflectorTop=3.204f, DeflectorInset=.20f;

    static void ApplyDeflectorCurve()
    {
        // Run after the established UV atlas lookup, before state batching.
        // This preserves the published layout and interpolates final paint UVs.
        var copies=new Dictionary<Mesh,Mesh>();int renderers=0;
        foreach(string path in Uv2Prefabs())
        {
            var root=PrefabUtility.LoadPrefabContents(path);bool dirty=false;
            try
            {
                foreach(var mf in root.GetComponentsInChildren<MeshFilter>(true))
                {
                    var source=mf.sharedMesh;if(!source||!source.name.StartsWith("smoke_deflectors"))continue;
                    if(!copies.TryGetValue(source,out var copy))
                    {
                        copy=CurveDeflectors(mf);copies.Add(source,copy);
                        AssetDatabase.CreateAsset(copy,AssetDatabase.GenerateUniqueAssetPath(Work+"/"+copy.name+".asset"));
                    }
                    mf.sharedMesh=copy;dirty=true;renderers++;
                }
                if(dirty)PrefabUtility.SaveAsPrefabAsset(root,path);
            }
            finally{PrefabUtility.UnloadPrefabContents(root);}
        }
        if(copies.Count!=3)throw new Exception("Expected three deflector LOD meshes, found "+copies.Count);
        AssetDatabase.SaveAssets();Line("Curved deflectors: "+copies.Count+" meshes, "+renderers+" renderers; published UV layout retained");
    }

    static Mesh CurveDeflectors(MeshFilter mf)
    {
        var source=mf.sharedMesh;
        var points=source.vertices.ToList();
        var normals=source.normals.ToList();
        if(normals.Count!=points.Count)throw new InvalidOperationException("Deflectors need source normals");
        var channels=new List<Vector4>[8];
        for(int c=0;c<8;c++){channels[c]=new List<Vector4>();source.GetUVs(c,channels[c]);}
        var colours=source.colors.ToList();
        var triangles=Enumerable.Range(0,source.subMeshCount).Select(s=>source.GetTriangles(s).ToList()).ToArray();
        // Slice long triangles before bending. Original vertices/UVs stay in
        // place in their arrays; new UVs are interpolated on the original faces.
        for(int row=0;row<8;row++)
        {
            float height=DeflectorCurveStart+(DeflectorTop-DeflectorCurveStart)*row/8f;
            var edgeCache=new Dictionary<long,int>();
            Func<int,int,int> crossing=(a,b)=>
            {
                if(a>b){int swap=a;a=b;b=swap;}
                long key=((long)a<<32)|(uint)b;int index;
                if(edgeCache.TryGetValue(key,out index))return index;
                float ya=mf.transform.TransformPoint(points[a]).y,yb=mf.transform.TransformPoint(points[b]).y;
                float t=(height-ya)/(yb-ya);
                if(t<.00001f)return a;if(t>.99999f)return b;
                index=points.Count;points.Add(Vector3.LerpUnclamped(points[a],points[b],t));
                normals.Add(Vector3.LerpUnclamped(normals[a],normals[b],t).normalized);
                for(int c=0;c<8;c++)if(channels[c].Count>0)channels[c].Add(Vector4.LerpUnclamped(channels[c][a],channels[c][b],t));
                if(colours.Count>0)colours.Add(Color.LerpUnclamped(colours[a],colours[b],t));
                edgeCache.Add(key,index);return index;
            };
            for(int sub=0;sub<triangles.Length;sub++)
            {
                var result=new List<int>();var input=triangles[sub];
                for(int n=0;n<input.Count;n+=3)
                {
                    int[] tri={input[n],input[n+1],input[n+2]};
                    float[] heights=tri.Select(i=>mf.transform.TransformPoint(points[i]).y).ToArray();
                    if(heights.Min()>=height-.000001f||heights.Max()<=height+.000001f){result.AddRange(tri);continue;}
                    foreach(int side in new[]{-1,1})
                    {
                        var polygon=new List<int>();
                        for(int j=0;j<3;j++)
                        {
                            int k=(j+1)%3;bool inside=side*(heights[j]-height)>=0,next=side*(heights[k]-height)>=0;
                            if(inside)polygon.Add(tri[j]);
                            if(inside!=next)polygon.Add(crossing(tri[j],tri[k]));
                        }
                        for(int j=1;j+1<polygon.Count;j++)
                        {
                            int a=polygon[0],b=polygon[j],c=polygon[j+1];
                            if(a!=b&&b!=c&&a!=c&&Vector3.Cross(points[b]-points[a],points[c]-points[a]).sqrMagnitude>1e-18f)
                                result.AddRange(new[]{a,b,c});
                        }
                    }
                }
                triangles[sub]=result;
            }
        }
        for(int i=0;i<points.Count;i++)
        {
            Vector3 p=mf.transform.TransformPoint(points[i]);
            if(p.y<=DeflectorCurveStart)continue;
            float t=Mathf.Clamp01((p.y-DeflectorCurveStart)/(DeflectorTop-DeflectorCurveStart));
            float lateral=Mathf.Clamp01((Mathf.Abs(p.x)-.58f)/(.588f));
            float inset=DeflectorInset*t*t;
            float a=1-(Mathf.Abs(p.x)>.58f&&Mathf.Abs(p.x)<1.168f?inset/.588f:0);
            float b=-Mathf.Sign(p.x)*2*DeflectorInset*t/(DeflectorTop-DeflectorCurveStart)*lateral;
            var worldNormal=mf.transform.worldToLocalMatrix.transpose.MultiplyVector(normals[i]);
            worldNormal=new Vector3(worldNormal.x/a,worldNormal.y-b*worldNormal.x/a,worldNormal.z);
            normals[i]=mf.transform.localToWorldMatrix.transpose.MultiplyVector(worldNormal).normalized;
            p.x-=Mathf.Sign(p.x)*inset*lateral;
            points[i]=mf.transform.InverseTransformPoint(p);
        }
        var mesh=new Mesh{name=source.name+"_curved_deflectors",indexFormat=UnityEngine.Rendering.IndexFormat.UInt32};
        mesh.SetVertices(points);mesh.SetNormals(normals);
        for(int c=0;c<8;c++)if(channels[c].Count>0)mesh.SetUVs(c,channels[c]);
        if(colours.Count>0)mesh.SetColors(colours);
        mesh.subMeshCount=triangles.Length;
        for(int s=0;s<triangles.Length;s++)mesh.SetTriangles(triangles[s],s);
        mesh.RecalculateBounds();if(mesh.uv.Length>0)mesh.RecalculateTangents();return mesh;
    }

    public static void CheckDeflectorCurve()
    {
        string dir=Environment.GetEnvironmentVariable("PROTO_CHECK_OUT")??OutPath("build_out/deflector_review");
        Directory.CreateDirectory(dir);var report=new StringBuilder();int failures=0;
        Action<bool,string> check=(ok,msg)=>{report.AppendLine((ok?"PASS ":"FAIL ")+msg);if(!ok)failures++;};
        try
        {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            var root=Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(Loco.Fbx));
            var turn=new GameObject("Model orientation");turn.transform.rotation=Quaternion.Euler(0,180,0);root.transform.SetParent(turn.transform,false);
            var targets=root.GetComponentsInChildren<MeshFilter>(true).Where(m=>m.name=="smoke_deflectors"||m.name.StartsWith("smoke_deflectors_LOD")).ToArray();
            check(targets.Length==3,"base and both LOD deflectors found");
            foreach(var mf in targets)
            {
                var before=mf.sharedMesh;var after=CurveDeflectors(mf);var old=before.vertices;var now=after.vertices;
                check(before.subMeshCount==after.subMeshCount,mf.name+" material slots retained");
                for(int c=0;c<8;c++)
                {
                    var a=new List<Vector4>();var b=new List<Vector4>();before.GetUVs(c,a);after.GetUVs(c,b);
                    check(a.SequenceEqual(b.Take(a.Count))&&(a.Count==0?b.Count==0:b.Count==after.vertexCount),mf.name+" original UV channel "+c+" retained; new vertices interpolated");
                }
                check(old.Select((v,i)=>new{p=mf.transform.TransformPoint(v),q=mf.transform.TransformPoint(now[i])}).Where(x=>x.p.y<=DeflectorCurveStart).All(x=>(x.p-x.q).sqrMagnitude<1e-12f),mf.name+" lower plate and mounts unchanged");
                check(now.All(v=>!float.IsNaN(v.x)&&!float.IsInfinity(v.x)),mf.name+" finite geometry");
                check(after.normals.All(v=>Mathf.Abs(v.magnitude-1)<.001f),mf.name+" unit normals");
                float max=old.Select((v,i)=>Mathf.Abs(mf.transform.TransformPoint(v).x-mf.transform.TransformPoint(now[i]).x)).Max();
                check(Mathf.Abs(max-DeflectorInset)<.002f,mf.name+" upper inward curve reaches 200 mm ("+max+")");
                report.AppendLine(mf.name+": vertices "+before.vertexCount+" -> "+after.vertexCount+", triangles "+before.triangles.Length/3+" -> "+after.triangles.Length/3);
            }
            // Isolated source-model review; no generated prefab or bundle changed.
            foreach(var m in root.GetComponentsInChildren<MeshRenderer>(true))if(m.name.Contains("_LOD"))m.gameObject.SetActive(false);
            // Neutral preview materials expose the form without the raw FBX's
            // pre-build texture assignments. The release materials are untouched.
            foreach(var r in root.GetComponentsInChildren<MeshRenderer>(true))
            {
                var mat=new Material(Shader.Find("Standard"));mat.color=r.name=="smoke_deflectors"?new Color(.12f,.19f,.34f):new Color(.45f,.48f,.52f);mat.SetFloat("_Glossiness",.25f);
                r.sharedMaterials=Enumerable.Repeat(mat,r.sharedMaterials.Length).ToArray();
            }
            RenderSettings.ambientMode=UnityEngine.Rendering.AmbientMode.Flat;RenderSettings.ambientLight=new Color(.65f,.65f,.65f);
            var light=new GameObject("Deflector review light").AddComponent<Light>();light.type=LightType.Directional;light.intensity=1.2f;light.transform.rotation=Quaternion.Euler(35,-35,0);
            Capture(Path.Combine(dir,"before_front.png"),new Vector3(0,2.6f,13),new Vector3(0,2.6f,5.7f),1.6f);
            Capture(Path.Combine(dir,"before_three_quarter.png"),new Vector3(-5,3.5f,11),new Vector3(0,2.6f,5.5f),2.1f);
            foreach(var mf in targets)mf.sharedMesh=CurveDeflectors(mf);
            Capture(Path.Combine(dir,"after_front.png"),new Vector3(0,2.6f,13),new Vector3(0,2.6f,5.7f),1.6f);
            Capture(Path.Combine(dir,"after_three_quarter.png"),new Vector3(-5,3.5f,11),new Vector3(0,2.6f,5.5f),2.1f);
        }
        catch(Exception e){failures++;report.AppendLine(e.ToString());}
        report.AppendLine("Failures: "+failures);File.WriteAllText(Path.Combine(dir,"checks.txt"),report.ToString());EditorApplication.Exit(failures==0?0:1);
    }

    public static void ReviewBuiltDeflectors()
    {
        string dir=Environment.GetEnvironmentVariable("PROTO_CHECK_OUT")??OutPath("build_out/deflector_review");
        Directory.CreateDirectory(dir);int code=0;
        try
        {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            var model=Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_CCL_CARS/PROTO 5AT/PROTO5AT_template.prefab"));
            foreach(var lod in model.GetComponentsInChildren<LODGroup>(true))lod.ForceLOD(0);
            foreach(var ps in model.GetComponentsInChildren<ParticleSystem>(true))ps.gameObject.SetActive(false);
            RenderSettings.ambientMode=UnityEngine.Rendering.AmbientMode.Flat;RenderSettings.ambientLight=new Color(.65f,.65f,.65f);
            var light=new GameObject("Built model review light").AddComponent<Light>();light.type=LightType.Directional;light.intensity=1.2f;light.transform.rotation=Quaternion.Euler(35,-35,0);
            Capture(Path.Combine(dir,"built_front.png"),new Vector3(0,2.6f,13),new Vector3(0,2.6f,5.7f),1.6f);
            Capture(Path.Combine(dir,"built_three_quarter.png"),new Vector3(-5,3.5f,11),new Vector3(0,2.6f,5.5f),2.1f);
        }
        catch(Exception e){code=1;File.WriteAllText(Path.Combine(dir,"built-preview-error.txt"),e.ToString());}
        EditorApplication.Exit(code);
    }
}
