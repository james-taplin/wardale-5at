// Compares what the player stands on and bumps into with what is seen. Changes nothing. Writes one line per ray: x z seen walk (heights), for the outside and inside the cab.
using System;using System.IO;using System.Linq;using System.Collections.Generic;using System.Text;
using UnityEditor;using UnityEngine;

public static class W13Walk
{
    public static void Report()
    {
        string outp=Environment.GetEnvironmentVariable("W13_OUT");foreach(var id in new[]{"PROTO5AT","PROTO5AT_tender"}){
            var g=(GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Wardale5AT/Content/Prefabs/"+id+"_template.prefab"));var root=g.transform;
            foreach(var c in g.GetComponentsInChildren<Collider>(true))if(!c.transform.IsChildOf(root.Find("[colliders]/[walkable]"))||c.isTrigger)c.enabled=false;
            root.Find("[colliders]/[walkable]").gameObject.SetActive(true);foreach(var t in root.Find("[colliders]/[walkable]").GetComponentsInChildren<Transform>(true))t.gameObject.SetActive(true);
            var walk=new HashSet<Collider>(root.Find("[colliders]/[walkable]").GetComponentsInChildren<Collider>(true).Where(c=>c.enabled));foreach(var c in walk)c.gameObject.layer=30;
            // the finest detail level, as solid meshes on a layer of their own
            var skip=new HashSet<Renderer>(g.GetComponentsInChildren<LODGroup>(true).SelectMany(l=>l.GetLODs().Skip(1)).SelectMany(l=>l.renderers).Where(r=>r));foreach(var l in g.GetComponentsInChildren<LODGroup>(true))foreach(var r in l.GetLODs()[0].renderers)skip.Remove(r);
            var names=new Dictionary<Collider,string>();
            foreach(var pre in new[]{root}.Concat(id=="PROTO5AT"?new[]{((GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Wardale5AT/Content/Prefabs/PROTO5AT_interior.prefab"))).transform}:new Transform[0]))
                foreach(var r in pre.GetComponentsInChildren<MeshRenderer>(false).Where(r=>!skip.Contains(r)&&r.enabled)){var m=r.GetComponent<MeshFilter>();if(!m||!m.sharedMesh)continue;string n=r.name;if(n.Contains("LOD1")||n.Contains("LOD2")||n.Contains("Shadow")||n.Contains("Glow")||n.Contains("Glare")||n.Contains("glass"))continue;var h=new GameObject("seen "+n);h.transform.SetPositionAndRotation(r.transform.position,r.transform.rotation);h.transform.localScale=r.transform.lossyScale;h.layer=31;var c=h.AddComponent<MeshCollider>();c.sharedMesh=m.sharedMesh;names[c]=n;}
            Physics.SyncTransforms();Physics.queriesHitBackfaces=true;var o=new StringBuilder();foreach(var c in walk)o.AppendLine("# "+c.name+" "+c.bounds.min.ToString("F2")+" "+c.bounds.max.ToString("F2")+((c as MeshCollider)?" "+((MeshCollider)c).sharedMesh.triangles.Length/3:""));
            RaycastHit a,b;void Ray(string kind,Vector3 from,Vector3 dir,float far){bool s=Physics.Raycast(from,dir,out a,far,1<<31),w=Physics.Raycast(from,dir,out b,far,1<<30);o.AppendLine(kind+"\t"+from.x.ToString("F2")+"\t"+from.y.ToString("F2")+"\t"+from.z.ToString("F2")+"\t"+(s?a.distance.ToString("F3"):"-")+"\t"+(w?b.distance.ToString("F3"):"-")+"\t"+(s?names[a.collider]:"")+"\t"+(w?b.collider.name:""));}
            float z0=id=="PROTO5AT"?-5:-4.8f,z1=id=="PROTO5AT"?6.9f:4.4f;for(float z=z0;z<=z1;z+=.1f)for(float x=-1.4f;x<=1.41f;x+=.1f)Ray("down",new Vector3(x,4.6f,z),Vector3.down,4.4f);
            if(id=="PROTO5AT")for(float z=-4.95f;z<=-2.6f;z+=.05f){for(float x=-1.25f;x<=1.26f;x+=.05f)Ray("cab",new Vector3(x,3.3f,z),Vector3.down,2.2f);foreach(float y in new[]{1.6f,1.9f,2.2f,2.5f,2.8f})foreach(int s in new[]{-1,1})Ray("side",new Vector3(0,y,z),Vector3.right*s,1.5f);}
            File.WriteAllText(outp+"_"+id+".txt",o.ToString());foreach(var q in UnityEngine.Object.FindObjectsOfType<GameObject>().Where(q=>!q.transform.parent&&!q.GetComponent<Camera>()&&!q.GetComponent<Light>()).ToArray())UnityEngine.Object.DestroyImmediate(q);}
        Debug.Log("W13 walk written");
    }
    public static void Run(){int code=0;try{Report();}catch(Exception e){code=1;Debug.LogException(e);}EditorApplication.Exit(code);}
}
