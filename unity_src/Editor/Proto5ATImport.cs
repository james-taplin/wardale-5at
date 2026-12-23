// PROTO 5AT: import settings for the Blender FBX exports + an import check against Blender's reference poses.
// Run windowed with the installed desktop licence: Unity -projectPath "<PROTO 5AT>" -executeMethod Proto5ATImport.Check
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;

public class Proto5ATImport : AssetPostprocessor
{
    public const string ModelDir = "Assets/5AT/Models";
    public const string LocoFbx = ModelDir + "/5AT_loco.fbx", TenderFbx = ModelDir + "/5AT_tender.fbx";

    // Blender bakes one take, frames 0..1100: nine wheel-revolution clips (reverser +1 .. -1) and the reverser clip.
    public static readonly (string name, int first, int last, bool loop)[] Clips =
    {
        ("wheel_fwd100", 0, 72, true), ("wheel_fwd75", 100, 172, true), ("wheel_fwd50", 200, 272, true),
        ("wheel_fwd25", 300, 372, true), ("wheel_mid", 400, 472, true), ("wheel_rev25", 500, 572, true),
        ("wheel_rev50", 600, 672, true), ("wheel_rev75", 700, 772, true), ("wheel_rev100", 800, 872, true),
        ("reverser", 1000, 1100, false),
    };

    void OnPreprocessModel()
    {
        if (!assetPath.StartsWith(ModelDir)) return;
        var mi = (ModelImporter)assetImporter;
        mi.globalScale = 1f;
        mi.useFileScale = true;
        mi.importCameras = false;
        mi.importLights = false;
        mi.importBlendShapes = false;
        mi.importNormals = ModelImporterNormals.Import;
        mi.isReadable = true;                                   // CCL/colliders read meshes
        mi.meshCompression = ModelImporterMeshCompression.Off;
        mi.materialImportMode = ModelImporterMaterialImportMode.ImportStandard;
        mi.materialLocation = ModelImporterMaterialLocation.External;
        mi.materialName = ModelImporterMaterialName.BasedOnMaterialName;
        mi.materialSearch = ModelImporterMaterialSearch.Local;
        bool loco = assetPath.EndsWith("5AT_loco.fbx");
        mi.importAnimation = loco;
        mi.animationType = ModelImporterAnimationType.Generic;
        mi.avatarSetup = ModelImporterAvatarSetup.NoAvatar;
        if (loco)
        {
            mi.resampleCurves = false;
            mi.animationCompression = ModelImporterAnimationCompression.Off;   // keep Blender's exact poses
            mi.clipAnimations = Clips.Select(c => new ModelImporterClipAnimation
            {
                name = c.name, takeName = mi.defaultClipAnimations.Length > 0 ? mi.defaultClipAnimations[0].takeName : "Scene",
                firstFrame = c.first, lastFrame = c.last, loopTime = c.loop, loop = c.loop,
            }).ToArray();
        }
    }

    static readonly StringBuilder R = new StringBuilder();
    static void L(string s) { R.AppendLine(s); Debug.Log("[Proto5AT] " + s); }

