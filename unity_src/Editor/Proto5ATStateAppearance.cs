// Editor-only preparation for DV's native explosion appearance handler.
// Its material swap API changes slot zero and discovers descendants, so each
// affected material must live on a separate leaf Renderer. No runtime code.
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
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
    static void SplitNativeStateRenderers(CarDef car, GameObject root)
    {
        var report = new StringBuilder(); int assertions = 0, splits = 0;
        Action<bool,string> check = (ok, label) => {
            assertions++; report.AppendLine((ok ? "PASS " : "FAIL ") + label);
            if (!ok) throw new InvalidOperationException("Native state geometry: " + label);
        };
        var aliases = new Dictionary<Object,Object>();
        var rendererSlots = new Dictionary<Renderer,Renderer[]>();
        var originals = root.GetComponentsInChildren<MeshRenderer>(true).ToArray();
        foreach (var original in originals)
        {
            var materials = original.sharedMaterials;
            bool descendants = original.GetComponentsInChildren<Renderer>(true).Any(r => r != original);
            if (materials.Length <= 1 && !descendants) continue;
            var filter = original.GetComponent<MeshFilter>();
            if (!filter || !filter.sharedMesh) throw new InvalidOperationException("Renderer has no mesh: " + original.name);
            var source = filter.sharedMesh;
            check(source.subMeshCount == materials.Length, car.Id + "/" + original.name + " mesh/material slot counts agree");
            var colliders = original.GetComponents<MeshCollider>();
            var colliderMeshes = colliders.Select(c => c.sharedMesh).ToArray();
            var children = new Renderer[materials.Length];
            for (int slot = 0; slot < materials.Length; slot++)
            {
                var child = Child(original.transform, "native_state_slot_" + slot + "_" + (materials[slot] ? materials[slot].name : "null"), Vector3.zero);
                child.gameObject.layer = original.gameObject.layer;
                var childFilter = child.gameObject.AddComponent<MeshFilter>();
                var childRenderer = child.gameObject.AddComponent<MeshRenderer>();
                EditorUtility.CopySerialized(original, childRenderer);
                childRenderer.sharedMaterials = new[] { materials[slot] };
                // Preserve all vertex attributes; only the index buffer is selected.
                var mesh = Object.Instantiate(source);
                mesh.name = "NativeState_" + car.Id + "_" + splits + "_" + slot;
                var triangles = source.GetTriangles(slot);
                mesh.subMeshCount = 1; mesh.SetTriangles(triangles, 0); mesh.RecalculateBounds();
                AssetDatabase.CreateAsset(mesh, Work + "/" + mesh.name + ".asset");
                childFilter.sharedMesh = mesh; children[slot] = childRenderer;
                string label = car.Id + "/" + original.name + " slot " + slot;
                check(mesh.vertices.SequenceEqual(source.vertices), label + " positions unchanged");
                check(mesh.normals.SequenceEqual(source.normals), label + " normals unchanged");
                check(mesh.tangents.SequenceEqual(source.tangents), label + " tangents unchanged");
                check(mesh.uv.SequenceEqual(source.uv) && mesh.uv2.SequenceEqual(source.uv2), label + " UV channels unchanged");
                check(mesh.GetTriangles(0).SequenceEqual(triangles), label + " triangles unchanged");
                check(child.localPosition == Vector3.zero && child.localRotation == Quaternion.identity && child.localScale == Vector3.one,
                    label + " animation parent retained with identity child");
                if (slot == 0) aliases[filter] = childFilter;
            }
            rendererSlots[original] = children; aliases[original] = children[0]; splits++;
            check(colliders.Select(c => c.sharedMesh).SequenceEqual(colliderMeshes), car.Id + "/" + original.name + " collider mesh references unchanged");
        }
        foreach (var set in root.GetComponentsInChildren<MaterialSet>(true))
        {
            set.AfterImport();
            foreach (var replacement in set.Replacements)
                if (replacement.Renderer && rendererSlots.TryGetValue(replacement.Renderer, out var slots))
                {
                    check(replacement.MaterialIndex >= 0 && replacement.MaterialIndex < slots.Length, "native paint material slot exists");
                    replacement.Renderer = slots[replacement.MaterialIndex]; replacement.MaterialIndex = 0;
                }
            set.OnValidate(); EditorUtility.SetDirty(set);
        }
        foreach (var group in root.GetComponentsInChildren<LODGroup>(true))
        {
            var lods = group.GetLODs();
            for (int i = 0; i < lods.Length; i++)
                lods[i].renderers = lods[i].renderers.SelectMany(r => r && rendererSlots.TryGetValue(r, out var slots) ? slots : new[] { r }).ToArray();
            group.SetLODs(lods); EditorUtility.SetDirty(group);
        }
        // Exact per-slot paint and LOD references were handled above. Other
        // renderer/filter references retain their prior slot-zero meaning.
        foreach (var component in root.GetComponentsInChildren<Component>(true).Where(c => c && !(c is MaterialSet) && !(c is LODGroup)))
        {
            if (component is Renderer || component is MeshFilter || component is Transform) continue;
            var so = new SerializedObject(component); var iterator = so.GetIterator(); bool changed = false;
            while (iterator.Next(true))
                if (iterator.propertyType == SerializedPropertyType.ObjectReference && iterator.objectReferenceValue &&
                    aliases.TryGetValue(iterator.objectReferenceValue, out var replacement))
                { iterator.objectReferenceValue = replacement; changed = true; }
            if (changed) so.ApplyModifiedPropertiesWithoutUndo();
        }
        foreach (var pair in rendererSlots)
        {
            var filter = pair.Key.GetComponent<MeshFilter>();
            Object.DestroyImmediate(pair.Key); Object.DestroyImmediate(filter);
        }
        foreach (var group in root.GetComponentsInChildren<LODGroup>(true))
            check(group.GetLODs().All(l => l.renderers.All(r => r)), car.Id + "/" + group.name + " LOD references intact");
        foreach (var set in root.GetComponentsInChildren<MaterialSet>(true))
            check(set.Replacements.All(r => r.Renderer && r.MaterialIndex < r.Renderer.sharedMaterials.Length), car.Id + " paint references intact");
        report.AppendLine("Split renderer holders: " + splits + "; checks: " + assertions + "; failures: 0");
        File.AppendAllText(Path.Combine(outDir, "native_state_partition_checks.txt"), report.ToString());
        Line(car.Id + ": native state leaf preparation, " + splits + " renderer holders; " + assertions + " geometry/reference checks passed");
    }

    static bool NativeStateTargetSurvivesImport(CustomCarVariant variant, Transform root, Transform target)
    {
        // CCL consumes these preview trees when it creates the real couplers
        // and car plates. A native explosion table must not retain their
        // subsequently destroyed GameObjects. Custom buffers are different:
        // the two visible-end pads are moved into [buffers] and survive.
        var branch = target;
        while (branch.parent && branch.parent != root) branch = branch.parent;
        if (branch.parent != root) return true;
        if (CarPartNames.INFO_PLATES.Contains(branch.name)) return target == branch;
        bool front = branch.name == CarPartNames.Couplers.RIG_FRONT;
        bool rear = branch.name == CarPartNames.Couplers.RIG_REAR;
        if (!front && !rear) return true;
        if (variant.BufferType != BufferType.Custom || (front ? variant.HideFrontCoupler : variant.HideBackCoupler)) return false;
        var pad = target;
        while (pad.parent && pad.parent != branch) pad = pad.parent;
        return (front ? CarPartNames.Buffers.FRONT_PADS : CarPartNames.Buffers.REAR_PADS).Contains(pad.name);
    }

    static void ConfigureNativeStateTemplate(CarDef car, CustomCarVariant variant, GameObject root, Func<Material,Material> burn)
    {
        foreach (var old in root.GetComponents<ExplosionModelHandlerProxy>()) Object.DestroyImmediate(old);
        var proxy = root.AddComponent<ExplosionModelHandlerProxy>();
        var lighting = root.transform.Find("5AT lighting");
        var intactGlass = root.transform.Find("5AT intact glass");
        var brokenGlass = root.transform.Find("5AT blown-out glass");
        proxy.gameObjectsToDisable = lighting ? new[] { lighting.gameObject } : new GameObject[0];
        proxy.gameObjectSwaps = new ExplosionModelHandlerProxy.GameObjectSwapData[0];
        var renderers = root.GetComponentsInChildren<MeshRenderer>(true)
            .Where(r => (!lighting || !r.transform.IsChildOf(lighting)) &&
                (!intactGlass || !r.transform.IsChildOf(intactGlass)) &&
                (!brokenGlass || !r.transform.IsChildOf(brokenGlass)) &&
                NativeStateTargetSurvivesImport(variant, root.transform, r.transform)).ToArray();
        foreach (var renderer in renderers)
            if (renderer.sharedMaterials.Length != 1 || renderer.GetComponentsInChildren<Renderer>(true).Any(r => r != renderer))
                throw new InvalidOperationException("Native explosion target must be one renderer on a leaf: " + car.Id + "/" + renderer.name);
        proxy.materialSwaps = renderers.GroupBy(r => burn(r.sharedMaterial)).Select(group => new ExplosionModelHandlerProxy.MaterialSwapData {
            swapMaterial = group.Key,
            affectedGameObjects = group.Select(r => r.gameObject).ToArray()
        }).ToArray();
        if (proxy.materialSwaps.Any(s => !s.swapMaterial)) throw new InvalidOperationException("Null native exploded material");
        proxy.OnValidate(); EditorUtility.SetDirty(proxy);
        Line(car.Id + ": native explosion appearance: " + renderers.Length + " exact renderer leaves in " + proxy.materialSwaps.Length + " material groups; lighting disabled/restored by DV");
    }

    static Component StateNativeHandler(GameObject root, ExplosionModelHandlerProxy proxy)
    {
        // Use the installed native handler; only proxy data is translated.
        // AddComponent on an active object can invoke Awake before fields have
        // been assigned. Keep the isolated fixture inactive while configuring.
        root.SetActive(false);
        var type = T("ExplosionModelHandler"); var handler = root.AddComponent(type);
        SetField(handler, "gameObjectsToDisable", proxy.gameObjectsToDisable);
        SetField(handler, "gameObjectSwaps", Array.CreateInstance(type.GetNestedType("GameObjectSwapData", BF), 0));
        var rowType = type.GetNestedType("MaterialSwapData", BF);
        var rows = Array.CreateInstance(rowType, proxy.materialSwaps.Length);
        for (int i = 0; i < rows.Length; i++)
        {
            var row = Activator.CreateInstance(rowType);
            SetField(row, "swapMaterial", proxy.materialSwaps[i].swapMaterial);
            SetField(row, "affectedGameObjects", proxy.materialSwaps[i].affectedGameObjects);
            rows.SetValue(row, i);
        }
        SetField(handler, "materialSwaps", rows); type.GetMethod("Awake", BF).Invoke(handler, null);
        return handler;
    }

    public static void CheckNativeStateHandlerTransitions()
    {
        string dir = Environment.GetEnvironmentVariable("PROTO_CHECK_OUT") ?? OutPath("build_out/native-state-transitions");
        Directory.CreateDirectory(dir); var report = new StringBuilder(); int count = 0, failures = 0;
        Action<bool,string> check = (ok, label) => { count++; report.AppendLine((ok ? "PASS " : "FAIL ") + label); if (!ok) failures++; };
        string managed = @"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed";
        string ccl = @"B:\SteamLibrary\steamapps\common\Derail Valley\Mods\DVCustomCarLoader";
        ResolveEventHandler resolve = (s,e) => {
            foreach (string folder in new[] { managed, ccl, Path.Combine(managed, "UnityModManager") })
            { string path = Path.Combine(folder, new AssemblyName(e.Name).Name + ".dll"); if (File.Exists(path)) return Assembly.LoadFrom(path); }
            return null;
        };
        AppDomain.CurrentDomain.AssemblyResolve += resolve;
        try
        {
            Assembly.LoadFrom(Path.Combine(managed, "Assembly-CSharp.dll"));
            // Fresh Editor loading of the game-exported bundle reported
            // serialization layout mismatches and empty proxy data, while the
            // raw bundle retained its serialized fields. Raw evidence verifies
            // backing fields independently; this behavior fixture uses the
            // generated source prefabs and the installed game's real handler.
            string[] roots = { "Assets/_CCL_CARS/PROTO 5AT" };
            var path = AssetDatabase.FindAssets("t:CustomCarPack", roots).Select(AssetDatabase.GUIDToAssetPath).Single();
            var pack = AssetDatabase.LoadAssetAtPath<CustomCarPack>(path); pack.AfterImport();
            report.AppendLine("Fixture input: generated source pack " + path);
            report.AppendLine("Exported bundle's serialized arrays must be checked separately by the raw bundle audit; this fixture does not prove Editor reload of game-exported bundles.");
            foreach (var substitution in pack.PaintSubstitutions) substitution.AfterImport();
            foreach (var car in pack.Cars)
            foreach (var variant in car.liveries)
            foreach (string theme in new[] { "DVRT", "DVRT_New", "Null" })
            {
                EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single); variant.AfterImport();
                // Hydrate custom-serialized data before the Editor clone, then
                // verify its arrays so an empty fixture cannot pass vacuously.
                var sourceProxy = variant.prefab.GetComponent<ExplosionModelHandlerProxy>();
                check(sourceProxy, car.id + " source native appearance proxy exists");
                if (!sourceProxy) throw new InvalidOperationException("Generated source appearance proxy missing");
                sourceProxy.AfterImport();
                check(sourceProxy.materialSwaps.Length > 0, car.id + " source custom serialization hydrated");
                if (sourceProxy.materialSwaps.Length == 0) throw new InvalidOperationException("Generated source material swap table empty");
                foreach (var set in variant.prefab.GetComponentsInChildren<MaterialSet>(true)) set.AfterImport();
                var root = Object.Instantiate(variant.prefab);
                var proxy = root.GetComponent<ExplosionModelHandlerProxy>();
                check(proxy, car.id + " native appearance handler cloned"); if (!proxy) continue;
                proxy.AfterImport();
                check(proxy.materialSwaps.Length == sourceProxy.materialSwaps.Length && proxy.gameObjectsToDisable.Length == sourceProxy.gameObjectsToDisable.Length,
                    car.id + " clone preserves hydrated native appearance data");
                if (proxy.materialSwaps.Length == 0) throw new InvalidOperationException("Editor clone lost native material swap table");
                foreach (var set in root.GetComponentsInChildren<MaterialSet>(true))
                {
                    set.AfterImport();
                    var paint = pack.PaintSubstitutions.Single(p => p.Paint == theme).Substitutions.SingleOrDefault(s => s.Original == set.OriginalMaterial);
                    if (paint == null) continue;
                    foreach (var row in set.Replacements)
                    { var mats = row.Renderer.sharedMaterials; mats[row.MaterialIndex] = paint.Substitute; row.Renderer.sharedMaterials = mats; }
                }
                var expected = new Dictionary<Renderer,Material>(); var normal = new Dictionary<Renderer,Material>();
                foreach (var group in proxy.materialSwaps)
                foreach (var target in group.affectedGameObjects)
                {
                    var renderer = target.GetComponent<Renderer>();
                    check(renderer && renderer.sharedMaterials.Length == 1 && target.GetComponentsInChildren<Renderer>(true).Length == 1,
                        car.id + " " + theme + " exact leaf " + target.name);
                    check(!expected.ContainsKey(renderer), car.id + " " + theme + " no overlapping target " + target.name);
                    expected.Add(renderer, group.swapMaterial); normal.Add(renderer, renderer.sharedMaterial);
                    // Root discovery must work even when this LOD renderer holder
                    // is inactive. Unity still searches the calling GameObject.
                    target.SetActive(false);
                }
                check(expected.Count > 0, car.id + " has explicit explosion renderer coverage");
                var handler = StateNativeHandler(root, proxy);
                for (int cycle = 0; cycle < 2; cycle++)
                {
                    handler.GetType().GetMethod("HandleExplosionModelChange").Invoke(handler, null);
                    check((bool)NativeField(handler, "usingExplodedModel"), car.id + " " + theme + " native exploded state cycle " + cycle);
                    foreach (var pair in expected) check(pair.Key.sharedMaterial == pair.Value,
                        car.id + " " + theme + " native scorch applies to inactive leaf " + pair.Key.name + " cycle " + cycle);
                    check(proxy.gameObjectsToDisable.All(go => !go.activeSelf), car.id + " native lighting disabled");
                    handler.GetType().GetMethod("RevertToUnexplodedModel").Invoke(handler, null);
                    check(!(bool)NativeField(handler, "usingExplodedModel"), car.id + " native repaired state");
                    foreach (var pair in normal) check(pair.Key.sharedMaterial == pair.Value,
                        car.id + " " + theme + " original paint restored " + pair.Key.name + " cycle " + cycle);
                    check(proxy.gameObjectsToDisable.All(go => go.activeSelf), car.id + " native lighting restored");
                }
                Object.DestroyImmediate(root);
            }
        }
        catch (Exception e) { failures++; report.AppendLine(e.ToString()); }
        finally { AppDomain.CurrentDomain.AssemblyResolve -= resolve; }
        report.AppendLine("checks: " + count + "; failures: " + failures);
        report.AppendLine("Installed native ExplosionModelHandler executed on generated source prefabs in an isolated Editor fixture. Raw exported field coverage is separate; live crash, SaveManager, streaming and physical repair acceptance remain pending.");
        File.WriteAllText(Path.Combine(dir, "native_state_handler_transitions.txt"), report.ToString());
        EditorApplication.Exit(failures == 0 ? 0 : 1);
    }
}
