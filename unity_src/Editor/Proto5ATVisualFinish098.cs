// Production integration of the matched V3 review. Native Standard only.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using CCL.Types;
using CCL.Types.Proxies.Customization;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    static void ApplyVisualFinish098()
    {
        Section("0.9.8 V3 casing and restrained finish");
        string folder = Work + "/Finish098"; Folder(folder);
        string tiles = Path.Combine(outDir, "finish098_tiles"); Directory.CreateDirectory(tiles);
        Texture2D temporaryAlbedo, temporaryNormal;
        MakeSurfaceReviewTiles098(tiles, out temporaryAlbedo, out temporaryNormal);
        Object.DestroyImmediate(temporaryAlbedo); Object.DestroyImmediate(temporaryNormal);
        foreach (string kind in new[] { "albedo", "normal" })
        {
            string asset = folder + "/5AT098_detail_" + kind + ".png";
            File.Copy(Path.Combine(tiles, "5AT098_review_detail_" + kind + ".png"), asset, true);
            AssetDatabase.ImportAsset(asset, ImportAssetOptions.ForceUpdate);
        }
        var albedo = SurfaceTexture("5AT098_detail_albedo", true, false, 512, true, folder);
        var normal = SurfaceTexture("5AT098_detail_normal", false, true, 512, true, folder);
        carFolder = Loco.Folder;
        var pack = (CustomCarPack)FindAsset("CustomCarPack");
        foreach (var material in pack.PaintSubstitutions.SelectMany(p => p.Substitutions)
            .SelectMany(p => new[] { p.Original, p.Substitute }).Where(m => m &&
                (m.name == "5AT_engine_surface" || m.name == "5AT_tender_surface")).Distinct())
        {
            if (material.shader.name != "Standard" || !material.GetTexture("_DetailMask")) throw new Exception("Exterior Standard/mask contract lost");
            material.SetTexture("_DetailAlbedoMap", albedo); material.SetTexture("_DetailNormalMap", normal);
            material.SetFloat("_DetailNormalMapScale", 1); material.EnableKeyword("_DETAIL_MULX2");
            EditorUtility.SetDirty(material);
        }
        var roots = new List<GameObject>(); var paths = new List<string>();
        var report = new StringBuilder();
        try
        {
            foreach (var car in new[] { Loco, Tender }) foreach (string suffix in new[] { "_template", "_interior", "_interactables" })
            {
                string path = car.Folder + "/" + car.Id + suffix + ".prefab";
                if (!File.Exists(path)) continue;
                paths.Add(path); roots.Add(PrefabUtility.LoadPrefabContents(path));
            }
            var loco = roots[paths.IndexOf(Loco.Folder + "/" + Loco.Id + "_template.prefab")];
            report.AppendLine(ApplyCasingBlend098Preview(loco));
            report.AppendLine(AddCladdingFastenerStudy098(loco));
            var fasteners = loco.transform.Find("Preview — six small cladding captive fixings");
            if (!fasteners) throw new Exception("Six cladding fixings missing");
            fasteners.name = "Six small cladding captive fixings";
            var fastenerRenderer = fasteners.GetComponent<MeshRenderer>();
            var lod = loco.GetComponent<LODGroup>();
            if (!lod) throw new Exception("Locomotive LOD group missing");
            var levels = lod.GetLODs();
            for (int i = 0; i < Math.Min(2, levels.Length); i++) levels[i].renderers = levels[i].renderers.Concat(new[] { fastenerRenderer }).ToArray();
            lod.SetLODs(levels);
            var hardware = new SurfaceDetailPreview098();
            ApplySmallHardwareReview098(hardware, roots.ToArray(), report);
            foreach (var root in roots)
            {
                foreach (var set in root.GetComponents<MaterialSet>())
                {
                    // Fixed machinery must never be recoloured by a cladding repaint.
                    set.Replacements = set.Replacements.Where(r => r.Renderer &&
                        r.MaterialIndex < r.Renderer.sharedMaterials.Length && r.Renderer.sharedMaterials[r.MaterialIndex] == set.OriginalMaterial).ToArray();
                    set.OnValidate();
                }
                foreach (var material in root.GetComponentsInChildren<Renderer>(true).SelectMany(r => r.sharedMaterials).Where(m => m && !AssetDatabase.Contains(m)).Distinct())
                {
                    material.hideFlags = HideFlags.None;
                    material.name = material.name.Replace("5AT098_review_", "5AT098_").Replace("_preview", "");
                    AssetDatabase.CreateAsset(material, AssetDatabase.GenerateUniqueAssetPath(folder + "/" + material.name + ".mat"));
                }
                foreach (var filter in root.GetComponentsInChildren<MeshFilter>(true).Where(f => f.sharedMesh && !AssetDatabase.Contains(f.sharedMesh)))
                {
                    filter.sharedMesh.hideFlags = HideFlags.None;
                    AssetDatabase.CreateAsset(filter.sharedMesh, AssetDatabase.GenerateUniqueAssetPath(folder + "/" + filter.sharedMesh.name.Replace('/', '_') + ".asset"));
                }
            }
            for (int i = 0; i < roots.Count; i++) PrefabUtility.SaveAsPrefabAsset(roots[i], paths[i]);
            report.AppendLine("PASS production: original exterior material identities, main maps and masks retained; all three casing LODs; fixed hardware removed from paint replacement lists; fasteners in LOD0/1; native damage generation follows this pass.");
            File.WriteAllText(Path.Combine(outDir, "finish098-production.txt"), report.ToString());
            Line(report.ToString());
        }
        finally { foreach (var root in roots) if (root) PrefabUtility.UnloadPrefabContents(root); }
        AssetDatabase.SaveAssets();
    }
}
