// Native DV moving buffers. Authoring only; CCL transplants the template pads
// into its TrainBufferController. No runtime component or new dependency.
using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    const string BufferTemplate098 = "Assets/CarCreator/Prefabs/car_template.prefab";

    static void ConfigureMovingBufferTemplate098(GameObject root, bool tender)
    {
        var template = AssetDatabase.LoadAssetAtPath<GameObject>(BufferTemplate098);
        if (!template) throw new InvalidOperationException("CCL car template missing");
        var old = root.transform.Find("[BufferStems]");
        if (old) Object.DestroyImmediate(old.gameObject);
        var donor = template.transform.Find("[BufferStems]");
        if (!donor) throw new InvalidOperationException("CCL template buffer housings missing");
        var stems = Object.Instantiate(donor.gameObject, root.transform).transform;
        stems.name = "[BufferStems]";
        // Only the train-coupling end carries buffers. The coupled locomotive
        // and tender retain their existing drawbar and clearance.
        int exposed = tender ? -1 : 1;
        foreach (Transform stem in stems.Cast<Transform>().ToArray())
        {
            if (Mathf.Sign(stem.localPosition.z) != exposed)
            { Object.DestroyImmediate(stem.gameObject); continue; }
            var sourceRig = template.transform.Find(exposed > 0 ? "[coupler_rig_front]" : "[coupler_rig_rear]");
            var targetRig = root.transform.Find(sourceRig.name);
            if (!targetRig) throw new InvalidOperationException("5AT coupler rig missing: " + sourceRig.name);
            var p = stem.localPosition;
            p.z += targetRig.localPosition.z - sourceRig.localPosition.z;
            stem.localPosition = p;
            foreach (var renderer in stem.GetComponentsInChildren<MeshRenderer>(true)) renderer.enabled = true;
        }
        if (stems.childCount != 2) throw new InvalidOperationException("Exactly two exposed buffer housings required");
        foreach (int direction in new[] { 1, -1 })
        {
            var rig = root.transform.Find(direction > 0 ? "[coupler_rig_front]" : "[coupler_rig_rear]");
            if (!rig) throw new InvalidOperationException("5AT coupler rig missing");
            var pads = rig.GetComponentsInChildren<MeshRenderer>(true).Where(r => r.name.StartsWith("Buffer_")).ToArray();
            if (pads.Length != 2) throw new InvalidOperationException("CCL template requires two pad renderers per end");
            foreach (var renderer in pads) renderer.enabled = direction == exposed;
            foreach (var renderer in rig.GetComponentsInChildren<MeshRenderer>(true).Where(r => r.name.StartsWith("HookPlate"))) renderer.enabled = false;
        }
    }

    static void ApplyMovingBuffers098()
    {
        Section("Native moving buffers: locomotive front / tender rear");
        string meshFolder = Work + "/MovingBuffers098"; Folder(meshFolder);
        foreach (var car in new[] { Loco, Tender })
        {
            string path = car.Folder + "/" + car.Id + "_template.prefab";
            var root = PrefabUtility.LoadPrefabContents(path);
            try
            {
                Line(StripBakedBuffers098(root, car.Tender));
                Line(StripBakedBufferColliders098(root, car.Tender));
                ConfigureMovingBufferTemplate098(root, car.Tender);
                int index = 0;
                foreach (var filter in root.GetComponentsInChildren<MeshFilter>(true))
                    if (filter.sharedMesh && !AssetDatabase.Contains(filter.sharedMesh))
                    {
                        string asset = meshFolder + "/" + car.Id + "_buffer_clearance_" + index++ + ".asset";
                        AssetDatabase.CreateAsset(filter.sharedMesh, asset);
                    }
                foreach (var collider in root.GetComponentsInChildren<MeshCollider>(true))
                    if (collider.sharedMesh && !AssetDatabase.Contains(collider.sharedMesh))
                    {
                        string asset = meshFolder + "/" + car.Id + "_buffer_collision_" + index++ + ".asset";
                        AssetDatabase.CreateAsset(collider.sharedMesh, asset);
                    }
                PrefabUtility.SaveAsPrefabAsset(root, path);
                Line(car.Id + ": two visible CCL Buffer07 pads, two fixed template housings, Custom buffer import retained; drawbar end has no visible buffers");
            }
            finally { PrefabUtility.UnloadPrefabContents(root); }
        }
        AssetDatabase.SaveAssets();
    }
}
