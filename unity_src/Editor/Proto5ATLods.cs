using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    [Serializable] class LodLevelRecord { public int level, triangles; public string mesh; }
    [Serializable] class LodPartRecord { public string name; public int original; public LodLevelRecord[] levels; }
    [Serializable] class LodManifest { public LodPartRecord[] parts; }

    static void BuildVisualLods(CarDef car)
    {
        var manifest = JsonUtility.FromJson<LodManifest>(File.ReadAllText(OutPath("renders/lod_current/lod_manifest.json")));
        var records = manifest.parts.ToDictionary(p => p.name);
        var library = AssetDatabase.LoadAssetAtPath<GameObject>(car.Fbx).GetComponentsInChildren<MeshRenderer>(true)
            .Where(r => r.name.EndsWith("_LOD1") || r.name.EndsWith("_LOD2")).ToDictionary(r => r.name);
        foreach (string suffix in new[] { "_template", "_interactables", "_interior" })
        {
            string path = car.Folder + "/" + car.Id + suffix + ".prefab";
            if (!File.Exists(path)) continue;
            var root = PrefabUtility.LoadPrefabContents(path);
            try
            {
                var levels = new[] { new List<Renderer>(), new List<Renderer>(), new List<Renderer>() };
                var originals = root.GetComponentsInChildren<MeshRenderer>(true);
                int allTriangles = originals.Sum(MeshTriangles);
                int colliders = root.GetComponentsInChildren<Collider>(true).Length;
                foreach (var renderer in originals)
                {
                    // The native 16-vertex UV-height shell replaces the old
                    // scaled cylinder. Its donor cylinder LODs have different
                    // axes/pivots and cannot represent shader-filled glass.
                    if(renderer.transform.parent && renderer.transform.parent.GetComponent(T(SightGlassGenerator100))) continue;
                    if (renderer.name == "cab_instrument_art" || renderer.name == "cabinet_door_art")
                        renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                    LodPartRecord record;
                    if (!records.TryGetValue(renderer.name, out record)) continue;
                    levels[0].Add(renderer);
                    for (int i = 1; i <= 2; i++)
                    {
                        var entry = record.levels[i - 1];
                        if (string.IsNullOrEmpty(entry.mesh)) continue;
                        MeshRenderer sample;
                        if (!library.TryGetValue(entry.mesh, out sample)) throw new InvalidOperationException("Missing LOD mesh " + entry.mesh);
                        var go = new GameObject("Visual LOD" + i);
                        go.transform.SetParent(renderer.transform, false);
                        bool wheelContact=renderer.name.StartsWith("wheelset_")||renderer.name.StartsWith("bogie_wheelset_")||renderer.name.StartsWith("tender_wheelset_");
                        // Decimated tyres bridge flange/tread stations by up to
                        // 3.7 mm. Reuse the accurate wheel geometry at every stage
                        // so pressure-driven shoes retain their measured fit.
                        // Other body/frame meshes still reduce and the car culls.
                        go.AddComponent<MeshFilter>().sharedMesh = wheelContact?renderer.GetComponent<MeshFilter>().sharedMesh:sample.GetComponent<MeshFilter>().sharedMesh;
                        if(!car.Tender)PolishMesh(go.GetComponent<MeshFilter>(),renderer.name);
                        if(car.Tender && renderer.name=="tender_body")
                        {
                            RemoveBakedTenderLink(go.GetComponent<MeshFilter>(),car.Origin);
                            PolishTenderSides(go.GetComponent<MeshFilter>());
                        }
                        var r = go.AddComponent<MeshRenderer>(); r.sharedMaterials = wheelContact?renderer.sharedMaterials:sample.sharedMaterials;
                        if(renderer.name=="chassis_R"||renderer.name=="chassis_L"||renderer.name.StartsWith("leading_bogie_")||renderer.name.StartsWith("tender_bogie_"))
                            ApplyUnderFrameVisualMesh(go.GetComponent<MeshFilter>(),renderer.name,root.transform);
                        r.shadowCastingMode = renderer.shadowCastingMode; r.receiveShadows = renderer.receiveShadows;
                        r.lightProbeUsage = renderer.lightProbeUsage; r.reflectionProbeUsage = renderer.reflectionProbeUsage;
                        r.enabled = renderer.enabled;
                        // The imported child mesh must still use the parent's local coordinate frame.
                        if ((r.bounds.center - renderer.bounds.center).magnitude > .15f ||
                            (r.bounds.size - renderer.bounds.size).magnitude > .35f)
                            throw new InvalidOperationException("LOD coordinate/bounds mismatch " + renderer.name + " level " + i + ": " + r.bounds + " versus " + renderer.bounds);
                        levels[i].Add(r);
                    }
                }
                if (levels[0].Count > 0)
                {
                    var group = root.AddComponent<LODGroup>();
                    group.fadeMode = LODFadeMode.None; // native DV shaders do not all support dither cross-fade
                    group.SetLODs(new[] { new LOD(.30f, levels[0].ToArray()), new LOD(.10f, levels[1].ToArray()), new LOD(.008f, levels[2].ToArray()) });
                    group.localReferencePoint = new Vector3(0, 1.8f, car.Tender ? -.29f : .85f);
                    group.size = car.Tender ? 10f : 12.4f;
                    group.animateCrossFading = false;
                    var always = originals.Where(r => !levels[0].Contains(r)).Sum(MeshTriangles);
                    Line("LOD " + car.Id + suffix + ": triangles " + string.Join(" / ", levels.Select(l => l.Sum(MeshTriangles) + always)) +
                        "; managed renderers " + string.Join(" / ", levels.Select(l => l.Count)) + "; outside LOD " + (originals.Length - levels[0].Count) +
                        "; original triangles " + allTriangles + "; collider count unchanged " + colliders);
                    if (root.GetComponentsInChildren<Collider>(true).Length != colliders) throw new InvalidOperationException("LOD changed colliders");
                }
                PrefabUtility.SaveAsPrefabAsset(root, path);
            }
            finally { PrefabUtility.UnloadPrefabContents(root); }
        }
    }

    static int MeshTriangles(Renderer r)
    {
        var filter = r.GetComponent<MeshFilter>();
        return filter && filter.sharedMesh ? filter.sharedMesh.triangles.Length / 3 : 0;
    }

    static void ValidateLods(GameObject root, Action<bool, string> check)
    {
        foreach (var group in root.GetComponentsInChildren<LODGroup>(true))
        {
            var levels = group.GetLODs();
            check(levels.Length == 3, root.name + " three LOD levels");
            check(levels.SelectMany(l => l.renderers).All(r => r != null), root.name + " LOD references present");
            check(levels[0].renderers.Sum(MeshTriangles) >= levels[1].renderers.Sum(MeshTriangles) &&
                  levels[1].renderers.Sum(MeshTriangles) >= levels[2].renderers.Sum(MeshTriangles), root.name + " LOD triangle counts decrease");
            var originals = new HashSet<Transform>(levels[0].renderers.Select(r => r.transform));
            foreach (var r in levels.Skip(1).SelectMany(l => l.renderers))
            {
                // A lower stage may retain an original renderer while dropping
                // small detail. Distinct reduced meshes must still follow their
                // original moving parent with an identity transform.
                check(originals.Contains(r.transform) || (originals.Contains(r.transform.parent) && r.transform.localPosition == Vector3.zero &&
                    r.transform.localRotation == Quaternion.identity && r.transform.localScale == Vector3.one),
                    r.name + " LOD retains original renderer or follows original motion at identity");
                check(r.gameObject.GetComponents<Component>().All(c => c is Transform || c is MeshFilter || c is MeshRenderer || (c is LODGroup && originals.Contains(r.transform))),
                    r.transform.parent.name + " LOD is visual only");
            }
            check(!levels.SelectMany(l => l.renderers).Any(r => r.name.StartsWith("lamp_") || r.name == "Lens" || r.name.StartsWith("window_front_") || r.name.StartsWith("cab_front_window_") || r.name.StartsWith("wiper_")),
                root.name + " native lighting and weather renderers retain independent ownership");
        }
    }
}
