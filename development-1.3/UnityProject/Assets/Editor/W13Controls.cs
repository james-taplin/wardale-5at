// Controls: every handle, door and switch names the parts the game outlines when a hand comes near (1.2 named none, so nothing lit up in VR), and the damaged cab gets the cubby lamp switch it lacked. Safe to run again.
using System;using System.Linq;using System.Collections.Generic;
using CCL.Types.Proxies;using CCL.Types.Proxies.Controls;
using UnityEditor;using UnityEngine;

public static class W13Controls
{
    static void Outline(GameObject root)
    {
        int n=0;var none=new List<string>();foreach(var c in root.GetComponentsInChildren<ControlSpecProxy>(true)){
            var seen=c.GetComponentsInChildren<MeshRenderer>(true).Where(r=>r.enabled&&r.GetComponent<MeshFilter>()&&r.GetComponent<MeshFilter>().sharedMesh&&r.GetComponentInParent<ControlSpecProxy>()==c&&!r.name.ToLower().Contains("glass")).Cast<Renderer>().ToList();
            if(seen.Count==0){none.Add(c.name);continue;}var t=c.GetComponent<HighlightTagProxy>();if(!t)t=c.gameObject.AddComponent<HighlightTagProxy>();t.renderers=seen;n++;}
        Debug.Log("W13 controls "+root.name+": "+n+" outlined"+(none.Count>0?", nothing to outline on "+string.Join(", ",none.ToArray()):""));
    }
    static void Cubby(GameObject root)
    {
        var from=AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Wardale5AT/Content/Prefabs/PROTO5AT_interior.prefab").transform;foreach(var (parent,n) in new[]{("Controls","Control CUBBY"),("","Cab106 label CUBBY")}){
            var home=parent==""?root.transform:root.transform.Find(parent);var old=home.Find(n);if(old)UnityEngine.Object.DestroyImmediate(old.gameObject);var a=from.Find(parent==""?n:parent+"/"+n);var b=UnityEngine.Object.Instantiate(a.gameObject,home,false);b.name=n;b.transform.localPosition=a.localPosition;b.transform.localRotation=a.localRotation;b.transform.localScale=a.localScale;}
        Debug.Log("W13 controls: cubby lamp switch in the damaged cab");
    }
    public static void Apply()
    {
        W13Sound.Edit("PROTO5AT_interior",Outline);W13Sound.Edit("PROTO5AT_exploded_interior",Cubby,Outline);foreach(var p in new[]{"PROTO5AT_interactables","PROTO5AT_exploded_interactables","PROTO5AT_tender_interactables","PROTO5AT_tender_exploded_interactables"})W13Sound.Edit(p,Outline);AssetDatabase.SaveAssets();
    }
    public static void Run(){int code=0;try{Apply();}catch(Exception e){code=1;Debug.LogException(e);}EditorApplication.Exit(code);}
}
