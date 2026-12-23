using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object = UnityEngine.Object;

// Inspects and renders instantiated copies only. Does not save scenes or prefabs.
public static partial class Proto5ATBuild
{
    public static void Review()
    {
        string dir = Environment.GetEnvironmentVariable("PROTO_REVIEW") ?? OutPath("build_out/review-baseline");
        Directory.CreateDirectory(dir);
        var report = new StringBuilder();
        int exitCode = 0;
        try
        {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            foreach (var c in new[] { Loco, Tender })
            {
                string folder = "Assets/_CCL_CARS/" + c.Name;
                foreach (string path in AssetDatabase.FindAssets("t:Prefab", new[] { folder }).Select(AssetDatabase.GUIDToAssetPath))
                {
                    var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                    report.AppendLine(path);
                    var all = prefab.GetComponentsInChildren<Component>(true);
                    report.AppendLine("  missing scripts=" + all.Count(x => x == null));
                    report.AppendLine("  components=" + string.Join(", ", all.Where(x => x != null && x.GetType().Namespace != null && x.GetType().Namespace.StartsWith("CCL")).GroupBy(x => x.GetType().Name).Select(x => x.Key + ":" + x.Count())));
                }
                var model = Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(folder + "/" + c.Id + "_template.prefab"));
                Vector3 assembledOrigin=c.Origin+(c.Tender?Vector3.back*TenderStandOff:Vector3.zero);
                model.transform.position = assembledOrigin;
                var interior = AssetDatabase.LoadAssetAtPath<GameObject>(folder + "/" + c.Id + "_interior.prefab");
                if (interior) { Object.Instantiate(interior).transform.position = c.Origin; var lod = model.transform.Find("[interior LOD]"); if (lod) lod.gameObject.SetActive(false); }
                var ext = AssetDatabase.LoadAssetAtPath<GameObject>(folder + "/" + c.Id + "_interactables.prefab");
                if (ext) Object.Instantiate(ext).transform.position = assembledOrigin;
            }
            CheckAssemblyFit(dir);
            var allTypes = AppDomain.CurrentDomain.GetAssemblies().Where(a => a.GetName().Name=="CCL.Types").SelectMany(a => a.GetTypes()).ToArray();
            foreach (string n in new[] { "LeverProxy", "InteractableProxy", "ControlSpecProxy", "LocoControlsReaderProxy", "BaseControlsOverriderProxy", "LocoIndicatorReaderProxy", "IndicatorGaugeProxy", "IndicatorScalerProxy", "IndicatorPortReaderProxy", "IndicatorBrakeReservoirReaderProxy", "HandbrakeFeederProxy", "HandWheelProxy", "InteriorControlsManagerProxy", "WheelRotationViaAnimationProxy", "BogieType", "BufferType" })
            {
                var type = allTypes.FirstOrDefault(t => t.Name == n);
                report.AppendLine("\nTYPE " + (type == null ? n + " MISSING" : type.FullName));
                if (type == null) continue;
                if (type.IsEnum) { report.AppendLine(string.Join(", ", Enum.GetNames(type).Select(x => x + "=" + Convert.ToInt32(Enum.Parse(type, x))))); continue; }
                for (var t = type; t != null && t.Namespace != "UnityEngine"; t = t.BaseType)
                    foreach (var f in t.GetFields(BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.DeclaredOnly))
                        if (f.IsPublic || f.GetCustomAttributes(typeof(SerializeField), false).Any()) report.AppendLine("  " + f.FieldType.Name + " " + f.Name);
            }
            foreach (var ps in Object.FindObjectsOfType<ParticleSystem>()) ps.gameObject.SetActive(false);
            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat;
            RenderSettings.ambientLight = new Color(0.6f, 0.62f, 0.66f);
            var light = new GameObject("Review key").AddComponent<Light>();
            light.type = LightType.Directional; light.intensity = 1.3f;
            light.transform.rotation = Quaternion.Euler(45, -35, 0);
            var fill = new GameObject("Review fill").AddComponent<Light>();
            fill.type = LightType.Directional; fill.intensity = 0.5f;
            fill.transform.rotation = Quaternion.Euler(25, 150, 0);
            var lodGroups = Object.FindObjectsOfType<LODGroup>();
            ReviewPerformance(dir);
            foreach (var group in lodGroups) group.ForceLOD(0);
            Capture(Path.Combine(dir,"side_window_seals.png"),new Vector3(.25f,2.85f,-4.55f),new Vector3(1.28f,2.83f,-3.80f),.52f);
            Capture(Path.Combine(dir,"drawbar_clearance.png"),new Vector3(2.25f,1.5f,-5.22f),new Vector3(0,1.16f,-5.22f),.65f);
            for (int level = 0; level < 3; level++)
            {
                foreach (var group in lodGroups) group.ForceLOD(level);
                Capture(Path.Combine(dir, "lod" + level + "_train.png"), new Vector3(20, 10, 22), new Vector3(0, 1.7f, -3.5f), 8);
                Capture(Path.Combine(dir, "lod" + level + "_profile.png"), new Vector3(28, 4.8f, -3.5f), new Vector3(0, 1.6f, -3.5f), 8);
            }
            foreach (var group in lodGroups) group.ForceLOD(0);
            // Editor-only CCL socket placement stand-ins. The pack contains markers;
            // the importer substitutes the real BE2 fitting in game.
            var chargePreview = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/CarCreator/Prefabs/[charge be2].prefab");
            foreach (var marker in Object.FindObjectsOfType<Transform>().Where(t => t.name == "[charge be2]").ToArray())
                if (chargePreview) Object.Instantiate(chargePreview, marker).name = "Review-only charge-port placement";
            Capture(Path.Combine(dir,"socket_mount.png"),new Vector3(2.6f,.78f,-3.65f),new Vector3(1.12f,1.15f,-4.435f),.43f);
            Capture(Path.Combine(dir, "loco_charging_access.png"), new Vector3(4.7f, 1.75f, -3.8f), new Vector3(1.22f, 1.025f, -4.435f), .78f);
            Capture(Path.Combine(dir, "tender_service_closed.png"), new Vector3(5.5f, 2.1f, -8.4f), new Vector3(1.2f, .75f, -9.06f), .95f);
            var serviceDoors = Object.FindObjectsOfType<Transform>().Where(t => t.name.StartsWith("Openable battery_door_")).ToArray();
            foreach (var door in serviceDoors)
            {
                var lever = door.GetComponent(T("CCL.Types.Proxies.Controls.LeverProxy"));
                float angle = Get<float>(lever, "jointLimitMin") + Get<float>(lever, "jointLimitMax");
                door.localRotation = Quaternion.AngleAxis(angle, Get<Vector3>(lever, "jointAxis"));
            }
            Capture(Path.Combine(dir, "tender_service_open.png"), new Vector3(5.5f, 2.1f, -8.4f), new Vector3(1.2f, .75f, -9.06f), .95f);
            foreach (var door in serviceDoors) door.localRotation = Quaternion.identity;
            Capture(Path.Combine(dir, "train_front.png"), new Vector3(20, 10, 22), new Vector3(0, 1.7f, -3.5f), 8);
            Capture(Path.Combine(dir, "train_side.png"), new Vector3(28, 4.8f, -3.5f), new Vector3(0, 1.6f, -3.5f), 8);
            Capture(Path.Combine(dir, "streamline_front.png"), new Vector3(12, 6, 16), new Vector3(0, 2.05f, 1.0f), 4.25f);
            Capture(Path.Combine(dir, "front_detail.png"), new Vector3(5.3f, 3.1f, 11.8f), new Vector3(0, 1.95f, 5.2f), 2.25f);
            Capture(Path.Combine(dir, "front_steps.png"), new Vector3(4.6f, 2.25f, 8.5f), new Vector3(1, 1.35f, 6.0f), 1.0f);
            ReviewLightMode("Full");
            Capture(Path.Combine(dir, "front_lights_white.png"), new Vector3(5.3f, 3.1f, 11.8f), new Vector3(0, 1.95f, 5.2f), 2.25f);
            ReviewLightMode("Red");
            Capture(Path.Combine(dir, "front_lights_red.png"), new Vector3(5.3f, 3.1f, 11.8f), new Vector3(0, 1.95f, 5.2f), 2.25f);
            ReviewLightMode("");
            Capture(Path.Combine(dir, "boiler_transition.png"), new Vector3(5.5f, 5.1f, 6.5f), new Vector3(0, 2.95f, 3.7f), 1.75f);
            Capture(Path.Combine(dir, "chimney_inside.png"), new Vector3(1.2f, 5.6f, 5.9f), new Vector3(0, 3.8f, 5.118f), .85f);
            Capture(Path.Combine(dir, "cab_roof_join.png"), new Vector3(5, 5.9f, -1.5f), new Vector3(0, 3.15f, -3.55f), 2.1f);
            Capture(Path.Combine(dir, "tender_rear.png"), new Vector3(5, 5.3f, -17.5f), new Vector3(0, 1.95f, -12.8f), 2.65f);
            Capture(Path.Combine(dir, "whistle_detail.png"), new Vector3(.8f, 4.35f, -.95f), new Vector3(0, 3.82f, -1.58f), .36f);
            Capture(Path.Combine(dir, "cab.png"), new Vector3(-0.4f, 2.85f, -4.8f), new Vector3(0, 2.5f, -2.45f), 0);
            Capture(Path.Combine(dir,"cab_floor.png"),new Vector3(0,2.85f,-4.6f),new Vector3(0,1.4f,-3.25f),0);
            Capture(Path.Combine(dir,"cab_rear_closed.png"),new Vector3(0,2.55f,-3.3f),new Vector3(0,2.5f,-5.0f),0);
            Capture(Path.Combine(dir,"door_closed_fit.png"),new Vector3(2.8f,2.4f,-4.1f),new Vector3(1.3f,2.2f,-4.435f),.85f);
            var proofDoor=Object.FindObjectsOfType<Transform>().Single(x=>x.name=="Openable door_R");
            var proofLever=proofDoor.GetComponent(T("CCL.Types.Proxies.Controls.LeverProxy"));
            proofDoor.localRotation=Quaternion.AngleAxis(90,Get<Vector3>(proofLever,"jointAxis"));
            Capture(Path.Combine(dir,"door_fixed_glass_open.png"),new Vector3(2.8f,2.5f,-5.8f),new Vector3(1.3f,2.25f,-4.435f),1.0f);
            proofDoor.localRotation=Quaternion.identity;
            ReviewInstrumentArtwork(dir, report);
            Capture(Path.Combine(dir, "tender_front.png"), new Vector3(4.6f, 4.4f, -4.7f), new Vector3(0, 2.1f, -6.5f), 3.6f);
            // Gold shapes show native-cup clearance envelopes, not replacement cup art.
            var oilMarkers = new GameObject("Review-only oil cup envelopes");
            var gold = new Material(Shader.Find("Standard")); gold.color = new Color(1f, .67f, .1f);
            foreach (var provider in Object.FindObjectsOfType<Transform>().Where(x => OilTags.Contains(x.name) && x.parent.name.StartsWith("coupling_rod")))
            {
                var marker = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
                marker.transform.SetParent(oilMarkers.transform, false);
                marker.transform.position = provider.position + Vector3.up * .045f;
                marker.transform.localScale = new Vector3(.07f, .045f, .07f);
                marker.GetComponent<MeshRenderer>().sharedMaterial = gold;
            }
            Capture(Path.Combine(dir, "oil_positions_right.png"), new Vector3(7.5f, 2.6f, -.5f), new Vector3(.8f, 1.05f, -.5f), 1.95f);
            Capture(Path.Combine(dir, "oil_positions_left.png"), new Vector3(-7.5f, 2.6f, .5f), new Vector3(-.8f, 1.05f, .1f), 1.95f);
            Capture(Path.Combine(dir, "oil_seat_closeup.png"), new Vector3(2f, 1.8f, -1.1f), new Vector3(.9f, 1.10f, -.4f), .40f);
            Object.DestroyImmediate(oilMarkers); Object.DestroyImmediate(gold);
            foreach (var ctrl in Object.FindObjectsOfType<Transform>().Where(x => x.name.StartsWith("Openable ")).ToArray())
            {
                var lever = ctrl.GetComponent(T("CCL.Types.Proxies.Controls.LeverProxy"));
                if (lever)
                {
                    float min = Get<float>(lever, "jointLimitMin"), max = Get<float>(lever, "jointLimitMax");
                    ctrl.localRotation *= Quaternion.AngleAxis(Mathf.Abs(min) > Mathf.Abs(max) ? min : max, Get<Vector3>(lever, "jointAxis"));
                }
                else
                {
                    var slider = ctrl.GetComponentInChildren(T("CCL.Types.Proxies.Controls.PullerProxy"));
                    if (slider) slider.transform.localPosition = Vector3.down * 2 * Get<float>(slider, "linearLimit");
                }
            }
            Capture(Path.Combine(dir, "cab_open.png"), new Vector3(4.2f, 4.4f, -6.3f), new Vector3(0, 2.5f, -3.5f), 2.5f);
            Capture(Path.Combine(dir, "cab_inside_open.png"), new Vector3(-0.4f, 2.85f, -4.8f), new Vector3(0, 2.5f, -2.45f), 0);
            Capture(Path.Combine(dir, "electrical_cabinet_open.png"), new Vector3(-.88f, 2.90f, -3.8f), new Vector3(-.88f, 2.90f, -4.97f), .43f);
            Capture(Path.Combine(dir, "roof_hatch_open.png"), new Vector3(1.55f, 5.25f, -4.8f), new Vector3(0, 3.85f, -3.7f), .95f);
            Capture(Path.Combine(dir, "roof_hatch_inside.png"), new Vector3(.22f, 2.65f, -4.18f), new Vector3(0, 3.9f, -3.65f), 0);
            Capture(Path.Combine(dir, "roof_hatch_hinges.png"), new Vector3(1.15f, 4.4f, -3.0f), new Vector3(0, 3.87f, -3.25f), .65f);
            Capture(Path.Combine(dir, "roof_hatch_side.png"), new Vector3(3f, 4.35f, -3.55f), new Vector3(0, 3.95f, -3.6f), .8f);
            // Hide the engine only for a clear view into the tender's front vestibule.
            foreach (var root in UnityEngine.SceneManagement.SceneManager.GetActiveScene().GetRootGameObjects())
                if (root.name.StartsWith("PROTO5AT_") && !root.name.StartsWith("PROTO5AT_tender")) root.SetActive(false);
            Capture(Path.Combine(dir, "tender_handbrake.png"), new Vector3(-1.8f, 3.5f, -3.1f), new Vector3(0.15f, 2.25f, -5.65f), 1.6f);
            Capture(Path.Combine(dir,"tender_master_valve.png"),new Vector3(.15f,2.6f,-5.22f),new Vector3(-.1f,2.15f,-6.1f),0);
            Capture(Path.Combine(dir, "tender_filler_open.png"), new Vector3(5, 3.1f, -3.6f), new Vector3(.7f, 1.65f, -5.9f), 1.35f);
            Capture(Path.Combine(dir, "tender_climbing_well.png"), new Vector3(.3f,5.2f,-4.9f), new Vector3(-.10f,2.7f,-5.65f),1.35f);
            Capture(Path.Combine(dir, "tender_rear_ladders.png"), new Vector3(3.8f,3.6f,-18f), new Vector3(0,1.85f,-14.15f),2.0f);
        }
        catch (Exception e) { report.AppendLine(e.ToString()); exitCode = 1; }
        File.WriteAllText(Path.Combine(dir, "review.txt"), report.ToString());
        EditorApplication.Exit(exitCode);
    }

    static void Capture(string file, Vector3 pos, Vector3 target, float ortho)
    {
        var cam = new GameObject("Review camera").AddComponent<Camera>();
        cam.transform.position = pos; cam.transform.LookAt(target);
        cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = new Color(0.15f, 0.17f, 0.2f);
        cam.nearClipPlane = 0.03f; cam.farClipPlane = 150; cam.fieldOfView = 75;
        cam.orthographic = ortho > 0; cam.orthographicSize = ortho;
        var rt = new RenderTexture(1600, 1000, 24);
        cam.targetTexture = rt; cam.Render();
        RenderTexture.active = rt;
        var img = new Texture2D(rt.width, rt.height, TextureFormat.RGB24, false);
        img.ReadPixels(new Rect(0, 0, rt.width, rt.height), 0, 0); img.Apply();
        File.WriteAllBytes(file, img.EncodeToPNG());
        RenderTexture.active = null; cam.targetTexture = null;
        Object.DestroyImmediate(img); rt.Release(); Object.DestroyImmediate(rt); Object.DestroyImmediate(cam.gameObject);
    }

    static void ReviewLightMode(string mode)
    {
        // Pose the saved native proxies for an editor-only visual preview; this is not a runtime test.
        foreach (var root in UnityEngine.SceneManagement.SceneManager.GetActiveScene().GetRootGameObjects())
        foreach (var sub in root.GetComponentsInChildren(T(LightsPrefix + "HeadlightsSubControllerStandardProxy"), true))
        {
            bool on = sub.name == mode;
            foreach (var head in sub.GetComponentsInChildren(T(LightsPrefix + "HeadlightProxy"), true))
            {
                var so = new SerializedObject(head);
                var optic = so.FindProperty("glare").objectReferenceValue as GameObject;
                if (optic) { optic.SetActive(on); var glare = optic.transform.Find("Glare"); if (glare) glare.gameObject.SetActive(false); }
                var renderer = so.FindProperty("headlightRenderer").objectReferenceValue as Renderer;
                if (renderer) renderer.sharedMaterial = so.FindProperty(on ? "emissionMaterialLit" : "emissionMaterialUnlit").objectReferenceValue as Material;
            }
            foreach (var light in sub.GetComponentsInChildren<Light>(true)) light.enabled = on;
        }
    }
}
