// Brings the sheets made by paint/paint.py into the project and wires the three finishes: DVRT, DVRT_New and Null (the game's primer).
using System;using System.Collections.Generic;using System.IO;using System.Linq;
using UnityEditor;using UnityEngine;using CCL.Types;

public static class W13Paint
{
    const string C="Assets/Wardale5AT/Content/",Dir=C+"Textures/W13/";
    static readonly string[] Finish={"DVRT","DVRT_New","Null"};
    static readonly string[,] Mats={{"-3068308969801765306/5AT_engine_surface","9042075085137641170/5AT_engine_surface","1979917158558990917/SOL_Sandblasted_engine"},{"237305844346663770/5AT_tender_surface","1723231112034213603/5AT_tender_surface","-5464497577512589682/SOL_Sandblasted_tender"},{"4527315155214254525/5AT_cab_surface","W13 DVRT_New/5AT_cab_surface","W13 Null/5AT_cab_surface"}};
    static readonly string[] Sheet={"engine","tender","cab"};
    static Texture2D Bring(string from,string to,TextureImporterType type,bool colour)
    {
        Directory.CreateDirectory(Path.GetDirectoryName(to));bool same=File.Exists(to)&&File.ReadAllBytes(to).SequenceEqual(File.ReadAllBytes(from));if(!same){File.Copy(from,to,true);AssetDatabase.ImportAsset(to,ImportAssetOptions.ForceUpdate);}
        var i=(TextureImporter)AssetImporter.GetAtPath(to);var s=i.GetDefaultPlatformTextureSettings();
        if(i.textureType!=type||i.sRGBTexture!=colour||s.format!=TextureImporterFormat.BC7||i.anisoLevel!=8||i.isReadable){i.textureType=type;i.sRGBTexture=colour;i.mipmapEnabled=true;i.anisoLevel=8;i.isReadable=false;i.maxTextureSize=2048;i.wrapMode=TextureWrapMode.Repeat;s.maxTextureSize=2048;s.format=TextureImporterFormat.BC7;s.compressionQuality=50;i.SetPlatformTextureSettings(s);i.SaveAndReimport();}
        return AssetDatabase.LoadAssetAtPath<Texture2D>(to);
    }
    /// W13_PAINTS=folder with DVRT, DVRT_New and Null inside
    public static void Apply(string folder)
    {
        for(int s=0;s<3;s++)for(int f=0;f<3;f++){
            string path=C+"Materials/"+Mats[s,f]+".mat";var m=AssetDatabase.LoadAssetAtPath<Material>(path);if(!m){Directory.CreateDirectory(Path.GetDirectoryName(path));AssetDatabase.Refresh();m=new Material(AssetDatabase.LoadAssetAtPath<Material>(C+"Materials/"+Mats[s,0]+".mat"));AssetDatabase.CreateAsset(m,path);}
            string n="5AT_"+Sheet[s]+"_",a=folder+"/"+Finish[f]+"/"+n,b=Dir+Finish[f]+"/"+n;      // the texture names stay as they were: skins find their sheet by name
            m.SetTexture("_MainTex",Bring(a+"albedo.png",b+"albedo.png",TextureImporterType.Default,true));m.SetTexture("_MetallicGlossMap",Bring(a+"metallic.png",b+"metallic.png",TextureImporterType.Default,false));m.SetTexture("_BumpMap",Bring(a+"normal.png",b+"normal.png",TextureImporterType.NormalMap,false));
            m.EnableKeyword("_METALLICGLOSSMAP");m.EnableKeyword("_NORMALMAP");m.SetFloat("_GlossMapScale",1);m.SetFloat("_BumpScale",1);m.SetColor("_Color",Color.white);
            if(m.HasProperty("_DetailNormalMapScale"))m.SetFloat("_DetailNormalMapScale",f==0?.8f:f==1?.15f:.5f);EditorUtility.SetDirty(m);
        }
        var pack=W13Look.Pack;for(int f=0;f<3;f++){
            var p=pack.PaintSubstitutions.Single(q=>q.Paint==Finish[f]);p.Substitutions=Enumerable.Range(0,3).Select(s=>new PaintSubstitutions.Substitution{Original=AssetDatabase.LoadAssetAtPath<Material>(C+"Materials/"+Mats[s,0]+".mat"),Substitute=AssetDatabase.LoadAssetAtPath<Material>(C+"Materials/"+Mats[s,f]+".mat")}).ToArray();
            p.OnValidate();EditorUtility.SetDirty(p);
        }
        Reach();AssetDatabase.SaveAssets();Debug.Log("W13PAINT applied");
    }
    /// Every painted surface goes on its paint list. In 1.2 the front casing, the heater casings and the cubby lamp knob were on none, so no can or spray changed them.
    static void Reach()
    {
        foreach(var c in W13Look.Pack.Cars)foreach(var v in c.liveries)foreach(var g in v.AllPrefabs.Where(x=>x&&!x.name.Contains("exploded")).Distinct()){
            string path=AssetDatabase.GetAssetPath(g);var root=PrefabUtility.LoadPrefabContents(path);bool changed=false;
            foreach(var p in root.GetComponentsInChildren<CCL.Types.Proxies.Customization.TrainCarPaintProxy>(true))foreach(var s in p.Sets){
                s.AfterImport();var all=root.GetComponentsInChildren<Renderer>(true).SelectMany(r=>r.sharedMaterials.Select((m,i)=>new{r,m,i})).Where(q=>q.m==s.OriginalMaterial).Select(q=>new CCL.Types.Proxies.Customization.MaterialSet.RendererMaterialReplacement{Renderer=q.r,MaterialIndex=q.i}).ToArray();
                if(all.Length!=s.Replacements.Length){Debug.Log("W13PAINT "+g.name+" "+s.OriginalMaterial.name+" "+s.Replacements.Length+" -> "+all.Length);s.Replacements=all;s.OnValidate();changed=true;}}
            if(changed)PrefabUtility.SaveAsPrefabAsset(root,path);PrefabUtility.UnloadPrefabContents(root);}
    }
    /// Which finish each prefab starts in, and any painted surface that no paint list reaches.
    public static void Report()
    {
        foreach(var c in W13Look.Pack.Cars)foreach(var v in c.liveries)foreach(var g in v.AllPrefabs.Where(x=>x).Distinct()){
            var reach=new HashSet<string>();var originals=new HashSet<Material>();foreach(var p in g.GetComponentsInChildren<CCL.Types.Proxies.Customization.TrainCarPaintProxy>(true)){
                foreach(var s in p.Sets){s.AfterImport();originals.Add(s.OriginalMaterial);foreach(var r in s.Replacements)if(r.Renderer)reach.Add(r.Renderer.GetInstanceID()+"/"+r.MaterialIndex);}
                Debug.Log("W13PAINT "+g.name+" "+p.targetArea+" starts in "+p.CurrentTheme+": "+string.Join(", ",p.Sets.Select(s=>(s.OriginalMaterial?s.OriginalMaterial.name:"none")+" on "+s.Replacements.Length).ToArray()));}
            var miss=new List<string>();foreach(var r in g.GetComponentsInChildren<Renderer>(true)){var m=r.sharedMaterials;for(int i=0;i<m.Length;i++)if(m[i]&&m[i].name.EndsWith("_surface")&&!reach.Contains(r.GetInstanceID()+"/"+i))miss.Add(r.name+" in "+r.transform.parent.name+" ("+m[i].name+")");}
            Debug.Log("W13PAINT "+g.name+" not reached "+miss.Count+": "+string.Join("; ",miss.Take(8).ToArray()));}
    }
    public static void Run(){int code=0;try{Report();string f=Environment.GetEnvironmentVariable("W13_PAINTS");if(!string.IsNullOrEmpty(f))Apply(f);}catch(Exception e){code=1;Debug.LogException(e);}EditorApplication.Exit(code);}
}
