// Build-only configuration of DV's own persisted window-breaking controller.
// No runtime assembly, damage rebalance, or replacement sound asset is required.
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    const string DamageGlassIntact = "5AT intact glass";
    const string DamageGlassBroken = "5AT blown-out glass";
    const string DamageGlassCollision = "5AT glass collision";
    const string DamageGlassProxy = "CCL.Types.Proxies.Controllers.WindowsBreakingControllerProxy";

    static bool DamageIsGlass(Material material)
        => material && (material.name == "glass" || material.name == "fire_window_glass");

    static bool DamageIsFluid(Material material)
        => material && material.name == "water";

    static bool DamageHasGlass(MeshRenderer renderer)
    {
        var filter = renderer.GetComponent<MeshFilter>();
        return filter && filter.sharedMesh && renderer.sharedMaterials.Select((material, slot) =>
            DamageIsGlass(material) && slot < filter.sharedMesh.subMeshCount && filter.sharedMesh.GetTriangles(slot).Length > 0).Any(x => x);
    }

    // Run after native-state partitioning and UV2, before template appearance
    // groups are assembled. Only stationary, persistent render leaves are moved.
    static void ConfigureExplosionGlass(CarDef car, GameObject root)
    {
        if (car.Tender) return;
        if (root.GetComponent(T(DamageGlassProxy))) throw new InvalidOperationException("Duplicate native window breaker");
        var glass = root.GetComponentsInChildren<MeshRenderer>(true).Where(DamageHasGlass)
            .Where(x => !DamageHasAncestorNamed(x.transform, "[interior LOD]")).ToArray();
        if (glass.Length == 0) throw new InvalidOperationException("No persistent 5AT glazing found after native-state partition");
        var intact = Child(root.transform, DamageGlassIntact, Vector3.zero);
        var broken = Child(root.transform, DamageGlassBroken, Vector3.zero);
        // Native TrainCarColliders moves these branches to the independent
        // kinematic interior body. A non-convex pane directly on the car root
        // instead belongs to the dynamic car Rigidbody and Unity rejects it.
        var walkable = root.transform.Find("[colliders]/[walkable]");
        var items = root.transform.Find("[colliders]/[items]");
        if (!walkable || !items) throw new InvalidOperationException("Native glass requires walkable and item collider branches");
        var collision = Child(walkable, DamageGlassCollision, Vector3.zero);
        var itemCollision = Child(items, DamageGlassCollision, Vector3.zero);
        broken.gameObject.SetActive(false);
        var highDetail = glass.Where(x => !DamageIsReducedLod(x.transform)).ToArray();
        foreach (var renderer in glass)
        {
            if (renderer.sharedMaterials.Length != 1 || renderer.GetComponentsInChildren<Renderer>(true).Length != 1)
                throw new InvalidOperationException("Glass must be a single-slot leaf before native break grouping: " + renderer.name);
            renderer.transform.SetParent(intact, true);
        }
        // Existing combined walkable/item meshes contain the gauge covers and
        // fixed cab pane. Remove those same glass triangles from the combined
        // shape, preserving every metal/frame triangle. The dedicated glass-only
        // shapes below can then disappear without removing the cab structure.
        foreach (var col in root.GetComponentsInChildren<MeshCollider>(true))
        {
            int slot = col.name == "mc_cab_shell" ? 2 : col.name == "mc_cab_fittings" ? 1 : -1;
            if (slot < 0 || !col.sharedMesh || slot >= col.sharedMesh.subMeshCount) continue;
            var frame = Object.Instantiate(col.sharedMesh);
            frame.name = "Native damage frame collider " + col.name + " " + col.transform.parent.name;
            frame.SetTriangles(new int[0], slot); frame.RecalculateBounds();
            AssetDatabase.CreateAsset(frame, Work + "/" + frame.name + ".asset");
            col.sharedMesh = frame;
        }
        // Match native locomotives: exact pane meshes in both walkable and item
        // branches. LOD duplicates remain render-only; native break/repair owns
        // all dedicated pane objects through its existing windowColliders list.
        var colliders = new List<Object>();
        foreach (var renderer in highDetail)
        foreach (var branch in new[] { collision, itemCollision })
        {
            var pane = Child(branch, "Solid " + renderer.name, Vector3.zero);
            pane.SetPositionAndRotation(renderer.transform.position, renderer.transform.rotation);
            pane.localScale = renderer.transform.lossyScale;
            pane.gameObject.AddComponent<MeshCollider>().sharedMesh = renderer.GetComponent<MeshFilter>().sharedMesh;
            // CCL ColliderProcessor assigns each conventional branch its
            // native layer before TrainCarColliders reparents the branch.
            colliders.Add(pane.gameObject);
        }
        var shardPrefab = DamageBuildShards(root.transform, highDetail);
        var controller = Add(root, DamageGlassProxy);
        Set(controller, "windowsRenderGO", intact.gameObject);
        Set(controller, "brokenWindowsRenderGO", broken.gameObject);
        Set(controller, "brokenWindowsPrefab", shardPrefab);
        Set(controller, "windowColliders", colliders);
        DamageBindBreakSound(root, controller);
        Line("Native breakable glass: " + glass.Length + " persistent glass/cover renderers across all LODs, " +
            colliders.Count + " full-detail walkable/item pane colliders; fitted 5AT shards; stock WindowGlassBreak_01.");
    }

    static bool DamageIsReducedLod(Transform transform)
    {
        for (var current = transform; current; current = current.parent)
            if (current.name.StartsWith("Visual LOD") || current.name.EndsWith("_LOD1") || current.name.EndsWith("_LOD2")) return true;
        return false;
    }

    static bool DamageHasAncestorNamed(Transform transform, string name)
    {
        for (var current = transform; current; current = current.parent)
            if (current.name == name) return true;
        return false;
    }

    static GameObject DamageBuildShards(Transform carRoot, MeshRenderer[] panes)
    {
        var prototype = new GameObject("5AT fitted glass fragments");
        try
        {
            int count = 0;
            foreach (var pane in panes)
            {
                var mesh = pane.GetComponent<MeshFilter>().sharedMesh;
                var vertices = mesh.vertices; var uv = mesh.uv; var triangles = mesh.GetTriangles(0);
                // Each fragment stays inside an existing pane triangle. Shared
                // normal glass material and original UVs require no new art.
                for (int at = 0; at + 2 < triangles.Length && count < 96; at += 3)
                {
                    int ia = triangles[at], ib = triangles[at + 1], ic = triangles[at + 2];
                    Vector3 a = carRoot.InverseTransformPoint(pane.transform.TransformPoint(vertices[ia]));
                    Vector3 b = carRoot.InverseTransformPoint(pane.transform.TransformPoint(vertices[ib]));
                    Vector3 c = carRoot.InverseTransformPoint(pane.transform.TransformPoint(vertices[ic]));
                    var centre = (a + b + c) / 3f;
                    if (Vector3.Cross(b - a, c - a).sqrMagnitude < 1e-10f) continue;
                    float radius = Mathf.Max((a - centre).magnitude, Mathf.Max((b - centre).magnitude, (c - centre).magnitude));
                    float factor = Mathf.Min(.30f, .07f / Mathf.Max(radius, .0001f));
                    Vector2 uvCentre = uv.Length == vertices.Length ? (uv[ia] + uv[ib] + uv[ic]) / 3f : Vector2.zero;
                    var partMesh = new Mesh { name = "5AT glass fragment " + count };
                    partMesh.vertices = new[] { (a - centre) * factor, (b - centre) * factor, (c - centre) * factor,
                        (a - centre) * factor, (b - centre) * factor, (c - centre) * factor };
                    var frontUv = uv.Length == vertices.Length ? new[] {
                        Vector2.Lerp(uvCentre, uv[ia], factor), Vector2.Lerp(uvCentre, uv[ib], factor), Vector2.Lerp(uvCentre, uv[ic], factor)
                    } : new[] { Vector2.zero, Vector2.right, Vector2.up };
                    partMesh.uv = frontUv.Concat(frontUv).ToArray();
                    var normal = Vector3.Cross(b - a, c - a).normalized;
                    partMesh.normals = new[] { normal, normal, normal, -normal, -normal, -normal };
                    partMesh.triangles = new[] { 0, 1, 2, 5, 4, 3 }; partMesh.RecalculateBounds();
                    AssetDatabase.CreateAsset(partMesh, Work + "/damage_glass_fragment_" + count + ".asset");
                    var piece = Child(prototype.transform, "Glass fragment " + count, centre);
                    piece.gameObject.AddComponent<MeshFilter>().sharedMesh = partMesh;
                    var renderer = piece.gameObject.AddComponent<MeshRenderer>(); renderer.sharedMaterial = pane.sharedMaterial;
                    renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                    // Native WindowsBreakingController creates Rigidbody on each
                    // direct child, launches it, then destroys the prefab after 2s.
                    count++;
                }
            }
            if (count == 0) throw new InvalidOperationException("No fitted window fragments could be built");
            return PrefabUtility.SaveAsPrefabAsset(prototype, Work + "/5AT fitted glass fragments.prefab");
        }
        finally { Object.DestroyImmediate(prototype); }
    }

    static void DamageBindBreakSound(GameObject root, Component controller)
    {
        var grabber = Add(root, "CCL.Types.Components.SoundGrabber");
        Set(grabber, "ScriptToAffect", controller);
        var so = new SerializedObject(grabber);
        var row = so.FindProperty("Replacements"); row.arraySize = 1;
        row = row.GetArrayElementAtIndex(0);
        row.FindPropertyRelative("FieldName").stringValue = "windowsBreakingAudio";
        row.FindPropertyRelative("ReplacementName").stringValue = "WindowGlassBreak_01";
        row.FindPropertyRelative("IsArray").boolValue = false;
        so.ApplyModifiedPropertiesWithoutUndo();
        grabber.GetType().GetMethod("OnValidate", BF).Invoke(grabber, null);
    }

    // Run BEFORE mapping cloned exploded materials. Removing only the glazing
    // submesh works for both split render leaves and original multi-slot meshes;
    // it cannot remove an entire backhead/cab-shell renderer accidentally.
    static void ConfigureExplodedGlass(GameObject exploded)
    {
        DamageFreezeExplodedGauges(exploded);
        int slots = 0;
        foreach (var renderer in exploded.GetComponentsInChildren<MeshRenderer>(true))
        {
            var filter = renderer.GetComponent<MeshFilter>(); if (!filter || !filter.sharedMesh) continue;
            var original = filter.sharedMesh;
            var removed = renderer.sharedMaterials.Select((material, index) => new { material, index })
                .Where(x => x.index < original.subMeshCount && (DamageIsGlass(x.material) || DamageIsFluid(x.material)) && original.GetTriangles(x.index).Length > 0)
                .Select(x => x.index).ToArray();
            if (removed.Length == 0) continue;
            if (removed.Length == original.subMeshCount) renderer.enabled = false;
            else
            {
                var mesh = Object.Instantiate(original); mesh.name = original.name + " exploded without glazing";
                foreach (int slot in removed) mesh.SetTriangles(new int[0], slot);
                mesh.RecalculateBounds();
                string path = Work + "/damage_mesh_" + Guid.NewGuid().ToString("N") + ".asset";
                AssetDatabase.CreateAsset(mesh, path); filter.sharedMesh = mesh;
            }
            slots += removed.Length;
        }
        // Dedicated pane shapes only. Keep all control grips, door slabs,
        // backhead structure and walkable floor intact on the damaged copy.
        foreach (var dedicated in exploded.GetComponentsInChildren<Transform>(true).Where(x => x.name == DamageGlassCollision))
            dedicated.gameObject.SetActive(false);
        Line(exploded.name + ": exploded copy removes " + slots + " glass/fluid slots while retaining all non-glass geometry.");
    }

    static void DamageFreezeExplodedGauges(GameObject exploded)
    {
        var gauges = exploded.GetComponentsInChildren<Component>(true)
            .Where(x => x && (x.GetType().Name == "IndicatorGaugeProxy" || x.GetType().Name == "IndicatorGaugeLaggingProxy" || x.GetType().Name == "IndicatorGaugeDelta"))
            .ToArray();
        var removed = new HashSet<Object>(gauges.Cast<Object>());
        foreach (var gauge in gauges)
            foreach (var reader in gauge.GetComponents<Component>().Where(x => x && x.GetType().Name.StartsWith("Indicator") && x.GetType().Name.EndsWith("ReaderProxy")))
                removed.Add(reader);
        // Clear only serialized references to the removed adapters. Other
        // indicators, controls, HUD readers and their bindings remain intact.
        foreach (var component in exploded.GetComponentsInChildren<Component>(true).Where(x => x && !removed.Contains(x)))
        {
            var serialized = new SerializedObject(component); var property = serialized.GetIterator(); bool changed = false;
            while (property.Next(true))
                if (property.propertyType == SerializedPropertyType.ObjectReference && removed.Contains(property.objectReferenceValue))
                { property.objectReferenceValue = null; changed = true; }
            if (changed) serialized.ApplyModifiedPropertiesWithoutUndo();
        }
        foreach (var component in removed) Object.DestroyImmediate(component);
        Line(exploded.name + ": " + gauges.Length + " exploded gauges frozen in authored pose; corresponding readers removed, references cleared.");
    }

    public static void RunExplosionGlassChecks()
    {
        int failures = 0, checks = 0;
        var text = new System.Text.StringBuilder();
        Action<bool, string> check = (ok, label) => { checks++; if (!ok) failures++; text.AppendLine((ok ? "PASS " : "FAIL ") + label); };
        AssetBundle bundle = null; GameObject instance = null, nativeHolder = null;
        string managed = @"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed";
        string ccl = @"B:\SteamLibrary\steamapps\common\Derail Valley\Mods\DVCustomCarLoader";
        ResolveEventHandler resolver = (sender, e) => {
            foreach (string folder in new[] { managed, ccl, Path.Combine(managed, "UnityModManager") })
            { string dll = Path.Combine(folder, new AssemblyName(e.Name).Name + ".dll"); if (File.Exists(dll)) return Assembly.LoadFrom(dll); }
            return null;
        };
        AppDomain.CurrentDomain.AssemblyResolve += resolver;
        try
        {
            Assembly.LoadFrom(Path.Combine(managed, "Assembly-CSharp.dll"));
            Assembly.LoadFrom(Path.Combine(managed, "DV.Simulation.dll"));
            Assembly.LoadFrom(Path.Combine(ccl, "CCL.Importer.dll"));
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            string path = Environment.GetEnvironmentVariable("PROTO_DAMAGE_BUNDLE");
            if (string.IsNullOrEmpty(path)) throw new InvalidOperationException("PROTO_DAMAGE_BUNDLE must name the candidate CCL bundle");
            bundle = AssetBundle.LoadFromFile(path);
            var pack = bundle.LoadAllAssets<CCL.Types.CustomCarPack>().Single(); pack.AfterImport();
            var variants = pack.Cars.SelectMany(x => x.liveries).ToArray();
            var explodedPrefabs = variants.SelectMany(x => new[] { x.explodedInteriorPrefab, x.explodedExternalInteractablesPrefab }).Where(x => x).Distinct();
            foreach (var exploded in explodedPrefabs)
            {
                check(!exploded.GetComponentsInChildren<Component>(true).Any(x => x && (x.GetType().Name == "IndicatorGaugeProxy" || x.GetType().Name == "IndicatorGaugeLaggingProxy" || x.GetType().Name == "IndicatorGaugeDelta")), exploded.name + " has no live gauge adapter after damage");
                foreach (var node in exploded.GetComponentsInChildren<Transform>(true).Where(x => x.name.StartsWith("Indicator needle_") || x.name == "Fuel flow gauge" || x.name == "Indicator battery volts" || x.name == "Indicator main reservoir"))
                    check(!node.GetComponents<Component>().Any(x => x && x.GetType().Name.StartsWith("Indicator") && x.GetType().Name.EndsWith("ReaderProxy")), exploded.name + "/" + node.name + " has no orphaned gauge reader");
            }
            var prefab = variants.Single(x => x.id == Loco.Id).prefab;
            instance = Object.Instantiate(prefab);
            var proxy = instance.GetComponent(T(DamageGlassProxy)); check(proxy, "one native window controller on persistent engine root");
            var intact = (GameObject)NativeField(proxy, "windowsRenderGO");
            var broken = (GameObject)NativeField(proxy, "brokenWindowsRenderGO");
            var colliders = (GameObject[])NativeField(proxy, "windowColliders");
            var shards = (GameObject)NativeField(proxy, "brokenWindowsPrefab");
            check(intact && broken && shards && colliders.Length > 0, "all native render, shard and solid-pane references survive export");
            check(intact.activeSelf && !broken.activeSelf, "intact glass starts visible; blown-out state starts hidden");
            check(intact.GetComponentsInChildren<MeshRenderer>(true).All(x => x.sharedMaterials.Length == 1 && DamageIsGlass(x.sharedMaterial)), "intact group contains glass-only renderer leaves");
            check(shards.transform.childCount > 0 && shards.transform.childCount <= 96, "fitted fragment prefab has bounded direct children");
            check(shards.GetComponentsInChildren<Rigidbody>(true).Length == 0, "native controller owns fragment rigidbodies");
            check(instance.GetComponents(T(DamageGlassProxy)).Length == 1, "no duplicate native damage controller");
            var sound = instance.GetComponents(T("CCL.Types.Components.SoundGrabber")).Single(x => (Component)NativeField(x, "ScriptToAffect") == proxy);
            check(sound && !string.IsNullOrEmpty(new SerializedObject(sound).FindProperty("_json").stringValue), "stock break sound replacement survives native serialization");
            nativeHolder = new GameObject("Isolated native window controller fixture"); nativeHolder.SetActive(false);
            var native = nativeHolder.AddComponent(T("DV.Damage.WindowsBreakingController"));
            foreach (string field in new[] { "windowsRenderGO", "brokenWindowsRenderGO", "brokenWindowsPrefab", "windowColliders" })
                SetField(native, field, NativeField(proxy, field));
            native.GetType().GetMethod("PrepareBrokenWindowsForBreaking", BF).Invoke(native, null);
            native.GetType().GetMethod("SetWindowsRenderState", BF).Invoke(native, new object[] { true });
            native.GetType().GetMethod("BreakWindowsLogicPart", BF).Invoke(native, null);
            check(!intact.activeSelf && broken.activeSelf && (bool)NativeField(native, "windowsBroken"), "installed native break logic hides every fixed pane/gauge cover and records broken state");
            check(colliders.All(x => !x.activeSelf), "installed native break logic removes only dedicated pane colliders");
            native.GetType().GetMethod("RepairWindows", BF).Invoke(native, null);
            check(intact.activeSelf && !broken.activeSelf && !(bool)NativeField(native, "windowsBroken"), "installed native repair restores fixed glazing and clears broken state");
            check(colliders.All(x => x.activeSelf), "installed native repair restores dedicated pane collision");
        }
        catch (Exception e) { failures++; text.AppendLine("EXCEPTION " + e); }
        finally
        {
            if (nativeHolder) Object.DestroyImmediate(nativeHolder);
            if (instance) Object.DestroyImmediate(instance);
            if (bundle) bundle.Unload(true);
            AppDomain.CurrentDomain.AssemblyResolve -= resolver;
        }
        string output = Environment.GetEnvironmentVariable("PROTO_DAMAGE_REPORT") ?? OutPath("reference/cp57_damage/native-glass-checks.txt");
        text.AppendLine("Checks: " + checks + "; failures: " + failures);
        File.WriteAllText(output, text.ToString()); Debug.Log(text.ToString());
        EditorApplication.Exit(failures == 0 ? 0 : 1);
    }
}
