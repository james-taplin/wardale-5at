using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

// Real UMM event dispatch and installed SM discovery. The fixture replaces only
// CCL's asset-import body with controlled livery registration; no skin is injected.
public static class Proto5ATIntegratedPaintChecks
{
    const BindingFlags BF = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static | BindingFlags.Instance;
    const string FixtureOwner = "5at-fixture.integrated-paints";
    const string FixOwner = "jimtaplin.derailvalley.toolbox.skinregistration";
    static readonly StringBuilder Report = new StringBuilder();
    static readonly List<Object> Objects = new List<Object>();
    static Assembly native, things, sm, ccl, umm, harmony, toolbox;
    static Type provider, modType, infoType, paintType, customType;
    static MethodInfo callback, cclCallback;
    static object fixtureHarmony, currentPack;
    static IList liveries, modEntries;
    static readonly List<Object> prepared = new List<Object>();
    static readonly List<Delegate> listeners = new List<Delegate>();
    static readonly List<string> Order = new List<string>();
    static int checks, failures, errors, registrations;
    static bool register = true, throwRegistration;
    static string output, packPath;
    static readonly string[] Ids = { "PROTO5AT", "PROTO5AT_tender" };
    static readonly string[] Themes = { "DVRT", "DVRT_New", "Null" };
    static readonly string[] Props = { "_MainTex", "_MetallicGlossMap", "_BumpMap" };

