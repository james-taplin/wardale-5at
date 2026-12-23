// Targeted cab usability changes. Existing control tuning, simulation and UVs remain intact.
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
    const float TrainBrakeLift102=.065f;
    static readonly Color AncillaryEmission102=new Color(.00625f,.5f,.0175f,1);
    // Native material transform: twelve existing pedal UV charts fold into a
    // non-overlapping repeating tile with >=20px gaps. Mesh UV0/UV2 stay exact.
    static readonly Vector2 PedalScale102=new Vector2(8.875f,16.375f);
    const string Cab102Dir="reference/cp102_cab_controls";
    const string Cab102Assets="Assets/5AT/CabPolish102";

    static Bounds BrakeGripBounds102(Transform control)
    {
        var points=control.GetComponentsInChildren<MeshFilter>(true)
            .SelectMany(f=>f.sharedMesh.vertices.Select(v=>control.InverseTransformPoint(f.transform.TransformPoint(v)))).ToArray();
        if(points.Length==0)throw new InvalidOperationException("Brake control has no visible geometry");
        var bounds=new Bounds(points[0],Vector3.zero);foreach(var p in points)bounds.Encapsulate(p);
        bounds.Expand(.006f);return bounds;
    }
    static void FullBrakeGrip102(Transform control)
    {
        var b=BrakeGripBounds102(control);
        foreach(string name in new[]{"collider","Interaction "+control.name.Substring("Control ".Length)})
        {
            var target=control.Find(name);var box=target?target.GetComponent<BoxCollider>():null;if(!box)continue; // render-only exterior proxy has no colliders
            target.localPosition=b.center;box.center=Vector3.zero;box.size=b.size;
        }
        // Keep the native pull point at the actual handle; moving it to the new
        // whole-lever box centre would unnecessarily change mouse leverage.
        var lever=control.GetComponent(T("CCL.Types.Proxies.Controls.LeverProxy"));
        if(lever)Set(lever,"interactionPoint",control.Find("Grip point 102"));
    }
    static Mesh BrakeSpacerMesh102()
    {
        const string path=Cab102Assets+"/brake_spindle_spacer.asset";
        var old=AssetDatabase.LoadAssetAtPath<Mesh>(path);if(old)return old;
        var v=new List<Vector3>();var n=new List<Vector3>();var uv=new List<Vector2>();var tri=new List<int>();
        const int sides=32;const float radius=.022f;
        for(int i=0;i<sides;i++)
        {
            float a=i*Mathf.PI*2/sides,b=(i+1)*Mathf.PI*2/sides;
            var p=new Vector3(Mathf.Cos(a)*radius,0,Mathf.Sin(a)*radius);
            var q=new Vector3(Mathf.Cos(b)*radius,0,Mathf.Sin(b)*radius);int start=v.Count;
            v.AddRange(new[]{p,q,q+Vector3.up*TrainBrakeLift102,p+Vector3.up*TrainBrakeLift102});
            n.AddRange(new[]{p.normalized,q.normalized,q.normalized,p.normalized});
            uv.AddRange(new[]{new Vector2((float)i/sides,0),new Vector2((float)(i+1)/sides,0),new Vector2((float)(i+1)/sides,1),new Vector2((float)i/sides,1)});
            tri.AddRange(new[]{start,start+2,start+1,start,start+3,start+2});
            foreach(bool top in new[]{false,true})
            {
                int k=v.Count;var shift=top?Vector3.up*TrainBrakeLift102:Vector3.zero;
                v.AddRange(new[]{shift,p+shift,q+shift});n.AddRange(Enumerable.Repeat(top?Vector3.up:Vector3.down,3));uv.AddRange(new[]{new Vector2(.5f,.5f),new Vector2(.5f,.5f),new Vector2(.5f,.5f)});
                tri.AddRange(top?new[]{k,k+2,k+1}:new[]{k,k+1,k+2});
            }
        }
        var mesh=new Mesh{name="5AT_train_brake_spindle_spacer"};mesh.SetVertices(v);mesh.SetNormals(n);mesh.SetUVs(0,uv);mesh.SetTriangles(tri,0);mesh.RecalculateBounds();
        AssetDatabase.CreateAsset(mesh,path);return mesh;
    }
    static Material BrakeSpacerMaterial102()
    {
        string path=Cab102Assets+"/brake_spindle_steel.mat";var m=AssetDatabase.LoadAssetAtPath<Material>(path);
        if(m)return m;m=new Material(Shader.Find("Standard")){name="5AT_brake_spindle_steel"};m.color=new Color(.19f,.205f,.21f);m.SetFloat("_Metallic",.65f);m.SetFloat("_Glossiness",.32f);AssetDatabase.CreateAsset(m,path);return m;
    }
    static float PaintNoise102(Vector3 p)
    {return Mathf.Repeat(Mathf.Sin(Vector3.Dot(p,new Vector3(127.1f,311.7f,74.7f)))*43758.5453f,1);}
    static void PedalPaint102(Vector3 p,out Color albedo,out Color metal)
    {
        // Baked in mesh metres onto EXISTING UV0. No extra UV stream or shader.
        float stripe=Mathf.Repeat((p.x+p.y)*14.285714f,1)<.5f?0:1;
        float grain=PaintNoise102(p*340),coarse=PaintNoise102(new Vector3(Mathf.Floor(p.x*95),Mathf.Floor(p.y*95),Mathf.Floor(p.z*95)));
        float edge=Mathf.Min(.07f-Mathf.Abs(p.x),Mathf.Min(-p.y,p.y+.23f));
        bool worn=(edge<.003f&&coarse>.24f)||(coarse>.86f&&grain>.50f)||Mathf.Repeat(p.x*220+p.y*.7f,1)<.016f;
        float paint=Mathf.Lerp(.026f,.73f,stripe)*( .93f+.12f*grain );
        float c=worn?.17f+.09f*grain:paint;albedo=new Color(c*.98f,c,c*.98f,1);
        metal=new Color(worn?.72f:.035f,0,0,worn?.39f:.24f);
    }
    static Texture2D[] PedalTextures102(Mesh mesh)
    {
        const int size=1024;var v=mesh.vertices;var uv=mesh.uv.Select(p=>Vector2.Scale(p,PedalScale102)).ToArray();var tris=mesh.triangles;
        if(uv.Length!=v.Length)throw new InvalidOperationException("Sander paint requires retained existing UV0");
        var a=Enumerable.Repeat(new Color(.08f,.08f,.08f,1),size*size).ToArray();var m=Enumerable.Repeat(new Color(.2f,0,0,.24f),size*size).ToArray();var owner=new bool[size*size];
        for(int i=0;i<tris.Length;i+=3)
        {
            int i0=tris[i],i1=tris[i+1],i2=tris[i+2];Vector2 p=uv[i0]*size,q=uv[i1]*size,s=uv[i2]*size;
            float cross=(q.x-p.x)*(s.y-p.y)-(q.y-p.y)*(s.x-p.x);if(Mathf.Abs(cross)<.000001f)continue;
            int x0=Mathf.FloorToInt(Mathf.Min(p.x,Mathf.Min(q.x,s.x)))-1,x1=Mathf.CeilToInt(Mathf.Max(p.x,Mathf.Max(q.x,s.x)))+1;
            int y0=Mathf.FloorToInt(Mathf.Min(p.y,Mathf.Min(q.y,s.y)))-1,y1=Mathf.CeilToInt(Mathf.Max(p.y,Mathf.Max(q.y,s.y)))+1;
            for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++)
            {
                float dx=x+.5f-p.x,dy=y+.5f-p.y;
                float b=(dx*(s.y-p.y)-dy*(s.x-p.x))/cross,c=((q.x-p.x)*dy-(q.y-p.y)*dx)/cross;
                if(b<-.00001f||c<-.00001f||b+c>1.00001f)continue;int k=((y%size+size)%size)*size+(x%size+size)%size;
                PedalPaint102(v[i0]*(1-b-c)+v[i1]*b+v[i2]*c,out a[k],out m[k]);owner[k]=true;
            }
        }
        // Eight texels of dilation, then native mip generation. Fixed-map UVs stay exact.
        for(int step=0;step<8;step++)
        {
            var next=(bool[])owner.Clone();var aa=(Color[])a.Clone();var mm=(Color[])m.Clone();
            for(int y=0;y<size;y++)for(int x=0;x<size;x++)
            {int k=y*size+x;if(owner[k])continue;foreach(int j in new[]{y*size+(x+size-1)%size,y*size+(x+1)%size,((y+size-1)%size)*size+x,((y+1)%size)*size+x})if(owner[j]){aa[k]=a[j];mm[k]=m[j];next[k]=true;break;}}
            owner=next;a=aa;m=mm;
        }
        var result=new Texture2D[2];
        for(int index=0;index<2;index++)
        {
            string name=index==0?"5AT_sander_worn_stripes_albedo":"5AT_sander_worn_stripes_metal";
            var temp=new Texture2D(size,size,TextureFormat.RGBA32,false,index==1);temp.SetPixels(index==0?a:m);temp.Apply();string path=Cab102Assets+"/"+name+".png";File.WriteAllBytes(path,temp.EncodeToPNG());Object.DestroyImmediate(temp);
            AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport);var importer=(TextureImporter)AssetImporter.GetAtPath(path);importer.sRGBTexture=index==0;importer.mipmapEnabled=true;importer.wrapMode=TextureWrapMode.Repeat;importer.filterMode=FilterMode.Trilinear;importer.anisoLevel=4;importer.textureCompression=TextureImporterCompression.CompressedHQ;importer.maxTextureSize=size;importer.SaveAndReimport();result[index]=AssetDatabase.LoadAssetAtPath<Texture2D>(path);
        }
        return result;
    }
    static void PaintSander102(Transform controls,Texture2D[] textures)
    {
        var pedal=controls.Find("Control sander");if(!pedal)throw new Exception("Missing existing sander pedal");
        foreach(var renderer in pedal.GetComponentsInChildren<MeshRenderer>(true))
        {
            var m=new Material(renderer.sharedMaterial){name="5AT_sander_worn_stripes"};m.mainTexture=textures[0];m.SetTexture("_MetallicGlossMap",textures[1]);m.mainTextureScale=PedalScale102;m.SetTextureScale("_MetallicGlossMap",PedalScale102);m.color=Color.white;
            m.SetFloat("_BumpScale",0);m.SetFloat("_SmoothnessLimit",.42f);m.SetTexture("_CabDetailMask",null);m.SetTexture("_CabMicrodetail",null);renderer.sharedMaterial=m;
        }
    }
    static void ApplyBrakeControls102(Transform controls)
    {
        var train=controls.Find("Control train_brake");var independent=controls.Find("Control independent_brake");
        if(!train||!independent)throw new Exception("Missing existing brake controls");
        if(controls.Find("Train brake spindle spacer 102"))throw new Exception("Cab polish already applied");
        foreach(var control in new[]{train,independent})
        {
            var area=control.Find("Interaction "+control.name.Substring("Control ".Length));
            if(area&&area.GetComponent<BoxCollider>()){var grip=Child(control,"Grip point 102",area.localPosition);grip.localRotation=area.localRotation;}
            FullBrakeGrip102(control);
        }
        var spacer=Child(controls,"Train brake spindle spacer 102",train.localPosition);spacer.gameObject.AddComponent<MeshFilter>().sharedMesh=BrakeSpacerMesh102();spacer.gameObject.AddComponent<MeshRenderer>().sharedMaterial=BrakeSpacerMaterial102();
        train.localPosition+=Vector3.up*TrainBrakeLift102;
    }
    static void ConfigureCabPolish102()
    {
        Directory.CreateDirectory(Cab102Assets);AssetDatabase.Refresh();
        string ip=Loco.Folder+"/"+Loco.Id+"_interior.prefab",ep=Loco.Folder+"/"+Loco.Id+"_template.prefab";
        var interior=PrefabUtility.LoadPrefabContents(ip);var exterior=PrefabUtility.LoadPrefabContents(ep);
        try
        {
            var controls=interior.transform.Find("Controls");var mesh=controls.Find("Control sander").GetComponentInChildren<MeshFilter>().sharedMesh;
            var textures=PedalTextures102(mesh);ApplyBrakeControls102(controls);PaintSander102(controls,textures);
            var label=interior.transform.Find(BurnerLabelRoot+"/SANDER");if(!label)throw new Exception("Missing sander caption");label.position+=Vector3.down*.010f;
            // Reuse exact modified visuals for the native exterior fallback. No new interaction components.
            var proxy=exterior.transform.Find("[interior LOD]");ApplyBrakeControls102(proxy.Find("Controls"));PaintSander102(proxy.Find("Controls"),textures);proxy.Find(BurnerLabelRoot+"/SANDER").localPosition=label.localPosition;
            foreach(var renderer in proxy.Find("Controls/Train brake spindle spacer 102").GetComponentsInChildren<Renderer>())renderer.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
            // Persist only the new private pedal materials; existing meshes and their UVs stay intact.
            int k=0;foreach(var m in interior.GetComponentsInChildren<Renderer>(true).Concat(exterior.GetComponentsInChildren<Renderer>(true)).Select(r=>r.sharedMaterial).Where(m=>m&&m.name=="5AT_sander_worn_stripes").Distinct())
            {AssetDatabase.CreateAsset(m,Cab102Assets+"/sander_"+(k++)+".mat");m.name="5AT_sander_worn_stripes";EditorUtility.SetDirty(m);}
            PrefabUtility.SaveAsPrefabAsset(interior,ip);PrefabUtility.SaveAsPrefabAsset(exterior,ep);AssetDatabase.SaveAssets();
            Line("Cab polish102: train brake +65mm with spindle spacer; full lever grab boxes, original handle pull points; floor SANDER caption and private worn stripes; green emission quarter strength. No brake force/input tuning/UV changes.");
        }
        finally{PrefabUtility.UnloadPrefabContents(interior);PrefabUtility.UnloadPrefabContents(exterior);}
    }
}
