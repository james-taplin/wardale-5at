// Brings the sheets made by paint/paint.py and paint/adopt.py into the project and wires the game's five paints: DVRT, DVRT_New, Null (primer), Relic ("Demo. New") and Relic_Rusty ("Demo. Old").
using System;using System.Collections.Generic;using System.IO;using System.Linq;
using UnityEditor;using UnityEngine;using CCL.Types;

public static class W13Paint
{
    const string C="Assets/Wardale5AT/Content/",Dir=C+"Textures/W13/";
    static readonly string[] Finish={"DVRT","DVRT_New","Null","Relic","Relic_Rusty"};
    const string Plain=C+"Textures/-8673411132993821156/5AT098_detail_albedo.asset";   // an even grey: no fine layer
    static readonly string[,] Mats={{"-3068308969801765306/5AT_engine_surface","9042075085137641170/5AT_engine_surface","1979917158558990917/SOL_Sandblasted_engine","W13 Relic/5AT_engine_surface","W13 Relic_Rusty/5AT_engine_surface"},{"237305844346663770/5AT_tender_surface","1723231112034213603/5AT_tender_surface","-5464497577512589682/SOL_Sandblasted_tender","W13 Relic/5AT_tender_surface","W13 Relic_Rusty/5AT_tender_surface"},{"4527315155214254525/5AT_cab_surface","W13 DVRT_New/5AT_cab_surface","W13 Null/5AT_cab_surface","W13 Relic/5AT_cab_surface","W13 Relic_Rusty/5AT_cab_surface"}};
    static readonly string[] Sheet={"engine","tender","cab"};
    static Texture2D Bring(string from,string to,TextureImporterType type,bool colour)
    {
        Directory.CreateDirectory(Path.GetDirectoryName(to));bool same=File.Exists(to)&&File.ReadAllBytes(to).SequenceEqual(File.ReadAllBytes(from));if(!same){File.Copy(from,to,true);AssetDatabase.ImportAsset(to,ImportAssetOptions.ForceUpdate);}
        var i=(TextureImporter)AssetImporter.GetAtPath(to);var s=i.GetDefaultPlatformTextureSettings();
        if(i.textureType!=type||i.sRGBTexture!=colour||s.format!=TextureImporterFormat.BC7||i.anisoLevel!=8||i.isReadable){i.textureType=type;i.sRGBTexture=colour;i.mipmapEnabled=true;i.anisoLevel=8;i.isReadable=false;i.maxTextureSize=2048;i.wrapMode=TextureWrapMode.Repeat;s.maxTextureSize=2048;s.format=TextureImporterFormat.BC7;s.compressionQuality=50;i.SetPlatformTextureSettings(s);i.SaveAndReimport();}
        return AssetDatabase.LoadAssetAtPath<Texture2D>(to);
    }
    // How strong the fine layer of chips and scratches lies on each paint: worn ones and primer carry it, new ones stay smooth.
    static readonly float[] Fine={.4f,.15f,.3f,.15f,.9f};static bool Smooth(int f){return f==1||f==3;}
    /// W13_PAINTS=folder with one folder for each paint inside; a paint without a folder is left as it is
    public static void Apply(string folder)
    {
        for(int s=0;s<3;s++)for(int f=0;f<Finish.Length;f++){
            if(!Directory.Exists(folder+"/"+Finish[f]))continue;
            string path=C+"Materials/"+Mats[s,f]+".mat";var m=AssetDatabase.LoadAssetAtPath<Material>(path);if(!m){Directory.CreateDirectory(Path.GetDirectoryName(path));AssetDatabase.Refresh();m=new Material(AssetDatabase.LoadAssetAtPath<Material>(C+"Materials/"+Mats[s,Smooth(f)?1:0]+".mat"));AssetDatabase.CreateAsset(m,path);}
            string n="5AT_"+Sheet[s]+"_",a=folder+"/"+Finish[f]+"/"+n,b=Dir+Finish[f]+"/"+n;      // the texture names stay as they were: skins find their sheet by name
            m.SetTexture("_MainTex",Bring(a+"albedo.png",b+"albedo.png",TextureImporterType.Default,true));m.SetTexture("_MetallicGlossMap",Bring(a+"metallic.png",b+"metallic.png",TextureImporterType.Default,false));m.SetTexture("_BumpMap",Bring(a+"normal.png",b+"normal.png",TextureImporterType.NormalMap,false));
            m.EnableKeyword("_METALLICGLOSSMAP");m.EnableKeyword("_NORMALMAP");m.SetFloat("_GlossMapScale",1);m.SetFloat("_BumpScale",1);m.SetColor("_Color",Color.white);
            if(s<2&&!Smooth(f)){       // worn paint and primer carry a fine layer of chips and scratches, as the game's own locos do: 1.7 m to the picture on both sheets. The new finish stays smooth.
                m.SetTexture("_DetailAlbedoMap",f!=2?Bring(folder+"/oldpaint_a.png",Dir+"oldpaint_a.png",TextureImporterType.Default,true):AssetDatabase.LoadAssetAtPath<Texture2D>(Plain));m.SetTexture("_DetailNormalMap",Bring(folder+"/oldpaint_n.png",Dir+"oldpaint_n.png",TextureImporterType.NormalMap,false));
                m.SetTextureScale("_DetailAlbedoMap",Vector2.one*(s==0?12f:7.4f));}
            if(m.HasProperty("_DetailNormalMapScale"))m.SetFloat("_DetailNormalMapScale",Fine[f]);EditorUtility.SetDirty(m);
        }
        Bare();var pack=W13Look.Pack;for(int f=0;f<Finish.Length;f++){
            var p=pack.PaintSubstitutions.SingleOrDefault(q=>q.Paint==Finish[f]);if(!p&&!Directory.Exists(folder+"/"+Finish[f]))continue;
            if(!p){string at=C+"Configuration/W13 "+Finish[f];Directory.CreateDirectory(at);AssetDatabase.Refresh();p=ScriptableObject.CreateInstance<PaintSubstitutions>();p.Paint=Finish[f];AssetDatabase.CreateAsset(p,at+"/5AT_"+Finish[f]+"_Paint.asset");pack.PaintSubstitutions=pack.PaintSubstitutions.Concat(new[]{p}).ToArray();EditorUtility.SetDirty(pack);}
            p.Substitutions=Enumerable.Range(0,3).Select(s=>new PaintSubstitutions.Substitution{Original=AssetDatabase.LoadAssetAtPath<Material>(C+"Materials/"+Mats[s,0]+".mat"),Substitute=AssetDatabase.LoadAssetAtPath<Material>(C+"Materials/"+Mats[s,f]+".mat")}).Concat(Finish[f]=="Relic_Rusty"?Rotten():new PaintSubstitutions.Substitution[0]).ToArray();
            p.OnValidate();EditorUtility.SetDirty(p);
        }
        Reach();AssetDatabase.SaveAssets();Debug.Log("W13PAINT applied");
    }
    /// Frames, bogies, buffers and other outside parts that no paint covers. In 1.2 each was one flat near-black; they now share one shader that gives them uneven old black, track dust and a little rust, and needs no picture.
    static void Bare()
    {
        var shader=Shader.Find("5AT/Matte Underframe Geometry AO");
        foreach(var q in new[]{      // material, colour, dust, rust, metal, smoothness
            new object[]{"5AT_underframe_matte",new Color32(40,40,40,255),.55f,.22f,.05f,.22f},new object[]{"5AT_brake_shoe_native",new Color32(50,47,44,255),.35f,.40f,.10f,.14f},new object[]{"Buffer",new Color32(33,33,33,255),.20f,.06f,.20f,.46f},
            new object[]{"5AT098_cast_painted_steel",new Color32(38,38,39,255),.45f,.08f,.05f,.30f},new object[]{"5AT098_generator_and_conduit_paint",new Color32(38,38,39,255),.45f,.08f,.05f,.30f},new object[]{"5AT124 inner well dark grey",new Color32(34,33,32,255),.55f,.25f,.02f,.12f},
            new object[]{"5AT124 black plastic treads",new Color32(30,30,30,255),.55f,.05f,0f,.14f},new object[]{"098_satin_steel_fittings",new Color32(64,64,63,255),.35f,.08f,.40f,.42f}}){
            int n=0;foreach(var g in AssetDatabase.FindAssets("t:Material",new[]{C+"Materials"})){string at=AssetDatabase.GUIDToAssetPath(g);var m=AssetDatabase.LoadAssetAtPath<Material>(at);if(m.name!=(string)q[0]||at.Contains("Relic_Rusty"))continue;
                m.shader=shader;m.SetColor("_Color",(Color32)q[1]);m.SetFloat("_DustAmount",(float)q[2]);m.SetFloat("_RustAmount",(float)q[3]);m.SetFloat("_Metallic",(float)q[4]);m.SetFloat("_Glossiness",(float)q[5]);m.SetFloat("_GeometryAOStrength",1);m.SetFloat("_GrainScale",180);m.SetColor("_DustColor",new Color32(92,90,83,255));m.SetColor("_RustColor",new Color32(64,45,34,255));EditorUtility.SetDirty(m);n++;}
            if(n==0)throw new Exception("no material "+q[0]);}
    }
    // These parts look the same in every paint but the ruined one, where they rust with the rest: material, colour, dust, rust.
    static readonly object[][] Rot={new object[]{"5AT_underframe_matte",new Color32(62,50,42,255),.75f,1f},new object[]{"5AT_brake_shoe_native",new Color32(70,50,38,255),.45f,1f},new object[]{"5AT098_cast_painted_steel",new Color32(64,50,41,255),.55f,.95f},new object[]{"5AT098_generator_and_conduit_paint",new Color32(64,50,41,255),.55f,.95f},new object[]{"5AT124 inner well dark grey",new Color32(52,43,37,255),.7f,.8f},new object[]{"098_satin_steel_fittings",new Color32(82,68,57,255),.45f,.8f}};
    static Material Plain_(object name){return AssetDatabase.FindAssets("t:Material",new[]{C+"Materials"}).Select(g=>AssetDatabase.GUIDToAssetPath(g)).Where(g=>!g.Contains("Relic_Rusty")).Select(g=>AssetDatabase.LoadAssetAtPath<Material>(g)).Single(m=>m.name==(string)name);}
    static IEnumerable<PaintSubstitutions.Substitution> Rotten()
    {
        foreach(var q in Rot){var m=Plain_(q[0]);string path=C+"Materials/W13 Relic_Rusty/"+q[0]+".mat";var n=AssetDatabase.LoadAssetAtPath<Material>(path);if(!n){n=new Material(m);AssetDatabase.CreateAsset(n,path);}n.shader=m.shader;n.CopyPropertiesFromMaterial(m);
            n.SetColor("_Color",(Color32)q[1]);n.SetFloat("_DustAmount",(float)q[2]);n.SetFloat("_RustAmount",(float)q[3]);n.SetFloat("_Metallic",0);n.SetFloat("_Glossiness",.10f);n.SetColor("_DustColor",new Color32(92,86,76,255));n.SetColor("_RustColor",new Color32(134,80,44,255));EditorUtility.SetDirty(n);
            yield return new PaintSubstitutions.Substitution{Original=m,Substitute=n};}
    }
    /// Every painted surface goes on its paint list. In 1.2 the front casing, the heater casings and the cubby lamp knob were on none, so no can or spray changed them.
    static void Reach()
    {
        foreach(var c in W13Look.Pack.Cars)foreach(var v in c.liveries)foreach(var g in v.AllPrefabs.Where(x=>x&&!x.name.Contains("exploded")).Distinct()){
            string path=AssetDatabase.GetAssetPath(g);var root=PrefabUtility.LoadPrefabContents(path);bool changed=false;
            foreach(var p in root.GetComponentsInChildren<CCL.Types.Proxies.Customization.TrainCarPaintProxy>(true).Where(x=>x.targetArea==CCL.Types.Proxies.Customization.TrainCarPaintProxy.Target.Exterior))foreach(var q in Rot){
                var m=Plain_(q[0]);if(p.Sets.Any(s=>s.OriginalMaterial==m)||!root.GetComponentsInChildren<Renderer>(true).Any(x=>x.sharedMaterials.Contains(m)))continue;var add=p.gameObject.AddComponent<CCL.Types.Proxies.Customization.MaterialSet>();add.OriginalMaterial=m;p.Sets.Add(add);changed=true;}
            foreach(var p in root.GetComponentsInChildren<CCL.Types.Proxies.Customization.TrainCarPaintProxy>(true))foreach(var s in p.Sets){
                s.AfterImport();var all=root.GetComponentsInChildren<Renderer>(true).SelectMany(r=>r.sharedMaterials.Select((m,i)=>new{r,m,i})).Where(q=>q.m==s.OriginalMaterial).Select(q=>new CCL.Types.Proxies.Customization.MaterialSet.RendererMaterialReplacement{Renderer=q.r,MaterialIndex=q.i}).ToArray();
                if(all.Length!=s.Replacements.Length){Debug.Log("W13PAINT "+g.name+" "+s.OriginalMaterial.name+" "+s.Replacements.Length+" -> "+all.Length);s.Replacements=all;s.OnValidate();changed=true;}}
            if(changed)PrefabUtility.SaveAsPrefabAsset(root,path);PrefabUtility.UnloadPrefabContents(root);}
    }
    /// Which paint each prefab starts in, and any painted surface that no paint list reaches.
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
