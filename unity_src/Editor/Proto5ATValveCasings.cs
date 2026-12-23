// Static valve-chest correction only. The original Blender chassis contains two
// overlapping closed chests per side; the existing moving spindle serves the outer
// one. Run after UV2 mapping and before native appearance partitioning. Align only
// that static chest to the unchanged spindle. All other vertex positions and every
// original shading/UV channel remain intact, including unused removed-chest vertices.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    const float ValveAxisBaseY = .940f, ValveSourceNormal = .433f;
    // Actual fixed Walschaerts valve line from kin.py (a_cl=175.6 mm), confirmed
    // against the installed rod's 0.33310025..0.39710025 m normal bounds.
    const float ValveAxisNormal = .365100506f;
    const float ValveEntryX = 1.070f, ValveEntryT = 4.160f;
    const float ValveBoreR = .045f, ValveSpindleR = .032f, ValveBoreDepth = .060f;
    const int ValveBoreSides = 36;
    static readonly float ValveIncline = Mathf.Atan2(.133f, 3.150f);
    static readonly Vector3 ValveAxis = new Vector3(0, Mathf.Sin(ValveIncline), Mathf.Cos(ValveIncline));
    static readonly Vector3 ValveNormal = new Vector3(0, Mathf.Cos(ValveIncline), -Mathf.Sin(ValveIncline));

    class ValveFace
    {
        public int Sub, A, B, C;
        public int[] Indices => new[] { A, B, C };
    }
    class ValveVertex
    {
        public Vector3 P, Local, N;
        public Vector4 T;
        public Vector4[] Uv;
        public Color Colour;
    }

    static void FixValveChestCasings()
    {
        Section("Static valve chest casings");
        var copies = new Dictionary<Mesh, Mesh>(); int renderers = 0;
        var evidence = new StringBuilder();
        foreach (string path in Uv2Prefabs())
        {
            var root = PrefabUtility.LoadPrefabContents(path); bool dirty = false;
            try
            {
                foreach (var f in root.GetComponentsInChildren<MeshFilter>(true))
                {
                    var original = f.sharedMesh;
                    if (!original || !(original.name.StartsWith("chassis_L") || original.name.StartsWith("chassis_R"))) continue;
                    if (!copies.TryGetValue(original, out var copy))
                    {
                        copy = FixValveChestMesh(original, f.transform, evidence);
                        copies[original] = copy;
                        if (copy) AssetDatabase.CreateAsset(copy, AssetDatabase.GenerateUniqueAssetPath(Work + "/" + original.name + "_valve_casing.asset"));
                    }
                    if (copy) { f.sharedMesh = copy; dirty = true; renderers++; }
                }
                if (dirty) PrefabUtility.SaveAsPrefabAsset(root, path);
            }
            finally { PrefabUtility.UnloadPrefabContents(root); }
        }
        int count = copies.Values.Count(m => m);
        if (count != 6) throw new Exception("Valve casings: expected six static chassis meshes, found " + count);
        AssetDatabase.SaveAssets();
        evidence.AppendLine("PASS six static chassis meshes corrected; moving gear is not visited");
        evidence.AppendLine("PASS all moving gear and all other static vertex positions retained exactly; only retained static chest vertices align to the existing spindle");
        evidence.AppendLine("PASS every original normal, tangent and UV channel value retained exactly; only static chest triangle references and appended bore faces change");
        evidence.AppendLine("PASS 90 mm bore, centred on existing 64 mm valve spindle; polygon minimum radial clearance " + ((ValveBoreR * Mathf.Cos(Mathf.PI / ValveBoreSides) - ValveSpindleR) * 1000).ToString("F3") + " mm");
        File.WriteAllText(Path.Combine(outDir, "valve-casing-authoring-checks.txt"), evidence.ToString());
        Line($"Valve casings: {count} static meshes / {renderers} renderers; one chest per side, bored rear heads; moving gear untouched");
    }

    static float ValveT(Vector3 p) => Vector3.Dot(p - Vector3.up * ValveAxisBaseY, ValveAxis);
    static float ValveN(Vector3 p) => Vector3.Dot(p - Vector3.up * ValveAxisBaseY, ValveNormal);
    static Vector3 ValvePoint(float x, float t, float n) => Vector3.right * x + Vector3.up * ValveAxisBaseY + ValveAxis * t + ValveNormal * n;

    static List<List<ValveFace>> ValveComponents(Mesh mesh, Vector3[] world)
    {
        int[] parents = Enumerable.Range(0, world.Length).ToArray();
        int Find(int i) { while (parents[i] != i) { parents[i] = parents[parents[i]]; i = parents[i]; } return i; }
        void Join(int a, int b) { parents[Find(a)] = Find(b); }
        var welds = new Dictionary<(int, int, int), int>();
        for (int i = 0; i < world.Length; i++)
        {
            var p = world[i]; var key = (Mathf.RoundToInt(p.x * 100000), Mathf.RoundToInt(p.y * 100000), Mathf.RoundToInt(p.z * 100000));
            if (welds.TryGetValue(key, out int old)) Join(i, old); else welds[key] = i;
        }
        var faces = new List<ValveFace>();
        for (int s = 0; s < mesh.subMeshCount; s++)
        {
            int[] tris = mesh.GetTriangles(s);
            for (int i = 0; i < tris.Length; i += 3)
            {
                var f = new ValveFace { Sub = s, A = tris[i], B = tris[i + 1], C = tris[i + 2] };
                Join(f.A, f.B); Join(f.A, f.C); faces.Add(f);
            }
        }
        return faces.GroupBy(f => Find(f.A)).Select(g => g.ToList()).ToList();
    }

    static bool IsValveChest(List<ValveFace> faces, Vector3[] world)
    {
        var p = faces.SelectMany(f => f.Indices).Distinct().Select(i => world[i]).ToArray();
        float lo = p.Min(ValveT), hi = p.Max(ValveT), n0 = p.Min(ValveN), n1 = p.Max(ValveN);
        float x0 = p.Min(q => Mathf.Abs(q.x)), x1 = p.Max(q => Mathf.Abs(q.x));
        // The reduced donor shells wander up to 13 mm; recognize their complete
        // disconnected components, never remove faces by overlapping volume alone.
        return lo >= 4.140f && hi <= 5.240f && hi - lo > 1.0f && n0 >= .255f && n1 <= .610f && n1 - n0 > .250f && x0 > .720f && x1 < 1.240f;
    }

    static ValveVertex ValveLerp(ValveVertex a, ValveVertex b, float t)
    {
        return new ValveVertex { P = Vector3.LerpUnclamped(a.P, b.P, t), Local = Vector3.LerpUnclamped(a.Local, b.Local, t),
            N = Vector3.LerpUnclamped(a.N, b.N, t).normalized, T = Vector4.LerpUnclamped(a.T, b.T, t),
            Uv = a.Uv.Zip(b.Uv, (x, y) => Vector4.LerpUnclamped(x, y, t)).ToArray(), Colour = Color.LerpUnclamped(a.Colour, b.Colour, t) };
    }

    static List<ValveVertex> ValveClip(List<ValveVertex> polygon, Func<ValveVertex, float> distance, bool inside)
    {
        var result = new List<ValveVertex>(); if (polygon.Count == 0) return result;
        var a = polygon[polygon.Count - 1]; float da = distance(a); bool keepA = inside ? da <= 0 : da >= 0;
        foreach (var b in polygon)
        {
            float db = distance(b); bool keepB = inside ? db <= 0 : db >= 0;
            if (keepA != keepB) result.Add(ValveLerp(a, b, da / (da - db)));
            if (keepB) result.Add(b);
            a = b; da = db; keepA = keepB;
        }
        return result;
    }

    static Mesh FixValveChestMesh(Mesh mesh, Transform pose, StringBuilder evidence)
    {
        var originalLocal = mesh.vertices; var local = (Vector3[])originalLocal.Clone(); var world = local.Select(pose.TransformPoint).ToArray();
        var components = ValveComponents(mesh, world);
        var groups = components.Where(g => IsValveChest(g, world)).ToList();
        if (groups.Count == 0) return null;
        if (groups.Count != 2) throw new Exception("Valve casings: " + mesh.name + " has " + groups.Count + " chest components, expected two");
        groups = groups.OrderBy(g => g.SelectMany(f => f.Indices).Distinct().Average(i => Mathf.Abs(world[i].x))).ToList();
        var inner = groups[0]; var outer = groups[1];
        float innerX = inner.SelectMany(f => f.Indices).Distinct().Average(i => Mathf.Abs(world[i].x));
        float outerX = outer.SelectMany(f => f.Indices).Distinct().Average(i => Mathf.Abs(world[i].x));
        if (Mathf.Abs(innerX - .900f) > .030f || Mathf.Abs(outerX - 1.062f) > .030f) throw new Exception("Valve casings: unexpected source centres on " + mesh.name);
        int side = mesh.name.StartsWith("chassis_L") ? -1 : 1;
        var casingVertices = new HashSet<int>(outer.SelectMany(f => f.Indices));
        var alignment = Vector3.right * (side * (ValveEntryX - 1.062f)) + ValveNormal * (ValveAxisNormal - ValveSourceNormal);
        foreach (int i in casingVertices) { world[i] += alignment; local[i] = pose.InverseTransformPoint(world[i]); }
        var normals = mesh.normals; var tangents = mesh.tangents; var colours = mesh.colors;
        var uv = Enumerable.Range(0, 8).Select(ch => { var list = new List<Vector4>(); mesh.GetUVs(ch, list); return list; }).ToArray();
        ValveVertex Original(int i) => new ValveVertex { P = world[i], Local = local[i], N = normals.Length == local.Length ? normals[i] : Vector3.up,
            T = tangents.Length == local.Length ? tangents[i] : new Vector4(1, 0, 0, 1), Colour = colours.Length == local.Length ? colours[i] : Color.white,
            Uv = uv.Select(u => u.Count == local.Length ? u[i] : Vector4.zero).ToArray() };
        var add = new List<ValveVertex>(); var addTris = Enumerable.Range(0, mesh.subMeshCount).Select(_ => new List<int>()).ToArray();
        var boreEdges = new List<(ValveVertex a, ValveVertex b, int sub)>();
        void Emit(List<ValveVertex> p, int sub)
        {
            for (int i = 1; i + 1 < p.Count; i++)
            {
                if (Vector3.Cross(p[i].Local - p[0].Local, p[i + 1].Local - p[0].Local).sqrMagnitude < 1e-16f) continue;
                int start = local.Length + add.Count; add.Add(p[0]); add.Add(p[i]); add.Add(p[i + 1]); addTris[sub].AddRange(new[] { start, start + 1, start + 2 });
            }
        }
        var remove = new HashSet<ValveFace>(inner); int bored = 0;
        float apothem = ValveBoreR * Mathf.Cos(Mathf.PI / ValveBoreSides);
        var planes = Enumerable.Range(0, ValveBoreSides).Select(k => { float a = (k + .5f) * 2 * Mathf.PI / ValveBoreSides; return new Vector2(Mathf.Cos(a), Mathf.Sin(a)); }).ToArray();
        Func<ValveVertex, Vector2> radial = p => new Vector2(p.P.x - side * ValveEntryX, ValveN(p.P) - ValveAxisNormal);
        void EmitOutside(List<ValveVertex> p, int sub)
        {
            // Retain the exact lip intersection, including reduced-LOD head
            // nonplanarity. The bore wall starts on these edges, with no gap.
            for (int i = 0; i < p.Count; i++)
            {
                var a = p[i]; var b = p[(i + 1) % p.Count];
                if ((a.P - b.P).sqrMagnitude < 1e-14f) continue;
                if (!planes.Any(n => Mathf.Abs(Vector2.Dot(radial(a), n) - apothem) < .000002f && Mathf.Abs(Vector2.Dot(radial(b), n) - apothem) < .000002f)) continue;
                // A cut edge can extend beyond the bore polygon. Trim that line
                // to the actual perimeter before constructing the internal wall.
                float lo = 0, hi = 1;
                foreach (var n in planes)
                {
                    float da = Vector2.Dot(radial(a), n) - apothem, db = Vector2.Dot(radial(b), n) - apothem;
                    if (Mathf.Abs(da) < .000002f) da = 0; if (Mathf.Abs(db) < .000002f) db = 0;
                    if (da > .000002f && db > .000002f) { hi = -1; break; }
                    if ((da > 0) != (db > 0)) { float t = da / (da - db); if (da > 0) lo = Mathf.Max(lo, t); else hi = Mathf.Min(hi, t); }
                }
                if (hi - lo > .000001f) boreEdges.Add((ValveLerp(a, b, lo), ValveLerp(a, b, hi), sub));
            }
            Emit(p, sub);
        }
        foreach (var face in outer)
        {
            var triangle = face.Indices.Select(Original).ToList();
            if (triangle.Min(p => ValveT(p.P)) > ValveEntryT + ValveBoreDepth) continue;
            if (planes.Any(n => triangle.All(p => Vector2.Dot(radial(p), n) > apothem))) continue;
            remove.Add(face); bored++;
            var remaining = triangle;
            foreach (var n in planes)
            {
                Func<ValveVertex, float> distance = p => Vector2.Dot(radial(p), n) - apothem;
                EmitOutside(ValveClip(remaining, distance, false), face.Sub);
                remaining = ValveClip(remaining, distance, true);
                if (remaining.Count == 0) break;
            }
        }
        if (bored == 0) throw new Exception("Valve casings: no rear cap was bored on " + mesh.name);
        var donorIndices = outer.SelectMany(f => f.Indices).Distinct().ToArray();
        int donor = donorIndices.OrderBy(i => (world[i] - ValvePoint(side * ValveEntryX, ValveEntryT, ValveAxisNormal)).sqrMagnitude).First();
        ValveVertex Bore(ValveVertex edge, bool rear)
        {
            var v = Original(donor); var offset = Vector3.right * (edge.P.x - side * ValveEntryX) + ValveNormal * (ValveN(edge.P) - ValveAxisNormal);
            v.P = rear ? ValvePoint(side * ValveEntryX, ValveEntryT + ValveBoreDepth, ValveAxisNormal) + offset : edge.P;
            v.Local = pose.InverseTransformPoint(v.P); v.N = pose.InverseTransformDirection(-offset).normalized;
            var tangent = pose.InverseTransformDirection(ValveAxis).normalized; v.T = new Vector4(tangent.x, tangent.y, tangent.z, 1); return v;
        }
        if (boreEdges.Count < ValveBoreSides) throw new Exception("Valve casings: incomplete bore perimeter on " + mesh.name);
        foreach (var edge in boreEdges)
        {
            var p = new List<ValveVertex> { Bore(edge.a, false), Bore(edge.b, false), Bore(edge.b, true), Bore(edge.a, true) };
            if (Vector3.Dot(Vector3.Cross(p[1].Local - p[0].Local, p[2].Local - p[0].Local), p[0].N + p[1].N + p[2].N) < 0) p.Reverse();
            Emit(p, edge.sub);
        }
        var copy = Object.Instantiate(mesh); copy.name = mesh.name;
        copy.vertices = local.Concat(add.Select(p => p.Local)).ToArray();
        if (normals.Length == local.Length) copy.normals = normals.Concat(add.Select(p => p.N)).ToArray();
        if (tangents.Length == local.Length) copy.tangents = tangents.Concat(add.Select(p => p.T)).ToArray();
        if (colours.Length == local.Length) copy.colors = colours.Concat(add.Select(p => p.Colour)).ToArray();
        for (int ch = 0; ch < uv.Length; ch++) if (uv[ch].Count == local.Length)
        {
            var values = uv[ch].Concat(add.Select(p => p.Uv[ch])).ToList();
            var attribute = (VertexAttribute)((int)VertexAttribute.TexCoord0 + ch);
            int dimensions = mesh.GetVertexAttributeDimension(attribute);
            if (dimensions == 2) copy.SetUVs(ch, values.Select(u => new Vector2(u.x, u.y)).ToList());
            else if (dimensions == 3) copy.SetUVs(ch, values.Select(u => new Vector3(u.x, u.y, u.z)).ToList());
            else if (dimensions == 4) copy.SetUVs(ch, values);
            else throw new Exception("Valve casings: unsupported UV channel dimensions " + dimensions);
        }
        var removedKeys = new HashSet<(int, int, int, int)>(remove.Select(f => (f.Sub, f.A, f.B, f.C)));
        for (int s = 0; s < mesh.subMeshCount; s++)
        {
            var source = mesh.GetTriangles(s); var keep = new List<int>();
            for (int i = 0; i < source.Length; i += 3) if (!removedKeys.Contains((s, source[i], source[i + 1], source[i + 2]))) keep.AddRange(new[] { source[i], source[i + 1], source[i + 2] });
            keep.AddRange(addTris[s]); copy.SetTriangles(keep, s);
        }
        // All vertex changes are confined to the retained disconnected static
        // chest. Every other existing vertex is exact, including moving gear.
        var actualVertices = copy.vertices;
        if (Enumerable.Range(0, originalLocal.Length).Any(i => !casingVertices.Contains(i) && !actualVertices[i].Equals(originalLocal[i]))) throw new Exception("Valve casings: non-casing vertex moved");
        if (!copy.normals.Take(normals.Length).SequenceEqual(normals) || !copy.tangents.Take(tangents.Length).SequenceEqual(tangents)) throw new Exception("Valve casings: original shading channels changed");
        for (int ch = 0; ch < uv.Length; ch++) if (uv[ch].Count > 0) { var actual = new List<Vector4>(); copy.GetUVs(ch, actual); if (!actual.Take(uv[ch].Count).SequenceEqual(uv[ch])) throw new Exception("Valve casings: original UV" + ch + " changed"); }
        copy.RecalculateBounds();
        evidence.AppendLine($"PASS {mesh.name}: original centres {innerX:F4}/{outerX:F4} m; removed {inner.Count} inboard-chest faces; retained casing aligns 8 mm outboard / {(ValveSourceNormal - ValveAxisNormal) * 1000:F4} mm down the cylinder normal; bored {bored} rear faces; appended {add.Count} vertices; original shading/UV channels retained");
        return copy;
    }
}
