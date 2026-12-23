// Continuous ladder tops on the tender. The Blender body built each rear hoop from
// twelve open straight tubes (gaps on the outside of the bend) and each vestibule
// handle as a post butted against an open bar. Runs after UV layout 2, so the published
// layout and art are untouched: new vertices copy the UV of the nearest original
// handrail vertex, and every other vertex/triangle of the mesh is kept as it was.
using System;
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    // Engine-space metres (x lateral, y up, z forward), from blender/tender.py.
    const float LadderTubeR = .016f, HoopR = .160f, HoopTopY = 3.303f, HandleTopY = 3.986f, HandleBend = .080f;
    static readonly float[] HoopZ = { -14.020f, -13.570f }, HandleZ = { -5.970f, -5.510f };
    const float HandlePostX = -.375f;

    class LadderEdit
    {
        public Vector3[] V; public Vector3[] N; public Vector4[] T; public Vector2[] UV; public List<int>[] Tris;
        public List<Vector3> AddV = new List<Vector3>(), AddN = new List<Vector3>(); public List<Vector4> AddT = new List<Vector4>();
        public List<Vector2> AddUV = new List<Vector2>(); public List<int>[] AddTris;
        public HashSet<int> Moved = new HashSet<int>(); public int Removed, Tubes; public float WorstJoin, WorstTwist;
    }

    static void FixLadderTops()
    {
        Section("Tender ladder tops");
        var fixedMeshes = new Dictionary<Mesh, Mesh>(); int renderers = 0;
        foreach (var path in Uv2Prefabs())
        {
            var root = PrefabUtility.LoadPrefabContents(path); bool dirty = false;
            try
            {
                foreach (var f in root.GetComponentsInChildren<MeshFilter>(true))
                {
                    var r = f.GetComponent<MeshRenderer>(); var mesh = f.sharedMesh;
                    if (!r || !mesh || !r.sharedMaterials.Any(m => Uv2Atlas(m) == 1)) continue;
                    if (!fixedMeshes.TryGetValue(mesh, out var copy))
                    {
                        copy = FixLadderMesh(mesh, f.transform, Tender.Origin);
                        fixedMeshes[mesh] = copy;
                        if (copy) AssetDatabase.CreateAsset(copy, AssetDatabase.GenerateUniqueAssetPath(Work + "/" + mesh.name.Replace('/', '_') + "_ladder_tops.asset"));
                    }
                    if (copy) { f.sharedMesh = copy; dirty = true; renderers++; }
                }
                if (dirty) PrefabUtility.SaveAsPrefabAsset(root, path);
            }
            finally { PrefabUtility.UnloadPrefabContents(root); }
        }
        AssetDatabase.SaveAssets();
        int count = fixedMeshes.Values.Count(m => m);
        if (count == 0) throw new Exception("Ladder tops: no tender mesh contained the rear hoops");
        Line($"Ladder tops: {count} tender meshes rebuilt, {renderers} renderers; UV layout 2 and art unchanged");
    }

    static Mesh FixLadderMesh(Mesh mesh, Transform pose, Vector3 origin)
    {
        var e = new LadderEdit
        {
            V = mesh.vertices.Select(v => pose.TransformPoint(v) + origin).ToArray(),
            N = mesh.normals, T = mesh.tangents, UV = mesh.uv,
            Tris = Enumerable.Range(0, mesh.subMeshCount).Select(s => mesh.GetTriangles(s).ToList()).ToArray(),
        };
        e.AddTris = e.Tris.Select(_ => new List<int>()).ToArray();
        bool lod0 = !mesh.name.Contains("LOD");
        int arcSteps = lod0 ? 16 : mesh.name.Contains("LOD1") ? 8 : 5;

        foreach (int sx in new[] { -1, 1 })
            foreach (float z in HoopZ)
                RebuildHoop(e, new Vector3(sx * 1.200f, HoopTopY, z), sx, arcSteps);
        foreach (float z in HandleZ)
            RebuildHandle(e, z, Mathf.Max(3, arcSteps / 2));
        if (e.Tubes == 0) return null;
        if (lod0 && e.Tubes != 6) throw new Exception($"Ladder tops: {mesh.name} rebuilt {e.Tubes} of 6 tubes");
        if (e.WorstJoin > .0005f) throw new Exception($"Ladder tops: {mesh.name} join gap {e.WorstJoin * 1000:F2} mm");

        var copy = Object.Instantiate(mesh); copy.name = mesh.name;
        int baseCount = e.V.Length;
        var inv = pose.worldToLocalMatrix;
        // Base vertices keep their exact local values unless the handle bend moved them.
        var local = mesh.vertices;
        foreach (int i in e.Moved) local[i] = inv.MultiplyPoint3x4(e.V[i] - origin);
        var verts = local.Concat(e.AddV.Select(p => (Vector3)inv.MultiplyPoint3x4(p - origin))).ToArray();
        var norms = e.N.Concat(e.AddN.Select(n => inv.MultiplyVector(n).normalized)).ToArray();
        copy.vertices = verts;
        copy.normals = norms;
        if (e.T.Length == baseCount) copy.tangents = e.T.Concat(e.AddT.Select(t => { var d = inv.MultiplyVector(t).normalized; return new Vector4(d.x, d.y, d.z, t.w); })).ToArray();
        copy.uv = e.UV.Concat(e.AddUV).ToArray();
        for (int ch = 1; ch < 8; ch++)
        {
            var list = new List<Vector2>(); mesh.GetUVs(ch, list);
            if (list.Count == baseCount) { list.AddRange(e.AddUV); copy.SetUVs(ch, list); }
        }
        if (mesh.colors.Length == baseCount) copy.colors = mesh.colors.Concat(e.AddV.Select(_ => Color.white)).ToArray();
        // Local-space winding check: Unity front faces have Cross(b-a,c-a) along the normal.
        for (int s = 0; s < e.Tris.Length; s++)
        {
            var add = e.AddTris[s];
            for (int i = 0; i < add.Count; i += 3)
            {
                int a = add[i], b = add[i + 1], c = add[i + 2];
                var n = norms[a] + norms[b] + norms[c];
                if (Vector3.Dot(Vector3.Cross(verts[b] - verts[a], verts[c] - verts[a]), n) < 0) { add[i + 1] = c; add[i + 2] = b; }
            }
            copy.SetTriangles(e.Tris[s].Concat(add).ToList(), s);
        }
        copy.RecalculateBounds();
        Line($"  {mesh.name}: removed {e.Removed} segment triangles, {e.Tubes} continuous tubes, start join {e.WorstJoin * 1000:F3} mm, end snap {e.WorstTwist * 1000:F2} mm");
        return copy;
    }

    // Rear hoop: a half torus from the outer post (x = sx*1.36) over to the inner post (sx*1.04).
    static void RebuildHoop(LadderEdit e, Vector3 centre, int sx, int arcSteps)
    {
        float z = centre.z;
        Func<Vector3, bool> onHoop = p => p.y > HoopTopY - .022f && Mathf.Abs(p.z - z) < .02f
            && Mathf.Abs(new Vector2(p.x - centre.x, p.y - HoopTopY).magnitude - HoopR) < .021f;
        // Post side triangles always reach the post bottom, so whole-triangle containment
        // removes only the hoop segments.
        var removedVerts = RemoveTriangles(e, f => f.All(onHoop), out int sub);
        if (removedVerts.Count == 0) return;
        // Post tops: their triangles reach down the post, never the orphaned hoop vertices.
        Func<Vector3, bool> down = q => q.y < HoopTopY - .05f;
        var outer = RingAt(e, new Vector3(centre.x + sx * HoopR, HoopTopY, z), Vector3.up, down);
        var inner = RingAt(e, new Vector3(centre.x - sx * HoopR, HoopTopY, z), Vector3.up, down);
        var profile = Profile(e, outer, new Vector3(centre.x + sx * HoopR, HoopTopY, z), Vector3.right * sx, Vector3.forward);
        var rings = new List<(Vector3 p, Vector3 n, Vector3 t)[]>();
        for (int i = 0; i <= arcSteps; i++)
        {
            float a = Mathf.PI * i / arcSteps;
            var radial = new Vector3(sx * Mathf.Cos(a), Mathf.Sin(a), 0);
            var travel = new Vector3(-sx * Mathf.Sin(a), Mathf.Cos(a), 0);
            rings.Add(profile.Select(o => { var off = o.x * radial + o.y * Vector3.forward; return (centre + HoopR * radial + off, off.normalized, travel); }).ToArray());
        }
        Join(e, rings, outer, inner);
        EmitTube(e, rings, outer.Count >= 3 ? outer : removedVerts, sub);
    }

    // Vestibule handle: shorten the post top and the bar end by the bend radius and join
    // them with a quarter torus, instead of an open bar end butting against an open post.
    static void RebuildHandle(LadderEdit e, float z, int arcSteps)
    {
        // The bar end and post top share a few positions; tell them apart by where their triangles go.
        // The post top and bar end carry small flat caps that would stay at the old corner.
        RemoveTriangles(e, f => f.All(p => Mathf.Abs(p.y - HandleTopY) < .0006f && new Vector2(p.x - HandlePostX, p.z - z).magnitude < LadderTubeR + .001f)
            || f.All(p => Mathf.Abs(p.x - HandlePostX) < .0006f && new Vector2(p.y - HandleTopY, p.z - z).magnitude < LadderTubeR + .001f), out _);
        var post = RingAt(e, new Vector3(HandlePostX, HandleTopY, z), Vector3.up, q => q.y < HandleTopY - .3f);
        var bar = RingAt(e, new Vector3(HandlePostX, HandleTopY, z), Vector3.right, q => q.x < HandlePostX - .1f);
        if (post.Count < 3 || bar.Count < 3) return;
        int sub = SubmeshOf(e, post[0]);
        var uvSource = post.Concat(bar).ToList();
        foreach (int i in post) { e.V[i] -= Vector3.up * HandleBend; e.Moved.Add(i); }
        foreach (int i in bar) { e.V[i] -= Vector3.right * HandleBend; e.Moved.Add(i); }
        var centre = new Vector3(HandlePostX - HandleBend, HandleTopY - HandleBend, z);
        var profile = Profile(e, post, new Vector3(HandlePostX, HandleTopY - HandleBend, z), Vector3.right, Vector3.forward);
        var rings = new List<(Vector3 p, Vector3 n, Vector3 t)[]>();
        for (int i = 0; i <= arcSteps; i++)
        {
            float a = .5f * Mathf.PI * i / arcSteps;
            var radial = new Vector3(Mathf.Cos(a), Mathf.Sin(a), 0);
            var travel = new Vector3(-Mathf.Sin(a), Mathf.Cos(a), 0);
            rings.Add(profile.Select(o => { var off = o.x * radial + o.y * Vector3.forward; return (centre + HandleBend * radial + off, off.normalized, travel); }).ToArray());
        }
        Join(e, rings, post, bar);
        EmitTube(e, rings, post, sub);
    }

    // Open tube end: vertices on the plane through `at` normal to `axis`, one tube radius out.
    static List<int> RingAt(LadderEdit e, Vector3 at, Vector3 axis, Func<Vector3, bool> partner)
    {
        var ring = new List<int>();
        for (int i = 0; i < e.V.Length; i++)
        {
            var d = e.V[i] - at;
            if (Mathf.Abs(Vector3.Dot(d, axis)) < .0006f && Mathf.Abs(Vector3.ProjectOnPlane(d, axis).magnitude - LadderTubeR) < .0012f
                && e.Tris.Any(t => SharesTriangle(t, i, e.V, partner))) ring.Add(i);
        }
        // Positions repeat where the mesh is split at UV/normal seams. Keep every copy, so a
        // moved ring moves all of them; Profile works from one copy per position.
        return ring;
    }

    // Cross-section offsets (radial-in-plane, forward) taken from the existing post ring so
    // the first ring coincides with it; a regular octagon if the LOD has no clean ring.
    static Vector2[] Profile(LadderEdit e, List<int> ring, Vector3 axisPoint, Vector3 radial, Vector3 forward)
    {
        if (ring.Count < 3) return Enumerable.Range(0, 8).Select(k => new Vector2(Mathf.Cos(k * Mathf.PI / 4), Mathf.Sin(k * Mathf.PI / 4)) * LadderTubeR).ToArray();
        return ring.GroupBy(i => Vector3Int.RoundToInt(e.V[i] * 1e5f)).Select(g => g.First())
            .Select(i => { var d = e.V[i] - axisPoint; return new Vector2(Vector3.Dot(d, radial), Vector3.Dot(d, forward)); })
            .OrderBy(o => Mathf.Atan2(o.y, o.x)).ToArray();
    }

    static bool SharesTriangle(List<int> tris, int vertex, Vector3[] v, Func<Vector3, bool> partner)
    {
        for (int i = 0; i < tris.Count; i += 3)
            if (tris[i] == vertex || tris[i + 1] == vertex || tris[i + 2] == vertex)
                if (partner(v[tris[i]]) || partner(v[tris[i + 1]]) || partner(v[tris[i + 2]])) return true;
        return false;
    }

    // The first ring is generated from the start ring's own profile, so it must coincide
    // (a real gap would fail the build). The last ring is snapped onto the far tube's open
    // end; any phase difference there becomes a slight twist, never a gap.
    static void Join(LadderEdit e, List<(Vector3 p, Vector3 n, Vector3 t)[]> rings, List<int> start, List<int> end)
    {
        foreach (var (ring, target, first) in new[] { (rings[0], start, true), (rings[rings.Count - 1], end, false) })
        {
            if (target.Count < 3) continue;
            for (int k = 0; k < ring.Length; k++)
            {
                int best = target.OrderBy(i => (e.V[i] - ring[k].p).sqrMagnitude).First();
                float d = (e.V[best] - ring[k].p).magnitude;
                if (first) e.WorstJoin = Mathf.Max(e.WorstJoin, d); else e.WorstTwist = Mathf.Max(e.WorstTwist, d);
                ring[k].p = e.V[best];
            }
        }
    }

    static void EmitTube(LadderEdit e, List<(Vector3 p, Vector3 n, Vector3 t)[]> rings, List<int> uvSource, int sub)
    {
        int n = rings[0].Length, start = e.V.Length + e.AddV.Count;
        // Each profile position keeps the UV of the matching vertex on the start (post-top)
        // ring all the way round the bend: the tube takes the post's own plain handrail finish
        // instead of stitching across several atlas islands.
        var near = rings[0].Select(v => uvSource.OrderBy(i => (e.V[i] - v.p).sqrMagnitude).First()).ToArray();
        foreach (var ring in rings)
            for (int k = 0; k < n; k++)
            {
                var v = ring[k];
                e.AddV.Add(v.p); e.AddN.Add(v.n); e.AddT.Add(new Vector4(v.t.x, v.t.y, v.t.z, e.T.Length > near[k] ? e.T[near[k]].w : 1f));
                e.AddUV.Add(e.UV.Length > near[k] ? e.UV[near[k]] : Vector2.zero);
            }
        for (int r = 0; r < rings.Count - 1; r++)
            for (int k = 0; k < n; k++)
            {
                int a = start + r * n + k, b = start + r * n + (k + 1) % n, c = a + n, d = b + n;
                e.AddTris[sub].AddRange(new[] { a, b, c, b, d, c });
            }
        e.Tubes++;
    }

    static List<int> RemoveTriangles(LadderEdit e, Func<Vector3[], bool> remove, out int sub)
    {
        var verts = new HashSet<int>(); sub = 0; int bestCount = -1;
        for (int s = 0; s < e.Tris.Length; s++)
        {
            var keep = new List<int>(); int here = 0;
            for (int i = 0; i < e.Tris[s].Count; i += 3)
            {
                var ids = new[] { e.Tris[s][i], e.Tris[s][i + 1], e.Tris[s][i + 2] };
                if (remove(ids.Select(j => e.V[j]).ToArray())) { foreach (var j in ids) verts.Add(j); here++; e.Removed++; }
                else keep.AddRange(ids);
            }
            e.Tris[s] = keep;
            if (here > bestCount) { bestCount = here; sub = s; }
        }
        return verts.ToList();
    }

    static int SubmeshOf(LadderEdit e, int vertex)
    {
        for (int s = 0; s < e.Tris.Length; s++) if (e.Tris[s].Contains(vertex)) return s;
        return 0;
    }
}