    static void Check(bool pass, string message) { checks++; Report.AppendLine((pass ? "PASS " : "FAIL ") + message); if (!pass) failures++; }
    static void Set(object target, string name, object value) { target.GetType().GetField(name, BF).SetValue(target, value); }
    static object Get(object target, string name) { return target.GetType().GetField(name, BF).GetValue(target); }
    static object Call(object target, string name, params object[] args) { return target.GetType().GetMethod(name, BF).Invoke(target, args); }
    static T Keep<T>(T obj) where T : Object { Objects.Add(obj); return obj; }
    static object HM(string name) { return Activator.CreateInstance(harmony.GetType("HarmonyLib.HarmonyMethod"), new object[] { typeof(Proto5ATIntegratedPaintChecks).GetMethod(name, BF) }); }
    static void Patch(MethodInfo target, string prefix = null, string postfix = null)
    {
        var patch = fixtureHarmony.GetType().GetMethod("Patch");
        var args = new object[patch.GetParameters().Length]; args[0] = target;
        if (prefix != null) args[1] = HM(prefix);
        if (postfix != null) args[2] = HM(postfix);
        patch.Invoke(fixtureHarmony, args);
    }
    static bool RegistrationBody(object __0, bool __1)
    {
        if (__1 && ReferenceEquals(__0, currentPack))
        {
            registrations++; Order.Add("CCL registration");
            if (register) foreach (var livery in prepared) if (!liveries.Contains(livery)) liveries.Add(livery);
            if (throwRegistration) throw new InvalidOperationException("EXPECTED fixture import failure");
        }
        return false; // The generated marker file is not a real ccl_bundle.
    }
    static void DiscoveryBody() { Order.Add("SM discovery"); }
    static void ErrorSeen(string __0) { if (__0.StartsWith("Unknown livery id:")) { errors++; Order.Add("unknown ID"); } }
    static int ConfigCount(object mod)
    {
        var collections = (IEnumerable)provider.GetField("skinConfigs", BF).GetValue(null);
        foreach (var collection in collections)
            if (ReferenceEquals(Get(collection, "modEntry"), mod)) return ((IEnumerable)Get(collection, "Configs")).Cast<object>().Count();
        return 0;
    }
    static void Toggle(object mod, bool value) { modType.GetProperty("Active").SetValue(mod, value, null); }
    static void Subscribe(bool cclFirst = false)
    {
        Unsubscribe();
        var evt = umm.GetType("UnityModManagerNet.UnityModManager").GetEvent("toggleModsListen");
        foreach (var method in cclFirst ? new[] { cclCallback, callback } : new[] { callback, cclCallback })
        {
            var listener = Delegate.CreateDelegate(evt.EventHandlerType, method);
            evt.AddEventHandler(null, listener); listeners.Add(listener);
        }
    }
    static void Unsubscribe()
    {
        if (umm == null) return;
        var evt = umm.GetType("UnityModManagerNet.UnityModManager").GetEvent("toggleModsListen");
        foreach (var listener in listeners) evt.RemoveEventHandler(null, listener);
        listeners.Clear();
    }
    static object Entry(string id, string path, bool active, string version = "1.0.0", Assembly assembly = null)
    {
        Directory.CreateDirectory(path);
        var info = Activator.CreateInstance(infoType); Set(info, "Id", id); Set(info, "Version", version); Set(info, "ManagerVersion", "0.27.3");
        var entry = Activator.CreateInstance(modType, new object[] { info, path + Path.DirectorySeparatorChar });
        Set(entry, "mActive", active); Set(entry, "mStarted", true);
        if (assembly != null) Set(entry, "mAssembly", assembly);
        return entry;
    }
    static void PrepareData()
    {
        var globals = Keep(ScriptableObject.CreateInstance(native.GetType("DV.Globals")));
        var model = Keep(ScriptableObject.CreateInstance(things.GetType("DV.ThingTypes.DVObjectModel")));
        liveries = (IList)Activator.CreateInstance(typeof(List<>).MakeGenericType(things.GetType("DV.ThingTypes.TrainCarLivery")));
        Set(model, "_liveries", liveries); Set(globals, "types", model);
        globals.GetType().GetField("_current", BF).SetValue(null, globals);
        model.GetType().GetField("current", BF).SetValue(null, model);
        var smMain = sm.GetType("SkinManagerMod.Main");
        var settings = smMain.GetProperty("Settings", BF);
        var configured = Activator.CreateInstance(settings.PropertyType); Set(configured, "parallelLoading", false);
        settings.GetSetMethod(true).Invoke(null, new[] { configured });
        var smEntry = Entry("SkinManagerMod", Path.Combine(output, "host"), true, "4.4.1", sm);
        smMain.GetProperty("Instance", BF).GetSetMethod(true).Invoke(null, new[] { smEntry });
        modEntries.Add(smEntry);
        modEntries.Add(Entry("DVCustomCarLoader", Path.Combine(output, "ccl-host"), true, "3.1.9", ccl));
        var themeDict = (IDictionary)provider.GetField("_themeDict", BF).GetValue(null);
        var nativeDict = (IDictionary)provider.GetField("_builtInThemeDict", BF).GetValue(null);
        foreach (string name in new[] { "DVRT", "DVRT_New", "Relic", "Relic_Rusty", "Null" })
        {
            var theme = Keep(ScriptableObject.CreateInstance(customType)); theme.name = name;
            themeDict[name] = theme; nativeDict[name] = theme;
        }
        packPath = Path.Combine(output, "embedded-pack"); Directory.CreateDirectory(packPath);
        File.WriteAllText(Path.Combine(packPath, "ccl_bundle"), "Fixture marker: CCL body replaced by controlled registration.");
        foreach (string id in Ids)
        {
            var root = Keep(new GameObject(id + " prefab")); root.SetActive(false);
            var material = Keep(new Material(Shader.Find("Standard")) { name = id + " body" });
            foreach (string prop in Props)
            {
                var tex = Keep(new Texture2D(4, 4)); tex.name = id + prop;
                material.SetTexture(prop, tex);
            }
            var leaf = GameObject.CreatePrimitive(PrimitiveType.Cube); leaf.transform.SetParent(root.transform, false);
            leaf.GetComponent<Renderer>().sharedMaterial = material;
            var paint = root.AddComponent(paintType);
            Set(paint, "sets", Array.CreateInstance(paintType.GetNestedType("MaterialSet"), 0));
            var livery = Keep(ScriptableObject.CreateInstance(things.GetType("DV.ThingTypes.TrainCarLivery")));
            Set(livery, "id", id); Set(livery, "prefab", root);
            var parent = Keep(ScriptableObject.CreateInstance(livery.GetType().GetField("parentType", BF).FieldType));
            Set(parent, "id", id); Set(livery, "parentType", parent);
            prepared.Add(livery);
            foreach (string theme in Themes)
            {
                string folder = Path.Combine(packPath, id, theme); Directory.CreateDirectory(folder);
                string baseTheme = theme == "DVRT_New" ? "Pristine" : theme == "Null" ? "Primer" : "DVRT";
                File.WriteAllText(Path.Combine(folder, "skin.json"), "{\"Name\":\"" + theme + "\",\"CarId\":\"" + id + "\",\"BaseTheme\":\"" + baseTheme + "\"}");
                foreach (string prop in Props)
                {
                    var tex = new Texture2D(4, 4, TextureFormat.RGBA32, false);
                    var color = theme == "DVRT_New" ? Color.blue : theme == "Null" ? Color.gray : Color.black;
                    tex.SetPixels(Enumerable.Repeat(color, 16).ToArray()); tex.Apply();
                    File.WriteAllBytes(Path.Combine(folder, id + prop + ".png"), tex.EncodeToPNG()); Object.DestroyImmediate(tex);
                }
            }
        }
        currentPack = Entry("PROTO5AT", packPath, false); modEntries.Add(currentPack);
    }


