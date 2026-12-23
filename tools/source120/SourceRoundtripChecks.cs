using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using Object=UnityEngine.Object;
public static class SourceRoundtripChecks
{
 [Serializable]class Row{public string id,json;}
 [Serializable]class Rows{public Row[] rows;}
 static string Work{get{return Environment.GetEnvironmentVariable("SOURCE_WORK");}}
 static string Original{get{return Environment.GetEnvironmentVariable("SOURCE_BUNDLE");}}
 static string Key(Transform tr){return tr.parent?Key(tr.parent)+"/"+tr.GetSiblingIndex()+":"+tr.name:tr.name;}
 static long Id(Object obj){string g;long id;return AssetDatabase.TryGetGUIDAndLocalFileIdentifier(obj,out g,out id)?id:0;}
 public static void Run()
 {
  int code=0;try{
   var old=AssetBundle.LoadFromFile(Original);var pack=old.LoadAllAssets<CCL.Types.CustomCarPack>().Single();var all=EditorUtility.CollectDependencies(new Object[]{pack});
   var raw=JsonUtility.FromJson<Rows>(File.ReadAllText(Path.Combine(Work,"raw-serialized.json"))).rows.ToDictionary(r=>long.Parse(r.id));
   var roots=all.OfType<GameObject>().Where(g=>!g.transform.parent).ToArray();
   // Editor-only diagram defaults are not a substitute for the exported values.
   foreach(var root in roots){var saved=AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Wardale5AT/Content/Prefabs/"+root.name+".prefab");if(!saved)continue;
    foreach(var comp in root.GetComponentsInChildren<MonoBehaviour>(true).Where(c=>c&&c.GetType().FullName.StartsWith("CCL.Types.Catalog.Diagram"))){
     var steps=new List<int>();var t=comp.transform;while(t!=root.transform){steps.Add(t.GetSiblingIndex());t=t.parent;}var target=saved.transform;for(int k=steps.Count-1;k>=0;k--)target=target.GetChild(steps[k]);
     var originalComps=comp.GetComponents<Component>();var index=Array.IndexOf(originalComps,comp);var dest=target.GetComponents<Component>()[index];
     EditorJsonUtility.FromJsonOverwrite(raw[Id(comp)].json,dest);EditorUtility.SetDirty(dest);
    }
    PrefabUtility.SavePrefabAsset(saved);
   }
   // Preserve runtime texture readability as well as its exact complete mip data.
   foreach(var tex in all.OfType<Texture2D>()){
    string path="Assets/Wardale5AT/Content/Textures/"+Id(tex)+"/"+tex.name+".asset";var saved=AssetDatabase.LoadAssetAtPath<Texture2D>(path);if(!saved)continue;
    var so=new SerializedObject(saved);so.FindProperty("m_IsReadable").boolValue=tex.isReadable;so.ApplyModifiedPropertiesWithoutUndo();EditorUtility.SetDirty(saved);
   }
   AssetDatabase.SaveAssets();
   var built=AssetBundle.LoadFromFile(Path.Combine(Work,"roundtrip-build2/Wardale 5AT/ccl_bundle"));var builtPack=built.LoadAllAssets<CCL.Types.CustomCarPack>().Single();var builtObjects=EditorUtility.CollectDependencies(new Object[]{builtPack});
   var oldFilters=all.OfType<MeshFilter>().ToDictionary(f=>Key(f.transform));var newFilters=builtObjects.OfType<MeshFilter>().ToDictionary(f=>Key(f.transform));
   int meshCount=0;float vertexError=0,normalError=0,uvError=0;
   foreach(var pair in oldFilters){var a=pair.Value.sharedMesh;var b=newFilters[pair.Key].sharedMesh;if(!a&&!b)continue;if(!a||!b||a.vertexCount!=b.vertexCount)throw new Exception("Mesh count "+pair.Key);
    var av=a.vertices;var bv=b.vertices;var an=a.normals;var bn=b.normals;var au=a.uv;var bu=b.uv;
    for(int i=0;i<av.Length;i++){vertexError=Mathf.Max(vertexError,(av[i]-bv[i]).magnitude);if(an.Length>i&&bn.Length>i)normalError=Mathf.Max(normalError,(an[i]-bn[i]).magnitude);if(au.Length>i&&bu.Length>i)uvError=Mathf.Max(uvError,(au[i]-bu[i]).magnitude);}meshCount++;
   }
   var animationRoot=all.OfType<Animator>().Single(a=>a.runtimeAnimatorController.name=="reverser").gameObject;
   var nativeClip=all.OfType<AnimationClip>().Single(c=>c.name=="reverser");var sourceClip=AssetDatabase.LoadAssetAtPath<AnimationClip>("Assets/Wardale5AT/AnimationSource/Clips/reverser.anim");
   var baseline=Object.Instantiate(animationRoot);var candidate=Object.Instantiate(animationRoot);var aa=baseline.GetComponent<Animator>();var ba=candidate.GetComponent<Animator>();aa.enabled=false;ba.enabled=false;
   var bindings=AnimationUtility.GetCurveBindings(sourceClip);float maxPosition=0,maxAngle=0;var details=new Dictionary<string,float>();
   for(int k=0;k<=200;k++){
    float time=nativeClip.length*k/200f;nativeClip.SampleAnimation(baseline,time);sourceClip.SampleAnimation(candidate,time);
    foreach(var bind in bindings){var a=baseline.transform.Find(bind.path);var b=candidate.transform.Find(bind.path);if(!a||!b)throw new Exception("Missing animation target "+bind.path);
     float d=(a.localPosition-b.localPosition).magnitude;maxPosition=Mathf.Max(maxPosition,d);maxAngle=Mathf.Max(maxAngle,Quaternion.Angle(a.localRotation,b.localRotation));if(!details.ContainsKey(bind.path))details[bind.path]=0;details[bind.path]=Mathf.Max(details[bind.path],d);
    }
   }
   File.WriteAllLines(Path.Combine(Work,"native-roundtrip.txt"),new[]{"Mesh instances "+meshCount,"Max native position error metres "+vertexError,"Max native normal error "+normalError,"Max native UV error "+uvError,"Reverser max position error metres "+maxPosition,"Reverser max angle error degrees "+maxAngle}.Concat(details.Select(p=>p.Key+" "+p.Value)));
   Object.DestroyImmediate(baseline);Object.DestroyImmediate(candidate);
   // Keep editable key times and reconstruct only native transforms that differ.
   if(maxPosition>.000001f||maxAngle>.01f){
    var sample=Object.Instantiate(animationRoot);sample.GetComponent<Animator>().enabled=false;
    foreach(var binding in bindings){
     var curve=AnimationUtility.GetEditorCurve(sourceClip,binding);var keys=curve.keys;var tr=sample.transform.Find(binding.path);if(!tr)throw new Exception("Missing curve path");
     for(int i=0;i<keys.Length;i++){nativeClip.SampleAnimation(sample,keys[i].time);var property=new SerializedObject(tr).FindProperty(binding.propertyName);if(property==null)throw new Exception("Cannot sample "+binding.propertyName);keys[i].value=property.floatValue;}
     var next=new AnimationCurve(keys){preWrapMode=curve.preWrapMode,postWrapMode=curve.postWrapMode};AnimationUtility.SetEditorCurve(sourceClip,binding,next);
    }
    EditorUtility.SetDirty(sourceClip);AssetDatabase.SaveAssets();Object.DestroyImmediate(sample);
   }
  }catch(Exception e){code=1;Debug.LogException(e);File.WriteAllText(Path.Combine(Work,"native-roundtrip-error.txt"),e.ToString());}EditorApplication.Exit(code);
 }
}
