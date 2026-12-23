// Authoring-only prototypes for native CCL resource grabbers. No runtime DLL.
using System;
using System.IO;
using CCL.Types;
using CCL.Types.Components;
using CCL.Types.Proxies.Headlights;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    public static void ExportNativeLens106Support()
    {
        int code = 0;
        GameObject root = null;
        string output = OutPath("reference/cp106_artwork/native_lenses");
        try
        {
            Directory.CreateDirectory(output);
            const string folder = "Assets/5AT/Artwork106LensSupport";
            if (!AssetDatabase.IsValidFolder(folder)) AssetDatabase.CreateFolder("Assets/5AT", "Artwork106LensSupport");
            root = GameObject.CreatePrimitive(PrimitiveType.Quad);
            root.name = "Artwork106 native DM3 lens binding prototype";
            Object.DestroyImmediate(root.GetComponent<Collider>());
            var filter = root.GetComponent<MeshFilter>();
            var renderer = root.GetComponent<Renderer>();
            var lamp = root.AddComponent<HeadlightProxy>();
            lamp.headlightRenderer = renderer;
            var fieldGrabber = root.AddComponent<MaterialGrabber>();
            fieldGrabber.ScriptToAffect = lamp;
            fieldGrabber.Replacements = new[] {
                new ResourceReplacement { FieldName="emissionMaterialLit", ReplacementName="headlights_lit" },
                new ResourceReplacement { FieldName="emissionMaterialUnlit", ReplacementName="headlights" }
            };
            fieldGrabber.OnValidate();
            var rendererGrabber = root.AddComponent<MaterialGrabberRenderer>();
            rendererGrabber.RenderersToAffect = new[] { renderer };
            rendererGrabber.Replacements = new[] { new MaterialGrabberRenderer.IndexToName { RendererIndex=0, ReplacementName="headlights" } };
            rendererGrabber.OnValidate();
            var meshGrabber = root.AddComponent<MeshGrabberFilter>();
            meshGrabber.Filter = filter;
            meshGrabber.ReplacementName = "dm3_headlights_glass_red_F";
            const string prefab = folder + "/native_lens_binding.prefab";
            PrefabUtility.SaveAsPrefabAsset(root, prefab);
            AssetDatabase.SaveAssets();
            var manifest = BuildPipeline.BuildAssetBundles(output, new[] { new AssetBundleBuild {
                assetBundleName="artwork106_native_lens_support", assetNames=new[] { prefab }
            } }, BuildAssetBundleOptions.ChunkBasedCompression, BuildTarget.StandaloneWindows64);
            if (!manifest) throw new Exception("Native lens support export failed");
            File.WriteAllText(Path.Combine(output, "AUTHORING.txt"),
                "Native CCL material/mesh grabber prototypes only. DM3 single lens supplied at runtime by game resources. " +
                "No native textures or shaders are redistributed. Main/headlight fields and idle renderer both bind native materials.");
            Debug.Log("ARTWORK106 native DM3 lens grabber support exported");
        }
        catch (Exception e) { code=1; Debug.LogException(e); File.WriteAllText(Path.Combine(output,"error.txt"),e.ToString()); }
        finally { if(root) Object.DestroyImmediate(root); EditorApplication.Exit(code); }
    }
}
