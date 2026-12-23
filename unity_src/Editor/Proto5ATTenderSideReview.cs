// Disposable model/paint review. Never saves or modifies the source bundle.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using CCL.Types;
using CCL.Types.Proxies.Customization;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    static HashSet<int> TenderSideVertices(Mesh mesh,Transform pose)
    {
        var vertices=mesh.vertices.Select(pose.TransformPoint).ToArray();var ids=new HashSet<int>();
        for(int sub=0;sub<mesh.subMeshCount;sub++)
        {
            var t=mesh.GetTriangles(sub);
            for(int i=0;i<t.Length;i+=3)
                if(TenderFlatSideFace(new[]{vertices[t[i]],vertices[t[i+1]],vertices[t[i+2]]}))for(int j=0;j<3;j++)ids.Add(t[i+j]);
        }
        return ids;
    }
    static int TenderBeadTriangles(Mesh mesh,Transform pose)
    {
        var v=mesh.vertices.Select(pose.TransformPoint).ToArray();int found=0;
        for(int sub=0;sub<mesh.subMeshCount;sub++){var t=mesh.GetTriangles(sub);for(int i=0;i<t.Length;i+=3)if(TenderBeadFace(new[]{v[t[i]],v[t[i+1]],v[t[i+2]]}))found++;}
        return found;
    }
    static int[] TenderGoldFaces(Mesh mesh,Transform pose)
    {
        var v=mesh.vertices.Select(pose.TransformPoint).ToArray();var found=new List<int>();
        for(int sub=0;sub<mesh.subMeshCount;sub++){var t=mesh.GetTriangles(sub);for(int i=0;i<t.Length;i+=3)
            if(new[]{v[t[i]],v[t[i+1]],v[t[i+2]]}.All(p=>Mathf.Abs(p.x)>=1.2988f && Mathf.Abs(p.x)<=1.3032f && Mathf.Abs(p.y-2.110f)<.0362f))found.AddRange(new[]{t[i],t[i+1],t[i+2]});}
        return found.ToArray();
    }
    static void ValidateTenderSides(GameObject root,Action<bool,string> check)
    {
        var meshes=root.GetComponentsInChildren<MeshFilter>(true).Where(m=>m.name=="tender_body" || (m.name.StartsWith("Visual LOD") && m.transform.parent.name=="tender_body")).ToArray();
        check(meshes.Length==3,"tender panel correction exists at all three LODs");
        foreach(var mf in meshes)
        {
            check(TenderBeadTriangles(mf.sharedMesh,mf.transform)==0,mf.name+" unwanted tender beads absent");
            var ids=TenderSideVertices(mf.sharedMesh,mf.transform);var normals=mf.sharedMesh.normals;
            check(ids.Count>0 && ids.All(i=>Vector3.Angle(mf.transform.TransformDirection(normals[i]),Vector3.right*Mathf.Sign(mf.transform.TransformPoint(mf.sharedMesh.vertices[i]).x))<.05f),mf.name+" flat tender side normals are planar");
            check(TenderGoldFaces(mf.sharedMesh,mf.transform).Length>0,mf.name+" gold tender lining retained");
        }
    }
    static void TenderReviewLight()
    {
        foreach(var light in Object.FindObjectsOfType<Light>())light.enabled=false;
        var key=new GameObject("Tender review sun").AddComponent<Light>();key.type=LightType.Directional;key.intensity=1.1f;key.transform.rotation=Quaternion.Euler(38,-35,0);key.shadows=LightShadows.None;
        var fill=new GameObject("Tender review sky").AddComponent<Light>();fill.type=LightType.Directional;fill.intensity=.32f;fill.transform.rotation=Quaternion.Euler(28,155,0);
        RenderSettings.ambientMode=UnityEngine.Rendering.AmbientMode.Flat;RenderSettings.ambientLight=new Color(.40f,.43f,.47f);
        var sky=new Cubemap(64,TextureFormat.RGBA32,true);
        foreach(CubemapFace face in new[]{CubemapFace.PositiveX,CubemapFace.NegativeX,CubemapFace.PositiveY,CubemapFace.NegativeY,CubemapFace.PositiveZ,CubemapFace.NegativeZ}){
            var px=new Color[64*64];for(int y=0;y<64;y++)for(int x=0;x<64;x++){float up=face==CubemapFace.PositiveY?1:face==CubemapFace.NegativeY?0:(y+.5f)/64;px[y*64+x]=Color.Lerp(new Color(.16f,.17f,.18f),new Color(.64f,.69f,.74f),up);}sky.SetPixels(px,face);
        }
        sky.Apply(true,false);RenderSettings.defaultReflectionMode=UnityEngine.Rendering.DefaultReflectionMode.Custom;RenderSettings.customReflection=sky;
    }
    static void CheckNativePaintThemes(CustomCarPack pack,Action<bool,string> check,StringBuilder report)
    {
        string managed=@"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed";
        ResolveEventHandler resolver=(s,e)=>{string path=Path.Combine(managed,new AssemblyName(e.Name).Name+".dll");return File.Exists(path)?Assembly.LoadFrom(path):null;};
        AppDomain.CurrentDomain.AssemblyResolve+=resolver;
        try
        {
            var native=Assembly.LoadFrom(Path.Combine(managed,"Assembly-CSharp.dll"));
            var themeType=native.GetType("DV.Customization.Paint.PaintTheme",true);
            var substitutionType=themeType.GetNestedType("Substitution");
            var setType=native.GetType("DV.Customization.Paint.TrainCarPaint+MaterialSet",true);
            var refType=native.GetType("DV.Customization.Paint.TrainCarPaint+RendererMaterialReplacement",true);
            check(pack.PaintSubstitutions.Select(p=>p.Paint).OrderBy(p=>p).SequenceEqual(new[]{"DVRT","DVRT_New"}),"native pack exposes DVRT and DVRT New, independently of Skin Manager");
            foreach(var definition in pack.PaintSubstitutions)
            {
                var theme=ScriptableObject.CreateInstance(themeType);var values=Array.CreateInstance(substitutionType,definition.Substitutions.Length);
                for(int i=0;i<values.Length;i++){var row=Activator.CreateInstance(substitutionType);substitutionType.GetField("original",BF).SetValue(row,definition.Substitutions[i].Original);substitutionType.GetField("substitute",BF).SetValue(row,definition.Substitutions[i].Substitute);values.SetValue(row,i);}
                themeType.GetField("substitutions",BF).SetValue(theme,values);
                foreach(var car in pack.Cars)
                {
                    var roots=car.liveries.Single().AllPrefabs.Select(p=>Object.Instantiate(p)).ToArray();
                    foreach(var root in roots)
                    foreach(var paint in root.GetComponents<TrainCarPaintProxy>())
                    {
                        check(paint.CurrentTheme=="DVRT_New",car.id+" "+paint.targetArea+" starts with the clean-blue native theme");
                        foreach(var set in paint.Sets)
                        {
                            set.AfterImport();var original=set.OriginalMaterial;
                            check((bool)themeType.GetMethod("HasSubstituteFor").Invoke(theme,new object[]{original}),definition.Paint+" supports "+car.id+" "+original.name+" using native theme lookup");
                            object[] args={original,null};check((bool)themeType.GetMethod("TryGetSubstitute").Invoke(theme,args),definition.Paint+" resolves its native material substitution");
                            var substitute=(Material)substitutionType.GetField("substitute",BF).GetValue(args[1]);
                            var instance=Activator.CreateInstance(setType);var references=Array.CreateInstance(refType,set.Replacements.Length);
                            for(int i=0;i<references.Length;i++)references.SetValue(Activator.CreateInstance(refType,new object[]{set.Replacements[i].Renderer,set.Replacements[i].MaterialIndex}),i);
                            setType.GetField("renderers",BF).SetValue(instance,references);setType.GetMethod("ApplyMaterial").Invoke(instance,new object[]{substitute});
                            check(set.Replacements.All(r=>r.Renderer.sharedMaterials[r.MaterialIndex]==substitute),definition.Paint+" actual game replacement reaches every "+car.id+" "+paint.targetArea+" LOD slot");
                            check(substitute==PaintFinishMaterial(pack,original.name=="5AT_cab_surface"?"cab":car.id==Loco.Id?"engine":"tender",definition.Paint=="DVRT"),definition.Paint+" selects the requested exterior finish and retains cab art");
                            setType.GetMethod("ApplyMaterial").Invoke(instance,new object[]{original});
                            check(set.Replacements.All(r=>r.Renderer.sharedMaterials[r.MaterialIndex]==original),car.id+" repaint can return all native slots to the original DVRT material");
                        }
                    }
                    foreach(var root in roots)Object.DestroyImmediate(root);
                }
                Object.DestroyImmediate(theme);
            }
            report.AppendLine("Native PaintTheme lookup and TrainCarPaint.MaterialSet.ApplyMaterial executed from the installed game assembly; no Skin Manager assembly loaded.");
        }
        finally{AppDomain.CurrentDomain.AssemblyResolve-=resolver;}
    }
    public static void ReviewTenderSides()
    {
        string output=Environment.GetEnvironmentVariable("PROTO_CHECK_OUT");Directory.CreateDirectory(output);
        bool baseline=Environment.GetEnvironmentVariable("PROTO_TENDER_SIDE_BASELINE")=="1";
        var report=new StringBuilder();int checks=0,failures=0;
        Action<bool,string> check=(ok,label)=>{checks++;report.AppendLine((ok?"PASS ":"FAIL ")+label);if(!ok)failures++;};
        try
        {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            var bundle=AssetBundle.LoadFromFile(Environment.GetEnvironmentVariable("PROTO_REVIEW_BUNDLE"));
            var pack=bundle.LoadAllAssets<CustomCarPack>().Single();pack.AfterImport();var variant=pack.Cars.Single(c=>c.id==Tender.Id).liveries.Single();
            var roots=variant.AllPrefabs.Select(p=>Object.Instantiate(p)).ToArray();
            foreach(var root in roots){root.transform.position=Tender.Origin+Vector3.back*TenderStandOff;foreach(var t in root.GetComponentsInChildren<Transform>(true))if(t.name.StartsWith("[car plate anchor"))foreach(var r in t.GetComponentsInChildren<Renderer>(true))r.enabled=false;}
            foreach(var ps in Object.FindObjectsOfType<ParticleSystem>())ps.gameObject.SetActive(false);
            var meshes=roots.SelectMany(r=>r.GetComponentsInChildren<MeshFilter>(true)).Where(m=>m.name=="tender_body" || (m.name.StartsWith("Visual LOD") && m.transform.parent.name=="tender_body")).ToDictionary(m=>m,m=>m.sharedMesh);
            check(meshes.Count==3,"tender side correction covers all three LODs");
            foreach(var pair in meshes)
            {
                var ids=TenderSideVertices(pair.Value,pair.Key.transform);var normals=pair.Value.normals;
                float error=ids.Max(i=>Vector3.Angle(pair.Key.transform.TransformDirection(normals[i]),Vector3.right*Mathf.Sign(pair.Key.transform.TransformPoint(pair.Value.vertices[i]).x)));
                int beads=TenderBeadTriangles(pair.Value,pair.Key.transform);report.AppendLine(pair.Key.name+" bead triangles="+beads+"; flat-panel vertices="+ids.Count+"; maximum normal deviation="+error.ToString("F4"));
                check(baseline?beads>0:beads==0,pair.Key.name+(baseline?" reproduces unwanted raised beads":" contains no unwanted raised beads"));
                check(baseline?error>1:error<.05f,pair.Key.name+(baseline?" reproduces uneven flat-panel normals":" flat-panel shading is planar"));
                check(TenderGoldFaces(pair.Value,pair.Key.transform).Length>0,pair.Key.name+" intended gold-lining faces remain");
            }
            var renderers=roots.SelectMany(r=>r.GetComponentsInChildren<Renderer>(true)).ToDictionary(r=>r,r=>r.sharedMaterials);TenderReviewLight();
            foreach(string stage in baseline?new[]{"Before","WithoutBeads","PlanarNormals"}:new[]{"Final"})
            {
                foreach(var pair in meshes)
                {
                    if(stage=="WithoutBeads" || stage=="PlanarNormals")
                    {
                        int removed,corrected;var mesh=CleanTenderSides(pair.Value,pair.Key.transform,true,stage=="PlanarNormals",out removed,out corrected);pair.Key.sharedMesh=mesh;
                        check(mesh.vertices.SequenceEqual(pair.Value.vertices),stage+" "+pair.Key.name+" vertex positions unchanged");
                        check(TenderGoldFaces(mesh,pair.Key.transform).SequenceEqual(TenderGoldFaces(pair.Value,pair.Key.transform)),stage+" "+pair.Key.name+" gold strip triangles retained");
                        for(int channel=0;channel<8;channel++){var a=new List<Vector4>();var b=new List<Vector4>();mesh.GetUVs(channel,a);pair.Value.GetUVs(channel,b);check(a.SequenceEqual(b),stage+" "+pair.Key.name+" UV"+channel+" retained");}
                    }
                }
                foreach(string surface in new[]{"Painted","Constant"})
                {
                    var replacements=new Dictionary<Material,Material>();
                    if(surface=="Constant")foreach(var m in renderers.Values.SelectMany(m=>m).Where(m=>m && m.name=="5AT_tender_surface").Distinct()){
                        var clone=new Material(m);clone.SetTexture("_MainTex",null);clone.SetTexture("_BumpMap",null);clone.SetTexture("_MetallicGlossMap",null);clone.SetTexture("_OcclusionMap",null);clone.DisableKeyword("_NORMALMAP");clone.DisableKeyword("_METALLICGLOSSMAP");clone.SetColor("_Color",new Color(.059f,.153f,.322f));clone.SetFloat("_Glossiness",.62f);clone.SetFloat("_Metallic",.1f);replacements[m]=clone;
                    }
                    foreach(var pair in renderers)pair.Key.sharedMaterials=pair.Value.Select(m=>m && replacements.ContainsKey(m)?replacements[m]:m).ToArray();
                    for(int lod=0;lod<3;lod++)
                    {
                        foreach(var group in Object.FindObjectsOfType<LODGroup>())group.ForceLOD(lod);
                        Capture(Path.Combine(output,stage+"_"+surface+"_right_LOD"+lod+".png"),new Vector3(6,4.7f,-6),new Vector3(0,2.6f,-8.7f),2.4f);
                        Capture(Path.Combine(output,stage+"_"+surface+"_left_LOD"+lod+".png"),new Vector3(-6,4.7f,-6),new Vector3(0,2.6f,-8.7f),2.4f);
                    }
                    foreach(var pair in renderers)pair.Key.sharedMaterials=pair.Value;foreach(var clone in replacements.Values)Object.DestroyImmediate(clone);
                }
                foreach(var pair in meshes){if(pair.Key.sharedMesh!=pair.Value)Object.DestroyImmediate(pair.Key.sharedMesh);pair.Key.sharedMesh=pair.Value;}
            }
            foreach(var root in roots)Object.DestroyImmediate(root);
            if(baseline)
            {
                check(pack.PaintSubstitutions.Length==1 && pack.PaintSubstitutions[0].Paint=="DVRT","0.2.8 reproduces only one registered native paint theme");
                check(pack.PaintSubstitutions[0].Substitutions.All(p=>p.Original==p.Substitute),"0.2.8 has no native blue-to-black substitution");
            }
            else CheckNativePaintThemes(pack,check,report);
            bundle.Unload(true);
        }
        catch(Exception e){failures++;report.AppendLine("EXCEPTION "+e);}
        report.AppendLine("Checks: "+checks+"; failures: "+failures);File.WriteAllText(Path.Combine(output,"checks.txt"),report.ToString());EditorApplication.Exit(failures==0?0:1);
    }
}
