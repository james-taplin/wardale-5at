// Editor-only reproduction of Skin Manager's removal/repaint contract.
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using CCL.Types;
using CCL.Types.Proxies.Customization;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    static readonly List<Action> PanelFixtureActions=new List<Action>();
    static StringBuilder panelReport;static int panelChecks,panelFailures,panelWaitFrame;static string panelOutput;
    public static void CheckBuiltinPanels(){EditorApplication.update+=StartBuiltinPanelFixture;}
    static void StartBuiltinPanelFixture()
    {
        if(EditorApplication.isCompiling||EditorApplication.isUpdating)return;
        EditorApplication.update-=StartBuiltinPanelFixture;
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
        SessionState.SetBool("PROTO5AT.BuiltinPanelFixture",true);ScheduleBuiltinPanelFixture();EditorApplication.isPlaying=true;
    }
    [InitializeOnLoadMethod]static void ScheduleBuiltinPanelFixture()
    {
        if(SessionState.GetBool("PROTO5AT.BuiltinPanelFixture",false))EditorApplication.update+=ResumeBuiltinPanelFixture;
    }
    static void ResumeBuiltinPanelFixture()
    {
        if(!EditorApplication.isPlaying)return;
        EditorApplication.update-=ResumeBuiltinPanelFixture;SessionState.EraseBool("PROTO5AT.BuiltinPanelFixture");
        EditorApplication.delayCall+=SetupBuiltinPanelFixture;
    }
    static void PanelCheck(bool ok,string text){panelChecks++;panelReport.AppendLine((ok?"PASS ":"FAIL ")+text);if(!ok)panelFailures++;}
    static void SetupBuiltinPanelFixture()
    {
        panelOutput=Environment.GetEnvironmentVariable("PROTO_CHECK_OUT");Directory.CreateDirectory(panelOutput);
        panelReport=new StringBuilder();panelChecks=panelFailures=0;PanelFixtureActions.Clear();
        string game=@"B:\SteamLibrary\steamapps\common\Derail Valley";
        AppDomain.CurrentDomain.AssemblyResolve+=(s,e)=>{
            string name=new AssemblyName(e.Name).Name+".dll";
            string p=Directory.GetFiles(Path.Combine(game,"DerailValley_Data/Managed"),name,SearchOption.AllDirectories).FirstOrDefault()
                ??Directory.GetFiles(Path.Combine(game,"Mods"),name,SearchOption.AllDirectories).FirstOrDefault();
            return p==null?null:Assembly.LoadFrom(p);
        };
        try{
            var native=Assembly.LoadFrom(Path.Combine(game,"DerailValley_Data/Managed/Assembly-CSharp.dll"));
            var sm=Assembly.LoadFrom(Path.Combine(game,"Mods/SkinManagerMod/SkinManagerMod.dll"));
            var main=sm.GetType("SkinManagerMod.Main",true);
            var settings=main.GetProperty("Settings",BF);
            settings.GetSetMethod(true).Invoke(null,new[]{Activator.CreateInstance(settings.PropertyType)});
            var things=Assembly.LoadFrom(Path.Combine(game,"DerailValley_Data/Managed/DV.ThingTypes.dll"));
            var nativePaint=native.GetType("DV.Customization.Paint.TrainCarPaint",true);
            var setType=nativePaint.GetNestedType("MaterialSet");var refType=nativePaint.GetNestedType("RendererMaterialReplacement");
            var themeType=native.GetType("DV.Customization.Paint.PaintTheme",true);var subType=themeType.GetNestedType("Substitution");
            var custom=sm.GetType("SkinManagerMod.CustomPaintTheme",true);var skinType=sm.GetType("SkinManagerMod.Skin",true);
            var skinTextureType=sm.GetType("SkinManagerMod.SkinTexture",true);var baseTheme=sm.GetType("SMShared.Json.BaseTheme",true);
            bool diskDiscovery=!string.IsNullOrEmpty(Environment.GetEnvironmentVariable("PROTO_SKIN_COMPAT_PATH"));
            bool integratedLoader=Environment.GetEnvironmentVariable("PROTO_INTEGRATED_PAINT_LOADER")=="1";
            Type integratedType=null;bool integratedRegistered=false;
            var provider=sm.GetType("SkinManagerMod.SkinProvider",true);
            MethodInfo reloadSkinMod=provider.GetMethod("ReloadSkinMod",BF);
            object compatibilityMod=null;
            var dataType=sm.GetType("SkinManagerMod.CarMaterialData",true);
            var dataCache=(IDictionary)dataType.GetField("_liveryToMaterialsMap",BF).GetValue(null);
            var strip=sm.GetType("SkinManagerMod.Patches.TrainCarPatches",true).GetMethod("BeforeInitializePaint",BF);
            var nativeApply=nativePaint.GetMethod("UpdateTheme",BF);
            var cclApply=sm.GetType("SkinManagerMod.Patches.TrainCarPaintPatches",true).GetMethod("ApplyCCLSubstitutions",BF);
            var packPath=AssetDatabase.FindAssets("t:CustomCarPack",new[]{"Assets/_CCL_CARS/PROTO 5AT"}).Select(AssetDatabase.GUIDToAssetPath).Single();
            var pack=AssetDatabase.LoadAssetAtPath<CustomCarPack>(packPath);pack.AfterImport();
            foreach(var definition in pack.PaintSubstitutions)definition.AfterImport();
            var discoveryThemes=new Dictionary<string,Object>();
            if(diskDiscovery){
                // Execute the installed disk-discovery implementation before and
                // after the CCL registration boundary. No skins/textures are
                // registered manually in this mode.
                string compatibilityPath=Environment.GetEnvironmentVariable("PROTO_SKIN_COMPAT_PATH");
                string baselinePath=Environment.GetEnvironmentVariable("PROTO_SKIN_BASELINE_PATH");
                var umm=Assembly.LoadFrom(Path.Combine(game,"DerailValley_Data/Managed/UnityModManager/UnityModManager.dll"));
                var modType=umm.GetType("UnityModManagerNet.UnityModManager+ModEntry",true);
                var infoType=umm.GetType("UnityModManagerNet.UnityModManager+ModInfo",true);
                Func<string,string,object> createMod=(path,id)=>{
                    var info=Activator.CreateInstance(infoType);
                    foreach(var field in new[]{("Id",id),("Version",Version),("ManagerVersion","0.27.3")})infoType.GetField(field.Item1,BF).SetValue(info,field.Item2);
                    var mod=Activator.CreateInstance(modType,new object[]{info,path+Path.DirectorySeparatorChar});
                    modType.GetField("mActive",BF).SetValue(mod,true);
                    modType.GetField("mStarted",BF).SetValue(mod,true);
                    return mod;
                };
                var fixtureMod=createMod(panelOutput,"PROTO5AT_PaintFixture");
                main.GetProperty("Instance",BF).GetSetMethod(true).Invoke(null,new[]{fixtureMod});
                var globals=ScriptableObject.CreateInstance(native.GetType("DV.Globals",true));
                var model=ScriptableObject.CreateInstance(things.GetType("DV.ThingTypes.DVObjectModel",true));
                var liveries=(IList)Activator.CreateInstance(typeof(List<>).MakeGenericType(things.GetType("DV.ThingTypes.TrainCarLivery",true)));
                model.GetType().GetField("_liveries",BF).SetValue(model,liveries);
                globals.GetType().GetField("types",BF).SetValue(globals,model);
                globals.GetType().GetField("_current",BF).SetValue(null,globals);
                model.GetType().GetField("current",BF).SetValue(null,model);
                var baselineMod=createMod(baselinePath,"PROTO5AT_Baseline");
                int rejected=(int)reloadSkinMod.Invoke(null,new[]{baselineMod,(object)true});
                PanelCheck(rejected==0,"actual disk discovery rejects the six embedded definitions before CCL livery registration");
                foreach(var v in pack.Cars.SelectMany(c=>c.liveries)){
                    v.AfterImport();
                    var registered=ScriptableObject.CreateInstance(things.GetType("DV.ThingTypes.TrainCarLivery",true));
                    registered.GetType().GetField("id",BF).SetValue(registered,v.id);
                    registered.GetType().GetField("prefab",BF).SetValue(registered,v.prefab);
                    registered.GetType().GetField("interiorPrefab",BF).SetValue(registered,v.interiorPrefab);
                    liveries.Add(registered);
                }
                compatibilityMod=createMod(compatibilityPath,integratedLoader?"PROTO5AT":"PROTO5AT_BuiltinPaints");
                var json=File.ReadAllText(Path.Combine(compatibilityPath,"Info.json"));
                if(integratedLoader){
                    var entries=(IList)umm.GetType("UnityModManagerNet.UnityModManager").GetField("modEntries",BF).GetValue(null);
                    var skinHost=createMod(panelOutput,"SkinManagerMod");modType.GetField("mAssembly",BF).SetValue(skinHost,sm);entries.Add(skinHost);
                    main.GetProperty("Instance",BF).GetSetMethod(true).Invoke(null,new[]{skinHost});
                    var modInfo=modType.GetField("Info",BF).GetValue(compatibilityMod);infoType.GetField("EntryMethod",BF).SetValue(modInfo,"Wardale5AT.Paints.Load");entries.Add(compatibilityMod);
                    var assembly=Assembly.LoadFrom(Path.Combine(compatibilityPath,"Wardale5ATPaints.dll"));integratedType=assembly.GetType("Wardale5AT.Paints");
                    integratedType.GetMethod("Load").Invoke(null,new[]{compatibilityMod});
                    PanelCheck(json.Contains("Wardale5ATPaints.dll")&&json.Contains("Wardale5AT.Paints.Load"),"single main mod supplies the pack-specific loader and embedded paint data");
                }else PanelCheck(json.Contains("PROTO5AT-"+Version)&&json.Contains("SkinManagerMod")&&!json.Contains("EntryMethod")&&!json.Contains("AssemblyName"),"separate data mod declares load-order dependencies and contains no runtime entry point");
            }
            foreach(var variant in pack.Cars.SelectMany(c=>c.liveries)){
                variant.AfterImport();var body=Object.Instantiate(variant.prefab);body.SetActive(false);
                foreach(var a in body.GetComponentsInChildren<Animator>(true))a.enabled=false;
                foreach(var p in body.GetComponentsInChildren<ParticleSystem>(true))p.gameObject.SetActive(false);
                foreach(var l in body.GetComponentsInChildren<Light>(true))l.enabled=false;
                var ext=Object.Instantiate(variant.externalInteractablesPrefab,body.transform);
                var car=body.AddComponent(native.GetType("TrainCar",true));
                var livery=ScriptableObject.CreateInstance(things.GetType("DV.ThingTypes.TrainCarLivery",true));
                livery.GetType().GetField("id",BF).SetValue(livery,variant.id);
                livery.GetType().GetField("prefab",BF).SetValue(livery,variant.prefab);
                livery.GetType().GetField("interiorPrefab",BF).SetValue(livery,variant.interiorPrefab);
                var parentField=livery.GetType().GetField("parentType",BF);
                var parent=ScriptableObject.CreateInstance(parentField.FieldType);
                parent.GetType().GetField("id",BF).SetValue(parent,variant.id);
                parentField.SetValue(livery,parent);
                car.GetType().GetField("carLivery",BF).SetValue(car,livery);
                dataCache[variant.id]=Activator.CreateInstance(dataType,new object[]{livery});
                var themes=new Dictionary<string,Object>();
                foreach(string name in new[]{"DVRT","DVRT_New","Null"}){
                    if(diskDiscovery&&discoveryThemes.ContainsKey(name)){themes[name]=discoveryThemes[name];continue;}
                    var theme=ScriptableObject.CreateInstance(custom);theme.name=name;
                    var list=(IList)custom.GetField("CCLSubstitutions",BF).GetValue(theme);
                    foreach(var row in pack.PaintSubstitutions.Single(d=>d.Paint==name).Substitutions){
                        var value=Activator.CreateInstance(subType);subType.GetField("original",BF).SetValue(value,row.Original);subType.GetField("substitute",BF).SetValue(value,row.Substitute);list.Add(value);
                    }
                    var nativeSubs=Array.CreateInstance(subType,list.Count);list.CopyTo(nativeSubs,0);
                    themeType.GetField("substitutions",BF).SetValue(theme,nativeSubs);
                    themes[name]=theme;
                    if(diskDiscovery){discoveryThemes[name]=theme;((IDictionary)provider.GetField("_themeDict",BF).GetValue(null))[name]=theme;}
                }
                Func<GameObject,Component> map=root=>{
                    Component exterior=null;
                    foreach(var proxy in root.GetComponents<TrainCarPaintProxy>()){
                        var paint=root.AddComponent(nativePaint);
                        nativePaint.GetField("targetArea",BF).SetValue(paint,Enum.ToObject(nativePaint.GetField("targetArea",BF).FieldType,(int)proxy.targetArea));
                        nativePaint.GetField("currentTheme",BF).SetValue(paint,themes["DVRT_New"]);
                        var sets=Array.CreateInstance(setType,proxy.Sets.Count);
                        for(int j=0;j<sets.Length;j++){
                            var src=proxy.Sets[j];src.AfterImport();var set=Activator.CreateInstance(setType);
                            setType.GetField("originalMaterial",BF).SetValue(set,src.OriginalMaterial);
                            var refs=Array.CreateInstance(refType,src.Replacements.Length);
                            for(int k=0;k<refs.Length;k++)refs.SetValue(Activator.CreateInstance(refType,new object[]{src.Replacements[k].Renderer,src.Replacements[k].MaterialIndex}),k);
                            setType.GetField("renderers",BF).SetValue(set,refs);sets.SetValue(set,j);
                        }
                        nativePaint.GetField("sets",BF).SetValue(paint,sets);
                        if(proxy.targetArea==TrainCarPaintProxy.Target.Exterior)exterior=paint;
                    }return exterior;
                };
                var bodyPaint=map(body);var extPaint=map(ext);
                car.GetType().GetField("<PaintExterior>k__BackingField",BF).SetValue(car,bodyPaint);
                var extSet=ext.GetComponents<MaterialSet>().Single(s=>s.OriginalMaterial.name=="5AT_"+(variant.id==Loco.Id?"engine":"tender")+"_surface");
                extSet.AfterImport();var slots=extSet.Replacements;
                Func<string,Material> finish=name=>pack.PaintSubstitutions.Single(d=>d.Paint==name).Substitutions.Single(s=>s.Original==extSet.OriginalMaterial).Substitute;
                nativeApply.Invoke(extPaint,null);
                PanelCheck(slots.All(s=>s.Renderer.sharedMaterials[s.MaterialIndex]==finish("DVRT_New")),variant.id+" plain native CCL reaches every external slot");
                nativePaint.GetField("currentTheme",BF).SetValue(extPaint,themes["DVRT"]);nativeApply.Invoke(extPaint,null);
                strip.Invoke(null,new object[]{ext});
                PanelFixtureActions.Add(()=>{
                    PanelCheck(ext.GetComponents(nativePaint).Length==0,variant.id+" actual Skin Manager prefix removes external native painters");
                    if(!diskDiscovery||variant.id==Loco.Id){
                        cclApply.Invoke(null,new object[]{bodyPaint,themes["DVRT_New"]});
                        custom.GetMethod("Apply").Invoke(themes["DVRT_New"],new object[]{ext,car});
                        PanelCheck(slots.All(s=>s.Renderer.sharedMaterials[s.MaterialIndex].mainTexture==finish("DVRT").mainTexture),variant.id+" baseline reproduces dirty panels after pristine CCL substitution");
                    }
                    if(diskDiscovery){
                        int loaded;
                        if(integratedLoader){
                            if(!integratedRegistered){
                                var update=compatibilityMod.GetType().GetField("OnUpdate",BF).GetValue(compatibilityMod) as Delegate;
                                update.DynamicInvoke(compatibilityMod,0.016f);integratedRegistered=true;
                            }
                            loaded=0;foreach(var collection in (IEnumerable)provider.GetField("skinConfigs",BF).GetValue(null))
                                if(ReferenceEquals(collection.GetType().GetField("modEntry",BF).GetValue(collection),compatibilityMod))loaded=((IEnumerable)collection.GetType().GetField("Configs",BF).GetValue(collection)).Cast<object>().Count();
                        }else loaded=(int)reloadSkinMod.Invoke(null,new[]{compatibilityMod,(object)true});
                        PanelCheck(loaded==6,variant.id+" installed Skin Manager discovers all six configs "+(integratedLoader?"through the bundled loader":"from the separate data mod")+" after registration");
                        foreach(string name in new[]{"DVRT","DVRT_New","Null"}){
                            var found=provider.GetMethod("FindSkinByName",new[]{typeof(string),typeof(string)}).Invoke(null,new object[]{variant.id,name});
                            PanelCheck(found!=null&&((IList)skinType.GetField("SkinTextures",BF).GetValue(found)).Count==3,variant.id+" "+name+" actual disk loader registers the three named PNG maps");
                        }
                    }else foreach(string name in new[]{"DVRT","DVRT_New","Null"}){
                        var skin=skinType.GetMethod("Default",new[]{typeof(string),baseTheme}).Invoke(null,new[]{(object)variant.id,Enum.Parse(baseTheme,"DVRT")});
                        var textures=(IList)skinType.GetField("SkinTextures",BF).GetValue(skin);
                        foreach(string prop in new[]{"_MainTex","_MetallicGlossMap","_BumpMap"}){
                            var texture=(Texture2D)finish(name).GetTexture(prop);
                            textures.Add(Activator.CreateInstance(skinTextureType,new object[]{texture.name,texture,null}));
                        }
                        custom.GetMethod("AddSkin").Invoke(themes[name],new[]{skin});
                    }
                    var cabSlots=ext.GetComponentsInChildren<Renderer>(true)
                        .SelectMany(r=>r.sharedMaterials.Select((m,index)=>(renderer:r,index:index,material:m)))
                        .Where(s=>s.material&&s.material.name.Replace(" (Instance)","")=="5AT_cab_surface")
                        .Select(s=>(renderer:s.renderer,index:s.index,texture:s.material.mainTexture)).ToArray();
                    if(variant.id==Loco.Id)PanelCheck(cabSlots.Length>0,variant.id+" actual cab material slots are included in preservation check");
                    else if(cabSlots.Length==0)panelReport.AppendLine("N/A "+variant.id+" external interactables do not contain a cab atlas; cab-map preservation belongs to the locomotive checks.");
                    foreach(string name in new[]{"DVRT_New","DVRT","Null","DVRT_New","DVRT"}){
                        custom.GetMethod("Apply").Invoke(themes[name],new object[]{ext,car});
                        foreach(string prop in new[]{"_MainTex","_MetallicGlossMap","_BumpMap"})
                        {
                            Texture expected=finish(name).GetTexture(prop);
                            if(diskDiscovery){
                                var found=provider.GetMethod("FindSkinByName",new[]{typeof(string),typeof(string)}).Invoke(null,new object[]{variant.id,name});
                                var loadedMap=skinType.GetMethod("GetTexture",new[]{typeof(string)}).Invoke(found,new object[]{expected.name});
                                expected=(Texture)skinTextureType.GetProperty("TextureData",BF).GetValue(loadedMap,null);
                            }
                            PanelCheck(slots.All(s=>s.Renderer.sharedMaterials[s.MaterialIndex].GetTexture(prop)==expected),variant.id+" "+(diskDiscovery?"disk-discovered ":"explicit ")+name+" updates all external "+prop+" slots");
                        }
                        if(cabSlots.Length>0)PanelCheck(cabSlots.All(s=>s.renderer.sharedMaterials[s.index].mainTexture==s.texture),variant.id+" "+name+" retains cab atlas on actual renderer slots");
                    }
                    panelReport.AppendLine(variant.id+": "+slots.Length+" external atlas slots exercised, including lower LODs.");
                });
            }
            if(integratedLoader)PanelFixtureActions.Add(()=>integratedType.GetMethod("Unload",BF).Invoke(null,new[]{compatibilityMod}));
            panelWaitFrame=Time.frameCount+2;EditorApplication.update+=FinishBuiltinPanelFixture;
        }catch(Exception e){panelFailures++;panelReport.AppendLine(e.ToString());WriteBuiltinPanelFixture();}
    }
    static void FinishBuiltinPanelFixture()
    {
        if(Time.frameCount<panelWaitFrame)return;
        EditorApplication.update-=FinishBuiltinPanelFixture;
        try{foreach(var action in PanelFixtureActions)action();}catch(Exception e){panelFailures++;panelReport.AppendLine(e.ToString());}
        WriteBuiltinPanelFixture();
    }
    static void WriteBuiltinPanelFixture()
    {
        panelReport.AppendLine("Checks: "+panelChecks+"; failures: "+panelFailures);
        panelReport.AppendLine(string.IsNullOrEmpty(Environment.GetEnvironmentVariable("PROTO_SKIN_COMPAT_PATH"))
            ?"Installed native paint, Skin Manager controller-removal prefix and CustomPaintTheme.Apply executed in isolated Play Mode. Theme/skin registrations supplied explicitly; mod bootstrap, disk discovery and in-game streaming remain acceptance checks."
            :"Installed SkinProvider.ReloadSkinMod performs actual skin.json discovery, validation, filename lookup and PNG loading before/after a controlled CCL registration boundary, followed by installed controller removal and repaint on all external slots. CCL livery/theme inputs are authored replicas; complete UMM/CCL game bootstrap, asynchronous loading and streaming remain live acceptance checks.");
        File.WriteAllText(Path.Combine(panelOutput,"checks.txt"),panelReport.ToString());EditorApplication.Exit(panelFailures==0?0:1);
    }
}
