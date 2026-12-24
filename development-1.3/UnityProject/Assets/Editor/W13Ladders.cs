// Ladders by the rule that works on the game's own locos and the Fell 10100: a thin climbing area (.17 m) in front of a flat solid face, both ending 35 mm below the floor above.
// In 1.2 the areas were .56 to .70 m deep over open steps: the player hung on them and could not climb down. Safe to run again.
using System;using System.Linq;using System.Collections.Generic;
using CCL.Types.Proxies;using CCL.Types.Components;
using UnityEditor;using UnityEngine;

public static class W13Ladders
{
    const float Depth=.17f,Under=.035f,Low=.10f;const string Prefabs="Assets/Wardale5AT/Content/Prefabs/",Meshes="Assets/Wardale5AT/Content/Meshes/W13/";
    // name, distance of the solid face from the centre line, floor above, bottom
    static readonly Dictionary<string,(float face,float deck,float low)> Loco=new Dictionary<string,(float,float,float)>{{"Cab left",(1.32f,1.40f,Low)},{"Cab right",(1.32f,1.40f,Low)},{"Front left running board",(1.37f,1.847f,Low)},{"Front right running board",(1.37f,1.847f,Low)}},
        Tender=new Dictionary<string,(float,float,float)>{{"Rear left",(1.42f,3.021f,Low)},{"Rear right",(1.42f,3.021f,Low)},{"Vestibule to tank top",(.35f,3.736f,1.45f)}};
    // Solid guides either side of a ladder, unseen: they keep a climber who starts off centre or at an angle on the steps. Distance along the loco from the ladder's middle, distance from the centre line, bottom, top.
    // At the cab and tender they stand within a hand's width of the visible rails. The front steps have no rails; there the guides stand out only 6 cm, so that nobody walking past catches on them.
    static readonly Dictionary<string,(float along,float x,float low,float high)[]> Rails=new Dictionary<string,(float,float,float,float)[]>{
        {"Cab",new[]{(-.345f,1.385f,1.14f,2.96f),(.345f,1.385f,1.14f,2.96f)}},{"Front",new[]{(-.39f,1.37f,.84f,2.06f),(.39f,1.37f,.84f,2.06f)}},{"Rear",new[]{(-.365f,1.47f,1.20f,3.52f),(.365f,1.47f,1.20f,3.52f)}},{"Vestibule",new[]{(.36f,-.30f,1.93f,4.18f)}}};
    static float Deep(string n)=>n.StartsWith("Rear")?.20f:Depth;   // the tender ladders are tall: a little more to catch hold of when stepping over the edge
    static BoxCollider Box(Transform walk,string n,Vector3 c,Vector3 size,bool teleport=false){var g=new GameObject(n);g.layer=walk.gameObject.layer;g.transform.SetParent(walk,false);g.transform.position=c;var b=g.AddComponent<BoxCollider>();b.size=size;if(teleport)g.AddComponent<TeleportArcPassThroughProxy>();return b;}
    static void Set(GameObject root,Dictionary<string,(float face,float deck,float low)> list)
    {
        var walk=root.transform.Find("[colliders]/[walkable]");foreach(var l in walk.GetComponentsInChildren<Ladder>(true)){
            var (face,deck,low)=list[l.name];var t=l.transform;var into=t.forward;into.y=0;float s=-Mathf.Sign(into.x);float top=deck-Under,mid=(top+low)/2;var p=new Vector3(0,0,t.position.z);   // the ladder stands on the side its climber does; the vestibule ladder is climbed from the middle
            bool inside=l.name.StartsWith("Vestibule");float solid=inside?-face:s*face,o=inside?1:s;var b=l.GetComponent<BoxCollider>();float width=b.size.x;
            t.position=new Vector3(solid+o*Deep(l.name)/2,mid,p.z);b.center=Vector3.zero;b.size=new Vector3(width,top-low,Deep(l.name));
            foreach(Transform old in walk.Cast<Transform>().Where(q=>q.name=="ladder step "+l.name||q.name=="handrail "+l.name||q.name=="door head "+l.name).ToArray())UnityEngine.Object.DestroyImmediate(old.gameObject);
            Box(walk,"ladder step "+l.name,new Vector3(solid-o*Depth/2,(top+low+.05f)/2,p.z),new Vector3(Depth,top-low-.05f,width+.01f));
            foreach(var r in Rails[l.name.Split(' ')[0]])Box(walk,"handrail "+l.name,new Vector3(inside?r.x:s*r.x,(r.low+r.high)/2,p.z+r.along),new Vector3(.12f,r.high-r.low,.037f),true);
if(l.name.StartsWith("Front"))Box(walk,"ladder step "+l.name,new Vector3(s*(face-.22f),deck-.03f,p.z),new Vector3(.36f,.06f,width+.01f));   // a flat landing over the rounded edge of the front casing
            Debug.Log("W13 ladder "+l.name+" at "+t.position.ToString("F3")+" size "+b.size.ToString("F3"));}
    }
    // The lowest tender step stands 20 cm further out than the rest of its ladder, so a climber's body caught under it. It stays visible; only its solid shape goes.
    static void Step(GameObject root)
    {
        var from=Source(root,"mc_tender_body");var v=Local(root,from);var tri=from.sharedMesh.triangles;var keep=new List<Vector3>();bool Out(Vector3 q)=>Mathf.Abs(q.x)>1.385f&&q.y<1.02f&&q.z<-3.95f&&q.z>-4.70f;int gone=0;
        for(int i=0;i<tri.Length;i+=3)if(Out(v[tri[i]])||Out(v[tri[i+1]])||Out(v[tri[i+2]]))gone++;else keep.AddRange(new[]{v[tri[i]],v[tri[i+1]],v[tri[i+2]]});
        Save(root,"mc_tender_body","W13 tender walk",keep);Debug.Log("W13 ladder: "+gone+" step triangles taken out of the tender's walking shape");
    }
    // Before each sideways step the game lifts the player up to 40 cm. The sheet over each cab side door then stopped them, so nobody could walk out that way. The walking shape is now open above the doors; the visible cab and what items touch are unchanged.
    static void Lintel(GameObject root)
    {
        var from=Source(root,"mc_cab_shell");var v=Local(root,from);var tri=from.sharedMesh.triangles;var keep=new List<Vector3>();int cut=0;
        for(int i=0;i<tri.Length;i+=3){var piece=new List<Vector3>{v[tri[i]],v[tri[i+1]],v[tri[i+2]]};float s=Mathf.Sign(piece[0].x+piece[1].x+piece[2].x);
            var planes=new[]{(new Vector3(s,0,0),1.15f),(Vector3.up,3.00f),(Vector3.down,-3.52f),(Vector3.forward,-4.79f),(Vector3.back,4.12f)};   // inside the opening when every normal.point is above its limit
            var outside=new List<List<Vector3>>();foreach(var (n,d) in planes){outside.Add(Clip(piece,-n,-d));piece=Clip(piece,n,d);if(piece.Count<3)break;}
            if(piece.Count<3){keep.AddRange(new[]{v[tri[i]],v[tri[i+1]],v[tri[i+2]]});continue;}cut++;foreach(var o in outside)for(int k=2;k<o.Count;k++)keep.AddRange(new[]{o[0],o[k-1],o[k]});}
        Save(root,"mc_cab_shell","W13 cab walk",keep);Debug.Log("W13 ladder: "+cut+" triangles cut back over the cab doors");
    }
    static List<Vector3> Clip(List<Vector3> p,Vector3 n,float d){var r=new List<Vector3>();for(int i=0;i<p.Count;i++){var a=p[i];var b=p[(i+1)%p.Count];float x=Vector3.Dot(n,a)-d,y=Vector3.Dot(n,b)-d;if(x>=0)r.Add(a);if(x>=0!=y>=0)r.Add(Vector3.Lerp(a,b,x/(x-y)));}return r;}
    static MeshCollider Source(GameObject root,string n)=>root.transform.Find("[colliders]/[items]/"+n).GetComponent<MeshCollider>();   // the untouched shape
    static Vector3[] Local(GameObject root,MeshCollider c)=>c.sharedMesh.vertices.Select(q=>root.transform.InverseTransformPoint(c.transform.TransformPoint(q))).ToArray();
    static void Save(GameObject root,string n,string name,List<Vector3> corners)
    {
        var c=root.transform.Find("[colliders]/[walkable]/"+n).GetComponent<MeshCollider>();var known=new Dictionary<Vector3,int>();var v=new List<Vector3>();var tri=new List<int>();
        for(int i=0;i<corners.Count;i+=3){var t=new int[3];for(int k=0;k<3;k++){var q=c.transform.InverseTransformPoint(root.transform.TransformPoint(corners[i+k]));if(!known.TryGetValue(q,out t[k])){known[q]=t[k]=v.Count;v.Add(q);}}if(t[0]!=t[1]&&t[1]!=t[2]&&t[0]!=t[2])tri.AddRange(t);}
        string path=Meshes+name+".asset";var m=new Mesh{name=name,indexFormat=UnityEngine.Rendering.IndexFormat.UInt32,vertices=v.ToArray(),triangles=tri.ToArray()};m.RecalculateNormals();m.RecalculateBounds();var had=AssetDatabase.LoadAssetAtPath<Mesh>(path);if(had){EditorUtility.CopySerialized(m,had);}else AssetDatabase.CreateAsset(m,path);c.sharedMesh=AssetDatabase.LoadAssetAtPath<Mesh>(path);
    }
    // An open cab door must not catch the teleport pointer meant for the cab.
    static void Doors(GameObject root){int n=0;foreach(var c in root.GetComponentsInChildren<Collider>(true).Where(c=>c.name=="Door walkable")){if(!c.GetComponent<TeleportArcPassThroughProxy>())c.gameObject.AddComponent<TeleportArcPassThroughProxy>();n++;}Debug.Log("W13 ladder: "+n+" doors let the teleport pointer through");}
    public static void Apply()
    {
        W13Sound.Edit("PROTO5AT_template",g=>{Set(g,Loco);Lintel(g);});W13Sound.Edit("PROTO5AT_tender_template",g=>{Set(g,Tender);Step(g);});
        foreach(var n in new[]{"PROTO5AT_interactables","PROTO5AT_exploded_interactables"})W13Sound.Edit(n,Doors);AssetDatabase.SaveAssets();
    }
    public static void Run(){int code=0;try{Apply();}catch(Exception e){code=1;Debug.LogException(e);}EditorApplication.Exit(code);}
}
