// Visual proposal only. Reads the installed-content bundle; changes scene copies.
// Never builds a bundle, saves a prefab, or modifies the installed locomotive.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    public static void ReviewDetail098()
    {
        string dir = Environment.GetEnvironmentVariable("PROTO_CHECK_OUT") ?? OutPath("renders/detail098/review_v3");
        string path = Environment.GetEnvironmentVariable("PROTO_REVIEW_BUNDLE");
        Directory.CreateDirectory(dir);
        int exit = 0; var report = new StringBuilder();
        AssetBundle bundle = null; SurfaceDetailPreview098 surfaces = null;
        var roots = new List<GameObject>();
        try
        {
            if (string.IsNullOrEmpty(path) || !File.Exists(path)) throw new Exception("Exact baseline bundle required");
            string beforeHash = DetailReviewHash098(path);
            report.AppendLine("5AT 0.9.8 visual proposal: preview scene only, no build/install.");
            report.AppendLine("Source bundle SHA256: " + beforeHash);
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            bundle = AssetBundle.LoadFromFile(path);
            var pack = bundle.LoadAllAssets<CCL.Types.CustomCarPack>().Single(); pack.AfterImport();
            var variant = pack.Cars.Single(c => c.id == "PROTO5AT").liveries.Single();
            variant.AfterImport();
            // Only normal visible parts. AllPrefabs also includes the exploded
            // counterparts and is not a list of simultaneously visible pieces.
            foreach (var prefab in new[] { variant.prefab, variant.interiorPrefab, variant.externalInteractablesPrefab })
                if (prefab) roots.Add(Object.Instantiate(prefab));
            foreach (var root in roots)
            {
                foreach (var animator in root.GetComponentsInChildren<Animator>(true)) animator.enabled = false;
                foreach (var ps in root.GetComponentsInChildren<ParticleSystem>(true)) ps.gameObject.SetActive(false);
                foreach (var light in root.GetComponentsInChildren<Light>(true)) light.enabled = false;
                foreach (var lod in root.GetComponentsInChildren<LODGroup>(true)) lod.ForceLOD(0);
                var interiorProxy = root.transform.Find("[interior LOD]"); if (interiorProxy) interiorProxy.gameObject.SetActive(false);
            }
            // Both columns use the same existing clean blue paint, never a new livery.
            var clean = pack.PaintSubstitutions.Single(p => p.Paint == "DVRT_New").Substitutions;
            foreach (var root in roots) foreach (var renderer in root.GetComponentsInChildren<Renderer>(true))
                renderer.sharedMaterials = renderer.sharedMaterials.Select(m => clean.FirstOrDefault(p => p.Original == m)?.Substitute ?? m).ToArray();
            SetDetailReviewLighting098();
            // BuildVisualLods leaves a transform named chimney, with the
            // rendered mesh on its Visual LOD0/1/2 children.
            var exterior = roots.Single(r => r.GetComponentsInChildren<Transform>(true).Any(t => t.name == "chimney"));
            DetailReviewViews098(dir, "before");
            DetailReviewClay098(roots, dir, "before");
            report.AppendLine(ApplyCasingBlend098Preview(exterior));
            surfaces = ApplySurfaceDetailPreview098(roots, dir); report.AppendLine(surfaces.Report);
            report.AppendLine(AddCladdingFastenerStudy098(exterior));
            DetailReviewViews098(dir, "after");
            DetailReviewClay098(roots, dir, "after");
            if (DetailReviewHash098(path) != beforeHash) throw new Exception("Source bundle unexpectedly changed");
            report.AppendLine("PASS source bundle bytes unchanged. No running-gear geometry, colliders, controls, simulation, UV layouts or installed files edited.");
            report.AppendLine("Studio lighting is identical in both columns. This is Unity material/geometry review, not a DV rain or gameplay acceptance test.");
            report.AppendLine("Six small removable-cladding screw heads are an engineering interpretation, not a recovered 5AT manufacturing drawing. Dedicated satin-metal material, no texture/UV dependency.");
        }
        catch (Exception error) { exit = 1; report.AppendLine(error.ToString()); }
        finally
        {
            if (surfaces != null) surfaces.Dispose();
            foreach (var root in roots) if (root) Object.DestroyImmediate(root);
            if (bundle) bundle.Unload(true);
            report.AppendLine("Review exit: " + exit);
            File.WriteAllText(Path.Combine(dir, "visual-proposal098.txt"), report.ToString());
        }
        EditorApplication.Exit(exit);
    }

    static string DetailReviewHash098(string path)
    { using (var sha = SHA256.Create()) using (var file = File.OpenRead(path)) return BitConverter.ToString(sha.ComputeHash(file)).Replace("-", "").ToLowerInvariant(); }

    static void SetDetailReviewLighting098()
    {
        RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Trilight;
        RenderSettings.ambientSkyColor = new Color(.40f, .46f, .55f);
        RenderSettings.ambientEquatorColor = new Color(.24f, .27f, .31f);
        RenderSettings.ambientGroundColor = new Color(.10f, .11f, .13f);
        RenderSettings.defaultReflectionMode = UnityEngine.Rendering.DefaultReflectionMode.Custom;
        RenderSettings.customReflection = DetailReviewReflection098(); RenderSettings.reflectionIntensity = 1;
        foreach (var spec in new[] { new Vector4(35, 135, 1.1f, 0), new Vector4(48, -40, .32f, 1) })
        {
            var light = new GameObject("Matched studio light").AddComponent<Light>();
            light.type = LightType.Directional; light.intensity = spec.z;
            light.color = spec.w == 0 ? new Color(1, .96f, .90f) : new Color(.80f, .89f, 1);
            light.transform.rotation = Quaternion.Euler(spec.x, spec.y, 0);
            light.shadows = LightShadows.Soft; light.shadowStrength = .55f;
        }
        var floor = GameObject.CreatePrimitive(PrimitiveType.Plane); floor.name = "Neutral review floor";
        floor.transform.position = new Vector3(0, -.065f, 0); floor.transform.localScale = Vector3.one * 10;
        var material = new Material(Shader.Find("Standard")); material.color = new Color(.22f, .24f, .27f);
        material.SetFloat("_Glossiness", .12f); floor.GetComponent<Renderer>().sharedMaterial = material;
    }

    static Cubemap DetailReviewReflection098()
    {
        const int size = 128;
        var cube = new Cubemap(size, TextureFormat.RGBAHalf, true);
        Vector3 box1 = new Vector3(-.5f, .8f, .2f).normalized, box2 = new Vector3(.8f, .35f, -.3f).normalized;
        for (int face = 0; face < 6; face++)
        {
            var pixels = new Color[size * size];
            for (int y = 0; y < size; y++) for (int x = 0; x < size; x++)
            {
                float u = (x + .5f) * 2 / size - 1, v = (y + .5f) * 2 / size - 1;
                Vector3 d;
                switch (face)
                {
                    case 0: d = new Vector3(1, -v, -u); break;
                    case 1: d = new Vector3(-1, -v, u); break;
                    case 2: d = new Vector3(u, 1, v); break;
                    case 3: d = new Vector3(u, -1, -v); break;
                    case 4: d = new Vector3(u, -v, 1); break;
                    default: d = new Vector3(-u, -v, -1); break;
                }
                d.Normalize();
                var col = Color.Lerp(new Color(.10f, .12f, .15f), new Color(.48f, .54f, .64f), Mathf.Clamp01(d.y * .7f + .4f));
                col += new Color(1, .98f, .94f) * Mathf.Pow(Mathf.Max(0, Vector3.Dot(d, box1)), 36) * 1.4f;
                col += new Color(.75f, .86f, 1) * Mathf.Pow(Mathf.Max(0, Vector3.Dot(d, box2)), 52) * .9f;
                col.a = 1; pixels[y * size + x] = col;
            }
            cube.SetPixels(pixels, (CubemapFace)face);
        }
        cube.Apply(true); return cube;
    }

    static void DetailReviewViews098(string dir, string prefix)
    {
        Capture(Path.Combine(dir, prefix + "_overview.png"), new Vector3(-10, 6.0f, 13), new Vector3(0, 2.0f, .8f), 4.4f);
        Capture(Path.Combine(dir, prefix + "_stack.png"), new Vector3(-2.0f, 4.2f, 7.1f), new Vector3(0, 3.48f, 5.118f), .76f);
        Capture(Path.Combine(dir, prefix + "_dome.png"), new Vector3(-1.9f, 4.5f, 1.5f), new Vector3(0, 3.73f, .448f), .64f);
        Capture(Path.Combine(dir, prefix + "_heater.png"), new Vector3(-2.2f, 4.0f, 3.9f), new Vector3(-.05f, 3.48f, 3.0f), 1.05f);
        Capture(Path.Combine(dir, prefix + "_paint_macro.png"), new Vector3(-1.12f, 3.61f, 3.08f), new Vector3(-.47f, 3.49f, 3.08f), .23f);
        Capture(Path.Combine(dir, prefix + "_machinery.png"), new Vector3(-3.5f, 1.75f, -.3f), new Vector3(-1.11f, 1.42f, -1.3f), .8f);
    }

    static void DetailReviewClay098(IEnumerable<GameObject> roots, string dir, string prefix)
    {
        var saved = new Dictionary<Renderer, Material[]>();
        var clay = new Material(Shader.Find("Standard")); clay.color = new Color(.55f, .59f, .64f); clay.SetFloat("_Glossiness", .32f);
        foreach (var root in roots) foreach (var renderer in root.GetComponentsInChildren<MeshRenderer>(true))
        {
            saved[renderer] = renderer.sharedMaterials;
            renderer.sharedMaterials = Enumerable.Repeat(clay, renderer.sharedMaterials.Length).ToArray();
        }
        Capture(Path.Combine(dir, prefix + "_clay.png"), new Vector3(-3.7f, 5.3f, 6.5f), new Vector3(0, 3.25f, 3.0f), 2.05f);
        Capture(Path.Combine(dir, prefix + "_dome_clay.png"), new Vector3(-1.9f, 4.5f, 1.5f), new Vector3(0, 3.73f, .448f), .64f);
        foreach (var pair in saved) if (pair.Key) pair.Key.sharedMaterials = pair.Value;
        Object.DestroyImmediate(clay);
    }

    static string AddCladdingFastenerStudy098(GameObject root)
    {
        var source = root.GetComponentsInChildren<MeshFilter>(true).Single(m => m.name == "boiler_fittings" ||
            ((m.name == "Visual LOD0" || m.name.StartsWith("native_state_slot_0_")) &&
                m.transform.parent && m.transform.parent.name == "boiler_fittings"));
        var mesh = source.sharedMesh; var points = mesh.vertices.Select(source.transform.TransformPoint).ToArray(); var indices = mesh.triangles;
        var positions = new List<Vector3>(); var normals = new List<Vector3>(); var triangles = new List<int>();
        var slots = new List<int>();
        int count = 0;
        foreach (int side in new[] { -1, 1 }) foreach (float z in new[] { 2.25f, 3.05f, 3.85f })
        {
            var desired = root.transform.TransformPoint(new Vector3(side * .5f, 3.475f, z));
            Vector3 best = Vector3.zero, normal = Vector3.zero; float distance = float.PositiveInfinity;
            for (int i = 0; i < indices.Length; i += 3)
            {
                Vector3 a = points[indices[i]], b = points[indices[i + 1]], c = points[indices[i + 2]];
                var centre = root.transform.InverseTransformPoint((a + b + c) / 3);
                if (centre.z < 2.05f || centre.z > 4.01f || centre.y < 3.30f || centre.x * side < .32f) continue;
                var q = DetailClosestTriangle098(desired, a, b, c); float d = (q - desired).sqrMagnitude;
                if (d >= distance) continue;
                var n = Vector3.Cross(b - a, c - a).normalized;
                if (Vector3.Dot(n, root.transform.right * side) < .25f) continue;
                distance = d; best = q; normal = n;
            }
            if (distance > .045f * .045f) throw new Exception("Cladding fastener cannot seat within 45 mm of intended existing wrapper region: " + side + "/" + z + " distance " + Mathf.Sqrt(distance));
            var tangent = Vector3.Cross(normal, Vector3.up).normalized; var bitangent = Vector3.Cross(normal, tangent).normalized;
            int start = positions.Count; const int segments = 12;
            float[] radii = { .0043f, .0038f, .00005f }, lifts = { .0001f, .00065f, .00072f };
            for (int r = 0; r < radii.Length; r++) for (int j = 0; j < segments; j++)
            {
                float angle = Mathf.PI * 2 * j / segments;
                var radial = tangent * Mathf.Cos(angle) + bitangent * Mathf.Sin(angle);
                positions.Add(root.transform.InverseTransformPoint(best + normal * lifts[r] + radial * radii[r]));
                normals.Add(root.transform.InverseTransformDirection((normal + radial * (r == 0 ? .5f : .15f)).normalized));
            }
            for (int r = 0; r < radii.Length - 1; r++) for (int j = 0; j < segments; j++)
            {
                int a = start + r * segments + j, b = start + r * segments + (j + 1) % segments, c = b + segments, d = a + segments;
                triangles.AddRange(new[] { a, b, c, a, c, d });
            }
            // A restrained scored screwdriver slot distinguishes the fixing
            // from a decorative metal dot. No texture or new UV island.
            int slot = positions.Count;
            foreach (var xy in new[] { new Vector2(-.0022f, -.00025f), new Vector2(.0022f, -.00025f),
                new Vector2(.0022f, .00025f), new Vector2(-.0022f, .00025f) })
            {
                positions.Add(root.transform.InverseTransformPoint(best + normal * .00078f + tangent * xy.x + bitangent * xy.y));
                normals.Add(root.transform.InverseTransformDirection(normal));
            }
            slots.AddRange(new[] { slot, slot + 1, slot + 2, slot, slot + 2, slot + 3 });
            count++;
        }
        var part = new GameObject("Preview — six small cladding captive fixings"); part.transform.SetParent(root.transform, false);
        var detail = new Mesh { name = "098_CladdingFastenerStudy_NoUV" }; detail.SetVertices(positions); detail.SetNormals(normals);
        detail.subMeshCount = 2; detail.SetTriangles(triangles, 0); detail.SetTriangles(slots, 1); detail.RecalculateBounds();
        part.AddComponent<MeshFilter>().sharedMesh = detail;
        var metal = new Material(Shader.Find("Standard")) { name = "098_satin_steel_fittings_preview" }; metal.color = new Color(.30f, .33f, .37f);
        metal.SetFloat("_Metallic", .82f); metal.SetFloat("_Glossiness", .38f);
        var scoring = new Material(Shader.Find("Standard")) { name = "098_fitting_slot_preview" }; scoring.color = new Color(.018f, .022f, .026f);
        scoring.SetFloat("_Metallic", .4f); scoring.SetFloat("_Glossiness", .22f);
        part.AddComponent<MeshRenderer>().sharedMaterials = new[] { metal, scoring };
        return "Preview: " + count + " small slotted satin-metal captive cladding fixings, diameter 8.6 mm, relief 0.78 mm, " + (triangles.Count + slots.Count) / 3 + " triangles in one mesh/two materials. No UVs or atlas allocation; existing wrapper locations, no new access panel.";
    }

    static Vector3 DetailClosestTriangle098(Vector3 p, Vector3 a, Vector3 b, Vector3 c)
    {
        Vector3 ab = b - a, ac = c - a, ap = p - a;
        float d1 = Vector3.Dot(ab, ap), d2 = Vector3.Dot(ac, ap); if (d1 <= 0 && d2 <= 0) return a;
        var bp = p - b; float d3 = Vector3.Dot(ab, bp), d4 = Vector3.Dot(ac, bp); if (d3 >= 0 && d4 <= d3) return b;
        float vc = d1 * d4 - d3 * d2; if (vc <= 0 && d1 >= 0 && d3 <= 0) return a + d1 / (d1 - d3) * ab;
        var cp = p - c; float d5 = Vector3.Dot(ab, cp), d6 = Vector3.Dot(ac, cp); if (d6 >= 0 && d5 <= d6) return c;
        float vb = d5 * d2 - d1 * d6; if (vb <= 0 && d2 >= 0 && d6 <= 0) return a + d2 / (d2 - d6) * ac;
        float va = d3 * d6 - d5 * d4; if (va <= 0 && d4 - d3 >= 0 && d5 - d6 >= 0) return b + (d4 - d3) / ((d4 - d3) + (d5 - d6)) * (c - b);
        float denom = 1 / (va + vb + vc); return a + ab * vb * denom + ac * vc * denom;
    }
}
