// Editor-only review of the continuous tender ladder tops and the closed door seals.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    public static void ReviewLadderTops()
    {
        string dir = Environment.GetEnvironmentVariable("PROTO_CHECK_OUT"); Directory.CreateDirectory(dir);
        var report = new StringBuilder(); int count = 0, failures = 0;
        Action<bool, string> check = (ok, label) => { count++; report.AppendLine((ok ? "PASS " : "FAIL ") + label); if (!ok) failures++; };
        try
        {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var sun = new GameObject("Sun").AddComponent<Light>(); sun.type = LightType.Directional; sun.intensity = 1.1f;
            sun.transform.rotation = Quaternion.Euler(40, 150, 0); sun.shadows = LightShadows.Soft;
            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat; RenderSettings.ambientLight = new Color(.45f, .47f, .5f);

            var tender = Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_CCL_CARS/PROTO 5AT tender/PROTO5AT_tender_template.prefab"));
            tender.transform.position = Tender.Origin;
            foreach (var lod in tender.GetComponentsInChildren<LODGroup>(true)) lod.ForceLOD(0);
            foreach (var f in tender.GetComponentsInChildren<MeshFilter>(true).Where(f => f.sharedMesh && f.sharedMesh.name.Contains("tender_body")))
            {
                string path = AssetDatabase.GetAssetPath(f.sharedMesh);
                check(path.EndsWith("_ladder_tops.asset"), f.name + " uses the rebuilt ladder-top mesh (" + Path.GetFileName(path) + ")");
                var original = AssetDatabase.LoadAssetAtPath<Mesh>(Work + "/UV2/" + f.sharedMesh.name.Replace("_ladder_tops", "").Replace('/', '_') + ".asset");
                if (!original) { report.AppendLine("  no UV2 original found for " + f.sharedMesh.name); continue; }
                // Triangles present before but not after, clustered at 5 cm in the engine frame.
                var after = new HashSet<(int, int, int)>();
                var fixedMesh = f.sharedMesh;
                for (int s = 0; s < fixedMesh.subMeshCount; s++) { var t = fixedMesh.GetTriangles(s); for (int i = 0; i < t.Length; i += 3) after.Add(Key(t[i], t[i + 1], t[i + 2])); }
                var v = original.vertices; var clusters = new Dictionary<Vector3Int, int>();
                for (int s = 0; s < original.subMeshCount; s++)
                {
                    var t = original.GetTriangles(s);
                    for (int i = 0; i < t.Length; i += 3)
                    {
                        if (after.Contains(Key(t[i], t[i + 1], t[i + 2]))) continue;
                        var c = f.transform.TransformPoint((v[t[i]] + v[t[i + 1]] + v[t[i + 2]]) / 3f);
                        var k = Vector3Int.RoundToInt(c * 20f); clusters[k] = clusters.TryGetValue(k, out var n) ? n + 1 : 1;
                    }
                }
                report.AppendLine("  " + fixedMesh.name + " removed-triangle clusters (engine m, 5 cm):");
                foreach (var kv in clusters.OrderBy(kv => kv.Key.z).ThenBy(kv => kv.Key.x).ThenBy(kv => kv.Key.y))
                    report.AppendLine($"    ({kv.Key.x / 20f:F2}, {kv.Key.y / 20f:F2}, {kv.Key.z / 20f:F2}) x{kv.Value}");
                check(clusters.Keys.All(k => k.y / 20f > 3.25f), fixedMesh.name + " removed only ladder-top triangles above the deck");
                if (!fixedMesh.name.Contains("LOD"))
                    foreach (var (label, m) in new[] { ("original", original), ("fixed", fixedMesh) })
                    {
                        var fv = m.vertices; var corner = new Vector3(-.375f, 3.986f, -5.97f);
                        var used = new HashSet<int>(); for (int s2 = 0; s2 < m.subMeshCount; s2++) foreach (var i in m.GetTriangles(s2)) used.Add(i);
                        if (label == "fixed")
                            check(!Enumerable.Range(0, fv.Length).Any(i => used.Contains(i) && f.transform.TransformPoint(fv[i]) is var w2 && w2.x > -.40f && w2.y > 3.980f && Mathf.Abs(w2.z - corner.z) < .03f),
                                "no geometry left at the old square handle corner");
                        report.AppendLine("  " + label + " vertices near handle corner (used in triangles):");
                        for (int i = 0; i < fv.Length; i++)
                        {
                            var w = f.transform.TransformPoint(fv[i]);
                            if (used.Contains(i) && (w - corner).magnitude < .1f && w.y > 3.85f) report.AppendLine($"    {i} ({w.x:F4}, {w.y:F4}, {w.z:F4})");
                        }
                    }
            }
            Capture(Path.Combine(dir, "hoop_right_close.png"), new Vector3(.55f, 3.75f, -14.65f), new Vector3(1.22f, 3.40f, -13.80f), 0);
            Capture(Path.Combine(dir, "hoop_right_side.png"), new Vector3(2.10f, 3.55f, -13.80f), new Vector3(1.20f, 3.40f, -13.80f), 0);
            Capture(Path.Combine(dir, "hoop_left_close.png"), new Vector3(-.55f, 3.75f, -14.65f), new Vector3(-1.22f, 3.40f, -13.80f), 0);
            Capture(Path.Combine(dir, "handle_elbows.png"), new Vector3(.25f, 4.35f, -6.45f), new Vector3(-.42f, 3.95f, -5.74f), 0);
            Capture(Path.Combine(dir, "handle_elbow_close.png"), new Vector3(-.15f, 4.12f, -6.25f), new Vector3(-.40f, 3.96f, -5.97f), 0);
            Capture(Path.Combine(dir, "handle_elbow_macro.png"), new Vector3(-.20f, 4.08f, -6.22f), new Vector3(-.41f, 3.95f, -5.97f), 0);
            Capture(Path.Combine(dir, "rear_hoops_overview.png"), new Vector3(2.6f, 4.6f, -16.2f), new Vector3(0, 3.3f, -13.8f), 0);
            Object.DestroyImmediate(tender);

            var loco = Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_CCL_CARS/PROTO 5AT/PROTO5AT_template.prefab"));
            foreach (var lod in loco.GetComponentsInChildren<LODGroup>(true)) lod.ForceLOD(0);
            var seal = loco.transform.Find("5AT model polish/Rear door rebate");
            check(seal, "rear door rebate present");
            if (seal)
            {
                var m = seal.GetComponent<MeshFilter>().sharedMesh;
                check(m.normals.All(n => Mathf.Abs(n.magnitude - 1) < .001f), "rear seal normals are unit length (no cancelled normals)");
                check(m.normals.Length == m.vertexCount && m.vertexCount == 4 * 2 * 4 * 13, "rear seal has four faces with separate vertices (" + m.vertexCount + ")");
            }
            Capture(Path.Combine(dir, "rear_door_seal_outside.png"), new Vector3(0, 2.95f, -5.95f), new Vector3(0, 3.05f, -5.0f), 0);
            Capture(Path.Combine(dir, "rear_door_seal_corner.png"), new Vector3(.10f, 3.15f, -5.45f), new Vector3(.27f, 3.25f, -5.0f), 0);
            Capture(Path.Combine(dir, "rear_door_seal_inside.png"), new Vector3(0, 2.75f, -4.2f), new Vector3(0, 3.0f, -5.0f), 0);
            Object.DestroyImmediate(loco);
        }
        catch (Exception e) { failures++; report.AppendLine("EXCEPTION " + e); }
        report.AppendLine("Checks: " + count + "; failures: " + failures);
        File.WriteAllText(Path.Combine(dir, "checks.txt"), report.ToString()); EditorApplication.Exit(failures == 0 ? 0 : 1);
    }

    static (int, int, int) Key(int a, int b, int c)
    {
        // Rotation-invariant triangle key (winding kept).
        if (a <= b && a <= c) return (a, b, c);
        if (b <= a && b <= c) return (b, c, a);
        return (c, a, b);
    }
}
