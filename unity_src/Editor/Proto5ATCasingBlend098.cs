using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    // Preview-only operation. The build entry does not call this method.
    // Coordinates are in the instantiated locomotive root's metre space.
    // Run after UV2: its lookup keys include the original vertex positions.
    public static string ApplyCasingBlend098Preview(GameObject locoRoot, bool blendHeater = true)
    {
        if (!locoRoot) throw new ArgumentNullException("locoRoot");
        var report = new StringBuilder("0.9.8 casing blend: preview instance only\n");
        report.AppendLine("Stack/heater retain their topology. Only the original dome island triangles are replaced by a smooth cap. Every original vertex UV0..7 remains exact; new cap UVs are interpolated within original dome UV charts. Material slots and transforms retained. No running gear, whistle, valves or handrails selected.");
        var copies = new Dictionary<Mesh, Mesh>();
        int count = 0;
        foreach (var mf in locoRoot.GetComponentsInChildren<MeshFilter>(true))
        {
            if (!mf.sharedMesh) continue;
            var source = mf.sharedMesh;
            // Native-state generation partitions the base renderer into
            // native_state_slot_* mesh children. Reduced meshes remain Visual
            // LOD1/2 beneath the same exact part parent. Earlier authoring
            // prefabs also had a direct base-part renderer.
            string parentPart = mf.transform.parent ? mf.transform.parent.name : "";
            bool stack = mf.name == "chimney" || mf.name.StartsWith("chimney_LOD", StringComparison.Ordinal) ||
                source.name.StartsWith("chimney", StringComparison.Ordinal) ||
                ((mf.name.StartsWith("Visual LOD", StringComparison.Ordinal) || mf.name.StartsWith("native_state_slot_", StringComparison.Ordinal)) && parentPart == "chimney");
            bool fittings = mf.name == "boiler_fittings" || mf.name.StartsWith("boiler_fittings_LOD", StringComparison.Ordinal) ||
                source.name.StartsWith("boiler_fittings", StringComparison.Ordinal) ||
                ((mf.name.StartsWith("Visual LOD", StringComparison.Ordinal) || mf.name.StartsWith("native_state_slot_", StringComparison.Ordinal)) && parentPart == "boiler_fittings");
            if (!stack && !fittings) continue;
            report.AppendLine("Selected " + parentPart + "/" + mf.name + " -> " + source.name);
            if (source.name.EndsWith("_casingblend098", StringComparison.Ordinal)) { report.AppendLine(mf.name + ": already blended; skipped"); continue; }
            Mesh mesh;
            if (!copies.TryGetValue(source, out mesh))
            {
                mesh = Object.Instantiate(source); mesh.name = source.name + "_casingblend098";
                var before = source.vertices; var after = before.ToArray(); var normalMask = new bool[before.Length];
                var matrix = locoRoot.transform.worldToLocalMatrix * mf.transform.localToWorldMatrix;
                var inverse = matrix.inverse;
                int stackChanged = 0, domeChanged = 0, heaterChanged = 0;
                float maxMovement = 0;
                for (int i = 0; i < before.Length; i++)
                {
                    Vector3 p = matrix.MultiplyPoint3x4(before[i]), q = p;
                    int region = stack ? BlendStack098(p, out q) : BlendFittings098(p, blendHeater, out q);
                    if (region == 0) continue;
                    normalMask[i] = true;
                    if ((q - p).sqrMagnitude < 1e-14f) continue;
                    after[i] = inverse.MultiplyPoint3x4(q);
                    maxMovement = Mathf.Max(maxMovement, (q - p).magnitude);
                    if (region == 1) stackChanged++; else if (region == 2) domeChanged++; else heaterChanged++;
                }
                mesh.vertices = after;
                RebuildCasingNormals098(source, mesh, before, after, normalMask, stack, matrix);
                bool domeRebuilt = false;
                if (fittings)
                {
                    int lod = (mf.name.Contains("LOD2") || source.name.Contains("LOD2")) ? 2 :
                        ((mf.name.Contains("LOD1") || source.name.Contains("LOD1")) ? 1 : 0);
                    domeRebuilt = ReplaceDomeCap098(source, mesh, matrix, lod, report);
                }
                mesh.RecalculateBounds();
                if (mesh.uv.Length == mesh.vertexCount) mesh.RecalculateTangents();
                RepairCapTangents098(mesh);
                if ((!domeRebuilt && source.vertexCount != mesh.vertexCount) || source.subMeshCount != mesh.subMeshCount)
                    throw new InvalidOperationException("Casing preview unexpectedly changed mesh topology: " + source.name);
                for (int sub = 0; sub < source.subMeshCount; sub++)
                    if (!domeRebuilt && !source.GetTriangles(sub).SequenceEqual(mesh.GetTriangles(sub)))
                        throw new InvalidOperationException("Casing preview changed triangle indices: " + source.name);
                for (int channel = 0; channel < 8; channel++)
                {
                    var a = new List<Vector4>(); var b = new List<Vector4>();
                    source.GetUVs(channel, a); mesh.GetUVs(channel, b);
                    if (!a.SequenceEqual(b.Take(a.Count)) || (a.Count == 0 ? b.Count != 0 : b.Count != mesh.vertexCount))
                        throw new InvalidOperationException("Casing preview changed retained UV channel " + channel + ": " + source.name);
                }
                copies.Add(source, mesh);
                report.AppendLine(source.name + ": vertices=" + source.vertexCount + " -> " + mesh.vertexCount + "; changed stack/old-dome/heater=" + stackChanged + "/" + domeChanged + "/" + heaterChanged + "; max old-vertex displacement=" + maxMovement.ToString("F6", CultureInfo.InvariantCulture) + " m; retained UV0..7 exact; " + (domeRebuilt ? "topology changed only in dome cap" : "all indices exact"));
                report.AppendLine("  local bounds " + source.bounds + " -> " + mesh.bounds);
            }
            mf.sharedMesh = mesh; count++;
        }
        report.AppendLine("Unique meshes=" + copies.Count + "; renderer references=" + count);
        if (copies.Count == 0) throw new InvalidOperationException("No stack or boiler-fittings meshes found on the supplied locomotive instance");
        return report.ToString();
    }

    static int BlendStack098(Vector3 p, out Vector3 q)
    {
        q = p;
        if (p.y < 3.2168f || p.y > 3.4272f || p.z < 4.40f || p.z > 5.84f) return 0;
        float[] ys = { 3.217f, 3.300f, 3.340f, 3.370f, 3.400f, 3.427f };
        float[] widths = { .300f, .335f, .333f, .315f, .296f, .290f };
        float[] halves = { .560f, .600f, .603f, .587f, .567f, .560f };
        float oldWidth = CasingInterp098(ys, widths, p.y), oldHalf = CasingInterp098(ys, halves, p.y);
        float longitudinal = p.z - 5.118f;
        // Protect each 175..180 mm lower bore and its bottom floor explicitly,
        // independently of the outer stadium-contour test below.
        float boreA = p.x * p.x + (longitudinal - .270f) * (longitudinal - .270f);
        float boreB = p.x * p.x + (longitudinal + .270f) * (longitudinal + .270f);
        if (Mathf.Min(boreA, boreB) <= .200f * .200f) return 0;
        float radialEnd = Mathf.Max(0, Mathf.Abs(longitudinal) - (oldHalf - oldWidth));
        float radial = Mathf.Sqrt(p.x * p.x + radialEnd * radialEnd) / oldWidth;
        // The two bore walls and their 3.345 m floor are inside this contour.
        // This guard remains usable on the existing reduced LOD meshes.
        if (radial < .82f || radial > 1.18f) return 0;
        float t = Mathf.Clamp01((p.y - 3.217f) / .210f), angle = t * Mathf.PI * .5f;
        float flare = 1 - Mathf.Sin(angle);
        float width = .290f + .070f * flare, half = .560f + .070f * flare;
        float scale = width / oldWidth;
        float side = Mathf.Sign(longitudinal);
        q.x = p.x * scale;
        q.z = 5.118f + side * (half - width) + (longitudinal - side * (oldHalf - oldWidth)) * scale;
        float boiler = 2.617f + Mathf.Sqrt(Mathf.Max(.0001f, .720f * .720f - q.x * q.x));
        // At the foot, tangent follows the boiler. At 3.427 m it is vertical.
        // A 5 mm buried seating edge avoids a daylight seam; the outlet and
        // all existing geometry from the neck upward remain exactly fixed.
        q.y = Mathf.Lerp(boiler - .005f, 3.427f, 1 - Mathf.Cos(angle));
        if (t >= .99999f) q = p;
        return 1;
    }

    static int BlendFittings098(Vector3 p, bool heater, out Vector3 q)
    {
        q = p;
        // Dome vertices stay intact (and unreferenced after replacement), so
        // every original UV coordinate remains auditable. The cap below uses
        // sufficient new rings instead of stretching its sparse old end caps.
        if (!heater || p.z < 1.7598f || p.z > 4.2702f || Mathf.Abs(p.x) > .5002f || p.y < 3.2598f || p.y > 3.6672f) return 0;
        float along = Mathf.Clamp01((p.z - 1.760f) / 2.510f), envelope = 1;
        if (along < .12f) envelope = Mathf.Sqrt(Mathf.Max(0, 1 - Mathf.Pow((.12f - along) / .12f, 2)));
        else if (along > .85f) envelope = Mathf.Sqrt(Mathf.Max(0, 1 - Mathf.Pow((along - .85f) / .15f, 2)));
        envelope = Mathf.Max(envelope, .01f);
        float hw = Mathf.Max(.015f, .500f * envelope);
        if (Mathf.Abs(p.x) < hw * .58f) return 3;
        float surface = BoilerCrown098(p.x, p.z), clearance = p.y - surface;
        if (clearance >= .100f) return 3;
        float fade = 1 - CasingSmooth098(Mathf.Max(0, clearance) / .100f);
        q.x += Mathf.Sign(p.x) * .025f * envelope * fade;
        float newSurface = BoilerCrown098(q.x, q.z);
        q.y = newSurface + (clearance <= 0 ? clearance : clearance * CasingSmooth098(clearance / .100f));
        return 3;
    }

    class DomeTriangle098
    {
        public int a, b, c, sub, chart;
        public Vector3 pa, pb, pc;
    }

    static bool OriginalDomeVertex098(Vector3 p)
    {
        return p.z >= .055f && p.z <= .841f && Mathf.Abs(p.x) <= .267f && p.y >= 3.480f && p.y <= 3.890f;
    }

    static bool ReplaceDomeCap098(Mesh source, Mesh mesh, Matrix4x4 matrix, int lod, StringBuilder report)
    {
        var old = source.vertices;
        var originalRoot = old.Select(matrix.MultiplyPoint3x4).ToArray();
        var selected = originalRoot.Select(OriginalDomeVertex098).ToArray();
        var dome = new List<DomeTriangle098>();
        var retained = new List<int>[source.subMeshCount];
        var parent = Enumerable.Range(0, old.Length).ToArray();
        Func<int, int> find = null;
        find = n => { while (parent[n] != n) { parent[n] = parent[parent[n]]; n = parent[n]; } return n; };
        Action<int, int> union = (a, b) => { parent[find(a)] = find(b); };
        for (int sub = 0; sub < source.subMeshCount; sub++)
        {
            retained[sub] = new List<int>(); var indices = source.GetTriangles(sub);
            for (int i = 0; i < indices.Length; i += 3)
            {
                int a = indices[i], b = indices[i + 1], c = indices[i + 2];
                if (selected[a] && selected[b] && selected[c])
                {
                    dome.Add(new DomeTriangle098 { a = a, b = b, c = c, sub = sub, pa = originalRoot[a], pb = originalRoot[b], pc = originalRoot[c] });
                    union(a, b); union(b, c);
                }
                else
                {
                    if (selected[a] || selected[b] || selected[c]) throw new InvalidOperationException("Dome selection crossed into an unrelated island: " + source.name);
                    retained[sub].Add(a); retained[sub].Add(b); retained[sub].Add(c);
                }
            }
        }
        if (dome.Count == 0) return false;
        foreach (var triangle in dome) triangle.chart = find(triangle.a);
        var charts = dome.GroupBy(t => t.chart).ToDictionary(g => g.Key, g => g.ToArray());
        var vertices = mesh.vertices.ToList(); var normals = mesh.normals.ToList();
        var colours = mesh.colors.ToList(); bool hasColours = colours.Count == old.Length;
        var uv = new List<Vector4>[8];
        for (int channel = 0; channel < uv.Length; channel++) { uv[channel] = new List<Vector4>(); source.GetUVs(channel, uv[channel]); }
        var output = retained.Select(x => x.ToList()).ToArray();
        var inverse = matrix.inverse;
        int segments = lod == 0 ? 64 : (lod == 1 ? 40 : 24), rings = lod == 0 ? 20 : (lod == 1 ? 14 : 10);
        var capPoints = new List<Vector3>(); var capNormals = new List<Vector3>();
        Vector3 normal;
        capPoints.Add(DomePoint098(0, 0, out normal)); capNormals.Add(normal);
        for (int ring = 1; ring <= rings; ring++) for (int segment = 0; segment < segments; segment++)
        {
            capPoints.Add(DomePoint098(1.15f * ring / rings, 2 * Mathf.PI * segment / segments, out normal)); capNormals.Add(normal);
        }
        var vertexCache = new Dictionary<long, int>(); int addedTriangles = 0;
        Func<Vector3, DomeTriangle098[], Tuple<DomeTriangle098, Vector3>> nearest = (point, options) =>
        {
            DomeTriangle098 best = null; Vector3 bestBary = Vector3.zero; float distance = float.PositiveInfinity;
            foreach (var triangle in options)
            {
                var bary = ClosestDomeBary098(point, triangle.pa, triangle.pb, triangle.pc);
                var nearestPoint = triangle.pa * bary.x + triangle.pb * bary.y + triangle.pc * bary.z;
                float d = (nearestPoint - point).sqrMagnitude;
                if (d < distance) { distance = d; best = triangle; bestBary = bary; }
            }
            return Tuple.Create(best, bestBary);
        };
        var allDome = dome.ToArray();
        Func<int, int, int> makeVertex = (geometry, chart) =>
        {
            long key = ((long)geometry << 32) | (uint)chart; int index;
            if (vertexCache.TryGetValue(key, out index)) return index;
            var sample = nearest(capPoints[geometry], charts[chart]); var triangle = sample.Item1; var bary = sample.Item2;
            index = vertices.Count; vertices.Add(inverse.MultiplyPoint3x4(capPoints[geometry]));
            normals.Add(matrix.transpose.MultiplyVector(capNormals[geometry]).normalized);
            for (int channel = 0; channel < uv.Length; channel++) if (uv[channel].Count != 0)
                uv[channel].Add(uv[channel][triangle.a] * bary.x + uv[channel][triangle.b] * bary.y + uv[channel][triangle.c] * bary.z);
            if (hasColours) colours.Add(colours[triangle.a] * bary.x + colours[triangle.b] * bary.y + colours[triangle.c] * bary.z);
            vertexCache.Add(key, index); return index;
        };
        Action<int, int, int> addTriangle = (a, b, c) =>
        {
            Vector3 centre = (capPoints[a] + capPoints[b] + capPoints[c]) / 3;
            var sample = nearest(centre, allDome); int chart = sample.Item1.chart;
            // One source UV chart per output triangle avoids interpolation
            // through unrelated atlas islands at newly sampled seams.
            int ia = makeVertex(a, chart), ib = makeVertex(b, chart), ic = makeVertex(c, chart);
            var face = Vector3.Cross(vertices[ib] - vertices[ia], vertices[ic] - vertices[ia]);
            var outward = (normals[ia] + normals[ib] + normals[ic]).normalized;
            if (Vector3.Dot(face, outward) < 0) { int swap = ib; ib = ic; ic = swap; }
            if (face.sqrMagnitude < 1e-20f) throw new InvalidOperationException("Degenerate generated dome triangle");
            output[sample.Item1.sub].Add(ia); output[sample.Item1.sub].Add(ib); output[sample.Item1.sub].Add(ic); addedTriangles++;
        };
        for (int segment = 0; segment < segments; segment++) addTriangle(0, 1 + segment, 1 + (segment + 1) % segments);
        for (int ring = 1; ring < rings; ring++) for (int segment = 0; segment < segments; segment++)
        {
            int a = 1 + (ring - 1) * segments + segment, b = 1 + (ring - 1) * segments + (segment + 1) % segments;
            int c = 1 + ring * segments + segment, d = 1 + ring * segments + (segment + 1) % segments;
            addTriangle(a, c, d); addTriangle(a, d, b);
        }
        if (vertices.Count > 65535) mesh.indexFormat = UnityEngine.Rendering.IndexFormat.UInt32;
        mesh.SetVertices(vertices); mesh.SetNormals(normals);
        for (int channel = 0; channel < uv.Length; channel++) if (uv[channel].Count != 0) mesh.SetUVs(channel, uv[channel]);
        if (hasColours) mesh.SetColors(colours);
        for (int sub = 0; sub < source.subMeshCount; sub++)
        {
            mesh.SetTriangles(output[sub], sub);
            if (!retained[sub].SequenceEqual(mesh.GetTriangles(sub).Take(retained[sub].Count))) throw new InvalidOperationException("Dome replacement changed retained triangle order");
        }
        for (int i = 0; i < old.Length; i++) if (selected[i] && mesh.vertices[i] != old[i])
            throw new InvalidOperationException("Original dome vertex unexpectedly changed before replacement");
        report.AppendLine("  Dome LOD" + lod + ": removed only " + dome.Count + " source island triangles; appended " + (vertices.Count - old.Length) + " vertices / " + addedTriangles + " triangles, " + segments + " around x " + rings + " rings; source UV charts=" + charts.Count);
        report.AppendLine("  Dome cap: centre Z=.448 m, height=.270 m, upper radii=.260/.386 m; tangent foot radius=1.15, buried 5 mm. Analytic normals; no underside cap. Other source triangles retained in exact order.");
        return true;
    }

    static Vector3 DomePoint098(float r, float angle, out Vector3 normal)
    {
        float x = .260f * r * Mathf.Cos(angle), z = .448f + .386f * r * Mathf.Sin(angle);
        const float start = .8f, foot = 1.15f, height = .270f, span = foot - start;
        float h, dh, w, dw;
        if (r <= start)
        {
            float root = Mathf.Sqrt(Mathf.Max(.0001f, 1 - r * r)); h = height * root; dh = -height * r / root; w = 0; dw = 0;
        }
        else
        {
            float t = Mathf.Clamp01((r - start) / span), t2 = t * t, t3 = t2 * t, t4 = t3 * t, t5 = t4 * t;
            float s = Mathf.Sqrt(1 - start * start), a0 = height * s, a1 = -height * start / s * span;
            float a2 = -.5f * height / (s * s * s) * span * span;
            float a3 = -10 * a0 - 6 * a1 - 3 * a2, a4 = 15 * a0 + 8 * a1 + 3 * a2, a5 = -6 * a0 - 3 * a1 - a2;
            h = a0 + a1 * t + a2 * t2 + a3 * t3 + a4 * t4 + a5 * t5;
            dh = (a1 + 2 * a2 * t + 3 * a3 * t2 + 4 * a4 * t3 + 5 * a5 * t4) / span;
            w = 6 * t5 - 15 * t4 + 10 * t3; dw = 30 * t2 * (1 - t) * (1 - t) / span;
            if (r >= foot - 1e-6f) { h = 0; dh = 0; w = 1; dw = 0; }
        }
        float barrel = BarrelRadius098(z), rootBarrel = Mathf.Sqrt(Mathf.Max(.0001f, barrel * barrel - x * x));
        const float compensateSlope = (.988f - .903f) / 4.100f;
        float f = 1 - w, relativeZ = z - .448f;
        float y = 2.617f + rootBarrel + h - .005f * w + compensateSlope * relativeZ * f;
        float radialSlope = dh - .005f * dw - compensateSlope * relativeZ * dw;
        float drdx = r > 1e-6f ? x / (.260f * .260f * r) : 0;
        float drdz = r > 1e-6f ? relativeZ / (.386f * .386f * r) : 0;
        float dydx = -x / rootBarrel + radialSlope * drdx;
        float dydz = -barrel * compensateSlope / rootBarrel + radialSlope * drdz + compensateSlope * f;
        normal = new Vector3(-dydx, 1, -dydz).normalized;
        return new Vector3(x, y, z);
    }

    static Vector3 ClosestDomeBary098(Vector3 p, Vector3 a, Vector3 b, Vector3 c)
    {
        Vector3 ab = b - a, ac = c - a, ap = p - a;
        if (Vector3.Cross(ab, ac).sqrMagnitude < 1e-20f)
        {
            float da = (p - a).sqrMagnitude, db = (p - b).sqrMagnitude, dc = (p - c).sqrMagnitude;
            return da <= db && da <= dc ? new Vector3(1, 0, 0) : (db <= dc ? new Vector3(0, 1, 0) : new Vector3(0, 0, 1));
        }
        float d1 = Vector3.Dot(ab, ap), d2 = Vector3.Dot(ac, ap);
        if (d1 <= 0 && d2 <= 0) return new Vector3(1, 0, 0);
        Vector3 bp = p - b; float d3 = Vector3.Dot(ab, bp), d4 = Vector3.Dot(ac, bp);
        if (d3 >= 0 && d4 <= d3) return new Vector3(0, 1, 0);
        float vc = d1 * d4 - d3 * d2;
        if (vc <= 0 && d1 >= 0 && d3 <= 0) { float v = d1 / (d1 - d3); return new Vector3(1 - v, v, 0); }
        Vector3 cp = p - c; float d5 = Vector3.Dot(ab, cp), d6 = Vector3.Dot(ac, cp);
        if (d6 >= 0 && d5 <= d6) return new Vector3(0, 0, 1);
        float vb = d5 * d2 - d1 * d6;
        if (vb <= 0 && d2 >= 0 && d6 <= 0) { float w = d2 / (d2 - d6); return new Vector3(1 - w, 0, w); }
        float va = d3 * d6 - d5 * d4;
        if (va <= 0 && d4 - d3 >= 0 && d5 - d6 >= 0) { float w = (d4 - d3) / ((d4 - d3) + (d5 - d6)); return new Vector3(0, 1 - w, w); }
        float denominator = 1 / (va + vb + vc), vFace = vb * denominator, wFace = vc * denominator;
        return new Vector3(1 - vFace - wFace, vFace, wFace);
    }

    static void RepairCapTangents098(Mesh mesh)
    {
        var ns = mesh.normals; var ts = mesh.tangents;
        if (ts.Length != mesh.vertexCount) return;
        for (int i = 0; i < ts.Length; i++)
        {
            Vector3 t = new Vector3(ts[i].x, ts[i].y, ts[i].z);
            if (float.IsNaN(t.x) || float.IsNaN(t.y) || float.IsNaN(t.z) || float.IsInfinity(t.sqrMagnitude) || t.sqrMagnitude < .01f)
            {
                var axis = Mathf.Abs(ns[i].x) < .9f ? Vector3.right : Vector3.forward;
                t = (axis - ns[i] * Vector3.Dot(ns[i], axis)).normalized; ts[i] = new Vector4(t.x, t.y, t.z, 1);
            }
        }
        mesh.tangents = ts;
    }

    static float CasingInterp098(float[] x, float[] y, float at)
    {
        if (at <= x[0]) return y[0];
        for (int i = 1; i < x.Length; i++) if (at <= x[i]) return Mathf.Lerp(y[i - 1], y[i], (at - x[i - 1]) / (x[i] - x[i - 1]));
        return y[y.Length - 1];
    }

    static float CasingSmooth098(float x) { x = Mathf.Clamp01(x); return x * x * (3 - 2 * x); }

    static float BarrelRadius098(float z)
    {
        if (z >= 4.650f) return .720f;
        if (z > 3.300f)
        {
            float t = (z - 3.300f) / 1.350f;
            float r0 = .903f + (.988f - .903f) * (4.200f - 3.300f) / 4.100f;
            float m0 = -(.988f - .903f) / 4.100f;
            return (2 * t * t * t - 3 * t * t + 1) * r0 + (t * t * t - 2 * t * t + t) * 1.350f * m0 + (-2 * t * t * t + 3 * t * t) * .720f;
        }
        return .903f + (.988f - .903f) * Mathf.Clamp01((4.200f - z) / 4.100f);
    }

    static float BoilerCrown098(float x, float z)
    {
        float r = BarrelRadius098(z);
        return 2.617f + Mathf.Sqrt(Mathf.Max(.0001f, r * r - x * x));
    }

    static void RebuildCasingNormals098(Mesh source, Mesh mesh, Vector3[] before, Vector3[] after, bool[] selected, bool stack, Matrix4x4 matrix)
    {
        var normals = source.normals.ToArray();
        if (normals.Length != before.Length) throw new InvalidOperationException("Casing mesh lacks source normals: " + source.name);
        var sums = new Dictionary<Vector3Int, Vector3>();
        Func<Vector3, Vector3Int> key = p => new Vector3Int(Mathf.RoundToInt(p.x * 1000000), Mathf.RoundToInt(p.y * 1000000), Mathf.RoundToInt(p.z * 1000000));
        for (int sub = 0; sub < mesh.subMeshCount; sub++)
        {
            var indices = mesh.GetTriangles(sub);
            for (int i = 0; i < indices.Length; i += 3)
            {
                int a = indices[i], b = indices[i + 1], c = indices[i + 2];
                if (!selected[a] && !selected[b] && !selected[c]) continue;
                // The stack's hidden bottom cap must not pull its visible
                // tangential seating-edge normals towards the underside.
                if (stack && new[] { a, b, c }.All(v => Mathf.Abs(matrix.MultiplyPoint3x4(before[v]).y - 3.217f) < .0002f)) continue;
                Vector3 n = Vector3.Cross(after[b] - after[a], after[c] - after[a]);
                if (n.sqrMagnitude < 1e-20f) continue;
                foreach (int v in new[] { a, b, c })
                {
                    var k = key(after[v]); Vector3 old;
                    sums.TryGetValue(k, out old); sums[k] = old + n;
                }
            }
        }
        for (int i = 0; i < normals.Length; i++)
        {
            Vector3 n;
            if (selected[i] && sums.TryGetValue(key(after[i]), out n) && n.sqrMagnitude > 1e-20f) normals[i] = n.normalized;
        }
        mesh.normals = normals;
    }
}
