// Puts one of the game's own locos beside the 5AT in a picture, so that paint and metal can be judged in the same light.
// It reads a private folder outside the project (W13_NATIVE_DIR); nothing of the game is ever saved in the project or shipped.
using System;using System.Collections.Generic;using System.Globalization;using System.IO;using System.Linq;
using UnityEditor;using UnityEngine;

public static class W13Native
{
    [Serializable] class Tex{public string slot,file;public float sx,sy;}
    [Serializable] class Num{public string name;public float value;}
    [Serializable] class Col{public string name;public float r,g,b,a;}
    [Serializable] class Mat{public string name;public Tex[] tex;public Num[] floats;public Col[] colors;}
    [Serializable] class Item{public string path,mesh;public float[] m;public string[] materials;}
    [Serializable] class Loco{public Item[] items;public Mat[] materials;}
    static readonly Dictionary<string,Texture2D> Pictures=new Dictionary<string,Texture2D>();static readonly Dictionary<string,Material> Mats=new Dictionary<string,Material>();
    static Texture2D Picture(string dir,string name,bool colour)
    {
        string key=name+colour;Texture2D t;if(Pictures.TryGetValue(key,out t)&&t)return t;t=new Texture2D(2,2,TextureFormat.RGBA32,true,!colour);t.LoadImage(File.ReadAllBytes(dir+"/tex/"+name+".png"));t.anisoLevel=8;t.wrapMode=TextureWrapMode.Repeat;t.Apply(true);return Pictures[key]=t;
    }
    static Material Of(string dir,Mat d,string swap)
    {
        Material m;if(Mats.TryGetValue(d.name+swap,out m)&&m)return m;m=new Material(Shader.Find("Standard")){name=d.name};
        foreach(var c in d.colors)if(m.HasProperty(c.name)&&c.name!="_EmissionColor")m.SetColor(c.name,new Color(c.r,c.g,c.b,c.a));foreach(var f in d.floats)if(m.HasProperty(f.name))m.SetFloat(f.name,f.value);
        foreach(var t in d.tex){if(!m.HasProperty(t.slot)||t.slot=="_EmissionMap"||t.slot=="_ParallaxMap")continue;m.SetTexture(t.slot,Picture(dir,t.file,t.slot=="_MainTex"||t.slot=="_DetailAlbedoMap"));m.SetTextureScale(t.slot,new Vector2(t.sx,t.sy));}
        if(m.GetTexture("_BumpMap")||m.GetTexture("_DetailNormalMap"))m.EnableKeyword("_NORMALMAP");if(m.GetTexture("_MetallicGlossMap"))m.EnableKeyword("_METALLICGLOSSMAP");if(m.GetTexture("_DetailAlbedoMap")||m.GetTexture("_DetailNormalMap"))m.EnableKeyword("_DETAIL_MULX2");m.SetFloat("_Mode",0);
        return Mats[d.name+swap]=m;
    }
    static Mesh Shape(string dir,Item i)
    {
        using(var r=new BinaryReader(File.OpenRead(dir+"/mesh/"+i.mesh+".bin"))){int n=r.ReadInt32(),subs=r.ReadInt32();var a=i.m;var M=new Matrix4x4();for(int y=0;y<4;y++)for(int x=0;x<4;x++)M[y,x]=a[y*4+x];var N=M.inverse.transpose;bool flip=M.determinant<0;
            var v=new Vector3[n];for(int k=0;k<n;k++)v[k]=M.MultiplyPoint3x4(new Vector3(r.ReadSingle(),r.ReadSingle(),r.ReadSingle()));var q=new Vector3[n];for(int k=0;k<n;k++)q[k]=N.MultiplyVector(new Vector3(r.ReadSingle(),r.ReadSingle(),r.ReadSingle())).normalized;
            var g=new Vector4[n];for(int k=0;k<n;k++){var t=M.MultiplyVector(new Vector3(r.ReadSingle(),r.ReadSingle(),r.ReadSingle())).normalized;float w=r.ReadSingle();g[k]=new Vector4(t.x,t.y,t.z,flip?-w:w);}var u=new Vector2[n];for(int k=0;k<n;k++)u[k]=new Vector2(r.ReadSingle(),r.ReadSingle());
            var m=new Mesh{indexFormat=UnityEngine.Rendering.IndexFormat.UInt32,vertices=v,normals=q,tangents=g,uv=u,subMeshCount=subs};for(int s=0;s<subs;s++){int c=r.ReadInt32();var t=new int[c];for(int k=0;k<c;k++)t[k]=r.ReadInt32();if(flip)for(int k=0;k<c;k+=3){int z=t[k];t[k]=t[k+1];t[k+1]=z;}m.SetTriangles(t,s);}m.RecalculateBounds();return m;}
    }
    /// what: name:x,y,z[;name:x,y,z...]
    public static GameObject Place(string what)
    {
        string dir=Environment.GetEnvironmentVariable("W13_NATIVE_DIR");var all=new GameObject("native");foreach(var one in what.Split(new[]{';'},StringSplitOptions.RemoveEmptyEntries)){
            var p=one.Split(':');var at=p[1].Split(',').Select(x=>float.Parse(x,CultureInfo.InvariantCulture)).ToArray();var loco=JsonUtility.FromJson<Loco>(File.ReadAllText(dir+"/"+p[0]+".json"));var root=new GameObject(p[0]);root.transform.SetParent(all.transform,false);var mats=loco.materials.ToDictionary(m=>m.name);
            foreach(var i in loco.items){if(i.materials.All(m=>m==""||m.StartsWith("Glass")||m.StartsWith("Window")))continue;var g=new GameObject(Path.GetFileName(i.path));g.transform.SetParent(root.transform,false);g.AddComponent<MeshFilter>().sharedMesh=Shape(dir,i);g.AddComponent<MeshRenderer>().sharedMaterials=i.materials.Select(m=>m==""?null:Of(dir,mats[m],"")).ToArray();}
            root.transform.position=new Vector3(at[0],at[1],at[2]);var b=new Bounds(root.transform.position,Vector3.zero);foreach(var r in root.GetComponentsInChildren<Renderer>())b.Encapsulate(r.bounds);Debug.Log("W13 native "+p[0]+" "+b.min.ToString("F2")+" "+b.max.ToString("F2"));}
        return all;
    }
}
