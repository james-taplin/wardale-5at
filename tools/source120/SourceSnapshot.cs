using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object=UnityEngine.Object;

public static class SourceSnapshot
{
    [Serializable] class Raw { public string id,json; }
    [Serializable] class RawList { public Raw[] rows; }
    [Serializable] class Tex {public string id;public int width,height,format,mips;public bool linear;}
    [Serializable] class TexList {public Tex[] rows;}
    static string Work {get{return Environment.GetEnvironmentVariable("SOURCE_WORK");}}
    static string Bundle {get{return Environment.GetEnvironmentVariable("SOURCE_BUNDLE");}}
    static string Safe(string s){return Regex.Replace(s,"[^a-zA-Z0-9_. -]","_");}
    static long Id(Object o){string guid;long id;return AssetDatabase.TryGetGUIDAndLocalFileIdentifier(o,out guid,out id)?id:0;}
    public static void Inventory()
    {
        int code=0;try{
            var b=AssetBundle.LoadFromFile(Bundle);if(!b)throw new Exception("Bundle not loaded");
            var loaded=b.LoadAllAssets<Object>();
            var all=EditorUtility.CollectDependencies(loaded).Concat(loaded).Where(o=>o).Distinct().ToArray();
            File.WriteAllLines(Path.Combine(Work,"native-objects.tsv"),all.Select(o=>Id(o)+"\t"+o.GetType().FullName+"\t"+o.name+"\t"+AssetDatabase.GetAssetPath(o)));
            File.WriteAllLines(Path.Combine(Work,"native-roots.tsv"),loaded.OfType<GameObject>().Select(o=>Id(o)+"\t"+o.name+"\t"+o.GetComponentsInChildren<Transform>(true).Length));
            Debug.Log("SOURCE INVENTORY "+loaded.Length+" named "+all.Length+" dependencies");
        }catch(Exception e){code=1;Debug.LogException(e);File.WriteAllText(Path.Combine(Work,"ERROR.txt"),e.ToString());}
        EditorApplication.Exit(code);
    }
    static Dictionary<Object,Object> map=new Dictionary<Object,Object>();
    static List<Object> originals=new List<Object>();
    static Dictionary<long,Object> byId;
    static void Remap(Object target)
    {
        var so=new SerializedObject(target);var it=so.GetIterator();bool enter=true;
        while(it.Next(enter)) {enter=true;if(it.propertyType!=SerializedPropertyType.ObjectReference)continue;
            var val=it.objectReferenceValue;Object replacement;if(val&&map.TryGetValue(val,out replacement)&&replacement!=val)it.objectReferenceValue=replacement;
        }
        so.ApplyModifiedPropertiesWithoutUndo();if(target)EditorUtility.SetDirty(target);
    }
    static void CopyFields(Object source,Object target)
    {
        var a=new SerializedObject(source);var b=new SerializedObject(target);var it=a.GetIterator();bool enter=true;
        while(it.Next(enter)){enter=false;
            if(new[]{"m_Script","m_GameObject","m_CorrespondingSourceObject","m_PrefabInstance","m_PrefabAsset"}.Contains(it.name))continue;
            if(b.FindProperty(it.propertyPath)!=null)b.CopyFromSerializedProperty(it);
        }
        b.ApplyModifiedPropertiesWithoutUndo();Remap(target);
    }
    static void MapHierarchy(GameObject from,GameObject to)
    {
        map[from]=to;
        var a=from.GetComponents<Component>();var b=to.GetComponents<Component>();if(a.Length!=b.Length)throw new Exception("Component mismatch "+from.name);
        for(int i=0;i<a.Length;i++)if(a[i])map[a[i]]=b[i];
        if(from.transform.childCount!=to.transform.childCount)throw new Exception("Child mismatch "+from.name);
        for(int i=0;i<from.transform.childCount;i++)MapHierarchy(from.transform.GetChild(i).gameObject,to.transform.GetChild(i).gameObject);
    }
    public static void Export()
    {
        int code=0;try{
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            var bundle=AssetBundle.LoadFromFile(Bundle);if(!bundle)throw new Exception("Cannot load source bundle");
            var loaded=bundle.LoadAllAssets<Object>();
            originals=EditorUtility.CollectDependencies(loaded).Concat(loaded).Where(o=>o).Distinct().ToList();
            byId=originals.Where(o=>Id(o)!=0).GroupBy(Id).ToDictionary(g=>g.Key,g=>g.First());
            // Bundle-owned objects can expose their bundle container path as an asset path.
            foreach(var o in originals){var id=Id(o);if(id!=0&&!AssetDatabase.Contains(o))byId[id]=o;}
            var raw=JsonUtility.FromJson<RawList>(File.ReadAllText(Path.Combine(Work,"raw-serialized.json")));
            int restored=0;
            foreach(var row in raw.rows){Object obj;if(!byId.TryGetValue(long.Parse(row.id),out obj))throw new Exception("Cannot map native object "+row.id);
                string json=Regex.Replace(row.json,"\\{\\\"m_FileID\\\":(-?[0-9]+),\\\"m_PathID\\\":(-?[0-9]+)\\}",m=>{
                    long id=long.Parse(m.Groups[2].Value);Object reference=null;
                    if(id!=0&&!byId.TryGetValue(id,out reference))throw new Exception("Missing native reference "+id+" on "+row.id);
                    return "{\"instanceID\":"+(reference?reference.GetInstanceID():0)+"}";});
                EditorJsonUtility.FromJsonOverwrite(json,obj);restored++;
            }
            // Rehydrate CCL editor-only fields from its packed runtime fields before saving.
            var pack=loaded.OfType<CCL.Types.CustomCarPack>().Single();pack.AfterImport();
            foreach(var o in originals.OfType<CCL.Types.ICustomSerialized>())o.AfterImport();
            const string root="Assets/Wardale5AT";
            foreach(var sub in new[]{"Meshes","Materials","Textures","Animation","Configuration","Prefabs","Audio","Scenes"})Directory.CreateDirectory(root+"/Content/"+sub);
            AssetDatabase.Refresh();
            // Original authored audio, with the exact existing importer metadata.
            var sourceAudio=Environment.GetEnvironmentVariable("SOURCE_AUDIO");
            foreach(var a in originals.OfType<AudioClip>()){
                var path=root+"/Audio/"+a.name+Path.GetExtension(Directory.GetFiles(sourceAudio,a.name+".*").Single(p=>!p.EndsWith(".meta")));
                if(!File.Exists(path))throw new Exception("Audio source not copied "+path);
                var asset=AssetDatabase.LoadAssetAtPath<AudioClip>(path);if(!asset)throw new Exception("Audio import failed "+path);
                if(asset.samples!=a.samples||asset.channels!=a.channels||asset.frequency!=a.frequency)throw new Exception("Audio shape differs "+a.name);
                map[a]=asset;
            }
            var shaders=AssetDatabase.FindAssets("t:Shader",new[]{root+"/Shaders"}).Select(AssetDatabase.GUIDToAssetPath).Select(AssetDatabase.LoadAssetAtPath<Shader>).ToArray();
            var scripts=Directory.GetFiles("Assets/CarCreator/Bin","*.dll").SelectMany(AssetDatabase.LoadAllAssetsAtPath).OfType<MonoScript>().Where(x=>x.GetClass()!=null).ToArray();
            foreach(var script in originals.OfType<MonoScript>()){
                var replacement=scripts.FirstOrDefault(s=>s.GetClass()==script.GetClass());if(!replacement)throw new Exception("Missing SDK script "+script.name);map[script]=replacement;
            }
            foreach(var clip in originals.OfType<AnimationClip>()){
                var asset=AssetDatabase.LoadAssetAtPath<AnimationClip>(root+"/AnimationSource/Clips/"+clip.name+".anim");
                if(!asset||AnimationUtility.GetCurveBindings(asset).Length==0||Mathf.Abs(asset.length-clip.length)>.001f)throw new Exception("Editable source animation missing/different "+clip.name);map[clip]=asset;
            }
            foreach(var ctrl in originals.OfType<RuntimeAnimatorController>()){
                var asset=AssetDatabase.LoadAssetAtPath<UnityEditor.Animations.AnimatorController>(root+"/AnimationSource/Animators/"+ctrl.name+".controller");
                if(!asset||asset.layers.Length==0)throw new Exception("Editable controller missing "+ctrl.name);map[ctrl]=asset;
            }
            foreach(var s in originals.OfType<Shader>()){
                var replacement=shaders.FirstOrDefault(x=>x.name==s.name)??Shader.Find(s.name);
                if(!replacement)throw new Exception("No shader source or builtin "+s.name);map[s]=replacement;
            }
            var texRows=JsonUtility.FromJson<TexList>(File.ReadAllText(Path.Combine(Work,"textures.json"))).rows.ToDictionary(x=>long.Parse(x.id));
            var types=new[]{typeof(Mesh),typeof(Texture2D),typeof(Material),typeof(ScriptableObject)};
            AssetDatabase.StartAssetEditing();try{
            foreach(var type in types)foreach(var o in originals.Where(x=>type.IsAssignableFrom(x.GetType())&&!map.ContainsKey(x)&&!(x is MonoScript))){
                string old=AssetDatabase.GetAssetPath(o);
                if(!string.IsNullOrEmpty(old)&&!old.StartsWith("archive:/")&&AssetDatabase.Contains(o)&&AssetDatabase.LoadMainAssetAtPath(old)==o){map[o]=o;continue;}
                string folder=o is Mesh?"Meshes":o is Texture2D?"Textures":o is Material?"Materials":o is ScriptableObject?"Configuration":"Animation";
                Object clone;
                if(o is Texture2D){var row=texRows[Id(o)];var tex=new Texture2D(row.width,row.height,(TextureFormat)row.format,row.mips>1,row.linear);
                    tex.LoadRawTextureData(File.ReadAllBytes(Path.Combine(Work,"texture-data",row.id+".bin")));tex.Apply(false,false);var oldTex=(Texture2D)o;
                    tex.wrapModeU=oldTex.wrapModeU;tex.wrapModeV=oldTex.wrapModeV;tex.wrapModeW=oldTex.wrapModeW;tex.filterMode=oldTex.filterMode;tex.anisoLevel=oldTex.anisoLevel;tex.mipMapBias=oldTex.mipMapBias;clone=tex;
                }else if(o is ScriptableObject){clone=ScriptableObject.CreateInstance(o.GetType());CopyFields(o,clone);}
                else clone=Object.Instantiate(o);
                clone.name=o.name;clone.hideFlags=HideFlags.None;
                string ext=o is Material?".mat":o is AnimationClip?".anim":o is RuntimeAnimatorController?".controller":".asset";
                string dir=root+"/Content/"+folder+"/"+Id(o);Directory.CreateDirectory(dir);string path=dir+"/"+Safe(o.name)+ext;
                AssetDatabase.CreateAsset(clone,path);map[o]=clone;
            }
            }finally{AssetDatabase.StopAssetEditing();}
            var roots=originals.OfType<GameObject>().Where(g=>!g.transform.parent).ToArray();
            var pairs=new List<KeyValuePair<GameObject,GameObject>>();
            foreach(var g in roots){var clone=Object.Instantiate(g);clone.name=g.name;clone.hideFlags=HideFlags.None;
                foreach(var comp in clone.GetComponentsInChildren<Component>(true))if(comp)Remap(comp);
                var path=root+"/Content/Prefabs/"+Safe(g.name)+".prefab";
                var saved=PrefabUtility.SaveAsPrefabAsset(clone,path);if(!saved)throw new Exception("Failed prefab "+path);
                MapHierarchy(g,saved);pairs.Add(new KeyValuePair<GameObject,GameObject>(g,saved));Object.DestroyImmediate(clone);
            }
            // Copy once all objects have project IDs, then remap every object reference.
            foreach(var pair in map.ToArray()){
                if(pair.Key is Shader||pair.Key is AudioClip||pair.Key is MonoScript||pair.Key==pair.Value||pair.Key is GameObject||pair.Key is Transform)continue;
                if(pair.Key is Component||pair.Key is Material||pair.Key is ScriptableObject)CopyFields(pair.Key,pair.Value);
            }
            foreach(var pair in pairs){
                var sourceTransforms=pair.Key.GetComponentsInChildren<Transform>(true);
                foreach(var tr in sourceTransforms){var target=(Transform)map[tr];target.localPosition=tr.localPosition;target.localRotation=tr.localRotation;target.localScale=tr.localScale;
                    var go=target.gameObject;go.name=tr.gameObject.name;go.layer=tr.gameObject.layer;go.tag=tr.gameObject.tag;go.SetActive(tr.gameObject.activeSelf);
                    GameObjectUtility.SetStaticEditorFlags(go,GameObjectUtility.GetStaticEditorFlags(tr.gameObject));
                }
                PrefabUtility.SavePrefabAsset(pair.Value);
            }
            foreach(var pair in map.ToArray())if(pair.Value&&pair.Value!=pair.Key&&!(pair.Value is Shader)&&!(pair.Value is AudioClip)&&!(pair.Value is GameObject)&&!(pair.Value is Transform))Remap(pair.Value);
            var savedPack=(CCL.Types.CustomCarPack)map[pack];
            // Rebuild both editor-facing and packed data through standard CCL authoring.
            savedPack.Version="1.2";savedPack.OnValidate();foreach(var car in savedPack.Cars)car.ForceValidation();
            AssetDatabase.SaveAssets();
            // Edit-friendly assembly scene. Every physical and control root remains separate.
            var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            foreach(var car in savedPack.Cars)foreach(var variant in car.liveries){
                var holder=new GameObject(car.id);if(car.id=="PROTO5AT_tender")holder.transform.position=new Vector3(0,0,-9.8f);
                foreach(var p in new[]{variant.prefab,variant.interiorPrefab,variant.externalInteractablesPrefab})if(p){var instance=(GameObject)PrefabUtility.InstantiatePrefab(p,scene);instance.transform.SetParent(holder.transform,false);}
            }
            EditorSceneManager.SaveScene(scene,root+"/Content/Scenes/Wardale 5AT 1.2.unity");
            var checks=new List<string>();
            foreach(var v in savedPack.Cars.SelectMany(c=>c.liveries))foreach(var p in new[]{v.prefab,v.interiorPrefab,v.externalInteractablesPrefab}.Where(x=>x)){
                if(p.GetComponentsInChildren<MonoBehaviour>(true).Any(x=>x==null))throw new Exception("Missing script "+p.name);
                foreach(var e in p.GetComponentsInChildren<CCL.Types.Proxies.ExplosionModelHandlerProxy>(true)){
                    e.AfterImport();int n=e.materialSwaps.Sum(x=>x.affectedGameObjects.Length);if(n!=(v.id=="PROTO5AT"?408:104))throw new Exception("Explosion group count "+v.id+" "+n);checks.Add(v.id+" explosion targets "+n);
                }
            }
            AssetDatabase.SaveAssets();
            File.WriteAllLines(Path.Combine(Work,"export-objects.tsv"),map.Where(p=>p.Key!=p.Value).Select(p=>Id(p.Key)+"\t"+p.Key.GetType().FullName+"\t"+p.Key.name+"\t"+AssetDatabase.GetAssetPath(p.Value)));
            File.WriteAllLines(Path.Combine(Work,"export-checks.txt"),new[]{"Restored raw records "+restored,"Mapped project objects "+map.Count,"Saved prefab roots "+pairs.Count}.Concat(checks));
            Debug.Log("SOURCE EXPORT COMPLETE "+map.Count+" mapped objects");
        }catch(Exception e){code=1;Debug.LogException(e);File.WriteAllText(Path.Combine(Work,"ERROR.txt"),e.ToString());}
        EditorApplication.Exit(code);
    }
}
