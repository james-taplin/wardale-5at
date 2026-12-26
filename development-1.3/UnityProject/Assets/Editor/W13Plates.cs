// The game hangs its own number boards on these four points: engine below the window under the lining, tender low down over the rear bogie. Safe to run again.  Each place is measured from its own vehicle.
using System;using System.Linq;
using UnityEditor;using UnityEngine;

public static class W13Plates
{
    public static void Place()
    {
        foreach(var q in new[]{("PROTO5AT_template",1.58f,-3.0f),("PROTO5AT_tender_template",1.42f,-2.85f)}){
            string path="Assets/Wardale5AT/Content/Prefabs/"+q.Item1+".prefab";var root=PrefabUtility.LoadPrefabContents(path);int n=0;
            for(int i=1;i<3;i++){var t=root.transform.Find("[car plate anchor"+i+"]");t.position=new Vector3(t.position.x,q.Item2,q.Item3);n++;Debug.Log("W13 board "+q.Item1+" "+t.position.ToString("F3"));}
            if(n!=2)throw new Exception("boards "+n);PrefabUtility.SaveAsPrefabAsset(root,path);PrefabUtility.UnloadPrefabContents(root);}
    }
    public static void Run(){int code=0;try{Place();AssetDatabase.SaveAssets();}catch(Exception e){code=1;Debug.LogException(e);}EditorApplication.Exit(code);}
}
