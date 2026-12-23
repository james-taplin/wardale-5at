// Scoped authoring/export and real native-controller checks. Does not install.
using System;
using System.IO;
using System.Linq;
using System.Text;
using CCL.Types;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    public static void CheckMovingBuffers098()
    {
        string dir = Environment.GetEnvironmentVariable("PROTO_CHECK_OUT") ?? OutPath("renders/buffers098");
        string path = Environment.GetEnvironmentVariable("PROTO_REVIEW_BUNDLE");
        string baseline = Environment.GetEnvironmentVariable("PROTO_BUFFER_BASELINE");
        Directory.CreateDirectory(dir);
        int checks = 0, failures = 0;
        var report = new StringBuilder();
        Action<bool,string> check = (ok,label) => { checks++; if (!ok) failures++; report.AppendLine((ok ? "PASS " : "FAIL ") + label); };
        string sourceHash = null;
        try
        {
            if (string.IsNullOrEmpty(path) || !File.Exists(path)) throw new Exception("Exact candidate bundle required");
            sourceHash = DetailReviewHash098(path);
            report.AppendLine("Moving buffers 0.9.8 candidate SHA256: " + sourceHash);
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            SetDetailReviewLighting098();
            if (!string.IsNullOrEmpty(baseline)) CaptureBufferBundle098(baseline, dir, "before", null);
            CaptureBufferBundle098(path, dir, "after", check);
            check(DetailReviewHash098(path) == sourceHash, "candidate bundle unchanged by validation");
        }
        catch (Exception error) { failures++; report.AppendLine("EXCEPTION " + error); }
        report.AppendLine("Checks: " + checks + "; failures: " + failures);
        report.AppendLine("Native controller is exercised against controlled scanner data. Actual in-game raycast acquisition, physical shunting, sound and save/reload remain game acceptance checks. Images are Unity authoring poses, not gameplay captures.");
        File.WriteAllText(Path.Combine(dir, "moving-buffers098.txt"), report.ToString());
        if (failures == 0 && Environment.GetEnvironmentVariable("PROTO_BUFFER_DAMAGE_CHECK") == "1")
        {
            // Existing fixture executes installed CCL's actual pad transplant,
            // deferred preview deletion and native destruction/repair handler.
            CheckBufferImportLifecycle098();
            return;
        }
        EditorApplication.Exit(failures == 0 ? 0 : 1);
    }

    public static void CheckBufferImportLifecycle098()
    {
        // The Editor creator library lacks CarCouplerFeeder from the installed
        // 3.1.11 importer, so its global mapper cannot initialize here. Use the
        // existing explicit native-handler data assignment for this bounded
        // fixture; actual BufferProcessor and destruction methods still run.
        SessionState.SetBool("PROTO5AT.BufferContract098", true);
        CheckDestructionImportLifecycle();
    }

    static void CaptureBufferBundle098(string bundlePath, string dir, string prefix, Action<bool,string> check)
    {
        var bundle = AssetBundle.LoadFromFile(bundlePath);
        if (!bundle) throw new Exception("Buffer review bundle failed to load: " + bundlePath);
        try
        {
            var pack = bundle.LoadAllAssets<CustomCarPack>().Single(); pack.AfterImport();
            foreach (var car in pack.Cars)
            {
                bool tender = car.id == "PROTO5AT_tender";
                var variant = car.liveries.Single(); variant.AfterImport();
                var root = Object.Instantiate(variant.prefab);
                try
                {
                    foreach (var animator in root.GetComponentsInChildren<Animator>(true)) animator.enabled = false;
                    foreach (var ps in root.GetComponentsInChildren<ParticleSystem>(true)) ps.gameObject.SetActive(false);
                    foreach (var light in root.GetComponentsInChildren<Light>(true)) light.enabled = false;
                    foreach (var lod in root.GetComponentsInChildren<LODGroup>(true)) lod.ForceLOD(0);
                    var clean = pack.PaintSubstitutions.Single(p => p.Paint == "DVRT_New").Substitutions;
                    foreach (var renderer in root.GetComponentsInChildren<Renderer>(true))
                        renderer.sharedMaterials = renderer.sharedMaterials.Select(m => clean.FirstOrDefault(p => p.Original == m)?.Substitute ?? m).ToArray();
                    var rig = root.transform.Find(tender ? "[coupler_rig_rear]" : "[coupler_rig_front]");
                    var pads = rig.GetComponentsInChildren<MeshRenderer>(true).Where(r => r.name.StartsWith("Buffer_")).ToArray();
                    string label = tender ? "tender" : "loco";
                    if (check != null)
                    {
                        check(variant.BufferType == BufferType.Custom, label + " retains supported Custom buffer import");
                        check(pads.Length == 2 && pads.All(r => r.enabled && r.gameObject.activeInHierarchy), label + " has two visible native template pads");
                        var stems = root.transform.Find("[BufferStems]");
                        check(stems && stems.GetComponentsInChildren<MeshRenderer>(true).Length == 2, label + " has exactly two fixed template housings");
                        var inner = root.transform.Find(tender ? "[coupler_rig_front]" : "[coupler_rig_rear]");
                        check(inner.GetComponentsInChildren<MeshRenderer>(true).Where(r => r.name.StartsWith("Buffer_")).All(r => !r.enabled), label + " drawbar end has no visible buffer pads");
                        CheckNativeBufferMotion098(root, tender, check);
                    }
                    CaptureBufferView098(dir, prefix + "_" + label + "_extended.png", tender);
                    if (check != null && !tender) DetailReviewViews098(dir, "release");
                    if (check != null)
                    {
                        // A clear visualisation within native travel; the real
                        // controller motion is independently executed above.
                        foreach (var pad in pads)
                        { var p = pad.transform.localPosition; p.z -= (tender ? -1 : 1) * .20f; pad.transform.localPosition = p; }
                        CaptureBufferView098(dir, prefix + "_" + label + "_compressed.png", tender);
                    }
                }
                finally { Object.DestroyImmediate(root); }
            }
        }
        finally { bundle.Unload(true); }
    }

    static void CaptureBufferView098(string dir, string name, bool tender)
    {
        Capture(Path.Combine(dir, name), tender ? new Vector3(-3, 2.5f, -8.8f) : new Vector3(3, 2.5f, 10.5f),
            tender ? new Vector3(0, 1.1f, -5.05f) : new Vector3(0, 1.1f, 6.9f), 1.4f);
    }
}