    public static void Run() { EditorApplication.update += Start; }
    static void Pump()
    {
        var update = modType.GetField("OnUpdate", BF).GetValue(currentPack) as Delegate;
        Check(update != null, "paint work is queued at the bounded next Update boundary");
        if (update != null) update.DynamicInvoke(currentPack, 0.016f);
        Check(modType.GetField("OnUpdate", BF).GetValue(currentPack) == null, "completed work removes its per-frame callback");
    }
    static void Start()
    {
        if (EditorApplication.isCompiling || EditorApplication.isUpdating) return;
        EditorApplication.update -= Start;
        output = Environment.GetEnvironmentVariable("PROTO_CHECK_OUT"); Directory.CreateDirectory(output);
        string game = @"B:\SteamLibrary\steamapps\common\Derail Valley";
        string managed = Path.Combine(game, "DerailValley_Data/Managed");
        ResolveEventHandler resolver = (s,e) => {
            string name = new AssemblyName(e.Name).Name + ".dll";
            foreach (string folder in new[]{managed, Path.Combine(managed,"UnityModManager"), Path.Combine(game,"Mods/SkinManagerMod"),Path.Combine(game,"Mods/DVCustomCarLoader"),Path.Combine(game,"Mods/DVLangHelper")}) {
                string path=Path.Combine(folder,name);if(File.Exists(path))return Assembly.LoadFrom(path);
            }return null;
        };
        AppDomain.CurrentDomain.AssemblyResolve += resolver;
        try {
            native=Assembly.LoadFrom(Path.Combine(managed,"Assembly-CSharp.dll"));
            things=Assembly.LoadFrom(Path.Combine(managed,"DV.ThingTypes.dll"));
            harmony=Assembly.LoadFrom(Path.Combine(managed,"UnityModManager/0Harmony.dll"));
            umm=Assembly.LoadFrom(Path.Combine(managed,"UnityModManager/UnityModManager.dll"));
            sm=Assembly.LoadFrom(Path.Combine(game,"Mods/SkinManagerMod/SkinManagerMod.dll"));
            ccl=Assembly.LoadFrom(Path.Combine(game,"Mods/DVCustomCarLoader/CCL.Importer.dll"));
            toolbox=Assembly.LoadFrom(Path.GetFullPath(Path.Combine(Application.dataPath,"../../runtime/build/Wardale5ATPaints.dll")));
            provider=sm.GetType("SkinManagerMod.SkinProvider");
            modType=umm.GetType("UnityModManagerNet.UnityModManager+ModEntry");infoType=umm.GetType("UnityModManagerNet.UnityModManager+ModInfo");
            modEntries=(IList)umm.GetType("UnityModManagerNet.UnityModManager").GetField("modEntries",BF).GetValue(null);
            paintType=native.GetType("DV.Customization.Paint.TrainCarPaint");customType=sm.GetType("SkinManagerMod.CustomPaintTheme");
            callback=provider.GetMethod("HandleModToggle",BF);cclCallback=ccl.GetType("CCL.Importer.CarManager").GetMethod("HandleModToggled",BF);
            fixtureHarmony=Activator.CreateInstance(harmony.GetType("HarmonyLib.Harmony"),new object[]{FixtureOwner});
            Patch(cclCallback,"RegistrationBody");Patch(provider.GetMethod("ReloadSkinMod",BF),"DiscoveryBody");
            Patch(sm.GetType("SkinManagerMod.Main").GetMethod("Error",BF),"ErrorSeen");
            throwRegistration=false;PrepareData();
            Set(Get(currentPack,"Info"),"EntryMethod","Wardale5AT.Paints.Load");
            Set(Get(currentPack,"Info"),"AssemblyName","Wardale5ATPaints.dll");
            File.Copy(toolbox.Location,Path.Combine(packPath,"Wardale5ATPaints.dll"),true);
            var paints=toolbox.GetType("Wardale5AT.Paints");
            Subscribe();Toggle(currentPack,true);
            Check((bool)modType.GetProperty("Active").GetValue(currentPack,null),"UMM actually loads and activates the pack's compiled entry point");
            paints=((Assembly)modType.GetProperty("Assembly").GetValue(currentPack,null)).GetType("Wardale5AT.Paints");
            Check(registrations==1&&liveries.Count==2,"real UMM activation calls CCL before deferred paint work");
            Check(errors==0&&ConfigCount(currentPack)==0,"EntryMethod prevents SM's premature automatic scan without any Harmony patch");
            Pump();
            Check(errors==0&&ConfigCount(currentPack)==6,"compiled loader discovers all six configs from disk after native registration boundary");
            Check(Order.IndexOf("CCL registration")<Order.IndexOf("SM discovery"),"paint discovery follows vehicle registration");
            var find=provider.GetMethod("FindSkinByName",new[]{typeof(string),typeof(string)});
            foreach(string id in Ids)foreach(string theme in Themes) {
                var skin=find.Invoke(null,new object[]{id,theme});
                Check(skin!=null&&!((bool)Get(skin,"IsDefault"))&&((IList)Get(skin,"SkinTextures")).Count==3,id+" "+theme+" uses three disk-loaded channels");
            }
            RepaintPanels(find);
            var legacy=Entry("PROTO5AT_BuiltinPaints",packPath,false);modEntries.Add(legacy);
            Toggle(legacy,true);Pump();
            Check(ConfigCount(currentPack)==0&&ConfigCount(legacy)==6,"a legacy companion activated later takes sole ownership without duplicate main definitions");
            RepaintPanels(find);
            Toggle(legacy,false);Pump();
            Check(ConfigCount(currentPack)==6&&ConfigCount(legacy)==0,"disabling that companion restores sole embedded ownership");
            provider.GetMethod("ReloadAllSkins").Invoke(null,new object[]{true});
            Check(ConfigCount(currentPack)==6,"ordinary global reload preserves this explicitly registered code mod's collection");
            Toggle(currentPack,false);Check(ConfigCount(currentPack)==0&&modType.GetField("OnUpdate",BF).GetValue(currentPack)==null,"deactivation unloads synchronously without relying on Update for a disabled mod");
            var smEntry=modEntries.Cast<object>().First(m=>(string)Get(Get(m,"Info"),"Id")=="SkinManagerMod");
            Set(smEntry,"mActive",false);Toggle(currentPack,true);Pump();
            Check(ConfigCount(currentPack)==0,"Skin Manager absent/disabled leaves no compatibility job or mandatory dependency");
            Set(smEntry,"mActive",true);
            paints.GetMethod("OnModToggle",BF).Invoke(null,new object[]{smEntry,true});Pump();
            Check(ConfigCount(currentPack)==6,"enabling Skin Manager later schedules a single own-pack registration");
            Toggle(currentPack,false);Toggle(legacy,true);
            Toggle(currentPack,true);Pump();Check(ConfigCount(currentPack)==0,"legacy companion active at boot prevents duplicate ownership in the main loader");
            Toggle(legacy,false);Pump();
            Check(ConfigCount(currentPack)==6,"removing the legacy companion allows embedded paints to take ownership");
            Check(toolbox.GetReferencedAssemblies().All(a=>a.Name!="0Harmony"&&a.Name!="SkinManagerMod"&&a.Name!="CCL.Importer"),"production loader has no Harmony, Skin Manager or CCL assembly dependency");
            paints.GetMethod("Unload",BF).Invoke(null,new[]{currentPack});
            Check(modType.GetField("OnUpdate",BF).GetValue(currentPack)==null,"unload removes its deferred callback");
        }catch(Exception ex){failures++;Report.AppendLine("EXCEPTION "+ex);}
        finally {
            if(toolbox!=null&&currentPack!=null)try{toolbox.GetType("Wardale5AT.Paints").GetMethod("Unload",BF).Invoke(null,new[]{currentPack});}catch{}
            Unsubscribe();
            if(fixtureHarmony!=null)fixtureHarmony.GetType().GetMethod("UnpatchAll").Invoke(fixtureHarmony,new object[]{FixtureOwner});
            foreach(var obj in Objects.AsEnumerable().Reverse())if(obj)Object.DestroyImmediate(obj);
            AppDomain.CurrentDomain.AssemblyResolve-=resolver;
            Report.AppendLine("Checks: "+checks+"; failures: "+failures);
            Report.AppendLine("Actual compiled 5AT loader, UMM activation and installed SM disk discovery/PNG loading/repaint. Only CCL import body replaced by controlled registration; generated representative panels, not complete game boot/streaming.");
            File.WriteAllText(Path.Combine(output,"integrated-paints.txt"),Report.ToString());EditorApplication.Exit(failures==0?0:1);
        }
    }
    static void RepaintPanels(MethodInfo find)
    {
        var dataType = sm.GetType("SkinManagerMod.CarMaterialData");
        var cache = (IDictionary)dataType.GetField("_liveryToMaterialsMap", BF).GetValue(null);
        var themeDict = (IDictionary)provider.GetField("_themeDict", BF).GetValue(null);
        foreach (var livery in prepared)
        {
            string id = (string)Get(livery, "id");
            cache[id] = Activator.CreateInstance(dataType, new object[] { livery });
            var holder = Keep(new GameObject(id + " inactive car")); holder.SetActive(false);
            var car = holder.AddComponent(native.GetType("TrainCar")); Set(car, "carLivery", livery);
            // Generated separately loaded panels have no painters, as in SM's
            // post-initialization path. Test its actual texture application.
            var panel = Keep(new GameObject(id + " moving panel"));
            var source = ((GameObject)Get(livery, "prefab")).GetComponentInChildren<Renderer>(true).sharedMaterial;
            var renderers = new List<Renderer>();
            for (int lod = 0; lod < 3; lod++)
            {
                var leaf = GameObject.CreatePrimitive(PrimitiveType.Cube); leaf.name = "Panel LOD " + lod;
                leaf.transform.SetParent(panel.transform, false); leaf.GetComponent<Renderer>().sharedMaterial = new Material(source);
                renderers.Add(leaf.GetComponent<Renderer>());
            }
            var group = panel.AddComponent<LODGroup>();
            group.SetLODs(new[] { new LOD(.7f, new[] { renderers[0] }), new LOD(.4f, new[] { renderers[1] }), new LOD(.1f, new[] { renderers[2] }) });
            foreach (string name in new[] { "DVRT", "DVRT_New", "DVRT", "Null", "DVRT_New", "DVRT" })
            {
                panel.transform.localRotation = Quaternion.Euler(Ids[0] == id ? 65 : 35, 0, 0);
                var rotation = panel.transform.localRotation;
                var skin = find.Invoke(null, new object[] { id, name });
                customType.GetMethod("Apply").Invoke(themeDict[name], new object[] { panel, car });
                foreach (string prop in Props)
                {
                    var slot = skin.GetType().GetMethod("GetTexture").Invoke(skin, new object[] { id + prop });
                    var expected = (Texture)slot.GetType().GetProperty("TextureData").GetValue(slot, null);
                    Check(expected && renderers.All(r => r.sharedMaterial.GetTexture(prop) == expected),
                        id + " auto-discovered " + name + " updates " + prop + " on every generated moving-panel LOD");
                }
                Check(panel.transform.localRotation == rotation, id + " repaint preserves the open-panel transform");
            }
        }
    }

}
