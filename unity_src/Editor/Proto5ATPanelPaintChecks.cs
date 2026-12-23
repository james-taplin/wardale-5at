// Editor-only regression using the installed Skin Manager texture fallback.
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using CCL.Types;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    static bool IsPaintedPanel(string name)=>new[]{"cab_door_L","cab_door_R","cab_rear_door"}.Contains(name)||name.StartsWith("tender_oil_door_")||name.StartsWith("tender_battery_door_");
    public static void ReviewPanelPaint()
    {
        string output=Environment.GetEnvironmentVariable("PROTO_CHECK_OUT");Directory.CreateDirectory(output);
        bool baseline=Environment.GetEnvironmentVariable("PROTO_PANEL_PAINT_BASELINE")=="1";
        var report=new StringBuilder();int checks=0,failures=0;
        Action<bool,string> check=(ok,label)=>{checks++;report.AppendLine((ok?"PASS ":"FAIL ")+label);if(!ok)failures++;};
        string game=@"B:\SteamLibrary\steamapps\common\Derail Valley";string managed=Path.Combine(game,"DerailValley_Data/Managed");
        ResolveEventHandler resolver=(s,e)=>{
            string name=new AssemblyName(e.Name).Name+".dll";
            foreach(string dir in new[]{managed,Path.Combine(game,"Mods/SkinManagerMod"),Path.Combine(game,"Mods/DVLangHelper"),Path.Combine(managed,"UnityModManager")}){string p=Path.Combine(dir,name);if(File.Exists(p))return Assembly.LoadFrom(p);}return null;
        };
        AppDomain.CurrentDomain.AssemblyResolve+=resolver;
        try
        {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            var bundle=AssetBundle.LoadFromFile(Environment.GetEnvironmentVariable("PROTO_REVIEW_BUNDLE"));var pack=bundle.LoadAllAssets<CustomCarPack>().Single();pack.AfterImport();
            var sm=Assembly.LoadFrom(Path.Combine(game,"Mods/SkinManagerMod/SkinManagerMod.dll"));
            var things=Assembly.LoadFrom(Path.Combine(managed,"DV.ThingTypes.dll"));
            var liveryType=things.GetType("DV.ThingTypes.TrainCarLivery",true);
            var dataType=sm.GetType("SkinManagerMod.CarMaterialData",true);var altType=dataType.GetNestedType("ThemeAlternative");
            var skinType=sm.GetType("SkinManagerMod.Skin",true);var themeType=sm.GetType("SMShared.Json.BaseTheme",true);
            var fallback=sm.GetType("SkinManagerMod.TextureUtility",true).GetMethod("ApplyTexturesToMaterial",BF);
            var applyRenderer=sm.GetType("SkinManagerMod.TextureUtility",true).GetMethod("ApplyTextures",new[]{typeof(MeshRenderer),skinType,dataType});
            var alternatives=(IDictionary)dataType.GetField("_materialSubstitutes",BF).GetValue(null);
            var lookup=dataType.GetMethod("GetDataForMaterial",new[]{typeof(Material)});
            foreach(var car in pack.Cars)
            {
                string atlas=car.id==Loco.Id?"engine":"tender";var variant=car.liveries.Single();
                var clean=pack.PaintSubstitutions.Single(p=>p.Paint=="DVRT_New").Substitutions.Single(p=>p.Original.name=="5AT_"+atlas+"_surface").Substitute;
                var dirty=pack.PaintSubstitutions.Single(p=>p.Paint=="DVRT").Substitutions.Single(p=>p.Original.name=="5AT_"+atlas+"_surface").Substitute;
                var original=pack.PaintSubstitutions.Single(p=>p.Paint=="DVRT").Substitutions.Single(p=>p.Original.name=="5AT_"+atlas+"_surface").Original;
                var list=(IList)Activator.CreateInstance(typeof(List<>).MakeGenericType(altType));list.Add(Activator.CreateInstance(altType,new object[]{Enum.Parse(themeType,"Pristine"),clean}));alternatives[original.name]=list;
                var livery=ScriptableObject.CreateInstance(liveryType);liveryType.GetField("id",BF).SetValue(livery,car.id);liveryType.GetField("prefab",BF).SetValue(livery,variant.prefab);liveryType.GetField("interiorPrefab",BF).SetValue(livery,variant.interiorPrefab);
                var data=Activator.CreateInstance(dataType,new object[]{livery});
                check(lookup.Invoke(data,new object[]{original})!=null,car.id+" actual Skin Manager indexes the base material");
                check(baseline?lookup.Invoke(data,new object[]{dirty})==null:lookup.Invoke(data,new object[]{dirty})!=null,car.id+(baseline?" reproduces missing black-material fallback lookup":" black material is recognized by repaint fallback"));
                check(baseline?original!=dirty:original==dirty,car.id+(baseline?" reproduces blue base instead of Skin Manager's expected DVRT base":" uses dirty DVRT as the standard base material"));
                if(!baseline)check(lookup.Invoke(data,new object[]{clean})!=null,car.id+" clean material is recognized by repaint fallback");
                foreach(string nativeTheme in baseline?new[]{"DVRT_New"}:new[]{"DVRT_New","DVRT"})
                {
                    var skin=skinType.GetMethod("Default",new[]{typeof(string),themeType}).Invoke(null,new[]{(object)car.id,Enum.Parse(themeType,nativeTheme=="DVRT_New"?"Pristine":"DVRT")});
                    var expected=nativeTheme=="DVRT_New"?clean:dirty;
                    foreach(var staleSource in baseline?new[]{dirty}:new[]{dirty,clean})
                    {
                        var stale=new Material(staleSource);stale.name=staleSource.name+" (Instance)";
                        // This is the installed method used on loaded external
                        // panels, even when a previous material instance remains.
                        fallback.Invoke(null,new object[]{stale,skin,data});
                        foreach(string prop in new[]{"_MainTex","_MetallicGlossMap","_BumpMap"})
                        {
                            bool matches=stale.GetTexture(prop)==expected.GetTexture(prop);
                            check(baseline?!matches:matches,car.id+" "+nativeTheme+" from "+staleSource.name+" "+prop+(baseline?" reproduces stale black texture":" restored to selected finish"));
                        }
                        Object.DestroyImmediate(stale);
                    }
                }
                var roots=variant.AllPrefabs.Select(p=>Object.Instantiate(p)).ToArray();
                foreach(var root in roots)root.transform.position=car.id==Tender.Id?Tender.Origin+Vector3.back*TenderStandOff:Vector3.zero;
                var panels=roots.SelectMany(r=>r.GetComponentsInChildren<MeshRenderer>(true)).Where(r=>IsPaintedPanel(r.name)||(r.name.StartsWith("Visual LOD") && IsPaintedPanel(r.transform.parent.name))).ToArray();
                check(panels.Length>0,car.id+" moving doors/hatches and their LODs are included");
                foreach(var panel in panels)
                {
                    var mats=panel.sharedMaterials;
                    check(mats.Any(m=>m==original),car.id+" "+panel.name+" exterior uses the canonical base material");
                    if(!baseline)
                    foreach(string nativeTheme in new[]{"DVRT","DVRT_New","DVRT","DVRT_New"})
                    {
                        var skin=skinType.GetMethod("Default",new[]{typeof(string),themeType}).Invoke(null,new[]{(object)car.id,Enum.Parse(themeType,nativeTheme=="DVRT_New"?"Pristine":"DVRT")});
                        var instance=new Material(nativeTheme=="DVRT"?clean:dirty);instance.name=original.name+" (Instance)";fallback.Invoke(null,new object[]{instance,skin,data});
                        check(instance.mainTexture==(nativeTheme=="DVRT"?dirty:clean).mainTexture,car.id+" "+panel.name+" alternating repaint "+nativeTheme+" restores correct albedo");Object.DestroyImmediate(instance);
                    }
                }
                if(!baseline)
                {
                    var renderers=roots.SelectMany(r=>r.GetComponentsInChildren<MeshRenderer>(true)).ToArray();
                    var key=new GameObject("Repaint diagnostic light").AddComponent<Light>();key.type=LightType.Directional;key.intensity=1.1f;key.transform.rotation=Quaternion.Euler(35,115,0);
                    RenderSettings.ambientMode=UnityEngine.Rendering.AmbientMode.Flat;RenderSettings.ambientLight=new Color(.4f,.4f,.4f);
                    foreach(var r in roots)
                    {
                        foreach(var a in r.GetComponentsInChildren<Animator>(true))a.enabled=false;
                        foreach(var p in r.GetComponentsInChildren<ParticleSystem>(true))p.gameObject.SetActive(false);
                        foreach(var l in r.GetComponentsInChildren<Light>(true))l.enabled=false;
                        foreach(var g in r.GetComponentsInChildren<LODGroup>(true))g.ForceLOD(0);
                    }
                    int pass=0;
                    foreach(string nativeTheme in new[]{"DVRT","DVRT_New","DVRT","DVRT_New"})
                    {
                        var skin=skinType.GetMethod("Default",new[]{typeof(string),themeType}).Invoke(null,new[]{(object)car.id,Enum.Parse(themeType,nativeTheme=="DVRT_New"?"Pristine":"DVRT")});
                        foreach(var r in renderers)applyRenderer.Invoke(null,new object[]{r,skin,data});
                        var expected=nativeTheme=="DVRT"?dirty:clean;
                        foreach(string prop in new[]{"_MainTex","_MetallicGlossMap","_BumpMap"})
                            check(panels.All(p=>p.sharedMaterials.Where(m=>m.name.StartsWith(original.name)).All(m=>m.GetTexture(prop)==expected.GetTexture(prop))),car.id+" actual renderer repaint "+pass+" "+nativeTheme+" updates every panel's "+prop);
                        var target=car.id==Loco.Id?new Vector3(1.25f,2.5f,-4.4f):Tender.Origin+Vector3.back*TenderStandOff+new Vector3(1.3f,2.6f,-.6f);
                        Capture(Path.Combine(output,car.id+"_"+pass+"_"+nativeTheme+".png"),target+new Vector3(3,.35f,-.7f),target,car.id==Loco.Id?.82f:1.65f);pass++;
                    }
                    Object.DestroyImmediate(key.gameObject);
                }
                foreach(var root in roots)Object.DestroyImmediate(root);Object.DestroyImmediate(livery);
            }
            report.AppendLine("Installed Skin Manager TextureUtility.ApplyTexturesToMaterial and CarMaterialData executed against the exported pack; no game state or installed mod changed.");bundle.Unload(true);
        }
        catch(Exception e){failures++;report.AppendLine("EXCEPTION "+e);}
        finally{AppDomain.CurrentDomain.AssemblyResolve-=resolver;}
        report.AppendLine("BundleSHA256: "+BitConverter.ToString(System.Security.Cryptography.SHA256.Create().ComputeHash(File.ReadAllBytes(Environment.GetEnvironmentVariable("PROTO_REVIEW_BUNDLE")))).Replace("-","").ToLowerInvariant());
        report.AppendLine("Checks: "+checks+"; failures: "+failures);File.WriteAllText(Path.Combine(output,"checks.txt"),report.ToString());EditorApplication.Exit(failures==0?0:1);
    }
}
