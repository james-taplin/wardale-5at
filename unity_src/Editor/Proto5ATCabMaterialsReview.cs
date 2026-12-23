// Cab material review on instantiated copies; no saved scene/prefab changes.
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
    public static void ReviewCabMaterials()
    {
        string dir = Environment.GetEnvironmentVariable("PROTO_CAB_REVIEW") ?? OutPath("renders/cab_materials_v1/unity_previews");
        Directory.CreateDirectory(dir);
        var report = new StringBuilder(); int code = 0, checks = 0;
        Action<bool,string> check = (ok,msg) => { checks++; report.AppendLine((ok ? "PASS " : "FAIL ") + msg); if (!ok) throw new Exception(msg); };
        try
        {
            check(PlayerSettings.colorSpace == ColorSpace.Linear, "Review uses Derail Valley Linear colour space");
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            foreach (string suffix in new[] { "_template", "_interior", "_interactables" })
            {
                string path = "Assets/_CCL_CARS/PROTO 5AT/PROTO5AT" + suffix + ".prefab";
                var asset = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                check(asset != null, "Cab source prefab " + suffix);
                var instance = Object.Instantiate(asset);
                if (suffix == "_template") { var lod = instance.transform.Find("[interior LOD]"); if (lod) lod.gameObject.SetActive(false); }
            }
            foreach (var group in Object.FindObjectsOfType<LODGroup>()) group.ForceLOD(0);
            foreach (var ps in Object.FindObjectsOfType<ParticleSystem>()) ps.gameObject.SetActive(false);
            foreach (var light in Object.FindObjectsOfType<Light>()) light.enabled = false;
            var cab = PaintAtlas("cab");
            check(cab.shader.name == "5AT/Dry Interior", "Cab retains built-in dry interior shader");
            check(!ShaderUtil.ShaderHasError(cab.shader), "Cab shader compiles without errors");
            check(cab.GetFloat("_SmoothnessLimit") > .8f, "Cab permits authored material smoothness");
            check(cab.GetTexture("_CabMicrodetail") != null && cab.GetTexture("_CabDetailMask") != null, "Fabric and carpet microdetail bound");
            var cabRenderers = Object.FindObjectsOfType<MeshRenderer>().Where(r => r.sharedMaterials.Contains(cab)).ToArray();
            check(cabRenderers.Length > 0, "Instantiated cab renderers use the reviewed material");
            var tileImporter = (TextureImporter)AssetImporter.GetAtPath(AssetDatabase.GetAssetPath(cab.GetTexture("_CabMicrodetail")));
            check(!tileImporter.sRGBTexture && tileImporter.wrapMode == TextureWrapMode.Repeat, "Linear, repeating microdetail tile");
            foreach (string mode in new[] { "albedo", "metallic", "normal" })
            {
                string path = "Assets/5AT/Textures/5AT_cab_" + mode + ".png";
                var importer = (TextureImporter)AssetImporter.GetAtPath(path);
                var image = AssetDatabase.LoadAssetAtPath<Texture2D>(path);
                check(image.width == 4096 && image.height == 4096, mode + " retains 4096 import");
                check(importer.sRGBTexture == (mode == "albedo"), mode + " colour-space binding");
                check(importer.textureType == (mode == "normal" ? TextureImporterType.NormalMap : TextureImporterType.Default), mode + " texture type");
                check(!importer.alphaIsTransparency, mode + " data alpha preserved");
            }
            var sun = new GameObject("Cab review daylight").AddComponent<Light>();
            sun.type = LightType.Directional; sun.intensity = 1.1f; sun.transform.rotation = Quaternion.Euler(38,-35,0);
            var fill = new GameObject("Cab review window fill").AddComponent<Light>();
            fill.type = LightType.Directional; fill.intensity = .30f; fill.transform.rotation = Quaternion.Euler(15,145,0);
            var lamp = new GameObject("Cab review warm lamp").AddComponent<Light>();
            lamp.type = LightType.Point; lamp.color = new Color(1,.83f,.64f); lamp.range = 5; lamp.intensity = 1.6f;
            lamp.transform.position = new Vector3(0,3.62f,-4.40f); lamp.enabled = false;
            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat;
            Action<string> views = prefix => {
                Capture(Path.Combine(dir,prefix + "_backhead.png"),new Vector3(0,2.93f,-4.65f),new Vector3(0,2.60f,-2.80f),1.20f);
                Capture(Path.Combine(dir,prefix + "_driver_seat.png"),new Vector3(-.16f,2.82f,-4.20f),new Vector3(-1.08f,2.05f,-3.42f),.48f);
                Capture(Path.Combine(dir,prefix + "_cloth_close.png"),new Vector3(-.50f,2.34f,-3.94f),new Vector3(-1.04f,1.94f,-3.45f),.16f);
                Capture(Path.Combine(dir,prefix + "_floor.png"),new Vector3(.10f,2.42f,-4.50f),new Vector3(0,1.41f,-3.55f),.69f);
                Capture(Path.Combine(dir,prefix + "_rear.png"),new Vector3(.12f,2.98f,-3.20f),new Vector3(0,2.72f,-4.94f),1.10f);
            };
            RenderSettings.ambientLight = new Color(.43f,.46f,.50f); views("4K_day");
            // Move the assembled train and camera together. Cloth must retain
            // its pattern instead of sliding through a world-space projection.
            var movedRoots = UnityEngine.SceneManagement.SceneManager.GetActiveScene().GetRootGameObjects();
            var shift = new Vector3(37.13f,2.20f,11.40f);
            foreach (var root in movedRoots) root.transform.position += shift;
            string motionPath = Path.Combine(dir,"4K_motion_cloth.png");
            Capture(motionPath,new Vector3(-.50f,2.34f,-3.94f)+shift,new Vector3(-1.04f,1.94f,-3.45f)+shift,.16f);
            foreach (var root in movedRoots) root.transform.position -= shift;
            var beforeMotion = new Texture2D(2,2);beforeMotion.LoadImage(File.ReadAllBytes(Path.Combine(dir,"4K_day_cloth_close.png")));
            var afterMotion = new Texture2D(2,2);afterMotion.LoadImage(File.ReadAllBytes(motionPath));
            double motionError=0;int motionSamples=0;
            for (int y=350;y<650;y++) for (int x=800;x<1200;x++)
            {
                Color a=beforeMotion.GetPixel(x,y),b=afterMotion.GetPixel(x,y);
                motionError+=Math.Abs(a.r-b.r)+Math.Abs(a.g-b.g)+Math.Abs(a.b-b.b);motionSamples+=3;
            }
            check(motionError/motionSamples<1.0/255,"Cloth pattern stays attached after train/camera translation (mean error " + (motionError/motionSamples*255).ToString("F3") + "/255)");
            Object.DestroyImmediate(beforeMotion);Object.DestroyImmediate(afterMotion);
            if (Environment.GetEnvironmentVariable("PROTO_CAB_DIAGNOSTICS") == "1")
            {
                var diagnostic = new Material(cab);
                foreach (var r in cabRenderers) r.sharedMaterials = r.sharedMaterials.Select(m => m == cab ? diagnostic : m).ToArray();
                Action<string> closeSeat = label => Capture(Path.Combine(dir,"diagnostic_" + label + "_seat.png"),new Vector3(-.50f,2.34f,-3.94f),new Vector3(-1.04f,1.94f,-3.45f),.16f);
                Action<string> floor = label => Capture(Path.Combine(dir,"diagnostic_" + label + "_floor.png"),new Vector3(.10f,2.42f,-4.50f),new Vector3(0,1.41f,-3.55f),.69f);
                closeSeat("baseline");
                diagnostic.SetFloat("_CabDetailStrength",0); closeSeat("no_detail"); floor("no_detail");
                diagnostic.SetFloat("_BumpScale",0); floor("flat_normal");
                diagnostic.SetFloat("_CabDetailStrength",1); diagnostic.SetFloat("_CabDetailScale",1); closeSeat("coarse_detail");
                var red = new Texture2D(1,1,TextureFormat.RGBA32,false,true); red.SetPixel(0,0,new Color(1,0,0,1));red.Apply();
                diagnostic.SetTexture("_CabDetailMask",red);closeSeat("forced_mask");
                diagnostic.mainTexture = Texture2D.whiteTexture;diagnostic.SetFloat("_CabDetailStrength",0);floor("flat_white");
                var grey = new Texture2D(1,1,TextureFormat.RGBA32,false);grey.SetPixel(0,0,new Color(.22f,.22f,.22f,1));grey.Apply();
                diagnostic.mainTexture=grey;diagnostic.SetTexture("_MetallicGlossMap",Texture2D.blackTexture);diagnostic.SetTexture("_CabDetailMask",Texture2D.blackTexture);floor("flat_grey");
                foreach (var r in cabRenderers) r.sharedMaterials = r.sharedMaterials.Select(m => m == diagnostic ? cab : m).ToArray();
                Object.DestroyImmediate(diagnostic);Object.DestroyImmediate(red);Object.DestroyImmediate(grey);
            }
            sun.enabled = false; fill.enabled = false; lamp.enabled = true;
            RenderSettings.ambientLight = new Color(.12f,.14f,.18f); views("4K_lamp");
            sun.enabled = true; fill.enabled = true; lamp.enabled = false;
            RenderSettings.ambientLight = new Color(.43f,.46f,.50f);
            var smaller = new Material(cab);
            smaller.mainTexture = SurfaceTexture("5AT_cab_albedo_2K",true,false,2048);
            smaller.SetTexture("_MetallicGlossMap",SurfaceTexture("5AT_cab_metallic_2K",false,false,2048));
            smaller.SetTexture("_BumpMap",SurfaceTexture("5AT_cab_normal_2K",false,true,2048));
            smaller.SetTexture("_CabDetailMask",SurfaceTexture("5AT_cab_detail_mask_2K",false,false,2048));
            foreach (var renderer in Object.FindObjectsOfType<MeshRenderer>())
            {
                var mats = renderer.sharedMaterials;
                for (int i = 0; i < mats.Length; i++) if (mats[i] == cab) mats[i] = smaller;
                renderer.sharedMaterials = mats;
            }
            views("2K_day");
            report.AppendLine("Checks: " + checks + "; Unity Editor renders only. In-game acceptance pending.");
            AssetDatabase.SaveAssets();
        }
        catch (Exception e) { code = 1; report.AppendLine(e.ToString()); }
        File.WriteAllText(Path.Combine(dir,"material_review_checks.txt"),report.ToString());
        EditorApplication.Exit(code);
    }
}