    public static void Check()
    {
        int code = 0;
        try
        {
            AssetDatabase.ImportAsset(LocoFbx, ImportAssetOptions.ForceUpdate);
            AssetDatabase.ImportAsset(TenderFbx, ImportAssetOptions.ForceUpdate);
            // the Blender -> FBX -> Unity chain turns the model 180 deg about Y; a yawed parent puts it back (front = +Z)
            var locoRoot = new GameObject("loco_root"); locoRoot.transform.rotation = Quaternion.Euler(0, 180, 0);
            var tenderRoot = new GameObject("tender_root"); tenderRoot.transform.rotation = Quaternion.Euler(0, 180, 0);
            var loco = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(LocoFbx), locoRoot.transform);
            var tender = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(TenderFbx), tenderRoot.transform);
            L($"loco root '{loco.name}' rot {loco.transform.localEulerAngles} scale {loco.transform.localScale}, transforms {loco.GetComponentsInChildren<Transform>().Length}");
            L($"loco bounds {Bounds(loco)}");
            L($"tender bounds {Bounds(tender)}");
            var clips = AssetDatabase.LoadAllAssetsAtPath(LocoFbx).OfType<AnimationClip>().Where(c => !c.name.StartsWith("__preview")).ToList();
            foreach (var c in clips) L($"clip {c.name}: {c.length:F3} s, {c.frameRate} fps, loop {c.isLooping}, curves {AnimationUtility.GetCurveBindings(c).Length}");
            var mats = AssetDatabase.FindAssets("t:Material", new[] { "Assets/5AT" }).Select(AssetDatabase.GUIDToAssetPath).ToList();
            L($"materials: {mats.Count} ({string.Join(", ", mats.Select(Path.GetFileNameWithoutExtension))})");
            // reference poses
            string csv = Path.GetFullPath(Path.Combine(Application.dataPath, "../../export/export_check.csv"));
            float worstP = 0, worstA = 0; string worstWhat = "";
            foreach (var line in File.ReadAllLines(csv))
            {
                var f = line.Split(',');
                int fr = int.Parse(f[0]);
                var v = f.Skip(2).Select(x => float.Parse(x, CultureInfo.InvariantCulture)).ToArray();
                var (clip, t) = ClipAt(clips, fr);
                var tr = loco.GetComponentsInChildren<Transform>().FirstOrDefault(x => x.name == f[1]);
                if (tr == null) { L("MISSING " + f[1]); code = 1; continue; }
                if (clip != null)                                  // diagnose a frame offset between Blender and Unity
                {
                    var errs = new List<string>();
                    for (int k = -2; k <= 2; k++)
                    {
                        clip.SampleAnimation(loco, Mathf.Max(0, t + k / clip.frameRate));
                        var b0 = VB(tr);
                        errs.Add($"{k}:{Vector3.Distance(b0.center, new Vector3(v[0], v[1], v[2])) * 1000:F0}/{Vector3.Distance(b0.size, new Vector3(v[3], v[4], v[5])) * 1000:F0}");
                    }
                    if (fr == 18 || fr == 818 || fr == 1050) L($"  offsets {f[1]} @ {fr}: " + string.Join(" ", errs));
                    clip.SampleAnimation(loco, t);
                }
                if (tr.GetComponent<MeshFilter>() == null) { L("NO MESH " + f[1]); code = 1; continue; }
                var bb = VB(tr);
                float dp = Vector3.Distance(bb.center, new Vector3(v[0], v[1], v[2]));
                float da = Vector3.Distance(bb.size, new Vector3(v[3], v[4], v[5]));     // size mismatch = wrong orientation
                if (dp > worstP) { worstP = dp; worstWhat = $"{f[1]} @ {fr}"; }
                worstA = Mathf.Max(worstA, da);
                if (dp > 0.002f || da > 0.002f) L($"  pose {f[1]} @ {fr} ({clip?.name} t={t:F3}): centre off {dp * 1000:F1} mm, size off {da * 1000:F1} mm  unity c {bb.center} s {bb.size}");
            }
            L($"POSE CHECK: worst bounds-centre error {worstP * 1000:F2} mm ({worstWhat}), worst bounds-size error {worstA * 1000:F2} mm");
            if (worstP > 0.002f || worstA > 0.002f) code = 1;
        }
        catch (Exception e) { L("EXCEPTION " + e); code = 1; }
        File.WriteAllText(Path.GetFullPath(Path.Combine(Application.dataPath, "../../unity_import_check.txt")), R.ToString());
        EditorApplication.Exit(code);
    }

    static (AnimationClip, float) ClipAt(List<AnimationClip> clips, int frame)
    {
        foreach (var c in Clips)
            if (frame >= c.first && frame <= c.last)
                return (clips.FirstOrDefault(x => x.name == c.name), (frame - c.first) / clips.First(x => x.name == c.name).frameRate);
        return (null, 0);
    }

    // exact world AABB of the mesh vertices (Renderer.bounds boxes the rotated local box, too big for rotated parts)
    static Bounds VB(Transform t)
    {
        var m = t.GetComponent<MeshFilter>().sharedMesh;
        var M = t.localToWorldMatrix;
        var vs = m.vertices;
        var b = new Bounds(M.MultiplyPoint3x4(vs[0]), Vector3.zero);
        foreach (var v in vs) b.Encapsulate(M.MultiplyPoint3x4(v));
        return b;
    }

    static string Bounds(GameObject go)
    {
        var rs = go.GetComponentsInChildren<Renderer>();
        var b = rs[0].bounds;
        foreach (var r in rs) b.Encapsulate(r.bounds);
        return $"min {b.min} max {b.max} ({rs.Length} renderers)";
    }
}
