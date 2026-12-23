// Source-prefab visual review only. Delayed scene creation avoids the known
// executeMethod startup lifecycle crash; no game/native simulation is started.
using System;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    public static void ReviewValveCasings()
    {
        EditorApplication.update += ValveCasingReviewUpdate;
    }

    static void ValveCasingReviewUpdate()
    {
        EditorApplication.update -= ValveCasingReviewUpdate;
        string dir = Environment.GetEnvironmentVariable("PROTO_CHECK_OUT") ?? OutPath("renders/cp59_valve_casings");
        Directory.CreateDirectory(dir); int code = 0; var report = new StringBuilder();
        try
        {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var variant = AssetDatabase.FindAssets("t:CustomCarVariant", new[] { "Assets/_CCL_CARS" })
                .Select(AssetDatabase.GUIDToAssetPath).Select(p => AssetDatabase.LoadAssetAtPath<CCL.Types.CustomCarVariant>(p))
                .Single(v => v && v.id == Loco.Id);
            var root = Object.Instantiate(variant.prefab);
            if (!root) throw new Exception("Casing review needs a successfully built source template");
            foreach (var a in root.GetComponentsInChildren<Animator>(true)) a.enabled = false;
            foreach (var p in root.GetComponentsInChildren<ParticleSystem>(true)) p.gameObject.SetActive(false);
            foreach (var l in root.GetComponentsInChildren<Light>(true)) l.enabled = false;
            var clean = AssetDatabase.LoadAssetAtPath<Material>(Work + "/DVRT_New/5AT_engine_surface.mat");
            if (!clean) throw new Exception("Clean native engine finish not found");
            foreach (var r in root.GetComponentsInChildren<MeshRenderer>(true))
                r.sharedMaterials = r.sharedMaterials.Select(m => m && m.name == clean.name ? clean : m).ToArray();
            var sun = new GameObject("Casing review sun").AddComponent<Light>(); sun.type = LightType.Directional; sun.intensity = 1.1f;
            sun.transform.rotation = Quaternion.Euler(38, 155, 0); sun.shadows = LightShadows.Soft;
            var rearFill = new GameObject("Casing review rear fill").AddComponent<Light>(); rearFill.type = LightType.Directional; rearFill.intensity = 1.0f;
            rearFill.transform.rotation = Quaternion.Euler(20, -25, 0); rearFill.shadows = LightShadows.None;
            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat; RenderSettings.ambientLight = new Color(.55f, .55f, .55f);
            var enabled = root.GetComponentsInChildren<MeshRenderer>(true).ToDictionary(r => r, r => r.enabled);
            foreach (int lod in new[] { 0, 1, 2 })
            {
                foreach (var g in root.GetComponentsInChildren<LODGroup>(true)) g.ForceLOD(lod);
                foreach (int side in new[] { -1, 1 })
                {
                    string suffix = (side < 0 ? "L" : "R") + "_LOD" + lod;
                    var target = ValvePoint(side * ValveEntryX, ValveEntryT + .03f, ValveAxisNormal);
                    var eye = ValvePoint(side * 1.35f, 3.48f, ValveAxisNormal + .05f);
                    Capture(Path.Combine(dir, "casing_context_" + suffix + ".png"), eye, target, .26f);
                    foreach (var r in enabled.Keys)
                    {
                        string path = AnimationUtility.CalculateTransformPath(r.transform, root.transform);
                        r.enabled = enabled[r] && (path.Contains("/chassis_" + (side < 0 ? "L" : "R") + "/") || path.Contains("/valve_spindle_" + (side < 0 ? "L" : "R") + "/"));
                    }
                    Capture(Path.Combine(dir, "casing_isolated_" + suffix + ".png"), eye, target, .22f);
                    foreach (var kv in enabled) kv.Key.enabled = kv.Value;
                }
            }
            report.AppendLine("PASS 12 source-prefab images: contextual and isolated valve casing/spindle, both sides, three LODs");
            report.AppendLine("CONTEXT Editor clean DVRT New materials, fixed authored initial pose; no game import, simulation or drive claimed");
            Object.DestroyImmediate(root);
        }
        catch (Exception e) { code = 1; report.AppendLine(e.ToString()); }
        File.WriteAllText(Path.Combine(dir, "visual-context.txt"), report.ToString());
        EditorApplication.Exit(code);
    }
}
