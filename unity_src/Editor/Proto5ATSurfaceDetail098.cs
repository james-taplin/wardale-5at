// Isolated visual-review helper. Not called by Build and never writes Unity assets.
// Uses the existing Standard detail inputs and existing UV coordinates; this is
// an unchanged-UV material treatment, not a UV-independent projection shader.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    public sealed class SurfaceDetailPreview098 : IDisposable
    {
        internal readonly Dictionary<Renderer, Material[]> Originals = new Dictionary<Renderer, Material[]>();
        internal readonly List<Material> Materials = new List<Material>();
        internal readonly List<Texture2D> Textures = new List<Texture2D>();
        public string Report { get; internal set; }
        public int RendererCount => Originals.Count;
        public int MaterialCount => Materials.Count;
        public void Revert()
        {
            foreach (var pair in Originals) if (pair.Key) pair.Key.sharedMaterials = pair.Value;
            Originals.Clear();
            foreach (var material in Materials) if (material) Object.DestroyImmediate(material);
            foreach (var texture in Textures) if (texture) Object.DestroyImmediate(texture);
            Materials.Clear(); Textures.Clear();
        }
        public void Dispose() => Revert();
    }

    // Pass scene instances, never prefab assets. Dispose after rendering to
    // restore all original renderer material references and destroy temporaries.
    public static SurfaceDetailPreview098 ApplySurfaceDetailPreview098(IEnumerable<GameObject> roots, string outputDir)
    {
        if (roots == null) throw new ArgumentNullException(nameof(roots));
        Directory.CreateDirectory(outputDir);
        var result = new SurfaceDetailPreview098();
        var report = new StringBuilder();
        var reviewRoots = roots.Where(r => r).Distinct().ToArray();
        report.AppendLine("5AT 0.9.8 MATERIAL REVIEW — PREVIEW ONLY");
        report.AppendLine("Native Standard detail albedo/normal and the existing class-strength mask. Existing UV coordinates reused; no unwrap, atlas edits or custom exterior shader.");
        report.AppendLine("Main paint, metallic/smoothness and base normal references, canonical material names, paint identity and detail tiling are retained. Rain and destruction must still be verified in the game before a release.");
        report.AppendLine("Fine paint film texture: seeded isotropic random surface filtered into three periodic Gaussian bands; micrometre RMS relief and no directional weave. No arbitrary seams, holes, rivets or mechanical parts.");
        try
        {
            Texture2D albedo, normal;
            MakeSurfaceReviewTiles098(outputDir, out albedo, out normal);
            result.Textures.Add(albedo); result.Textures.Add(normal);
            var replacements = new Dictionary<Material, Material>();
            var seen = new HashSet<Renderer>();
            foreach (var root in reviewRoots)
            {
                if (EditorUtility.IsPersistent(root)) throw new InvalidOperationException("Surface review requires instantiated roots, not persistent assets: " + root.name);
                foreach (var renderer in root.GetComponentsInChildren<Renderer>(true))
                {
                    if (!seen.Add(renderer)) continue;
                    var materials = renderer.sharedMaterials;
                    var changed = (Material[])materials.Clone(); bool affected = false;
                    for (int i = 0; i < materials.Length; i++)
                    {
                        var original = materials[i];
                        if (!original || (original.name != "5AT_engine_surface" && original.name != "5AT_tender_surface")) continue;
                        if (original.shader.name != "Standard") throw new InvalidOperationException("Expected native Standard exterior: " + original.name);
                        if (!original.GetTexture("_DetailMask")) throw new InvalidOperationException("Existing surface class mask is missing: " + original.name);
                        if (!replacements.TryGetValue(original, out var candidate))
                        {
                            candidate = new Material(original) { name = original.name, hideFlags = HideFlags.DontSave };
                            candidate.SetTexture("_DetailAlbedoMap", albedo);
                            candidate.SetTexture("_DetailNormalMap", normal);
                            candidate.SetFloat("_DetailNormalMapScale", 1f);
                            candidate.EnableKeyword("_DETAIL_MULX2");
                            foreach (string property in new[] { "_MainTex", "_MetallicGlossMap", "_BumpMap", "_DetailMask" })
                                if (candidate.GetTexture(property) != original.GetTexture(property)) throw new Exception("Protected atlas binding changed: " + property);
                            if (candidate.GetTextureScale("_DetailAlbedoMap") != original.GetTextureScale("_DetailAlbedoMap")) throw new Exception("Detail physical scale changed");
                            if (ShaderUtil.ShaderHasError(candidate.shader)) throw new Exception("Standard shader compilation error");
                            replacements.Add(original, candidate); result.Materials.Add(candidate);
                            report.AppendLine("PASS " + original.name + ": Standard, canonical name and all four protected map bindings retained; detail tiling " + candidate.GetTextureScale("_DetailAlbedoMap"));
                        }
                        changed[i] = candidate; affected = true;
                    }
                    if (affected)
                    {
                        result.Originals.Add(renderer, materials);
                        renderer.sharedMaterials = changed;
                    }
                }
            }
            if (result.RendererCount == 0) throw new InvalidOperationException("No existing 5AT Standard exterior materials found in review instances");
            ApplySmallHardwareReview098(result, reviewRoots, report);
            report.AppendLine("PASS " + result.RendererCount + " renderer instances, " + result.MaterialCount + " temporary material clones. No AssetDatabase asset writes, prefab saves, UV changes, build hooks or runtime additions.");
            report.AppendLine("The large-surface treatment is intentionally close-range finish. Bright rods retain their existing atlas mask. Existing underframe procedural steel, cab cloth, all saved base skins and native burnt assets are untouched.");
            report.AppendLine("A future implementation should import the exported normal PNG as TextureImporterType.NormalMap (linear) and albedo as sRGB, repeating/trilinear/mipmapped, following ConfigureSurfaceDetail. This helper supplies equivalent in-memory RGBA normals to Standard.");
            result.Report = report.ToString();
            File.WriteAllText(Path.Combine(outputDir, "surface-detail-preview098.txt"), result.Report);
            return result;
        }
        catch
        {
            result.Revert(); throw;
        }
    }

    static void ApplySmallHardwareReview098(SurfaceDetailPreview098 result, GameObject[] roots, StringBuilder report)
    {
        var hardware = new Dictionary<string, Material>();
        var seen = new HashSet<Renderer>(); int rendererCount = 0;
        foreach (var root in roots)
        foreach (var renderer in root.GetComponentsInChildren<Renderer>(true))
        {
            if (!seen.Add(renderer)) continue;
            string kind = null;
            for (var p = renderer.transform; p && p != root.transform; p = p.parent)
            {
                // These exact authoring groups contain only the established
                // auxiliary machinery and its fixed tubing, not cladding.
                if (p.name == "compressor_feedpump") { kind = "cast painted steel"; break; }
                if (p.name == "electrical_equipment") { kind = "generator and conduit paint"; break; }
            }
            if (kind == null && (renderer.name == "Socket enclosure" || renderer.name == "Mounting flange"))
            {
                for (var p = renderer.transform.parent; p && p != root.transform; p = p.parent)
                    if (p.name.StartsWith("5AT charge mount ", StringComparison.Ordinal)) { kind = "socket enclosure paint"; break; }
            }
            if (kind == null) continue;
            var filter = renderer.GetComponent<MeshFilter>();
            if (!filter || !filter.sharedMesh) continue;
            // The current small machinery groups have one exterior slot. A
            // future mixed-material redesign must be reviewed rather than
            // having every newly added slot overwritten by this prototype.
            if (renderer.sharedMaterials.Length == 0 || renderer.sharedMaterials.Any(m => !m || m.name != "5AT_engine_surface"))
            {
                report.AppendLine("SKIP small hardware mixed or noncanonical slot: " + renderer.name); continue;
            }
            if (!hardware.TryGetValue(kind, out var material))
            {
                var shader = Shader.Find("Standard");
                if (!shader || ShaderUtil.ShaderHasError(shader)) throw new Exception("Native Standard unavailable for small hardware preview");
                material = new Material(shader) { name = "5AT098_review_" + kind.Replace(' ', '_'), hideFlags = HideFlags.DontSave };
                Color tint = kind == "cast painted steel" ? new Color(.18f, .195f, .205f) : kind == "generator and conduit paint" ? new Color(.23f, .245f, .25f) : new Color(.16f, .175f, .18f);
                material.SetColor("_Color", tint.linear);
                // These are coated surfaces: metallic substrate does not make
                // intact paint metallic. Bare fasteners, if added by a review
                // entry, need a separate satin steel material.
                material.SetFloat("_Metallic", 0f);
                material.SetFloat("_Glossiness", kind == "generator and conduit paint" ? .38f : .30f);
                material.SetFloat("_Mode", 0f); material.SetInt("_SrcBlend", 1); material.SetInt("_DstBlend", 0); material.SetInt("_ZWrite", 1);
                material.renderQueue = -1;
                hardware.Add(kind, material); result.Materials.Add(material);
                report.AppendLine("PASS UV-independent small hardware: " + kind + "; solid native Standard dielectric paint, metallic 0, smoothness " + material.GetFloat("_Glossiness").ToString("F2") + ", no textures or UV sampling.");
            }
            if (!result.Originals.ContainsKey(renderer)) result.Originals.Add(renderer, renderer.sharedMaterials);
            renderer.sharedMaterials = Enumerable.Repeat(material, renderer.sharedMaterials.Length).ToArray(); rendererCount++;
            report.AppendLine("  small hardware instance: " + AnimationUtility.CalculateTransformPath(renderer.transform, root.transform));
        }
        report.AppendLine("Small hardware exact-group whitelist: " + rendererCount + " renderer instances. Merged boiler_fittings (heater, dome, handrails, safety valves and whistle) deliberately excluded; doors, hatches, cylinders, wheels, rods and controls unchanged.");
        report.AppendLine("Compatibility boundary: these are review instance overrides. Before production, new fixed hardware materials must be included in the existing native destruction-material setup, retain native Standard wetness handling, and be checked at all LODs. They must not become skin-eligible cladding materials.");
    }

    static void MakeSurfaceReviewTiles098(string dir, out Texture2D albedo, out Texture2D normal)
    {
        const int size = 512;
        const double tileMetres = .25;
        var a = new Color32[size * size]; var n = new Color32[size * size];
        var random = new System.Random(598098);
        var seed = new double[size * size];
        for (int i = 0; i < seed.Length; i++) seed[i] = random.NextDouble() * 2 - 1;
        // A wrapped, separable Gaussian has an isotropic 2D response. The
        // differences remove long-range bias and pixel-scale noise, avoiding
        // the visible coherent weave left by a few analytic sine waves.
        var fine = SurfaceReviewBand098(seed, size, 1.1, 2.4);
        var medium = SurfaceReviewBand098(seed, size, 3.5, 8.0);
        var broad = SurfaceReviewBand098(seed, size, 14.0, 34.0);
        var height = new double[seed.Length];
        for (int i = 0; i < height.Length; i++) height[i] = fine[i] * .000005 + medium[i] * .000014 + broad[i] * .000025;
        double maxSlope = 0, slopeSquared = 0;
        int minGrey = 255, maxGrey = 0;
        double twicePixelMetres = 2 * tileMetres / size;
        for (int y = 0; y < size; y++) for (int x = 0; x < size; x++)
        {
            int i = y * size + x;
            double dx = (height[y * size + (x + 1) % size] - height[y * size + (x + size - 1) % size]) / twicePixelMetres;
            double dy = (height[((y + 1) % size) * size + x] - height[((y + size - 1) % size) * size + x]) / twicePixelMetres;
            double slope = dx * dx + dy * dy;
            maxSlope = Math.Max(maxSlope, Math.Sqrt(slope)); slopeSquared += slope;
            var direction = new Vector3((float)-dx, (float)-dy, 1).normalized;
            byte nx = (byte)Mathf.Clamp(Mathf.RoundToInt((direction.x * .5f + .5f) * 255), 0, 255);
            byte ny = (byte)Mathf.Clamp(Mathf.RoundToInt((direction.y * .5f + .5f) * 255), 0, 255);
            byte nz = (byte)Mathf.Clamp(Mathf.RoundToInt((direction.z * .5f + .5f) * 255), 0, 255);
            // RG normal storage with A=1 works with desktop Standard's
            // UnpackNormalmapRGorAG and remains a conventional RGB PNG.
            n[i] = new Color32(nx, ny, nz, 255);
            // Nearly neutral multiplication: do not add dirt or recolour the
            // existing livery. Most paint character comes from reflection.
            byte grey = (byte)Mathf.Clamp(Mathf.RoundToInt(128 + (float)(fine[i] * .14 + medium[i] * .18)), 126, 130);
            minGrey = Math.Min(minGrey, grey); maxGrey = Math.Max(maxGrey, grey);
            a[i] = new Color32(grey, grey, grey, 255);
        }
        albedo = new Texture2D(size, size, TextureFormat.RGBA32, true, false) { name = "5AT098_review_detail_albedo", hideFlags = HideFlags.DontSave };
        normal = new Texture2D(size, size, TextureFormat.RGBA32, true, true) { name = "5AT098_review_detail_normal", hideFlags = HideFlags.DontSave };
        foreach (var texture in new[] { albedo, normal }) { texture.wrapMode = TextureWrapMode.Repeat; texture.filterMode = FilterMode.Trilinear; texture.anisoLevel = 4; }
        albedo.SetPixels32(a); albedo.Apply(true, false);
        normal.SetPixels32(n); normal.Apply(true, false);
        File.WriteAllBytes(Path.Combine(dir, "5AT098_review_detail_albedo.png"), albedo.EncodeToPNG());
        File.WriteAllBytes(Path.Combine(dir, "5AT098_review_detail_normal.png"), normal.EncodeToPNG());
        File.WriteAllText(Path.Combine(dir, "surface-detail-tile098.txt"), "512 x 512; nominal 0.25 metre repeating tile; maximum normal deviation " + (Math.Atan(maxSlope) * 180 / Math.PI).ToString("F3") + " degrees; RMS slope equivalent " + (Math.Atan(Math.Sqrt(slopeSquared / height.Length)) * 180 / Math.PI).ToString("F3") + " degrees. Seeded periodic isotropic Gaussian-band random height; per-band RMS heights 5/14/25 micrometres; no finite set of directional waves. Albedo RGB " + minGrey + "–" + maxGrey + "; base atlas colour/metallic/smoothness/base-normal unchanged.\n");
    }

    static double[] SurfaceReviewBand098(double[] source, int size, double innerSigma, double outerSigma)
    {
        var inner = SurfaceReviewBlur098(source, size, innerSigma);
        var outer = SurfaceReviewBlur098(source, size, outerSigma);
        double mean = 0, square = 0;
        for (int i = 0; i < inner.Length; i++) { inner[i] -= outer[i]; mean += inner[i]; }
        mean /= inner.Length;
        for (int i = 0; i < inner.Length; i++) { inner[i] -= mean; square += inner[i] * inner[i]; }
        double scale = 1 / Math.Max(Math.Sqrt(square / inner.Length), 1e-12);
        for (int i = 0; i < inner.Length; i++) inner[i] *= scale;
        return inner;
    }

    static double[] SurfaceReviewBlur098(double[] source, int size, double sigma)
    {
        int radius = (int)Math.Ceiling(sigma * 3.5);
        var kernel = new double[radius * 2 + 1]; double sum = 0;
        for (int i = -radius; i <= radius; i++) { double value = Math.Exp(-.5 * i * i / (sigma * sigma)); kernel[i + radius] = value; sum += value; }
        for (int i = 0; i < kernel.Length; i++) kernel[i] /= sum;
        var horizontal = new double[source.Length]; var result = new double[source.Length];
        for (int y = 0; y < size; y++) for (int x = 0; x < size; x++)
        {
            double value = 0;
            for (int k = -radius; k <= radius; k++) value += source[y * size + (x + k + size) % size] * kernel[k + radius];
            horizontal[y * size + x] = value;
        }
        for (int y = 0; y < size; y++) for (int x = 0; x < size; x++)
        {
            double value = 0;
            for (int k = -radius; k <= radius; k++) value += horizontal[((y + k + size) % size) * size + x] * kernel[k + radius];
            result[y * size + x] = value;
        }
        return result;
    }
}
