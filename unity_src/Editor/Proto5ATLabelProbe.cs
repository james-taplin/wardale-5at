// Read-only probe: cab control positions, printed label quads and the surfaces behind them.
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
    public static void ProbeCabLabels()
    {
        string dir = Environment.GetEnvironmentVariable("PROTO_CHECK_OUT"); Directory.CreateDirectory(dir);
        var r = new StringBuilder(); int code = 0;
        try
        {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var sun = new GameObject("Sun").AddComponent<Light>(); sun.type = LightType.Directional; sun.transform.rotation = Quaternion.Euler(35, 160, 0);
            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat; RenderSettings.ambientLight = new Color(.55f, .57f, .6f);
            var ext = Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_CCL_CARS/PROTO 5AT/PROTO5AT_template.prefab"));
            var lod = ext.transform.Find("[interior LOD]"); if (lod) lod.gameObject.SetActive(false);
            var inte = Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_CCL_CARS/PROTO 5AT/PROTO5AT_interior.prefab"));
            foreach (var g in ext.GetComponentsInChildren<LODGroup>(true)) g.ForceLOD(0);
            var labels = inte.transform.Find("Burner control labels"); if (labels) labels.gameObject.SetActive(false);
            foreach (var c in ext.GetComponentsInChildren<Collider>(true).Concat(inte.GetComponentsInChildren<Collider>(true))) c.enabled = false;
            var surfaces = new List<MeshCollider>();
            foreach (var root in new[] { ext, inte })
                foreach (var f in root.GetComponentsInChildren<MeshFilter>(false))
                {
                    if (!f.sharedMesh || f.name.Contains("instrument_art") || f.name.Contains("LOD") || f.GetComponentInParent<TextMesh>()) continue;
                    if (f.transform.parent && f.transform.parent.name.Contains("LOD")) continue;
                    var mc = f.gameObject.AddComponent<MeshCollider>(); mc.sharedMesh = f.sharedMesh; surfaces.Add(mc);
                }
            Physics.SyncTransforms();
            Func<Vector3, Vector3, string> cast = (p, d) =>
            {
                var hits = Physics.RaycastAll(p, d, .6f).OrderBy(h => h.distance).ToArray();
                if (hits.Length == 0) return "none";
                var h0 = hits[0];
                return $"{h0.distance:F3} on {h0.collider.name} n=({h0.normal.x:F2},{h0.normal.y:F2},{h0.normal.z:F2})";
            };
            r.AppendLine("== Controls (interior), world centre of renderer bounds; casts +x -x +y -y +z -z");
            var controls = inte.transform.Find("Controls");
            foreach (Transform c in controls)
            {
                var rs = c.GetComponentsInChildren<Renderer>(true);
                var b = rs.Length > 0 ? rs.Select(x => x.bounds).Aggregate((a, x) => { a.Encapsulate(x); return a; }) : new Bounds(c.position, Vector3.zero);
                r.AppendLine($"{c.name}: pivot {V(c.position)} centre {V(b.center)} size {V(b.size)}");
                foreach (var d in new[] { Vector3.right, Vector3.left, Vector3.up, Vector3.down, Vector3.forward, Vector3.back })
                    r.AppendLine($"    {V(d)} -> {cast(b.center, d)}");
            }
            r.AppendLine("== Other interior roots");
            foreach (Transform c in inte.transform) r.AppendLine("  " + c.name + " " + V(c.position));
            r.AppendLine("== Printed label/dial quads in instrument art (centre, size, normal, surface behind)");
            foreach (var f in ext.GetComponentsInChildren<MeshFilter>(true).Where(x => x.name.Contains("instrument_art") || x.name.Contains("door_art")))
            {
                var m = f.sharedMesh; var v = m.vertices.Select(f.transform.TransformPoint).ToArray(); var t = m.triangles;
                // Union-find on shared vertex positions.
                var parent = Enumerable.Range(0, v.Length).ToArray();
                Func<int, int> find = null; find = i => parent[i] == i ? i : (parent[i] = find(parent[i]));
                for (int i = 0; i < t.Length; i += 3) { parent[find(t[i + 1])] = find(t[i]); parent[find(t[i + 2])] = find(t[i]); }
                foreach (var g in t.Distinct().GroupBy(find))
                {
                    var pts = g.Select(i => v[i]).ToArray();
                    var b = new Bounds(pts[0], Vector3.zero); foreach (var p in pts) b.Encapsulate(p);
                    int tri = Array.FindIndex(Enumerable.Range(0, t.Length / 3).ToArray(), k => find(t[k * 3]) == g.Key);
                    var n = Vector3.Cross(v[t[tri * 3 + 1]] - v[t[tri * 3]], v[t[tri * 3 + 2]] - v[t[tri * 3]]).normalized;
                    r.AppendLine($"  {f.name} verts {pts.Length} centre {V(b.center)} size {V(b.size)} n {V(n)} behind {cast(b.center + n * .002f, -n)} front {cast(b.center + n * .002f, n)}");
                }
            }
            Capture(Path.Combine(dir, "left_wall.png"), new Vector3(-.2f, 2.6f, -3.6f), new Vector3(-1.25f, 2.4f, -3.9f), 0);
            Capture(Path.Combine(dir, "fuse_cabinet.png"), new Vector3(-.4f, 2.7f, -4.3f), new Vector3(-.95f, 2.85f, -4.93f), 0);
            Capture(Path.Combine(dir, "backhead_top.png"), new Vector3(0, 3.2f, -3.6f), new Vector3(0, 3.5f, -2.76f), 0);
            Capture(Path.Combine(dir, "driver_side.png"), new Vector3(.2f, 2.8f, -3.9f), new Vector3(-.7f, 2.3f, -3.0f), 0);
            Capture(Path.Combine(dir, "fireman_side.png"), new Vector3(-.2f, 2.8f, -3.9f), new Vector3(.7f, 2.3f, -3.0f), 0);
            Capture(Path.Combine(dir, "right_wall.png"), new Vector3(.2f, 2.6f, -3.6f), new Vector3(1.25f, 2.4f, -3.9f), 0);
        }
        catch (Exception e) { code = 1; r.AppendLine("EXCEPTION " + e); }
        File.WriteAllText(Path.Combine(dir, "probe.txt"), r.ToString()); EditorApplication.Exit(code);
    }
}
