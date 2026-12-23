// Editor-only check of the installed DV buffer controller. The inactive fixture
// supplies source-template geometry and real scanner components, then calls the
// native scan-state callback directly. It does not claim automatic raycast
// acquisition, whole-game import, collisions, spring forces or save/load testing.
using System;
using System.IO;
using System.Linq;
using System.Reflection;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    static void CheckNativeBufferMotion098(GameObject authoringRoot, bool tender, Action<bool, string> check)
    {
        const BindingFlags flags = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance;
        string label = tender ? "tender rear" : "locomotive front";
        string game = @"B:\SteamLibrary\steamapps\common\Derail Valley";
        string managed = Path.Combine(game, "DerailValley_Data/Managed");
        ResolveEventHandler resolver = (sender, args) => {
            string path = Path.Combine(managed, new AssemblyName(args.Name).Name + ".dll");
            return File.Exists(path) ? Assembly.LoadFrom(path) : null;
        };
        GameObject holder = null;
        AppDomain.CurrentDomain.AssemblyResolve += resolver;
        try
        {
            var native = AppDomain.CurrentDomain.GetAssemblies().FirstOrDefault(a => a.GetName().Name == "Assembly-CSharp")
                ?? Assembly.LoadFrom(Path.Combine(managed, "Assembly-CSharp.dll"));
            Type controllerType = native.GetType("TrainBufferController", true);
            Type scannerType = native.GetType("CouplingScanner", true);
            Transform sourceRig = authoringRoot.transform.Find(tender ? "[coupler_rig_rear]" : "[coupler_rig_front]");
            if (!sourceRig) throw new InvalidOperationException(label + " has no authoring coupler rig");
            Transform sourceChain = sourceRig.Find("BuffersAndChainRig");
            if (!sourceChain) throw new InvalidOperationException(label + " has no template chain rig");
            string leftName = tender ? "Buffer_RL" : "Buffer_FL";
            string rightName = tender ? "Buffer_RR" : "Buffer_FR";
            Transform sourceLeft = sourceRig.Find(leftName), sourceRight = sourceRig.Find(rightName);
            if (!sourceLeft || !sourceRight) throw new InvalidOperationException(label + " has no template buffer pad pair");

            holder = new GameObject("5AT native buffer motion fixture 0.9.8");
            holder.SetActive(false); // No scanner coroutine, TrainCar bootstrap or automatic lifecycle.
            var own = BufferMotionRig098(holder.transform, authoringRoot.transform, sourceChain,
                sourceLeft, sourceRight, controllerType, scannerType, "source " + label);
            var other = BufferMotionRig098(holder.transform, authoringRoot.transform, sourceChain,
                sourceLeft, sourceRight, controllerType, scannerType, "opposing native buffer rig");
            Transform ownTransform = own.transform, otherTransform = other.transform;
            Transform left = (Transform)controllerType.GetField("bufferAnchorLeft").GetValue(own);
            Transform right = (Transform)controllerType.GetField("bufferAnchorRight").GetValue(own);
            Transform leftPad = (Transform)controllerType.GetField("bufferModelLeft").GetValue(own);
            Transform rightPad = (Transform)controllerType.GetField("bufferModelRight").GetValue(own);
            Component otherScanner = (Component)controllerType.GetField("couplingScanner").GetValue(other);
            float range = left.localPosition.z;
            check(range > 0.05f && range < 0.5f && Mathf.Abs(right.localPosition.z - range) < 0.00001f,
                label + " template supplies a finite equal compression stroke " + range.ToString("F3") + " m");

            controllerType.GetMethod("Awake", flags).Invoke(own, null);
            controllerType.GetMethod("Awake", flags).Invoke(other, null);
            check(leftPad.parent == left && rightPad.parent == right,
                label + " native Awake reparents both moving pads to independent compression anchors");
            check(BufferMotionNear098(left.localPosition.z, range) && BufferMotionNear098(right.localPosition.z, range),
                label + " native initialization leaves both buffers fully extended");
            Vector3 leftOffset = leftPad.localPosition, rightOffset = rightPad.localPosition;
            Quaternion ownRotation = ownTransform.rotation;
            otherTransform.rotation = ownRotation * Quaternion.Euler(0, 180, 0);
            otherTransform.position = ownTransform.position + ownTransform.forward * (range * 3);
            controllerType.GetMethod("OnScannerStateChanged", flags).Invoke(own, new object[] { otherScanner });
            controllerType.GetMethod("UpdateVisible", flags).Invoke(own, null);
            check(BufferMotionNear098(left.localPosition.z, range) && BufferMotionNear098(right.localPosition.z, range),
                label + " native visible update keeps separated buffers fully extended");

            Vector3 leftRest = leftPad.position, rightRest = rightPad.position;
            otherTransform.position = ownTransform.position + ownTransform.forward * range;
            controllerType.GetMethod("UpdateVisible", flags).Invoke(own, null);
            check(BufferMotionNear098(left.localPosition.z, range * 0.5f) && BufferMotionNear098(right.localPosition.z, range * 0.5f),
                label + " native straight contact compresses both buffers to half stroke");
            Vector3 leftTravel = leftPad.position - leftRest, rightTravel = rightPad.position - rightRest;
            check(BufferMotionNear098(Vector3.Dot(leftTravel, ownTransform.forward), -range * 0.5f)
                && BufferMotionNear098(Vector3.Dot(rightTravel, ownTransform.forward), -range * 0.5f),
                label + " actual moving pad meshes retract inward by half stroke");
            check(tender ? leftTravel.z > 0.05f && rightTravel.z > 0.05f : leftTravel.z < -0.05f && rightTravel.z < -0.05f,
                label + " compression travels in the correct car-frame direction");
            check((leftPad.localPosition - leftOffset).sqrMagnitude < 0.00000001f
                && (rightPad.localPosition - rightOffset).sqrMagnitude < 0.00000001f,
                label + " native pad mounting offsets remain fixed on their sliding anchors");

            otherTransform.rotation = ownRotation * Quaternion.Euler(0, 168, 0);
            otherTransform.position = ownTransform.position + ownTransform.forward * (range * 1.5f);
            controllerType.GetMethod("UpdateVisible", flags).Invoke(own, null);
            check(left.localPosition.z >= -0.00001f && left.localPosition.z <= range + 0.00001f
                && right.localPosition.z >= -0.00001f && right.localPosition.z <= range + 0.00001f
                && Mathf.Abs(left.localPosition.z - right.localPosition.z) > 0.05f,
                label + " native angled contact produces independent bounded left/right compression");

            otherTransform.rotation = ownRotation * Quaternion.Euler(0, 180, 0);
            otherTransform.position = ownTransform.position - ownTransform.forward * 0.1f;
            controllerType.GetMethod("UpdateVisible", flags).Invoke(own, null);
            check(BufferMotionNear098(left.localPosition.z, 0) && BufferMotionNear098(right.localPosition.z, 0),
                label + " excessive contact is clamped to full compression");

            controllerType.GetMethod("OnScannerStateChanged", flags).Invoke(own, new object[] { null });
            check(BufferMotionNear098(left.localPosition.z, range) && BufferMotionNear098(right.localPosition.z, range)
                && (leftPad.position - leftRest).sqrMagnitude < 0.00000001f
                && (rightPad.position - rightRest).sqrMagnitude < 0.00000001f,
                label + " losing scanner contact returns the real pads to their original extended positions");
            check(Quaternion.Angle(ownTransform.rotation, ownRotation) < 0.0001f,
                label + " native compression preserves the coupler rig orientation");
        }
        finally
        {
            if (holder) Object.DestroyImmediate(holder);
            AppDomain.CurrentDomain.AssemblyResolve -= resolver;
        }
    }

    static bool BufferMotionNear098(float a, float b) { return Mathf.Abs(a - b) < 0.0001f; }

    static Component BufferMotionRig098(Transform holder, Transform sourceRoot, Transform sourceChain,
        Transform sourceLeft, Transform sourceRight, Type controllerType, Type scannerType, string name)
    {
        var rig = new GameObject(name).transform;
        rig.SetParent(holder, false);
        rig.localPosition = sourceRoot.InverseTransformPoint(sourceChain.position);
        rig.localRotation = Quaternion.Inverse(sourceRoot.rotation) * sourceChain.rotation;
        Component scanner = rig.gameObject.AddComponent(scannerType);
        Component controller = rig.gameObject.AddComponent(controllerType);
        controllerType.GetField("couplingScanner").SetValue(controller, scanner);
        foreach (bool left in new[] { true, false })
        {
            Transform sourceAnchor = sourceChain.Find(left ? "buffer anchor left" : "buffer anchor right");
            if (!sourceAnchor) throw new InvalidOperationException(name + " is missing a source buffer anchor");
            var anchor = new GameObject(sourceAnchor.name).transform;
            anchor.SetParent(rig, false);
            anchor.localPosition = sourceAnchor.localPosition;
            anchor.localRotation = sourceAnchor.localRotation;
            Transform sourcePad = left ? sourceLeft : sourceRight;
            var pad = Object.Instantiate(sourcePad.gameObject, holder, false).transform;
            pad.position = sourceRoot.InverseTransformPoint(sourcePad.position);
            pad.rotation = Quaternion.Inverse(sourceRoot.rotation) * sourcePad.rotation;
            controllerType.GetField(left ? "bufferAnchorLeft" : "bufferAnchorRight").SetValue(controller, anchor);
            controllerType.GetField(left ? "bufferModelLeft" : "bufferModelRight").SetValue(controller, pad);
        }
        return controller;
    }
}
