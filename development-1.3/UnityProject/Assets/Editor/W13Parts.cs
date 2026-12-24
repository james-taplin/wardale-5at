// Brings the shapes made by tools/w13.sh gear into the project: existing meshes get new contents, new meshes get nodes of their own in the prefabs and in the right level of detail.
using System;using System.Collections.Generic;using System.IO;using System.Linq;
using UnityEditor;using UnityEngine;

public static class W13Parts
{
    [Serializable] public class Fresh{public string name,stuff,file,home;public int lod;}
    [Serializable] public class List{public Fresh[] fresh;}
    const string Prefabs="Assets/Wardale5AT/Content/Prefabs/",Meshes="Assets/Wardale5AT/Content/Meshes/W13",Mats="Assets/Wardale5AT/Content/Materials/W13";
    // name, colour, metallic, smoothness, texture (see model/stuff.py), pictures to the metre: the bare metals, wood and leather that no paint covers
    static readonly object[][] Stuff={
        new object[]{"brass",new Color(.60f,.49f,.32f),.85f,.72f,"metal",2f},new object[]{"copper",new Color(.40f,.285f,.225f),.70f,.66f,"metal",2f},new object[]{"steel",new Color(.40f,.395f,.385f),.80f,.58f,"metal",2f},new object[]{"iron",new Color(.17f,.17f,.18f),.35f,.34f,null,1f},
        new object[]{"tread",Color.white,1f,1f,"tread",2f},new object[]{"wood",Color.white,0f,1f,"wood",1f},new object[]{"rubber",new Color(.045f,.045f,.048f),0f,.32f,null,1f},new object[]{"lagging",new Color(.34f,.32f,.28f),0f,.12f,null,1f},
        new object[]{"red",new Color(.36f,.060f,.050f),0f,.50f,null,1f},new object[]{"leather",new Color(.062f,.054f,.050f),0f,.20f,null,1f},new object[]{"cream",new Color(.23f,.225f,.20f),0f,.12f,null,1f},new object[]{"black",new Color(.05f,.05f,.055f),0f,.45f,null,1f}};
    const string Pictures="Assets/Wardale5AT/Content/Textures/W13/";
    static Texture2D Picture(string name)
    {
        string path=Pictures+name+".png";if(!File.Exists(path))return null;var i=(TextureImporter)AssetImporter.GetAtPath(path);if(!i){AssetDatabase.ImportAsset(path);i=(TextureImporter)AssetImporter.GetAtPath(path);}
        var type=name.EndsWith("_n")?TextureImporterType.NormalMap:TextureImporterType.Default;bool colour=name.EndsWith("_a");if(i.textureType!=type||i.sRGBTexture!=colour||i.anisoLevel!=8){i.textureType=type;i.sRGBTexture=colour;i.anisoLevel=8;i.wrapMode=TextureWrapMode.Repeat;i.mipmapEnabled=true;i.SaveAndReimport();}
        return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
    }
    public static Material Of(string name)
    {
        Directory.CreateDirectory(Mats);string path=Mats+"/W13 "+name+".mat";var m=AssetDatabase.LoadAssetAtPath<Material>(path);var s=Stuff.Single(x=>(string)x[0]==name);
        if(!m){m=new Material(Shader.Find("5AT/Standard Geometry AO"));AssetDatabase.CreateAsset(m,path);}
        m.shader=Shader.Find("5AT/Standard Geometry AO");m.SetColor("_Color",(Color)s[1]);m.SetFloat("_Metallic",(float)s[2]);m.SetFloat("_Glossiness",(float)s[3]);m.SetFloat("_GlossMapScale",(float)s[3]);m.SetFloat("_GeometryAOStrength",1);
        string set=(string)s[4];if(set!=null){Texture2D a=Picture(set+"_a"),n=Picture(set+"_n"),g=Picture(set+"_m");m.SetTexture("_MainTex",a);m.SetTextureScale("_MainTex",Vector2.one*(float)s[5]);m.SetTexture("_MetallicGlossMap",g);m.EnableKeyword("_METALLICGLOSSMAP");if(n){m.SetTexture("_BumpMap",n);m.EnableKeyword("_NORMALMAP");}}
        m.enableInstancing=true;EditorUtility.SetDirty(m);return m;
    }
    public static void Import(string json)
    {
        WardaleSourceTools.ImportModelAt(json);var list=JsonUtility.FromJson<List>(File.ReadAllText(json)).fresh??new Fresh[0];string dir=Path.GetDirectoryName(json);if(list.Length==0)return;
        Directory.CreateDirectory(Meshes);AssetDatabase.Refresh();var edits=new List<string>();
        foreach(var f in list){string path=Meshes+"/"+f.name+" "+f.lod+".asset";if(!AssetDatabase.LoadAssetAtPath<Mesh>(path))AssetDatabase.CreateAsset(new Mesh{name=f.name+" "+f.lod},path);edits.Add("{\"guid\":\""+AssetDatabase.AssetPathToGUID(path)+"\",\"file\":\""+f.file+"\"}");}
        AssetDatabase.SaveAssets();string more=Path.Combine(dir,"fresh-import.json");File.WriteAllText(more,"{\"meshes\":["+string.Join(",",edits.ToArray())+"]}");WardaleSourceTools.ImportModelAt(more);
        foreach(var home in list.Where(f=>f.home!="mesh").GroupBy(f=>f.home)){string path=Prefabs+home.Key+".prefab";var root=PrefabUtility.LoadPrefabContents(path);
            try{var holder=root.transform.Find("W13 details");if(!holder){holder=new GameObject("W13 details").transform;holder.SetParent(root.transform,false);holder.gameObject.layer=root.transform.childCount>1?root.transform.GetChild(0).gameObject.layer:root.layer;}
                foreach(Transform old in holder.Cast<Transform>().ToArray())UnityEngine.Object.DestroyImmediate(old.gameObject);   // the list is always complete: what it no longer names is gone
                var group=root.GetComponent<LODGroup>();var lods=group?group.GetLODs():null;if(lods!=null)for(int i=0;i<lods.Length;i++)lods[i].renderers=lods[i].renderers.Where(x=>x).ToArray();
                foreach(var f in home){var g=new GameObject(f.name+" LOD"+f.lod);g.transform.SetParent(holder,false);g.layer=holder.gameObject.layer;g.AddComponent<MeshFilter>().sharedMesh=AssetDatabase.LoadAssetAtPath<Mesh>(Meshes+"/"+f.name+" "+f.lod+".asset");var r=g.AddComponent<MeshRenderer>();r.sharedMaterial=Of(f.stuff);
                    if(lods!=null)lods[f.lod].renderers=lods[f.lod].renderers.Where(x=>x).Concat(new Renderer[]{r}).ToArray();}
                if(lods!=null)group.SetLODs(lods);PrefabUtility.SaveAsPrefabAsset(root,path);}finally{PrefabUtility.UnloadPrefabContents(root);}
        }
        var kept=new HashSet<string>(list.Select(f=>f.name+" "+f.lod));foreach(var path in Directory.GetFiles(Meshes,"* ?.asset").Select(q=>q.Replace('\\','/')).Where(q=>!kept.Contains(Path.GetFileNameWithoutExtension(q))).ToArray()){AssetDatabase.DeleteAsset(path);Debug.Log("W13 parts: gone "+path);}
        if(list.Any(f=>f.name=="Smokebox lens"))Lens();
        AssetDatabase.SaveAssets();Debug.Log("W13 parts: "+list.Length+" new meshes placed");
    }
    static readonly Vector3 Lamp=new Vector3(0,3.270f,6.597f);   // where the smokebox lamp shines from: LAMP in model/boiler.py
    /// In 1.2 the glass of the smokebox lamp lay between the frames, far below its lamp. All four copies (unlit and three beams) now get the new lens, in its lamp, and the light starts there.
    static void Lens()
    {
        string path=Prefabs+"PROTO5AT_template.prefab";var root=PrefabUtility.LoadPrefabContents(path);var mesh=AssetDatabase.LoadAssetAtPath<Mesh>(Meshes+"/Smokebox lens 0.asset");int n=0;
        try{foreach(var t in root.GetComponentsInChildren<Transform>(true)){bool unlit=t.name=="lamp_F_smokebox_white"&&t.GetComponent<MeshFilter>(),lit=t.name=="Lens"&&t.parent.parent.name.EndsWith("lamp_F_smokebox_white");if(!unlit&&!lit)continue;
                if(lit)t.parent.parent.position=root.transform.TransformPoint(Lamp);t.GetComponent<MeshFilter>().sharedMesh=mesh;t.position=root.transform.TransformPoint(new Vector3(0,0,lit?.0015f:0));t.rotation=root.transform.rotation;var s=t.parent.lossyScale;t.localScale=new Vector3(1/s.x,1/s.y,1/s.z);n++;}
            if(n!=4)throw new Exception("Smokebox lens: expected 4 nodes, found "+n);PrefabUtility.SaveAsPrefabAsset(root,path);}finally{PrefabUtility.UnloadPrefabContents(root);}
    }
    // What the player walks on and what dropped things rest on follow the new boiler: its own simplest detail level, plus the chimney and heaters, which had no solid shape before.
    public static void Solid()
    {
        W13Sound.Edit("PROTO5AT_template",root=>{
            MeshFilter Far(string guid){var mesh=AssetDatabase.LoadAssetAtPath<Mesh>(AssetDatabase.GUIDToAssetPath(guid));return root.GetComponentsInChildren<MeshFilter>(true).First(m=>m.sharedMesh==mesh&&m.GetComponent<MeshRenderer>());}
            var from=new Dictionary<string,MeshFilter>{{"mc_boiler",Far("50c6562620426f546a55bff351f92cae")},{"mc_chimney",Far("6892ecc53ab92674b8a66c46730830b5")},{"mc_heater_casings",Far("9c4d826c3ebdba34c979acc35b99b600")},{"mc_front_lamps",Far("8837189a938da0743bc12551d0ba18a7")}};
            foreach(string group in new[]{"[walkable]","[items]"}){var at=root.transform.Find("[colliders]/"+group);foreach(var f in from){
                var t=at.Find(f.Key);if(!t){t=new GameObject(f.Key).transform;t.SetParent(at,false);t.gameObject.layer=at.gameObject.layer;t.gameObject.AddComponent<MeshCollider>();}
                t.SetPositionAndRotation(f.Value.transform.position,f.Value.transform.rotation);var c=t.GetComponent<MeshCollider>();c.convex=false;c.sharedMesh=f.Value.sharedMesh;Debug.Log("W13 solid "+group+" "+f.Key+": "+f.Value.sharedMesh.name+", "+f.Value.sharedMesh.triangles.Length/3+" triangles");}}});
        AssetDatabase.SaveAssets();
    }
    public static void RunSolid(){int code=0;try{Solid();}catch(Exception e){code=1;Debug.LogException(e);}EditorApplication.Exit(code);}
    public static void Run(){int code=0;try{Import(Environment.GetEnvironmentVariable("W13_PARTS"));Solid();}catch(Exception e){code=1;Debug.LogException(e);}EditorApplication.Exit(code);}
}
