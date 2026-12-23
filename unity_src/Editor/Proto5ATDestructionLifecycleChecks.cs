// Editor-only regression for CCL-owned preview objects consumed during import.
// Runs installed CCL buffer/plate processing, CarChanger's real prefix, and DV's
// real material handler. No game installation, runtime DLL or Harmony patches.
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.Serialization;
using System.Text;
using CCL.Types;
using CCL.Types.Proxies;
using CCL.Types.Proxies.Customization;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    const string DestructionFixturePending = "PROTO5AT.DestructionFixturePending";
    static IEnumerator destructionFixtureRoutine;
    static StringBuilder destructionFixtureReport;
    static int destructionFixtureChecks, destructionFixtureFailures;
    static ResolveEventHandler destructionFixtureResolver;
    static string destructionFixtureOutput;
    static bool destructionFixtureSkinReapply;
    static bool destructionFixtureBufferContract098;

    public static void CheckExplosionSkinReapply()
    {
        SessionState.SetBool("PROTO5AT.DestructionSkinReapply",true);
        CheckDestructionImportLifecycle();
    }

    public static void CheckDestructionImportLifecycle()
    {
        EditorApplication.update -= StartDestructionFixture;
        EditorApplication.update += StartDestructionFixture;
    }

    static void StartDestructionFixture()
    {
        if (EditorApplication.isCompiling || EditorApplication.isUpdating) return;
        EditorApplication.update -= StartDestructionFixture;
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        SessionState.SetBool(DestructionFixturePending, true);
        ScheduleDestructionFixture();
        EditorApplication.isPlaying = true;
    }

    [InitializeOnLoadMethod]
    static void ScheduleDestructionFixture()
    {
        if (!SessionState.GetBool(DestructionFixturePending, false)) return;
        EditorApplication.update -= ResumeDestructionFixture;
        EditorApplication.update += ResumeDestructionFixture;
    }

    static void ResumeDestructionFixture()
    {
        if (!EditorApplication.isPlaying) return;
        EditorApplication.update -= ResumeDestructionFixture;
        SessionState.EraseBool(DestructionFixturePending);
        destructionFixtureOutput = Environment.GetEnvironmentVariable("PROTO_CHECK_OUT") ?? OutPath("reference/cp65_repaint_damage/destruction-lifecycle");
        Directory.CreateDirectory(destructionFixtureOutput);
        destructionFixtureReport = new StringBuilder();
        destructionFixtureChecks = destructionFixtureFailures = 0;
        string game = @"B:\SteamLibrary\steamapps\common\Derail Valley";
        destructionFixtureResolver = (s,e) => {
            string name = new AssemblyName(e.Name).Name + ".dll";
            foreach (string folder in new[] { Path.Combine(game,"DerailValley_Data/Managed"), Path.Combine(game,"Mods/DVCustomCarLoader"),
                Path.Combine(game,"Mods/DVCarChanger"), Path.Combine(game,"Mods/DVLangHelper"), Path.Combine(game,"DerailValley_Data/Managed/UnityModManager") })
            { string path = Path.Combine(folder,name); if (File.Exists(path)) return Assembly.LoadFrom(path); }
            return null;
        };
        AppDomain.CurrentDomain.AssemblyResolve += destructionFixtureResolver;
        destructionFixtureSkinReapply=SessionState.GetBool("PROTO5AT.DestructionSkinReapply",false);
        SessionState.EraseBool("PROTO5AT.DestructionSkinReapply");
        destructionFixtureBufferContract098=SessionState.GetBool("PROTO5AT.BufferContract098",false);
        SessionState.EraseBool("PROTO5AT.BufferContract098");
        destructionFixtureRoutine = destructionFixtureSkinReapply ? DestructionSkinReapplyRoutine() : DestructionImportRoutine();
        EditorApplication.update += AdvanceDestructionFixture;
    }

    static void DestructionCheck(bool ok, string label)
    {
        destructionFixtureChecks++;
        destructionFixtureReport.AppendLine((ok ? "PASS " : "FAIL ") + label);
        if (!ok) destructionFixtureFailures++;
    }

    static void AdvanceDestructionFixture()
    {
        try { if (destructionFixtureRoutine.MoveNext()) return; }
        catch (Exception e) { destructionFixtureFailures++; destructionFixtureReport.AppendLine("EXCEPTION " + e); }
        EditorApplication.update -= AdvanceDestructionFixture;
        (destructionFixtureRoutine as IDisposable)?.Dispose();
        AppDomain.CurrentDomain.AssemblyResolve -= destructionFixtureResolver;
        destructionFixtureReport.AppendLine("checks: " + destructionFixtureChecks + "; failures: " + destructionFixtureFailures);
        destructionFixtureReport.AppendLine(destructionFixtureSkinReapply
            ? "Installed DV explosion material handler, TrainCar.InitializeObjectPaint and Skin Manager Before/AfterInitializePaint execute on generated source clone data in Play Mode. Native paint tables/themes and an inactive TrainCar owner are fixture inputs. No TrainCar.Awake, full game bootstrap, physical explosion, streaming or SaveManager acceptance is claimed."
            : "Installed native CCL SetupCustomBuffers and InfoPlateProcessor execute with a minimal inactive buffer donor. Deferred Destroy is allowed to finish in Play Mode. The donor only supplies required native rig references; no native game asset or installed mod is changed. This fixture does not prove whole-game bootstrap, explosion physics, SaveManager, streaming or repair UI behavior.");
        if (destructionFixtureBufferContract098)
            destructionFixtureReport.AppendLine("Buffer-contract fixture: native explosion-handler data assigned explicitly through existing StateNativeHandler. The global CCL Mapper is not exercised: installed importer 3.1.11 requires CarCouplerFeeder absent from this Editor creator library. Actual BufferProcessor, InfoPlateProcessor, native destruction/repair and CarChanger methods are exercised. No library upgrade or production workaround was made.");
        File.WriteAllText(Path.Combine(destructionFixtureOutput,destructionFixtureSkinReapply ? "destruction-skin-reapply.txt" : "destruction-import-lifecycle.txt"),destructionFixtureReport.ToString());
        EditorApplication.Exit(destructionFixtureFailures == 0 ? 0 : 1);
    }

    static void DestructionDonorBuffers(GameObject root)
    {
        var buffers = new GameObject(CarPartNames.Buffers.ROOT).transform;
        buffers.SetParent(root.transform, false);
        foreach (int side in new[] { -1, 1 })
        {
            var rig = new GameObject(CarPartNames.Buffers.CHAIN_REGULAR).transform;
            rig.SetParent(buffers,false); rig.localPosition = new Vector3(0,1.05f,side*5);
            rig.gameObject.AddComponent(T("TrainBufferController"));
            foreach (string anchor in CarPartNames.Buffers.ANCHORS) new GameObject(anchor).transform.SetParent(rig,false);
            var hoses = new GameObject("hoses").transform; hoses.SetParent(rig,false);
            foreach (string hose in new[] { "CouplingHoseRig", "CouplingHoseRigMU" }) new GameObject(hose).transform.SetParent(hoses,false);
        }
    }

    static Object DestructionRunCclProcessors(Assembly importer, CustomCarVariant variant, GameObject root)
    {
        var plugin = importer.GetType("CCL.Importer.CCLPlugin",true);
        var settingsField = plugin.GetField("Settings",BF);
        if (settingsField.GetValue(null) == null) settingsField.SetValue(null,Activator.CreateInstance(settingsField.FieldType));
        var nativeVariantType = importer.GetType("CCL.Importer.Types.CCL_CarVariant",true);
        var nativeVariant = ScriptableObject.CreateInstance(nativeVariantType);
        SetField(nativeVariant,"prefab",root);
        foreach (string field in new[] { "BufferType", "HideFrontCoupler", "HideBackCoupler", "HideHookPlates", "UseCustomHosePositions" })
            SetField(nativeVariant,field,NativeField(variant,field));
        DestructionDonorBuffers(root);
        var buffers = importer.GetType("CCL.Importer.Processing.BufferProcessor",true);
        buffers.GetMethod("SetupCustomBuffers",BF).Invoke(null,new object[] { root,nativeVariant });
        var contextType = importer.GetType("CCL.Importer.Processing.ModelProcessor",true);
        var context = FormatterServices.GetUninitializedObject(contextType);
        contextType.GetField("Car",BF).SetValue(context,nativeVariant);
        var platesType = importer.GetType("CCL.Importer.Processing.InfoPlateProcessor",true);
        platesType.GetMethod("ExecuteStep",BF).Invoke(Activator.CreateInstance(platesType,true),new[] { context });
        return nativeVariant;
    }

    static Component DestructionMapNativeHandler(Assembly importer, ExplosionModelHandlerProxy proxy)
    {
        // Execute the actual installed proxy map, not a fixture-only field copy.
        // Inactive parent suppresses Awake until all mapped data is assigned.
        var mapper = importer.GetType("CCL.Importer.Mapper",true);
        var method = mapper.GetMethods(BF).Single(m=>m.Name=="MapComponent" && m.IsGenericMethodDefinition && m.GetParameters().Length==1);
        var handler = (Component)method.MakeGenericMethod(typeof(ExplosionModelHandlerProxy),T("ExplosionModelHandler")).Invoke(null,new object[] { proxy });
        handler.GetType().GetMethod("Awake",BF).Invoke(handler,null);
        mapper.GetMethod("ClearComponentCache",BF).Invoke(null,null);
        return handler;
    }

    static IEnumerator DestructionImportRoutine()
    {
        string game = @"B:\SteamLibrary\steamapps\common\Derail Valley";
        Assembly.LoadFrom(Path.Combine(game,"DerailValley_Data/Managed/Assembly-CSharp.dll"));
        var importer = Assembly.LoadFrom(Path.Combine(game,"Mods/DVCustomCarLoader/CCL.Importer.dll"));
        var settings = importer.GetType("CCL.Importer.CCLPlugin",true).GetField("Settings",BF);
        if (settings.GetValue(null)==null) settings.SetValue(null,Activator.CreateInstance(settings.FieldType));
        var changer = Assembly.LoadFrom(Path.Combine(game,"Mods/DVCarChanger/CarChanger.Game.dll"));
        var prefix = changer.GetType("CarChanger.Game.Patches.ExplosionModelHandlerPatches",true).GetMethod("HandleExplosionModelChangePrefix",BF);
        var packPath = AssetDatabase.FindAssets("t:CustomCarPack",new[] { "Assets/_CCL_CARS/PROTO 5AT" }).Select(AssetDatabase.GUIDToAssetPath).Single();
        var pack = AssetDatabase.LoadAssetAtPath<CustomCarPack>(packPath); pack.AfterImport();
        destructionFixtureReport.AppendLine("Generated source: " + packPath + "; pack " + pack.Version);
        destructionFixtureReport.AppendLine("CCL importer: " + importer.Location + "; CarChanger: " + changer.Location);
        bool compare = Environment.GetEnvironmentVariable("PROTO_DAMAGE_COMPARE_BASELINE") == "1";
        destructionFixtureReport.AppendLine(compare ? "A/B mode: existing 0.9.5 target table versus identical table filtered in memory. Known baseline null-target exceptions must reproduce; corrected cases must complete." : "Candidate mode: no target correction is applied by the fixture; all serialized source targets must survive native processing.");
        foreach (var paint in pack.PaintSubstitutions) paint.AfterImport();
        foreach (var car in pack.Cars)
        foreach (var variant in car.liveries)
        foreach (string theme in new[] { "DVRT", "DVRT_New", "Null" })
        foreach (bool withChanger in new[] { false,true })
        foreach (bool fixInMemory in compare ? new[] { false,true } : new[] { false })
        {
            variant.AfterImport();
            var sourceProxy = variant.prefab.GetComponent<ExplosionModelHandlerProxy>(); sourceProxy.AfterImport();
            foreach (var set in variant.prefab.GetComponentsInChildren<MaterialSet>(true)) set.AfterImport();
            var holder = new GameObject("Inactive destruction fixture"); holder.SetActive(false);
            var root = Object.Instantiate(variant.prefab,holder.transform);
            var proxy = root.GetComponent<ExplosionModelHandlerProxy>(); proxy.AfterImport();
            string label = car.id + " " + theme + (withChanger ? " CarChanger+native" : " native") + (compare ? (fixInMemory ? " corrected" : " baseline") : " candidate");
            int before = proxy.materialSwaps.Sum(g=>g.affectedGameObjects.Length);
            if (fixInMemory)
                foreach (var group in proxy.materialSwaps)
                    group.affectedGameObjects = group.affectedGameObjects.Where(go=>NativeStateTargetSurvivesImport(variant,root.transform,go.transform)).ToArray();
            foreach (var set in root.GetComponentsInChildren<MaterialSet>(true))
            {
                set.AfterImport();
                var paint = pack.PaintSubstitutions.Single(p=>p.Paint==theme).Substitutions.SingleOrDefault(s=>s.Original==set.OriginalMaterial);
                if (paint == null) continue;
                foreach (var row in set.Replacements)
                { var mats = row.Renderer.sharedMaterials; mats[row.MaterialIndex] = paint.Substitute; row.Renderer.sharedMaterials = mats; }
            }
            var retained = proxy.materialSwaps.SelectMany(g=>g.affectedGameObjects).ToArray();
            var originalMaterials = retained.ToDictionary(go=>go.GetComponent<Renderer>(),go=>go.GetComponent<Renderer>().sharedMaterial);
            var expected = proxy.materialSwaps.SelectMany(g=>g.affectedGameObjects.Select(go=>new { renderer=go.GetComponent<Renderer>(), material=g.swapMaterial })).ToArray();
            var handler = destructionFixtureBufferContract098 ? StateNativeHandler(root,proxy) : DestructionMapNativeHandler(importer,proxy);
            var nativeVariant = DestructionRunCclProcessors(importer,variant,root);
            int frame = Time.frameCount; while (Time.frameCount < frame + 2) yield return null;
            int missing = retained.Count(go=>!go);
            bool expectBroken = compare && !fixInMemory;
            destructionFixtureReport.AppendLine("INFO " + label + ": original targets=" + before + "; retained=" + retained.Length + "; missing after CCL=" + missing);
            DestructionCheck(expectBroken ? missing > 0 : missing == 0,label + (expectBroken ? " reproduces dead authoring references after actual CCL processing" : " no target is destroyed by native CCL processing"));
            if (!expectBroken)
            {
                var buffers = root.transform.Find(CarPartNames.Buffers.ROOT);
                var survivingPads = retained.Where(go=>go && go.transform.IsChildOf(buffers)).ToArray();
                DestructionCheck(survivingPads.Length==2,label + " retains both real custom-buffer pads moved by CCL");
            }
            Exception transitionFailure = null;
            try
            {
                if (withChanger) prefix.Invoke(null,new object[] { handler });
                handler.GetType().GetMethod("HandleExplosionModelChange",BF).Invoke(handler,null);
            }
            catch (TargetInvocationException e) { transitionFailure = e.InnerException; }
            if (expectBroken)
            {
                DestructionCheck(transitionFailure is MissingReferenceException || transitionFailure is NullReferenceException,label + " reproduces missing-target exception before scorched appearance completes");
                destructionFixtureReport.AppendLine("EXPECTED BASELINE EXCEPTION " + transitionFailure);
            }
            else
            {
                DestructionCheck(transitionFailure==null,label + " explosion transition completes");
                if (transitionFailure != null) destructionFixtureReport.AppendLine(transitionFailure.ToString());
                if (transitionFailure==null)
                {
                    DestructionCheck((bool)NativeField(handler,"usingExplodedModel"),label + " native exploded state set");
                    foreach (var row in expected) DestructionCheck(row.renderer.sharedMaterial==row.material,label + " scorches " + row.renderer.name);
                    handler.GetType().GetMethod("RevertToUnexplodedModel",BF).Invoke(handler,null);
                    DestructionCheck(!(bool)NativeField(handler,"usingExplodedModel"),label + " repair clears native appearance state");
                    foreach (var row in originalMaterials) DestructionCheck(row.Key.sharedMaterial==row.Value,label + " repair restores " + row.Key.name);
                    if (withChanger) prefix.Invoke(null,new object[] { handler });
                    handler.GetType().GetMethod("HandleExplosionModelChange",BF).Invoke(handler,null);
                    DestructionCheck(expected.All(row=>row.renderer.sharedMaterial==row.material),label + " repeat explosion restores all scorch materials");
                    handler.GetType().GetMethod("RevertToUnexplodedModel",BF).Invoke(handler,null);
                    DestructionCheck(originalMaterials.All(row=>row.Key.sharedMaterial==row.Value),label + " repeat repair restores all original paints");
                }
            }
            Object.Destroy(holder); Object.Destroy(nativeVariant);
            frame=Time.frameCount;while(Time.frameCount<frame+2)yield return null;
        }
        destructionFixtureReport.AppendLine("Zero health is distinct from TrainCar.isExploded: native ExplosionActivationOnSignal only calls UpdateModelToExploded from its configured explosion signal, and OnHealthUpdated only reverts at health >=95. No extra blast or health-trigger behavior is added by this appearance correction.");
    }
}
