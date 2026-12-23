// Isolated inspection export from the actual staged bundle. No game installation.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Security.Cryptography;
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine.Rendering;
using CCL.Types;
using CCL.Types.Components;
using CCL.Types.Proxies.Headlights;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    [Serializable] class View127Texture { public string file,name; public float[] repeat,offset; }
    [Serializable] class View127Material { public string name,shader;public float[] color;public float metal,rough,normalScale,aoStrength,opacity;public bool transparent,cutout,packedAO;public View127Texture albedo,normal,mr,ao; }
    [Serializable] class View127Theme { public string id,label;public List<View127Material> materials=new List<View127Material>(); }
    [Serializable] class View127Geometry {public string name,region;public int material,vertexCount,indexCount,vertexOffset,indexOffset;}
    [Serializable] class View127Compaction {public string mesh,region;public int submesh,sourceVertices,usedVertices,omittedVertices,triangleCorners,attributeChecks,invalidUnreferencedPositions;public float[] sourceMin,sourceMax,usedMin,usedMax;}
    [Serializable] class View127Export {public string status,bundle,bundleSHA256,exception;public List<View127Theme> themes=new List<View127Theme>();public List<View127Geometry> geometry=new List<View127Geometry>();public List<View127Compaction> compaction=new List<View127Compaction>();public List<string> checks=new List<string>();public int sourceRenderers,triangles,vertices;}
    class View127Bucket {public string region;public int material;public List<float> vertices=new List<float>();public List<int> triangles=new List<int>();}
    static readonly Dictionary<string,string> View127TexCache=new Dictionary<string,string>();
    static string View127Dir;
    static Material View127Conversion;
    static float V127Float(Material m,string p,float fallback){return m.HasProperty(p)?m.GetFloat(p):fallback;}
    static float[] V127Color(Color c){return new[]{c.r,c.g,c.b,c.a};}
    static View127Texture V127Tex(Material m,string p,string kind,float gloss=1)
    {
        if(!m.HasProperty(p)||!m.GetTexture(p))return null;var tex=m.GetTexture(p);
        string key=tex.GetInstanceID()+"/"+kind+"/"+gloss.ToString("R",System.Globalization.CultureInfo.InvariantCulture);string file;
        if(!View127TexCache.TryGetValue(key,out file)) {
            file="textures/native_"+View127TexCache.Count.ToString("D3")+"_"+kind+".png";
            int w=tex.width,h=tex.height;bool colour=kind=="albedo";var rt=RenderTexture.GetTemporary(w,h,0,RenderTextureFormat.ARGB32,colour?RenderTextureReadWrite.sRGB:RenderTextureReadWrite.Linear);
            var old=RenderTexture.active;var image=new Texture2D(w,h,TextureFormat.RGBA32,false,!colour);
            try {View127Conversion.SetFloat("_Kind",kind=="normal"?1:kind=="mr"?2:0);View127Conversion.SetFloat("_Gloss",gloss);Graphics.Blit(tex,rt,View127Conversion);RenderTexture.active=rt;image.ReadPixels(new Rect(0,0,w,h),0,0);image.Apply();File.WriteAllBytes(Path.Combine(View127Dir,file),image.EncodeToPNG());}
            finally {RenderTexture.active=old;RenderTexture.ReleaseTemporary(rt);Object.DestroyImmediate(image);}
            View127TexCache[key]=file;
        }
        var scale=m.GetTextureScale(p);var offset=m.GetTextureOffset(p);
        return new View127Texture{file=file,name=tex.name,repeat=new[]{scale.x,scale.y},offset=new[]{offset.x,offset.y}};
    }
    static View127Material V127Mat(Material m)
    {
        var c=m.HasProperty("_Color")?m.GetColor("_Color"):m.HasProperty("_BaseColor")?m.GetColor("_BaseColor"):new Color(.22f,.24f,.25f,1);
        float mode=V127Float(m,"_Mode",0),gloss=V127Float(m,"_GlossMapScale",1);bool useMetal=m.HasProperty("_MetallicGlossMap")&&m.GetTexture("_MetallicGlossMap")&&m.IsKeywordEnabled("_METALLICGLOSSMAP");
        var d=new View127Material{name=m.name,shader=m.shader.name,color=V127Color(c),metal=V127Float(m,"_Metallic",0),rough=1-V127Float(m,"_Glossiness",.35f),normalScale=V127Float(m,"_BumpScale",1),opacity=c.a,transparent=mode>=2||m.renderQueue>=3000,cutout=mode==1};
        d.albedo=V127Tex(m,"_MainTex","albedo");if(m.IsKeywordEnabled("_NORMALMAP"))d.normal=V127Tex(m,"_BumpMap","normal");if(useMetal){d.mr=V127Tex(m,"_MetallicGlossMap","mr",gloss);d.metal=1;d.rough=1;}
        if(m.HasProperty("_GeometryAOMap")&&m.GetTexture("_GeometryAOMap")){d.ao=V127Tex(m,"_GeometryAOMap","ao");d.packedAO=true;d.aoStrength=V127Float(m,"_GeometryAOStrength",0);}
        else if(m.HasProperty("_OcclusionMap")&&m.GetTexture("_OcclusionMap"))
        {
            d.ao=V127Tex(m,"_OcclusionMap","ao");d.aoStrength=V127Float(m,"_OcclusionStrength",1);
            // Stock Standard samples public AO green on transformed UV0;
            // _OcclusionMap_ST and _UVSec do not choose those coordinates.
            if(m.HasProperty("_MainTex"))
            {
                var scale=m.GetTextureScale("_MainTex");var offset=m.GetTextureOffset("_MainTex");
                d.ao.repeat=new[]{scale.x,scale.y};d.ao.offset=new[]{offset.x,offset.y};
            }
        }
        return d;
    }
    static bool V127Finite(float value){return !float.IsNaN(value)&&!float.IsInfinity(value);}
    static float[] V127Vertex(Vector3[] p,Vector3[] n,Vector2[] u,List<Vector3> a,Matrix4x4 mat,Matrix4x4 nm,int i)
    {
        var v=mat.MultiplyPoint3x4(p[i]);var normal=nm.MultiplyVector(n.Length==p.Length?n[i]:Vector3.up).normalized;
        var uv=u.Length==p.Length?u[i]:Vector2.zero;var ao=a.Count==p.Length?a[i]:Vector3.zero;
        var record=new[]{-v.x,v.y,v.z,-normal.x,normal.y,normal.z,uv.x,uv.y,ao.x,ao.y,ao.z};
        if(record.Any(value=>!V127Finite(value)))throw new Exception("Nonfinite referenced browser vertex "+i);
        return record;
    }
    static void V127Add(View127Bucket b,Mesh mesh,Transform tr,int sub,View127Export report)
    {
        var p=mesh.vertices;var n=mesh.normals;var u=mesh.uv;var a=new List<Vector3>();mesh.GetUVs(2,a);
        var mat=tr.localToWorldMatrix;var nm=mat.inverse.transpose;var f=mesh.GetTriangles(sub);
        if(f.Length%3!=0)throw new Exception("Nontriangle browser submesh "+mesh.name);
        var remap=new Dictionary<int,int>();var records=new Dictionary<int,float[]>();int firstCorner=b.triangles.Count;
        Vector3 sourceMin=Vector3.one*float.PositiveInfinity,sourceMax=Vector3.one*float.NegativeInfinity;
        Vector3 usedMin=sourceMin,usedMax=sourceMax;int invalid=0;
        foreach(var source in p)
        {
            var v=mat.MultiplyPoint3x4(source);v.x=-v.x;
            if(!V127Finite(v.x)||!V127Finite(v.y)||!V127Finite(v.z)){invalid++;continue;}
            sourceMin=Vector3.Min(sourceMin,v);sourceMax=Vector3.Max(sourceMax,v);
        }
        Func<int,int> mapped=i=>
        {
            if(i<0||i>=p.Length)throw new Exception("Browser source index outside mesh "+mesh.name);
            int result;if(remap.TryGetValue(i,out result))return result;
            var record=V127Vertex(p,n,u,a,mat,nm,i);result=b.vertices.Count/11;remap.Add(i,result);records.Add(i,record);b.vertices.AddRange(record);
            var position=new Vector3(record[0],record[1],record[2]);usedMin=Vector3.Min(usedMin,position);usedMax=Vector3.Max(usedMax,position);return result;
        };
        for(int i=0;i<f.Length;i+=3){b.triangles.Add(mapped(f[i]));b.triangles.Add(mapped(f[i+2]));b.triangles.Add(mapped(f[i+1]));}
        // Audit each original corner through the same handedness/winding
        // conversion. Different source indices are never welded, even if
        // positions coincide; all11 original attributes remain distinct.
        for(int i=0;i<f.Length;i++)
        {
            int corner=i%3,exported=b.triangles[firstCorner+(i/3)*3+(corner==1?2:corner==2?1:0)];
            if(exported!=remap[f[i]])throw new Exception("Browser compaction changed corner index");
            var expected=V127Vertex(p,n,u,a,mat,nm,f[i]);
            for(int k=0;k<11;k++)if(b.vertices[exported*11+k]!=expected[k])throw new Exception("Browser compaction changed corner attribute "+k);
        }
        if(f.Length==0){sourceMin=sourceMax=usedMin=usedMax=Vector3.zero;}
        report.compaction.Add(new View127Compaction{mesh=mesh.name,region=b.region,submesh=sub,sourceVertices=p.Length,
            usedVertices=remap.Count,omittedVertices=p.Length-remap.Count,triangleCorners=f.Length,attributeChecks=f.Length*11,
            invalidUnreferencedPositions=invalid,sourceMin=new[]{sourceMin.x,sourceMin.y,sourceMin.z},sourceMax=new[]{sourceMax.x,sourceMax.y,sourceMax.z},
            usedMin=new[]{usedMin.x,usedMin.y,usedMin.z},usedMax=new[]{usedMax.x,usedMax.y,usedMax.z}});
    }
    static void V127CompactionFixture(View127Export report)
    {
        var go=new GameObject("Browser compaction negative fixture");var mesh=new Mesh();
        try
        {
            go.transform.position=new Vector3(1,2,3);go.transform.rotation=Quaternion.Euler(12,23,34);go.transform.localScale=new Vector3(1.25f,.75f,2);
            mesh.name="compaction_unused_far_and_distinct_uv";
            mesh.vertices=new[]{Vector3.zero,Vector3.right,Vector3.up,Vector3.zero,new Vector3(2,2,0),new Vector3(99999,77777,-88888)};
            mesh.normals=Enumerable.Repeat(new Vector3(.1f,.2f,.9f).normalized,6).ToArray();
            mesh.uv=new[]{Vector2.zero,Vector2.right,Vector2.up,new Vector2(.31f,.47f),Vector2.one,new Vector2(9,9)};
            mesh.SetUVs(2,new List<Vector3>{new Vector3(.1f,.2f,1),new Vector3(.2f,.3f,2),new Vector3(.3f,.4f,3),new Vector3(.7f,.8f,0),Vector3.one,new Vector3(99,99,99)});
            mesh.subMeshCount=2;mesh.SetTriangles(new[]{0,1,2,3,2,1},0);mesh.SetTriangles(new[]{1,4,2},1);
            var fixture=new View127Export();var first=new View127Bucket{region="fixture",material=0};var second=new View127Bucket{region="fixture",material=0};
            V127Add(first,mesh,go.transform,0,fixture);V127Add(second,mesh,go.transform,1,fixture);
            if(first.vertices.Count/11!=4||second.vertices.Count/11!=3||first.triangles.Count!=6||second.triangles.Count!=3)throw new Exception("Submesh-only compaction fixture count mismatch");
            if(first.triangles[0]==first.triangles[3])throw new Exception("Coincident positions with distinct UV/AO attributes were welded");
            if(fixture.compaction.Any(x=>x.usedMin.Concat(x.usedMax).Any(v=>Mathf.Abs(v)>100)))throw new Exception("Unused far vertex polluted browser bounds");
            if(!fixture.compaction.All(x=>x.sourceMin.Concat(x.sourceMax).Any(v=>Mathf.Abs(v)>10000)))throw new Exception("Unused-far negative fixture was ineffective");
            report.checks.Add("Compaction negative fixture: unused far vertex excluded; submeshes isolated; coincident UV/AO-seam vertices not welded; every transformed corner attribute preserved");
        }
        finally{Object.DestroyImmediate(mesh);Object.DestroyImmediate(go);}
    }
    public static void ExportViewer127()
    {
        string file=Environment.GetEnvironmentVariable("PROTO_VIEW127_BUNDLE");View127Dir=Environment.GetEnvironmentVariable("PROTO_VIEW127_OUTPUT");Directory.CreateDirectory(View127Dir);Directory.CreateDirectory(Path.Combine(View127Dir,"textures"));
        var report=new View127Export{status="running",bundle=file};AssetBundle bundle=null,native=null;GameObject root=null;int code=0;string oldFull=Environment.GetEnvironmentVariable("PROTO_AO_FULL"),oldPaint=Environment.GetEnvironmentVariable("PROTO_AO_PAINT");
        try {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);V127CompactionFixture(report);View127TexCache.Clear();View127Conversion=new Material(Shader.Find("Hidden/5AT127ReviewConversion"));if(!View127Conversion.shader)throw new Exception("Review conversion shader missing");
            using(var sha=SHA256.Create())report.bundleSHA256=BitConverter.ToString(sha.ComputeHash(File.ReadAllBytes(file))).Replace("-","").ToLowerInvariant();
            native=AssetBundle.LoadFromFile(OutPath("reference/cp106_artwork/native_lenses/native_DM3_inspection_only"));var nativeMaterials=native.LoadAllAssets<Material>().ToDictionary(m=>m.name);var nativeGlass=native.LoadAllAssets<Mesh>().Single(m=>m.name=="dm3_headlights_glass_red_F");var standard=native.LoadAllAssets<Shader>().Single(s=>s.name=="Standard");
            bundle=AssetBundle.LoadFromFile(file);var pack=bundle.LoadAllAssets<CustomCarPack>().Single();pack.AfterImport();
            foreach(var variant in pack.Cars.SelectMany(c=>c.liveries).Where(v=>v.id=="PROTO5AT"||v.id=="PROTO5AT_tender")){variant.AfterImport();bool tender=variant.id=="PROTO5AT_tender";int count=variant.prefab.transform.Cast<Transform>().Count(t=>t.name=="[charge be2]");if(count!=(tender?2:0))throw new Exception("Wrong charging marker count "+variant.id);if(!tender&&variant.prefab.GetComponentsInChildren<Transform>(true).Any(t=>t.name.StartsWith("5AT charge mount")))throw new Exception("Locomotive mounting box remains");report.checks.Add(variant.id+": native charging markers "+count);var serviceChecks=new List<string>();ValidateNativeServiceAccess(tender?Tender:Loco,variant.prefab,(ok,msg)=>{if(!ok)throw new Exception(msg);serviceChecks.Add(msg);});report.checks.AddRange(serviceChecks);}
            Environment.SetEnvironmentVariable("PROTO_AO_FULL","1");Environment.SetEnvironmentVariable("PROTO_AO_PAINT",null);root=AO100Spawn(pack,standard,"ao_on");
            foreach(var g in root.GetComponentsInChildren<MaterialGrabber>(true)){g.AfterImport();if(!(g.ScriptToAffect is HeadlightProxy))continue;foreach(var q in g.Replacements)if(nativeMaterials.ContainsKey(q.ReplacementName))g.ScriptToAffect.GetType().GetField(q.FieldName).SetValue(g.ScriptToAffect,nativeMaterials[q.ReplacementName]);}
            foreach(var g in root.GetComponentsInChildren<MaterialGrabberRenderer>(true)){g.AfterImport();foreach(var r in g.RenderersToAffect){var m=r.sharedMaterials;foreach(var q in g.Replacements)if(nativeMaterials.ContainsKey(q.ReplacementName))m[q.RendererIndex]=nativeMaterials[q.ReplacementName];r.sharedMaterials=m;}}
            foreach(var g in root.GetComponentsInChildren<MeshGrabberFilter>(true))if(g.ReplacementName=="dm3_headlights_glass_red_F")g.Filter.sharedMesh=nativeGlass;
            var renderers=root.GetComponentsInChildren<MeshRenderer>(true).Where(r=>r.enabled&&r.gameObject.activeInHierarchy&&r.shadowCastingMode!=ShadowCastingMode.ShadowsOnly&&r.GetComponent<MeshFilter>()&&r.GetComponent<MeshFilter>().sharedMesh).ToArray();
            var low=new HashSet<Renderer>();var high=new HashSet<Renderer>();foreach(var group in root.GetComponentsInChildren<LODGroup>(true)){var ls=group.GetLODs();if(ls.Length==0)continue;foreach(var r in ls[0].renderers)if(r)high.Add(r);foreach(var l in ls.Skip(1))foreach(var r in l.renderers)if(r)low.Add(r);}renderers=renderers.Where(r=>!low.Contains(r)||high.Contains(r)).ToArray();
            var originals=renderers.SelectMany(r=>r.sharedMaterials).Where(m=>m).Distinct().ToList();
            foreach(string name in new[]{"DVRT","DVRT_New"}) {var paint=pack.PaintSubstitutions.Single(p=>p.Paint==name);var theme=new View127Theme{id=name,label=name=="DVRT"?"DVRT · built-in 2K":"DVRT New · built-in 2K"};foreach(var m in originals){var replacement=paint.Substitutions.Where(s=>s.Original==m).Select(s=>s.Substitute).FirstOrDefault()??m;theme.materials.Add(V127Mat(replacement));}report.themes.Add(theme);}
            var buckets=new Dictionary<string,View127Bucket>();
            foreach(var renderer in renderers){var mesh=renderer.GetComponent<MeshFilter>().sharedMesh;string path=AnimationUtility.CalculateTransformPath(renderer.transform,root.transform);string region=path.Contains("tender")?"tender":path.Contains("interior")||path.Contains("cab_")?"cab":"exterior";for(int sub=0;sub<mesh.subMeshCount;sub++){var mats=renderer.sharedMaterials;if(sub>=mats.Length||!mats[sub])continue;int mi=originals.IndexOf(mats[sub]);string key=region+"/"+mi;View127Bucket b;if(!buckets.TryGetValue(key,out b)){b=new View127Bucket{material=mi,region=region};buckets[key]=b;}V127Add(b,mesh,renderer.transform,sub,report);}}
            using(var stream=new FileStream(Path.Combine(View127Dir,"geometry.bin"),FileMode.Create))using(var writer=new BinaryWriter(stream)){foreach(var b in buckets.Values){var d=new View127Geometry{name=originals[b.material].name,material=b.material,region=b.region,vertexCount=b.vertices.Count/11,indexCount=b.triangles.Count,vertexOffset=(int)stream.Position};foreach(float value in b.vertices)writer.Write(value);d.indexOffset=(int)stream.Position;foreach(int value in b.triangles)writer.Write(value);report.geometry.Add(d);report.vertices+=d.vertexCount;report.triangles+=d.indexCount/3;}}
            report.sourceRenderers=renderers.Length;report.checks.Add("Actual exported LOD0 geometry; world transforms and UV0/packed AO UV2 preserved, mirrored X/winding for browser handedness");report.checks.Add("Submesh-only indexed compaction: "+report.compaction.Sum(x=>x.usedVertices)+" referenced vertices; "+report.compaction.Sum(x=>x.omittedVertices)+" unused/source-prefix records omitted; "+report.compaction.Sum(x=>x.triangleCorners)+" corners and "+report.compaction.Sum(x=>x.attributeChecks)+" attribute values verified");report.checks.Add("Native DM3 front/rear glass/material replacements applied; no generated concept geometry");report.status="exported_staged_native_geometry_and_materials_browser_review_pending";
        }catch(Exception e){code=1;report.status="failed";report.exception=e.ToString();Debug.LogException(e);}
        finally {if(root)Object.DestroyImmediate(root);if(bundle)bundle.Unload(true);if(native)native.Unload(true);if(View127Conversion)Object.DestroyImmediate(View127Conversion);Environment.SetEnvironmentVariable("PROTO_AO_FULL",oldFull);Environment.SetEnvironmentVariable("PROTO_AO_PAINT",oldPaint);File.WriteAllText(Path.Combine(View127Dir,"model.json"),JsonUtility.ToJson(report,true));EditorApplication.Exit(code);}
    }
}
