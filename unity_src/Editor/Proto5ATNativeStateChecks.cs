using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using CCL.Types;
using CCL.Types.Proxies.Customization;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    static void CheckExportedNativeStates(string file)
    {
        var report=new List<string>();int count=0;
        Action<bool,string> check=(ok,label)=>{count++;report.Add((ok?"PASS ":"FAIL ")+label);if(!ok)throw new Exception(label);};
        var bundle=AssetBundle.LoadFromFile(file);
        try
        {
            var pack=bundle.LoadAllAssets<CustomCarPack>().Single();pack.AfterImport();
            check(pack.Cars.Length==2 && pack.Cars.Sum(c=>c.liveries.Count)==2,"one canonical engine and one canonical tender, no state variants");
            var sand=pack.PaintSubstitutions.Single(p=>p.Paint=="Null");sand.AfterImport();
            check(sand.Substitutions.Length==2,"native sand can has exactly two exterior substitutions");
            check(sand.Substitutions.Select(s=>s.Original.name).OrderBy(n=>n).SequenceEqual(new[]{"5AT_engine_surface","5AT_tender_surface"}),"sand leaves cab/independent instruments outside replacement table");
            foreach(var pair in sand.Substitutions)
            {
                check(pair.Substitute.shader.name==pair.Original.shader.name,"sand retains original Standard shader "+pair.Original.name);
                foreach(string p in new[]{"_MainTex","_MetallicGlossMap","_BumpMap"})
                {
                    var map=pair.Substitute.GetTexture(p) as Texture2D;check(map&&map.width==2048&&map.height==2048,"sand native2K "+pair.Original.name+" "+p);
                }
                foreach(string p in new[]{"_DetailAlbedoMap","_DetailNormalMap","_DetailMask"})check(pair.Substitute.GetTexture(p)==pair.Original.GetTexture(p),"sand preserves surface detail "+pair.Original.name+" "+p);
            }
            foreach(var car in pack.Cars)
            {
                var v=car.liveries.Single();
                check(v.prefab.GetComponent(T("CCL.Types.Proxies.ExplosionModelHandlerProxy")),car.id+" native appearance handler exported");
                if(v.interiorPrefab)check(v.explodedInteriorPrefab,car.id+" exploded interior bound");
                if(v.externalInteractablesPrefab)check(v.explodedExternalInteractablesPrefab,car.id+" exploded interactables bound");
                foreach(var prefab in new[]{v.explodedInteriorPrefab,v.explodedExternalInteractablesPrefab}.Where(p=>p))
                {
                    check(prefab.GetComponentsInChildren<TrainCarPaintProxy>(true).Length==0 && prefab.GetComponentsInChildren<MaterialSet>(true).Length==0,prefab.name+" reload cannot apply ordinary paint");
                    check(prefab.GetComponentsInChildren(T("CCL.Types.Proxies.Indicators.IndicatorEmissionProxy"),true).Length==0,prefab.name+" no dynamic emission reader can relight burnt lenses/fire");
                    foreach(var r in prefab.GetComponentsInChildren<Renderer>(true))foreach(var m in r.sharedMaterials.Where(m=>m))
                    {
                        check(m.name.StartsWith("SOL_Exploded_"),prefab.name+" "+r.name+" exploded material coverage");
                        check(m.shader.name=="Standard (Specular setup)" && m.GetColor("_SpecColor").maxColorComponent==0 && !m.IsKeywordEnabled("_EMISSION") && m.IsKeywordEnabled("_SPECULARHIGHLIGHTS_OFF") && m.IsKeywordEnabled("_GLOSSYREFLECTIONS_OFF"),m.name+" dull specular-zero material");
                    }
                }
            }
            // Dependencies are not necessarily top-level bundle assets. Follow the
            // actual handler and prefab references that the native importer uses.
            var bound=new List<Material>();
            foreach(var v in pack.Cars.SelectMany(c=>c.liveries))
            {
                var handler=v.prefab.GetComponent<CCL.Types.Proxies.ExplosionModelHandlerProxy>();handler.AfterImport();
                bound.AddRange(handler.materialSwaps.Select(s=>s.swapMaterial));
                foreach(var prefab in new[]{v.explodedInteriorPrefab,v.explodedExternalInteractablesPrefab}.Where(p=>p))
                    bound.AddRange(prefab.GetComponentsInChildren<Renderer>(true).SelectMany(r=>r.sharedMaterials));
            }
            var maps=bound.Where(m=>m && m.name.StartsWith("SOL_Exploded_")).Distinct().ToArray();
            foreach(string atlas in new[]{"engine","tender","cab"})
            {
                var mat=maps.First(m=>m.mainTexture && m.mainTexture.name=="5AT_"+atlas+"_albedo");
                check(mat.GetTexture("_SpecGlossMap")&&mat.GetTexture("_BumpMap"),"burnt "+atlas+" uses specular and normal maps");
                check(!mat.GetTexture("_OcclusionMap") && (!mat.HasProperty("_MetallicGlossMap") || !mat.GetTexture("_MetallicGlossMap")),"burnt "+atlas+" binds neither metallic nor fake occlusion");
            }
            report.Add("Checks: "+count+"; exit code: 0. Exported native assets; in-game sand/explosion/save/repair acceptance pending.");
        }
        finally{File.WriteAllLines(Path.Combine(outDir,"native-state-assets-checks.txt"),report);bundle.Unload(true);}
    }

    public static void ReviewNativeStates()
    {
        EditorApplication.update -= ReviewNativeStatesReady;
        EditorApplication.update += ReviewNativeStatesReady;
    }
    static void ReviewNativeStatesReady()
    {
        if(EditorApplication.isCompiling || EditorApplication.isUpdating)return;
        EditorApplication.update -= ReviewNativeStatesReady;
        string output=Environment.GetEnvironmentVariable("PROTO_CHECK_OUT");Directory.CreateDirectory(output);int code=0;AssetBundle bundle=null;
        try
        {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            var sourcePath=AssetDatabase.FindAssets("t:CustomCarPack",new[]{"Assets/_CCL_CARS/PROTO 5AT"}).Select(AssetDatabase.GUIDToAssetPath).Single();
            var pack=AssetDatabase.LoadAssetAtPath<CustomCarPack>(sourcePath);pack.AfterImport();
            File.WriteAllText(Path.Combine(output,"preview-context.txt"),"Unity source-prefab appearance review: "+sourcePath+". Raw exported serialization is checked separately; this is not an in-game image.");
            foreach(var p in pack.PaintSubstitutions)p.AfterImport();
            var key=new GameObject("State review key").AddComponent<Light>();key.type=LightType.Directional;key.intensity=1.15f;key.transform.rotation=Quaternion.Euler(35,-35,0);
            var fill=new GameObject("State review fill").AddComponent<Light>();fill.type=LightType.Directional;fill.intensity=.4f;fill.transform.rotation=Quaternion.Euler(25,155,0);
            RenderSettings.ambientMode=UnityEngine.Rendering.AmbientMode.Flat;RenderSettings.ambientLight=new Color(.42f,.45f,.48f);
            foreach(string state in new[]{"DVRT_New","Null","Exploded"})
            {
                var instances=new List<GameObject>();
                foreach(var car in pack.Cars)
                {
                    var v=car.liveries.Single();v.AfterImport();
                    foreach(var p in v.prefab.GetComponentsInChildren<CCL.Types.Proxies.ExplosionModelHandlerProxy>(true))p.AfterImport();
                    foreach(var s in v.prefab.GetComponents<MaterialSet>())s.AfterImport();
                    var body=Object.Instantiate(v.prefab);instances.Add(body);
                    var interior=state=="Exploded"?v.explodedInteriorPrefab:v.interiorPrefab;
                    var external=state=="Exploded"?v.explodedExternalInteractablesPrefab:v.externalInteractablesPrefab;
                    var parts=new List<GameObject>{body};
                    if(interior)parts.Add(Object.Instantiate(interior));if(external)parts.Add(Object.Instantiate(external));
                    instances.AddRange(parts.Skip(1));
                    foreach(var part in parts)
                    {
                        part.transform.position=car.id==Tender.Id?Tender.Origin+Vector3.back*TenderStandOff:Vector3.zero;
                        foreach(var a in part.GetComponentsInChildren<Animator>(true))a.enabled=false;
                        foreach(var ps in part.GetComponentsInChildren<ParticleSystem>(true))ps.gameObject.SetActive(false);
                        foreach(var l in part.GetComponentsInChildren<Light>(true))l.enabled=false;
                        foreach(var lod in part.GetComponentsInChildren<LODGroup>(true))lod.ForceLOD(0);
                        if(part==body && car.id==Loco.Id)part.transform.Find("[interior LOD]").gameObject.SetActive(false);
                        if(state=="Exploded")
                        {
                            foreach(var r in part.GetComponentsInChildren<Renderer>(true))r.sharedMaterials=r.sharedMaterials.Select(m=>m&&BurnMaterials.ContainsKey(m)?BurnMaterials[m]:m).ToArray();
                            // Reuse exported native proxy data rather than a separate preview paint map.
                            var h=part.GetComponent(T("CCL.Types.Proxies.ExplosionModelHandlerProxy"));
                            if(h)ApplyNativeExplosionProxyPreview(h);
                            var intact=part.transform.Find(DamageGlassIntact);if(intact)intact.gameObject.SetActive(false);
                            var collision=part.transform.Find(DamageGlassCollision);if(collision)collision.gameObject.SetActive(false);
                        }
                        else foreach(var set in part.GetComponents<MaterialSet>())
                        {
                            set.AfterImport();var subs=pack.PaintSubstitutions.Single(p=>p.Paint==state).Substitutions;
                            var pair=subs.FirstOrDefault(p=>p.Original==set.OriginalMaterial);
                            if(pair!=null)foreach(var replacement in set.Replacements) {var mats=replacement.Renderer.sharedMaterials;mats[replacement.MaterialIndex]=pair.Substitute;replacement.Renderer.sharedMaterials=mats;}
                        }
                    }
                }
                Capture(Path.Combine(output,state+"_right.png"),new Vector3(19,4,-2.7f),new Vector3(0,1.9f,-3.7f),7.8f);
                Capture(Path.Combine(output,state+"_left.png"),new Vector3(-19,4,-2.7f),new Vector3(0,1.9f,-3.7f),7.8f);
                Capture(Path.Combine(output,state+"_backhead.png"),new Vector3(0,2.90f,-4.6f),new Vector3(0,2.62f,-2.80f),1.08f);
                foreach(var i in instances)Object.DestroyImmediate(i);
            }
        }
        catch(Exception e){code=1;File.WriteAllText(Path.Combine(output,"review-error.txt"),e.ToString());}
        finally{if(bundle)bundle.Unload(true);EditorApplication.Exit(code);}
    }
    static void ApplyNativeExplosionProxyPreview(Component proxy)
    {
        proxy.GetType().GetMethod("AfterImport",BF).Invoke(proxy,null);
        var disables=(GameObject[])NativeField(proxy,"gameObjectsToDisable");foreach(var go in disables)if(go)go.SetActive(false);
        foreach(object swap in (System.Collections.IEnumerable)NativeField(proxy,"materialSwaps"))
        {
            var material=(Material)NativeField(swap,"swapMaterial");
            foreach(GameObject go in (System.Collections.IEnumerable)NativeField(swap,"affectedGameObjects"))
                foreach(var renderer in go.GetComponentsInChildren<Renderer>())renderer.sharedMaterial=material;
        }
    }
}
