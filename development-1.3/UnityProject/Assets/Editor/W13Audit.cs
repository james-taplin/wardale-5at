// Reads the finished vehicles for things a player walks on, climbs, aims at or grabs, and lists what looks wrong. Changes nothing.
using System;using System.IO;using System.Linq;using System.Collections.Generic;using System.Text;
using UnityEditor;using UnityEngine;
using CCL.Types.Components;using CCL.Types.Proxies.Controls;

public static class W13Audit
{
    const string Folder="Assets/Wardale5AT/Content/Prefabs/";
    static string V(Vector3 v){return v.x.ToString("F2")+","+v.y.ToString("F2")+","+v.z.ToString("F2");}
    static string Where(Transform t,Transform r){string s=t.name;while(t.parent&&t.parent!=r){t=t.parent;s=t.name+"/"+s;}return s;}
    static string B(Collider c){var b=c.bounds;return V(b.min)+" to "+V(b.max);}
    public static void Report()
    {
        var o=new StringBuilder();foreach(var path in Directory.GetFiles(Folder,"*.prefab").OrderBy(p=>p)){
            string id=Path.GetFileNameWithoutExtension(path);if(id.EndsWith("diagram")||id.EndsWith("Sound"))continue;var g=(GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(path));var r=g.transform;Physics.SyncTransforms();
            o.AppendLine("=== "+id);int lost=g.GetComponentsInChildren<Transform>(true).Sum(t=>GameObjectUtility.GetMonoBehavioursWithMissingScriptCount(t.gameObject));if(lost>0)o.AppendLine("  LOST SCRIPTS "+lost);
            foreach(var m in g.GetComponentsInChildren<MeshFilter>(true)){if(!m.sharedMesh&&!m.GetComponents<MonoBehaviour>().Any())o.AppendLine("  no mesh: "+Where(m.transform,r));}
            foreach(var m in g.GetComponentsInChildren<MeshRenderer>(true))if(m.sharedMaterials.Length==0||m.sharedMaterials.Any(x=>!x))o.AppendLine("  no material: "+Where(m.transform,r)+(m.GetComponents<MonoBehaviour>().Any()?" (grabbed)":""));
            o.AppendLine("  root children: "+string.Join(", ",r.Cast<Transform>().Select(t=>t.name+(t.gameObject.activeSelf?"":" (off)")).ToArray()));
            var controls=g.GetComponentsInChildren<ControlSpecProxy>(true);var mine=new HashSet<Collider>();
            foreach(var c in controls){var cs=c.GetComponentsInChildren<Collider>(true).Where(x=>x.GetComponentInParent<ControlSpecProxy>()==c||true).ToArray();foreach(var x in cs)mine.Add(x);
                var tag=c.GetComponentsInChildren<MonoBehaviour>(true).Where(m=>m&&m.GetType().Name.Contains("Highlight")).ToArray();string why=cs.Length==0?" NO COLLIDER":"";if(cs.Any(x=>x.gameObject.layer!=13))why+=" layers "+string.Join("/",cs.Select(x=>x.gameObject.layer.ToString()).Distinct().ToArray());if(tag.Length==0)why+=" no highlight part";
                foreach(var d in controls)if(string.CompareOrdinal(d.name,c.name)>0)foreach(var x in cs)foreach(var y in d.GetComponentsInChildren<Collider>(true)){Vector3 dir;float deep;if(x!=y&&x.enabled&&y.enabled&&Physics.ComputePenetration(x,x.transform.position,x.transform.rotation,y,y.transform.position,y.transform.rotation,out dir,out deep)&&deep>.001f)why+=" TOUCHES "+d.name+" "+(deep*1000).ToString("F0")+" mm";}
                var b=cs.Length>0?cs[0].bounds:new Bounds(c.transform.position,Vector3.zero);foreach(var x in cs)b.Encapsulate(x.bounds);o.AppendLine("  control "+c.name+" ["+c.GetType().Name.Replace("Proxy","")+"] at "+V(b.center)+" size "+V(b.size)+why);}
            foreach(var c in g.GetComponentsInChildren<Collider>(true).Where(c=>!mine.Contains(c)))o.AppendLine("  shape "+Where(c.transform,r)+" ["+c.GetType().Name.Replace("Collider","")+"] layer "+c.gameObject.layer+(c.isTrigger?" trigger":"")+(c.GetComponent<Ladder>()?" LADDER":"")+(c.gameObject.activeInHierarchy?"":" (off)")+" "+B(c));
            foreach(var l in g.GetComponentsInChildren<LODGroup>(true)){var q=l.GetLODs();o.AppendLine("  detail levels "+Where(l.transform,r)+": "+string.Join(" / ",q.Select(x=>x.renderers.Count(y=>y)+(x.renderers.Any(y=>!y)?" LOST "+x.renderers.Count(y=>!y):"")+" at "+(x.screenRelativeTransitionHeight*100).ToString("F1")+"%").ToArray()));}
            var kinds=g.GetComponentsInChildren<MonoBehaviour>(true).Where(m=>m&&(m.GetType().Name.Contains("Teleport")||m.GetType().Name.Contains("Hover"))).Select(m=>m.GetType().Name+" on "+Where(m.transform,r));foreach(var k in kinds)o.AppendLine("  "+k);
            int details=g.GetComponentsInChildren<Transform>(true).Count(t=>t.name.StartsWith("W13"));o.AppendLine("  new detail nodes: "+details+", renderers "+g.GetComponentsInChildren<Renderer>(true).Length+", triangles "+g.GetComponentsInChildren<MeshFilter>(true).Where(m=>m.sharedMesh).Sum(m=>m.sharedMesh.triangles.Length/3));UnityEngine.Object.DestroyImmediate(g);}
        File.WriteAllText(Environment.GetEnvironmentVariable("W13_OUT")??"audit.txt",o.ToString());Debug.Log("W13 audit written");
    }
    public static void Run(){int code=0;try{Report();}catch(Exception e){code=1;Debug.LogException(e);}EditorApplication.Exit(code);}
}
