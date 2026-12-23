using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    [Serializable] class WindowData { public string name; public float[] size_m; }
    [Serializable] class WindowFile { public WindowData[] windows; }
    static void BuildWipers(CarDef car, GameObject root)
    {
        if (car.Tender) return;
        const string wp = "CCL.Types.Proxies.Weather.";
        var frames = JsonUtility.FromJson<FramesFile>(File.ReadAllText(OutPath("export/control_frames.json"))).frames.ToDictionary(x => x.name);
        var windows = JsonUtility.FromJson<WindowFile>(File.ReadAllText(OutPath("renders/finish_v1/controls.json"))).windows;
        var body = root.transform.Find("Model/5AT/engine");
        var assembly = Child(root.transform, "5AT wipers", Vector3.zero);
        var controller = Add(assembly.gameObject, wp + "WiperControllerProxy");
        Set(controller, "speeds", new List<float> { 0, 1, 1, 2 });
        Set(controller, "timeBetweenWipes", new List<float> { 0, 3, 0, 0 });
        var input = Add(assembly.gameObject, wp + "WipersSimControlInputProxy");
        Set(input, "controlId", "fiveATWipers.EXT_IN"); Set(input, "powerFuseId", "fiveATAux.OUT"); Set(input, "wiperController", controller);
        var drivers = new List<Object>();
        foreach (string side in new[] { "L", "R" })
        {
            var source = body.GetComponentsInChildren<Transform>(true).Single(x => x.name == "wiper_" + side);
            var frame = frames[source.name];
            var bladeStart = source.Find(source.name + "_start"); var bladeEnd = source.Find(source.name + "_end");
            Vector3 up = (source.position - (bladeStart.position + bladeEnd.position) * .5f).normalized;
            var driverTr = Child(assembly, "Wiper driver " + side, Vec(frame.position));
            driverTr.rotation = Quaternion.LookRotation(Vec(frame.axis).normalized, up);
            var rotor = Child(driverTr, "Wiper rotor " + side, Vector3.zero);
            var visual = MoveVisual(body, source.name, rotor, car, false);
            var wiper = Add(rotor.gameObject, wp + "WiperProxy");
            Set(wiper, "start", visual.Find("wiper_" + side + "_start")); Set(wiper, "end", visual.Find("wiper_" + side + "_end"));
            // Native driver sweeps from its initial rotation to initial + maxAngle.
            rotor.localRotation = Quaternion.Euler(0, 0, -11);
            var driver = Add(driverTr.gameObject, wp + "RotaryWiperDriverProxy");
            Set(driver, "rotationaryTransforms", new List<Object> { rotor }); Set(driver, "wiper", wiper); Set(driver, "maxAngle", 22f);
            drivers.Add(driver);
            var anchor = body.GetComponentsInChildren<Transform>(true).Single(x => x.name == "window_front_" + side);
            var wt = Child(assembly, "Rain window " + side, anchor.position); wt.rotation = driverTr.rotation;
            var window = Add(wt.gameObject, wp + "WindowProxy");
            var size = windows.Single(x => x.name == anchor.name).size_m;
            Set(window, "sizeInMeters", new Vector2(size[0], size[1])); Set(window, "simulate", true); Set(window, "useBakedUVs", false);
            var renderer = body.GetComponentsInChildren<MeshRenderer>(true).Single(x => x.name == "cab_front_window_" + side);
            var glass = SplitWindowGlass(renderer, side);
            Set(window, "visuals", new List<Object> { glass }); Set(window, "wipers", new List<Object> { wiper });
            // Native Window.Awake registers itself with the wiper; do not pre-add it twice.
            window.GetType().GetMethod("CreateWindowEdges", BF).Invoke(window, null);
        }
        Set(controller, "wiperDrivers", drivers);
        Line("two native 22-degree wipers: off / intermittent / slow / fast; isolated glass renderers use native rain materials");
    }

    static MeshRenderer SplitWindowGlass(MeshRenderer original, string side)
    {
        var source = original.GetComponent<MeshFilter>().sharedMesh;
        int index = Array.FindIndex(original.sharedMaterials, x => x && x.name == "glass");
        if (index < 0) throw new InvalidOperationException("No glass submesh on " + original.name);
        var glassMesh = Object.Instantiate(source); glassMesh.name = "5AT front glass " + side;
        var triangles = source.GetTriangles(index); glassMesh.subMeshCount = 1; glassMesh.SetTriangles(triangles, 0); glassMesh.RecalculateBounds();
        var frameMesh = Object.Instantiate(source); frameMesh.name = "5AT front window frame " + side;
        frameMesh.SetTriangles(new int[0], index); frameMesh.RecalculateBounds();
        const string folder = "Assets/5AT/Electrical"; Folder(folder);
        foreach (var mesh in new[] { glassMesh, frameMesh })
        {
            string path = folder + "/" + mesh.name + ".asset";
            if (AssetDatabase.LoadAssetAtPath<Mesh>(path)) AssetDatabase.DeleteAsset(path);
            AssetDatabase.CreateAsset(mesh, path);
        }
        original.GetComponent<MeshFilter>().sharedMesh = frameMesh;
        var glass = Child(original.transform, "Rain glass " + side, Vector3.zero);
        glass.gameObject.AddComponent<MeshFilter>().sharedMesh = glassMesh;
        var renderer = glass.gameObject.AddComponent<MeshRenderer>(); renderer.sharedMaterial = original.sharedMaterials[index];
        renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        return renderer;
    }

    static void BuildBuzzer(Transform sound)
    {
        const string folder = "Assets/5AT/Electrical"; Folder(folder);
        const string clipPath = folder + "/5AT_buzzer.wav";
        // Repeating half-second pulse, half-second silence with click-free ramps.
        int rate = 22050, samples = rate;
        using (var writer = new BinaryWriter(File.Create(clipPath)))
        {
            writer.Write(System.Text.Encoding.ASCII.GetBytes("RIFF")); writer.Write(36 + samples * 2);
            writer.Write(System.Text.Encoding.ASCII.GetBytes("WAVEfmt ")); writer.Write(16); writer.Write((short)1); writer.Write((short)1);
            writer.Write(rate); writer.Write(rate * 2); writer.Write((short)2); writer.Write((short)16);
            writer.Write(System.Text.Encoding.ASCII.GetBytes("data")); writer.Write(samples * 2);
            for (int i = 0; i < samples; i++)
            {
                double phase = 2 * Math.PI * i / rate;
                double t=(double)i/rate;
                double envelope=t<.5 ? Math.Min(1,Math.Min(t/.012,(.5-t)/.012)) : 0;
                writer.Write((short)(12000 * envelope * (Math.Sin(650 * phase) + .25 * Math.Sin(1300 * phase))));
            }
        }
        AssetDatabase.ImportAsset(clipPath, ImportAssetOptions.ForceSynchronousImport);
        var root = Child(sound, "Electrical warning buzzer", new Vector3(-.9f, 2.6f, -3.2f));
        var audio = Add(root.gameObject, "CCL.Types.Proxies.Audio.LayeredAudioProxy");
        Set(audio, "masterVolume", .55f); Set(audio, "randomizeStartTime", false);
        audio.GetType().GetMethod("AddLayer").Invoke(audio, null);
        var layer = root.GetComponentInChildren(T("CCL.Types.Proxies.Audio.AudioLayerProxy"));
        Set(layer, "name", "Intermittent warning tone"); Set(layer, "volumeCurve", AnimationCurve.Linear(0, 0, 1, 1));
        var source = layer.GetComponent<AudioSource>(); source.clip = AssetDatabase.LoadAssetAtPath<AudioClip>(clipPath);
        source.loop = true; source.minDistance = 2; source.maxDistance = 70;
        var reader = Add(root.gameObject, "CCL.Types.Proxies.Audio.LayeredAudioPortReaderProxy");
        Set(reader, "portId", "bell.BELL_NORMALIZED"); Set(reader, "updateType", 1);
    }
}
