using System;
using System.Linq;
using System.IO;
using System.Text;
using UnityEditor;
using UnityEngine;

public static partial class Proto5ATBuild
{
    static void ReviewInstrumentArtwork(string dir, StringBuilder report)
    {
        var gauges = UnityEngine.Object.FindObjectsOfType(T("CCL.Types.Proxies.Indicators.IndicatorGaugeProxy"))
            .Cast<Component>().Where(g => !g.transform.root.name.Contains("tender")).ToArray();
        var rotations = gauges.Select(g => g.transform.localRotation).ToArray();
        for (int pose = 0; pose < 3; pose++)
        {
            for (int i = 0; i < gauges.Length; i++)
            {
                var g = gauges[i];
                g.transform.localRotation = rotations[i] * Quaternion.AngleAxis(Mathf.Lerp(Get<float>(g, "minAngle"), Get<float>(g, "maxAngle"), pose * .5f), Get<Vector3>(g, "rotationAxis"));
                if (pose == 0) report.AppendLine("Dial " + g.name + ": " + Get<float>(g,"minValue") + ".." + Get<float>(g,"maxValue") + "; sweep=" + Get<float>(g,"maxAngle"));
            }
            Capture(Path.Combine(dir, "gauges_" + pose + ".png"), new Vector3(0, 2.94f, -4.5f), new Vector3(0, 2.94f, -2.79f), .9f);
            Capture(Path.Combine(dir, "voltmeter_" + pose + ".png"), new Vector3(-.72f, 2.99f, -4.0f), new Vector3(-.72f, 2.99f, -4.82f), .13f);
        }
        for (int i = 0; i < gauges.Length; i++) gauges[i].transform.localRotation = rotations[i];
        Capture(Path.Combine(dir, "switch_labels.png"), new Vector3(-.6f, 2.42f, -3.86f), new Vector3(-1.25f, 2.36f, -3.86f), .23f);
    }

    static void ConfigureSurfaceMaterials()
    {
        Section("UV atlases and calibrated instrument artwork");
        foreach (string group in new[] { "engine", "tender", "cab", "instruments" })
        {
            bool dial = group == "instruments";
            string name = "5AT_" + group + (dial ? "" : "_surface");
            var materials = AssetDatabase.FindAssets("t:Material", new[] { "Assets/5AT/Models" })
                .Select(AssetDatabase.GUIDToAssetPath).Select(AssetDatabase.LoadAssetAtPath<Material>)
                .Where(m => m.name == name).ToArray();
            if (materials.Length != 1) throw new Exception("Expected one imported material " + name + "; got " + materials.Length);
            var mat = materials[0]; mat.shader = Shader.Find(group == "cab" || dial ? "5AT/Dry Interior" : "Standard"); mat.color = Color.white;
            // Preserve the calibrated instrument response; allow the cab atlas
            // to distinguish polished fittings from matt fabric and carpet.
            if (group == "cab" || dial) mat.SetFloat("_SmoothnessLimit", group == "cab" ? .85f : .28f);
            mat.mainTexture = SurfaceTexture("5AT_" + group + (dial ? "" : "_albedo"), true, false, dial ? 2048 : BuiltInSize);
            mat.SetFloat("_Mode", 0); mat.SetInt("_SrcBlend", 1); mat.SetInt("_DstBlend", 0); mat.SetInt("_ZWrite", 1);
            mat.DisableKeyword("_ALPHATEST_ON"); mat.DisableKeyword("_ALPHABLEND_ON"); mat.DisableKeyword("_ALPHAPREMULTIPLY_ON"); mat.renderQueue = -1;
            mat.SetFloat("_Metallic", 0); mat.SetFloat("_Glossiness", .25f);
            if (!dial)
            {
                mat.SetTexture("_MetallicGlossMap", SurfaceTexture("5AT_" + group + "_metallic", false, false, BuiltInSize));
                mat.EnableKeyword("_METALLICGLOSSMAP"); mat.SetFloat("_GlossMapScale", 1);
                mat.SetTexture("_BumpMap", SurfaceTexture("5AT_" + group + "_normal", false, true, BuiltInSize));
                mat.EnableKeyword("_NORMALMAP"); mat.SetFloat("_BumpScale", 1);
            }
            if (group == "engine" || group == "tender") ConfigureSurfaceDetail(mat, group);
            if (group == "cab")
            {
                mat.SetTexture("_CabDetailMask", SurfaceTexture("5AT_cab_detail_mask", false, false, BuiltInSize));
                mat.SetTexture("_CabMicrodetail", SurfaceTexture("5AT_cab_microdetail", false, false, 1024, true));
                mat.SetFloat("_CabDetailScale", 6.25f); mat.SetFloat("_CabDetailStrength", .75f);
            }
            EditorUtility.SetDirty(mat);
            Line("  bound " + name + " to baked maps (Standard, opaque)");
        }
    }

    static Texture2D SurfaceTexture(string name, bool colour, bool normal, int size, bool repeat = false, string folder = "Assets/5AT/Textures")
    {
        string path = folder + "/" + name + ".png";
        var importer = AssetImporter.GetAtPath(path) as TextureImporter;
        if (!importer) throw new Exception("Missing texture " + path);
        var type = normal ? TextureImporterType.NormalMap : TextureImporterType.Default;
        if (importer.textureType == type && importer.sRGBTexture == colour && importer.mipmapEnabled &&
            importer.wrapMode == (repeat ? TextureWrapMode.Repeat : TextureWrapMode.Clamp) && importer.filterMode == FilterMode.Trilinear && importer.anisoLevel == 4 &&
            importer.alphaSource == TextureImporterAlphaSource.FromInput && !importer.alphaIsTransparency &&
            importer.maxTextureSize == size && !importer.isReadable && importer.textureCompression == TextureImporterCompression.CompressedHQ &&
            importer.compressionQuality == 100 && !importer.crunchedCompression)
            return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
        importer.textureType = normal ? TextureImporterType.NormalMap : TextureImporterType.Default;
        importer.sRGBTexture = colour; importer.mipmapEnabled = true;
        importer.wrapMode = repeat ? TextureWrapMode.Repeat : TextureWrapMode.Clamp; importer.filterMode = FilterMode.Trilinear; importer.anisoLevel = 4;
        importer.alphaSource = TextureImporterAlphaSource.FromInput; importer.alphaIsTransparency = false;
        importer.maxTextureSize = size; importer.isReadable = false;
        importer.textureCompression = TextureImporterCompression.CompressedHQ;
        importer.compressionQuality = 100; importer.crunchedCompression = false;
        importer.SaveAndReimport();
        return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
    }
}
