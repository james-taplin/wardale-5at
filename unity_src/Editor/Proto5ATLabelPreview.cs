// Editor-only preview of the standoff cab labels on the current prefabs, without a build.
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
    public static void PreviewCabLabels()
    {
        string dir = Environment.GetEnvironmentVariable("PROTO_CHECK_OUT"); Directory.CreateDirectory(dir);
        var log = new StringBuilder(); int code = 0;
        try
        {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            const string interiorPath = "Assets/_CCL_CARS/PROTO 5AT/PROTO5AT_interior.prefab", exteriorPath = "Assets/_CCL_CARS/PROTO 5AT/PROTO5AT_template.prefab";
            var placements = PlaceCabLabels(AssetDatabase.LoadAssetAtPath<GameObject>(interiorPath), AssetDatabase.LoadAssetAtPath<GameObject>(exteriorPath), log, false);
            var sun = new GameObject("Sun").AddComponent<Light>(); sun.type = LightType.Directional; sun.intensity = .9f;
            sun.transform.rotation = Quaternion.Euler(35, 200, 0); sun.shadows = LightShadows.Soft;
            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat; RenderSettings.ambientLight = new Color(.62f, .63f, .66f);
            var exterior = Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(exteriorPath));
            var lod = exterior.transform.Find("[interior LOD]"); if (lod) lod.gameObject.SetActive(false);
            foreach (var g in exterior.GetComponentsInChildren<LODGroup>(true)) g.ForceLOD(0);
            var interior = Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(interiorPath));
            var old = interior.transform.Find(BurnerLabelRoot); if (old) Object.DestroyImmediate(old.gameObject);
            foreach (var t in interior.transform.Find("Ancillary status").GetComponentsInChildren<Transform>(true).Where(t => t.name == "Plaque" || t.name == "Label").ToArray())
                Object.DestroyImmediate(t.gameObject);
            var art = exterior.GetComponentsInChildren<MeshFilter>(true).Single(m => m.name == "cab_instrument_art");
            RemovePrintedCabLabels(art, false);
            BuildCabLabels(Child(interior.transform, BurnerLabelRoot, Vector3.zero), placements, false);
            Capture(Path.Combine(dir, "backhead_driver_eye.png"), new Vector3(-.55f, 2.95f, -3.95f), new Vector3(-.05f, 2.55f, -2.80f), 0);
            Capture(Path.Combine(dir, "backhead_fireman_eye.png"), new Vector3(.55f, 2.95f, -3.95f), new Vector3(.15f, 2.55f, -2.80f), 0);
            Capture(Path.Combine(dir, "backhead_low.png"), new Vector3(0, 2.35f, -3.60f), new Vector3(0, 1.85f, -2.80f), 0);
            Capture(Path.Combine(dir, "backhead_top.png"), new Vector3(.10f, 3.20f, -3.45f), new Vector3(.20f, 3.30f, -2.80f), 0);
            Capture(Path.Combine(dir, "pedestal.png"), new Vector3(-.95f, 2.45f, -3.35f), new Vector3(-.38f, 2.0f, -3.15f), 0);
            Capture(Path.Combine(dir, "left_wall_switches.png"), new Vector3(-.55f, 2.55f, -3.85f), new Vector3(-1.25f, 2.35f, -3.90f), 0);
            Capture(Path.Combine(dir, "fuse_cabinet.png"), new Vector3(-.75f, 2.85f, -4.35f), new Vector3(-.90f, 2.85f, -4.93f), 0);
            // Starter glow frames over a dark window: off, starter running, ignition flash.
            var glowShader = Shader.Find("5AT/Starter Flame Glow");
            log.AppendLine("glow shader " + (glowShader && !ShaderUtil.ShaderHasError(glowShader) ? "ok" : "FAILED"));
            foreach (var (value, x) in new[] { (0f, -2f), (.6f, -1.8f), (1f, -1.6f) })
            {
                var disc = GameObject.CreatePrimitive(PrimitiveType.Quad); disc.transform.position = new Vector3(x, 6f, 0); disc.transform.localScale = Vector3.one * .15f;
                var back = GameObject.CreatePrimitive(PrimitiveType.Quad); back.transform.position = new Vector3(x, 6f, .01f); back.transform.localScale = Vector3.one * .16f;
                back.GetComponent<Renderer>().sharedMaterial = new Material(Shader.Find("Unlit/Color")) { color = new Color(.03f, .02f, .02f) };
                var m = new Material(glowShader); m.SetColor("_EmissionColor", Color.white * value); m.SetFloat("_PreviewTime", 1.3f);
                disc.GetComponent<Renderer>().sharedMaterial = m;
            }
            Capture(Path.Combine(dir, "starter_glow_off_run_flash.png"), new Vector3(-1.8f, 6f, -.45f), new Vector3(-1.8f, 6f, 0), 0);
            Capture(Path.Combine(dir, "close_oil_feed.png"), new Vector3(-.10f, 2.55f, -3.25f), new Vector3(-.10f, 2.45f, -2.80f), 0);
        }
        catch (Exception e) { code = 1; log.AppendLine("EXCEPTION " + e); }
        File.WriteAllText(Path.Combine(dir, "preview.txt"), log.ToString()); EditorApplication.Exit(code);
    }

    // Renders the cab exactly as built (no label rebuilding).
    public static void CaptureBuiltCab()
    {
        string dir = Environment.GetEnvironmentVariable("PROTO_CHECK_OUT"); Directory.CreateDirectory(dir);
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        var sun = new GameObject("Sun").AddComponent<Light>(); sun.type = LightType.Directional; sun.intensity = .9f;
        sun.transform.rotation = Quaternion.Euler(35, 200, 0); sun.shadows = LightShadows.Soft;
        RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat; RenderSettings.ambientLight = new Color(.62f, .63f, .66f);
        var exterior = Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_CCL_CARS/PROTO 5AT/PROTO5AT_template.prefab"));
        var lod = exterior.transform.Find("[interior LOD]"); if (lod) lod.gameObject.SetActive(false);
        foreach (var g in exterior.GetComponentsInChildren<LODGroup>(true)) g.ForceLOD(0);
        Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_CCL_CARS/PROTO 5AT/PROTO5AT_interior.prefab"));
        Capture(Path.Combine(dir, "built_backhead.png"), new Vector3(-.15f, 2.95f, -3.95f), new Vector3(0, 2.6f, -2.80f), 0);
        Capture(Path.Combine(dir, "built_top_manifold.png"), new Vector3(-.10f, 3.25f, -3.40f), new Vector3(0, 3.42f, -2.80f), 0);
        Capture(Path.Combine(dir, "built_low.png"), new Vector3(0, 2.35f, -3.60f), new Vector3(0, 1.85f, -2.80f), 0);
        Capture(Path.Combine(dir, "built_wall.png"), new Vector3(-.55f, 2.55f, -3.85f), new Vector3(-1.25f, 2.35f, -3.90f), 0);
        Capture(Path.Combine(dir, "built_pedestal.png"), new Vector3(-.95f, 2.45f, -3.35f), new Vector3(-.38f, 2.0f, -3.15f), 0);
        Capture(Path.Combine(dir, "built_fuses.png"), new Vector3(-.85f, 2.95f, -4.55f), new Vector3(-1.05f, 2.90f, -4.92f), 0);
        Capture(Path.Combine(dir, "built_valves_close.png"), new Vector3(-.13f, 3.70f, -3.20f), new Vector3(-.13f, 3.52f, -2.81f), 0);
        var report = new System.Text.StringBuilder();
        foreach (var n in new[] { "Control compressor", "Control lubricator", "Control dynamo" })
        {
            var t = GameObject.Find(n) ? GameObject.Find(n).transform : null;
            if (!t) { report.AppendLine(n + " missing"); continue; }
            var rs = t.GetComponentsInChildren<Renderer>(true);
            foreach (var mf in t.GetComponentsInChildren<MeshFilter>(true)) report.AppendLine("   mesh " + mf.name + " " + (mf.sharedMesh ? mf.sharedMesh.name + " v" + mf.sharedMesh.vertexCount : "null") + " bounds " + V(mf.GetComponent<Renderer>().bounds.center) + " " + V(mf.GetComponent<Renderer>().bounds.size) + " rot " + V(mf.transform.rotation.eulerAngles));
            report.AppendLine(n + " pos " + V(t.position) + " renderers " + rs.Length + " mats " + string.Join(",", rs.SelectMany(r => r.sharedMaterials).Select(m => m ? m.name : "null")) + " comps " + string.Join(",", t.GetComponents<Component>().Select(c => c.GetType().Name)));
        }
        foreach (var mf in Object.FindObjectsOfType<MeshFilter>())
        {
            if (!mf.sharedMesh || mf.transform.GetComponentInParent<Transform>().name.StartsWith("Control")) continue;
            var v = mf.sharedMesh.vertices; var tri = mf.sharedMesh.triangles; int inside = 0;
            for (int i = 0; i < tri.Length; i += 3)
            {
                bool all = true;
                for (int c = 0; c < 3; c++) { var p = mf.transform.TransformPoint(v[tri[i + c]]); all &= Mathf.Abs(p.x) < .075f && p.y > 3.43f && p.y < 3.60f && p.z > -2.90f && p.z < -2.70f; }
                if (all) inside++;
            }
            if (inside > 0) report.AppendLine("static near lubricator: " + mf.name + " (" + mf.sharedMesh.name + ") tris " + inside + " parent " + (mf.transform.parent ? mf.transform.parent.name : "-"));
        }
        File.WriteAllText(Path.Combine(dir, "controls.txt"), report.ToString());
        EditorApplication.Exit(0);
    }

    // Renders the brake cutout at both ends of its native toggle travel.
    public static void CheckCutoutSwing()
    {
        string dir = Environment.GetEnvironmentVariable("PROTO_CHECK_OUT"); Directory.CreateDirectory(dir);
        var log = new StringBuilder();
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        var sun = new GameObject("Sun").AddComponent<Light>(); sun.type = LightType.Directional; sun.transform.rotation = Quaternion.Euler(35, 200, 0);
        RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat; RenderSettings.ambientLight = new Color(.62f, .63f, .66f);
        var exterior = Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_CCL_CARS/PROTO 5AT/PROTO5AT_template.prefab"));
        var lod = exterior.transform.Find("[interior LOD]"); if (lod) lod.gameObject.SetActive(false);
        foreach (var g in exterior.GetComponentsInChildren<LODGroup>(true)) g.ForceLOD(0);
        var interior = Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_CCL_CARS/PROTO 5AT/PROTO5AT_interior.prefab"));
        var control = interior.transform.Find("Controls/Control brake_cutout");
        var proxy = control.GetComponent(T("CCL.Types.Proxies.Controls.ToggleSwitchProxy"));
        var so = new SerializedObject(proxy); var it = so.GetIterator(); it.NextVisible(true);
        while (it.NextVisible(false)) log.AppendLine(it.propertyPath + " = " + (it.propertyType == SerializedPropertyType.Vector3 ? it.vector3Value.ToString("F3") : it.propertyType == SerializedPropertyType.Float ? it.floatValue.ToString("F2") : it.propertyType.ToString()));
        Vector3 axis = so.FindProperty("jointAxis") != null ? so.FindProperty("jointAxis").vector3Value : Vector3.right;
        float min = so.FindProperty("jointLimitMin") != null ? so.FindProperty("jointLimitMin").floatValue : 0, max = so.FindProperty("jointLimitMax") != null ? so.FindProperty("jointLimitMax").floatValue : 90;
        var rest = control.localRotation;
        foreach (var (label, angle) in new[] { ("min", min), ("max", max) })
        {
            control.localRotation = rest * Quaternion.AngleAxis(angle, axis);
            var b = control.GetComponentsInChildren<Renderer>().Select(r => r.bounds).Aggregate((a, x) => { a.Encapsulate(x); return a; });
            log.AppendLine(label + " " + angle + " deg: visual bounds " + V(b.center) + " size " + V(b.size));
            Capture(Path.Combine(dir, "cutout_" + label + ".png"), new Vector3(-.80f, 2.15f, -3.30f), new Vector3(-.40f, 2.0f, -3.03f), 0);
        }
        File.WriteAllText(Path.Combine(dir, "cutout.txt"), log.ToString());
        EditorApplication.Exit(0);
    }
}
