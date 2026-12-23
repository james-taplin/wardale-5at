// Brings the shapes made by tools/w13.sh gear into the project: existing meshes get new contents, new meshes get nodes of their own in the prefabs and in the right level of detail.
using System;using System.Collections.Generic;using System.IO;using System.Linq;
using UnityEditor;using UnityEngine;

public static class W13Parts
{
    [Serializable] public class Fresh{public string name,stuff,file,home;public int lod;}
    [Serializable] public class List{public Fresh[] fresh;}
    const string Prefabs="Assets/Wardale5AT/Content/Prefabs/",Meshes="Assets/Wardale5AT/Content/Meshes/W13",Mats="Assets/Wardale5AT/Content/Materials/W13";
    // name, colour, metallic, smoothness: the bare metals and rubber that no paint covers
    static readonly object[][] Stuff={
        new object[]{"brass",new Color(.70f,.53f,.27f),1f,.60f},new object[]{"copper",new Color(.68f,.38f,.27f),1f,.52f},new object[]{"steel",new Color(.55f,.56f,.57f),1f,.58f},new object[]{"iron",new Color(.17f,.17f,.18f),.35f,.34f},
        new object[]{"rubber",new Color(.045f,.045f,.048f),0f,.32f},new object[]{"lagging",new Color(.34f,.32f,.28f),0f,.12f},new object[]{"red",new Color(.46f,.045f,.035f),0f,.55f},new object[]{"wood",new Color(.30f,.17f,.09f),0f,.42f},new object[]{"leather",new Color(.085f,.075f,.07f),0f,.38f},new object[]{"cream",new Color(.72f,.68f,.55f),0f,.45f},new object[]{"black",new Color(.05f,.05f,.055f),0f,.45f}};
    public static Material Of(string name)
    {
        Directory.CreateDirectory(Mats);string path=Mats+"/W13 "+name+".mat";var m=AssetDatabase.LoadAssetAtPath<Material>(path);var s=Stuff.Single(x=>(string)x[0]==name);
        if(!m){m=new Material(Shader.Find("5AT/Standard Geometry AO"));AssetDatabase.CreateAsset(m,path);}
        m.shader=Shader.Find("5AT/Standard Geometry AO");m.SetColor("_Color",(Color)s[1]);m.SetFloat("_Metallic",(float)s[2]);m.SetFloat("_Glossiness",(float)s[3]);m.SetFloat("_GeometryAOStrength",1);m.enableInstancing=true;EditorUtility.SetDirty(m);return m;
    }
    public static void Import(string json)
    {
        WardaleSourceTools.ImportModelAt(json);var list=JsonUtility.FromJson<List>(File.ReadAllText(json)).fresh??new Fresh[0];string dir=Path.GetDirectoryName(json);if(list.Length==0)return;
        Directory.CreateDirectory(Meshes);AssetDatabase.Refresh();var edits=new List<string>();
        foreach(var f in list){string path=Meshes+"/"+f.name+" "+f.lod+".asset";if(!AssetDatabase.LoadAssetAtPath<Mesh>(path))AssetDatabase.CreateAsset(new Mesh{name=f.name+" "+f.lod},path);edits.Add("{\"guid\":\""+AssetDatabase.AssetPathToGUID(path)+"\",\"file\":\""+f.file+"\"}");}
        AssetDatabase.SaveAssets();string more=Path.Combine(dir,"fresh-import.json");File.WriteAllText(more,"{\"meshes\":["+string.Join(",",edits.ToArray())+"]}");WardaleSourceTools.ImportModelAt(more);
        foreach(var home in list.Where(f=>f.home!="mesh").GroupBy(f=>f.home)){string path=Prefabs+home.Key+".prefab";var root=PrefabUtility.LoadPrefabContents(path);
            try{var holder=root.transform.Find("W13 details");if(!holder){holder=new GameObject("W13 details").transform;holder.SetParent(root.transform,false);holder.gameObject.layer=root.transform.childCount>1?root.transform.GetChild(0).gameObject.layer:root.layer;}
                foreach(var name in home.Select(f=>f.name).Distinct())foreach(Transform old in holder.Cast<Transform>().Where(t=>t.name.StartsWith(name+" LOD")).ToArray())UnityEngine.Object.DestroyImmediate(old.gameObject);
                var group=root.GetComponent<LODGroup>();var lods=group?group.GetLODs():null;
                foreach(var f in home){var g=new GameObject(f.name+" LOD"+f.lod);g.transform.SetParent(holder,false);g.layer=holder.gameObject.layer;g.AddComponent<MeshFilter>().sharedMesh=AssetDatabase.LoadAssetAtPath<Mesh>(Meshes+"/"+f.name+" "+f.lod+".asset");var r=g.AddComponent<MeshRenderer>();r.sharedMaterial=Of(f.stuff);
                    if(lods!=null)lods[f.lod].renderers=lods[f.lod].renderers.Where(x=>x).Concat(new Renderer[]{r}).ToArray();}
                if(lods!=null)group.SetLODs(lods);PrefabUtility.SaveAsPrefabAsset(root,path);}finally{PrefabUtility.UnloadPrefabContents(root);}
        }
        if(list.Any(f=>f.name=="Smokebox lens"))Lens();
        AssetDatabase.SaveAssets();Debug.Log("W13 parts: "+list.Length+" new meshes placed");
    }
    /// In 1.2 the glass of the smokebox lamp lay between the frames, far below its lamp. All four copies (unlit and three beams) now get the new lens, in its lamp.
    static void Lens()
    {
        string path=Prefabs+"PROTO5AT_template.prefab";var root=PrefabUtility.LoadPrefabContents(path);var mesh=AssetDatabase.LoadAssetAtPath<Mesh>(Meshes+"/Smokebox lens 0.asset");int n=0;
        try{foreach(var t in root.GetComponentsInChildren<Transform>(true)){bool unlit=t.name=="lamp_F_smokebox_white"&&t.GetComponent<MeshFilter>(),lit=t.name=="Lens"&&t.parent.parent.name.EndsWith("lamp_F_smokebox_white");if(!unlit&&!lit)continue;
                t.GetComponent<MeshFilter>().sharedMesh=mesh;t.position=root.transform.TransformPoint(new Vector3(0,0,lit?.0015f:0));t.rotation=root.transform.rotation;var s=t.parent.lossyScale;t.localScale=new Vector3(1/s.x,1/s.y,1/s.z);n++;}
            if(n!=4)throw new Exception("Smokebox lens: expected 4 nodes, found "+n);PrefabUtility.SaveAsPrefabAsset(root,path);}finally{PrefabUtility.UnloadPrefabContents(root);}
    }
    public static void Run(){int code=0;try{Import(Environment.GetEnvironmentVariable("W13_PARTS"));}catch(Exception e){code=1;Debug.LogException(e);}EditorApplication.Exit(code);}
}
