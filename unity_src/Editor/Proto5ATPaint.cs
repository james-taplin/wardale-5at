// Editor-only UV finishing and native CCL paint registration. No runtime patch.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using CCL.Types.Proxies.Customization;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    [Serializable] class FittingUVFace { public string group, part; public int face; public Vector2[] uv; }
    [Serializable] class FittingUVManifest { public List<FittingUVFace> faces = new List<FittingUVFace>(); }

    static Material PaintAtlas(string group) => AssetDatabase.FindAssets("t:Material",new[]{"Assets/5AT/Models"})
        .Select(AssetDatabase.GUIDToAssetPath).Select(AssetDatabase.LoadAssetAtPath<Material>)
        .Single(m=>m.name=="5AT_"+group+"_surface");

    static void BuildPaintSupport()
    {
        Section("4K surfaces, final fitting UVs and native paint material sets");
        var manifest=new FittingUVManifest();
        string stamp=OutPath("textures/fitting_uv_stamp.json");bool initialise=!File.Exists(stamp);
        var counters=new Dictionary<string,int>{{"engine",0},{"tender",0},{"cab",0}};
        var images=new Dictionary<string,Texture2D>();
        if(initialise)foreach(var group in counters.Keys)
            foreach(var channel in new[]{"albedo","metallic","normal"})
            {
                var image=new Texture2D(2,2,TextureFormat.RGBA32,false,channel!="albedo");
                image.LoadImage(File.ReadAllBytes(OutPath("textures/5AT_"+group+"_"+channel+".png")));
                if(image.width!=4096||image.height!=4096)throw new Exception("Base skin must be 4K: "+group+" "+channel);
                images[group+"_"+channel]=image;
            }
        foreach(var car in new[]{Loco,Tender})
        foreach(var suffix in new[]{"_template","_interior","_interactables"})
        {
            string path=car.Folder+"/"+car.Id+suffix+".prefab";
            if(!File.Exists(path))continue;
            var root=PrefabUtility.LoadPrefabContents(path);
            try
            {
                foreach(var filter in root.GetComponentsInChildren<MeshFilter>(true).OrderBy(f=>AnimationUtility.CalculateTransformPath(f.transform,root.transform)))
                {
                    var renderer=filter.GetComponent<MeshRenderer>();
                    if(!renderer||filter.sharedMesh.name!="Cube")continue;
                    var original=renderer.sharedMaterial;
                    if(!original||!new[]{"paint_black","steel_dark","rubber"}.Contains(original.name))continue;
                    bool seal=AnimationUtility.CalculateTransformPath(filter.transform,root.transform).Contains("side window seals");
                    string group=seal?"cab":car.Tender?"tender":"engine";
                    int slot=counters[group]++;
                    if(slot>=16)throw new Exception("Reserved fitting UV strip full: "+group);
                    var mesh=Object.Instantiate(filter.sharedMesh);mesh.name="PaintUV_"+group+"_"+slot;
                    var normals=mesh.normals;var uv=mesh.uv;
                    for(int face=0;face<6;face++)
                    {
                        // Six independent faces per part, 4 px padding inside each cell.
                        var min=new Vector2(slot/16f+4f/4096f,.875f+face/48f+4f/4096f);
                        var size=new Vector2(1f/16f-8f/4096f,1f/48f-8f/4096f);
                        for(int i=0;i<uv.Length;i++)
                        {
                            var n=normals[i];int axis=Mathf.Abs(n.x)>.5f?(n.x>0?0:1):Mathf.Abs(n.y)>.5f?(n.y>0?2:3):(n.z>0?4:5);
                            if(axis==face)uv[i]=min+Vector2.Scale(uv[i],size);
                        }
                        manifest.faces.Add(new FittingUVFace{group=group,part=car.Id+"/"+AnimationUtility.CalculateTransformPath(filter.transform,root.transform),face=face,
                            uv=new[]{min,min+new Vector2(size.x,0),min+size,min+new Vector2(0,size.y)}});
                        if(initialise)foreach(var channel in new[]{"albedo","metallic","normal"})
                        {
                            var col=channel=="normal"?new Color(.5f,.5f,1,1):channel=="metallic"?
                                new Color(original.HasProperty("_Metallic")?original.GetFloat("_Metallic"):0,0,0,original.HasProperty("_Glossiness")?original.GetFloat("_Glossiness"):.25f):original.color;
                            int x=slot*256,y=3584+(int)(face*4096f/48f),height=(int)((face+1)*4096f/48f)-(int)(face*4096f/48f);
                            images[group+"_"+channel].SetPixels(x,y,256,height,Enumerable.Repeat(col,256*height).ToArray());
                        }
                    }
                    mesh.uv=uv;mesh.RecalculateTangents();
                    AssetDatabase.CreateAsset(mesh,Work+"/"+mesh.name+".asset");filter.sharedMesh=mesh;renderer.sharedMaterial=PaintAtlas(group);
                }
                foreach(var old in root.GetComponents<TrainCarPaintProxy>())Object.DestroyImmediate(old);
                foreach(int area in new[]{0,1})
                {
                    var materials=area==0?new[]{PaintAtlas(car.Tender?"tender":"engine")}:car.Tender?new Material[0]:new[]{PaintAtlas("cab")};
                    if(materials.Length==0)continue;
                    // Keep both targets on the template even when their renderers live
                    // in the separately loaded interior. DV forwards theme changes.
                    var paint=root.AddComponent<TrainCarPaintProxy>();paint.CurrentTheme="DVRT_New";
                    paint.targetArea=(TrainCarPaintProxy.Target)area;
                    foreach(var material in materials)
                    {
                        var set=root.AddComponent<MaterialSet>();set.OriginalMaterial=material;
                        set.Replacements=root.GetComponentsInChildren<Renderer>(true)
                            .SelectMany(r=>r.sharedMaterials.Select((m,i)=>new{r,m,i})).Where(x=>x.m==material)
                            .Select(x=>new MaterialSet.RendererMaterialReplacement{Renderer=x.r,MaterialIndex=x.i}).ToArray();
                        set.OnValidate();paint.Sets.Add(set);
                        if(set.Replacements.Any(x=>x.Renderer.sharedMaterials[x.MaterialIndex]!=material))throw new Exception("Paint slot mismatch");
                        Line("Paint "+car.Id+suffix+" "+paint.targetArea+" "+material.name+": "+set.Replacements.Length+" material slots including LODs");
                    }
                }
                PrefabUtility.SaveAsPrefabAsset(root,path);
            }
            finally{PrefabUtility.UnloadPrefabContents(root);}
        }
        foreach(var entry in images)
        {
            byte[] bytes=entry.Value.EncodeToPNG();string filename="5AT_"+entry.Key+".png";
            File.WriteAllBytes(OutPath("textures/"+filename),bytes);
            string asset="Assets/5AT/Textures/"+filename;File.WriteAllBytes(asset,bytes);
            AssetDatabase.ImportAsset(asset,ImportAssetOptions.ForceUpdate);Object.DestroyImmediate(entry.Value);
        }
        string layout=JsonUtility.ToJson(manifest,true);
        if(!initialise&&File.ReadAllText(stamp)!=layout)throw new Exception("Published fitting UV assignment changed. Rebuild and republish the UV kit explicitly before using this layout.");
        File.WriteAllText(Path.Combine(outDir,"fitting_uv_layout.json"),layout);
        File.WriteAllText(stamp,layout);
        // Register the clean supplied artwork as native DVRT New paint.
        // Other native themes need their own 5AT artwork; no stock UVs are reused.
        var substitutions=ScriptableObject.CreateInstance<CCL.Types.PaintSubstitutions>();substitutions.Paint="DVRT_New";
        substitutions.Substitutions=new[]{"engine","tender","cab"}.Select(g=>new CCL.Types.PaintSubstitutions.Substitution{Original=PaintAtlas(g),Substitute=PaintAtlas(g)}).ToArray();
        substitutions.OnValidate();AssetDatabase.CreateAsset(substitutions,Work+"/5AT_BasePaint.asset");
        var pack=AssetDatabase.FindAssets("t:CustomCarPack",new[]{Loco.Folder}).Select(AssetDatabase.GUIDToAssetPath)
            .Select(AssetDatabase.LoadAssetAtPath<CCL.Types.CustomCarPack>).Single();
        pack.PaintSubstitutions=new[]{substitutions};EditorUtility.SetDirty(pack);
        Line("Native DVRT New base paint registered; independent exterior/interior targets. Fitting faces: "+manifest.faces.Count);
    }
}
