using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    static void BuildOpenables(CarDef car, Transform body, Transform external, ControlsFile data)
    {
        var moved = new Dictionary<string, Transform>();
        var entries = data.animated.Where(x => x.kind == "door" || x.kind == "hatch" || x.kind == "window_slide").ToArray();
        foreach (var entry in entries.OrderBy(x => x.kind == "window_slide" ? 1 : 0))
        {
            var frame = controlFrames[entry.@object];
            Transform sourceRoot = body;
            var source = body.GetComponentsInChildren<Transform>(true).FirstOrDefault(x => x.name == entry.@object);
            if (!source) { sourceRoot = external; source = external.GetComponentsInChildren<Transform>(true).First(x => x.name == entry.@object); }
            var parent = moved.ContainsKey(frame.parent ?? "") ? moved[frame.parent] : external;
            Bounds before = BoundsOf(source.gameObject);
            var mount = Child(parent, "Openable " + entry.name, Vector3.zero);
            mount.position = Vec(frame.position) - car.Origin;
            Component control;
            Transform moving;
            if (entry.kind == "window_slide")
            {
                // Native Puller maps 0..1 onto local y=0..-2*linearLimit.
                float distance = (entry.travel[1] - entry.travel[0]) / 1000f;
                var direction = Vec(frame.linearAxis).normalized * Mathf.Sign(distance);
                mount.rotation = Quaternion.FromToRotation(Vector3.down, direction);
                moving = Child(mount, "Slider", Vector3.zero);
                var anchor = Child(mount, "Joint centre", Vector3.down * Mathf.Abs(distance) / 2);
                control = Add(moving.gameObject, "CCL.Types.Proxies.Controls.PullerProxy");
                Set(control, "useCustomConnectionAnchor", true); Set(control, "connectionAnchor", anchor);
                Set(control, "pivot", moving); Set(control, "linearLimit", Mathf.Abs(distance) / 2);
                Set(control, "useSteppedPuller", true); Set(control, "notches", 21);
            }
            else
            {
                moving = mount;
                control = Add(moving.gameObject, "CCL.Types.Proxies.Controls.LeverProxy");
                Set(control, "jointAxis", moving.InverseTransformDirection(Vec(frame.axis).normalized));
                Set(control, "jointLimitMin", Mathf.Min(entry.travel[0], entry.travel[1]));
                Set(control, "jointLimitMax", Mathf.Max(entry.travel[0], entry.travel[1]));
                Set(control, "invertDirection", entry.travel[1] < entry.travel[0]);
                Set(control, "useLimits", true); Set(control, "useSteppedJoint", true);
                Set(control, "notches", 21); Set(control, "useSpring", true);
                Set(control, "jointSpring", 60f); Set(control, "jointDamper", 10f);
                Set(control, "rigidbodyMass", 5f); Set(control, "rigidbodyDrag", 10f);
            }
            var visual = MoveVisual(sourceRoot, entry.@object, moving, car, false);
            moved[entry.@object] = moving;
            Bounds after = BoundsOf(visual.gameObject);
            if ((before.center - after.center).magnitude > .0001f || (before.size - after.size).magnitude > .0001f)
                throw new InvalidOperationException("Openable moved in closed pose: " + entry.name);
            // Mesh bounds in control space; retain a thin but usable grip over the actual panel.
            var verts = visual.GetComponentsInChildren<MeshFilter>().SelectMany(m => m.sharedMesh.vertices.Select(v => moving.InverseTransformPoint(m.transform.TransformPoint(v)))).ToArray();
            var bounds = new Bounds(verts[0], Vector3.zero); foreach (var v in verts) bounds.Encapsulate(v);
            var collider = Child(moving, "collider", bounds.center).gameObject.AddComponent<BoxCollider>();
            collider.size = Vector3.Max(bounds.size, Vector3.one * .015f);
            Set(control, "colliderGameObjects", new List<Object> { collider.gameObject });
            if (entry.kind == "door")
            {
                // Grip colliders are Interactable, which the player walks through.
                // Keep a separate solid collider on the moving panel, using CCL's
                // native layer proxy so the importer preserves Train_Walkable.
                var walkable = Child(moving, entry.name == "rear_door" ? "Rear door walkable" : "Door walkable", bounds.center).gameObject;
                var solid = walkable.AddComponent<BoxCollider>();
                solid.size = collider.size;
                var layer = Add(walkable, "CCL.Types.Proxies.InteriorNonStandardLayerProxy");
                Set(layer, "Layer", 11); // CCL.Types.DVLayer.Train_Walkable
                Set(layer, "includeChildren", false);
            }
            // Puller uses a normalized fraction; Lever uses a notch multiplier.
            Set(control, "scrollWheelHoverScroll", entry.kind == "window_slide" ? .05f : 1f);
            var area = Object.Instantiate(collider.gameObject, moving); area.name = "Interaction " + entry.name;
            area.GetComponent<BoxCollider>().isTrigger = true; area.SetActive(false);
            Set(control, "nonVrStaticInteractionArea", Add(area, "CCL.Types.Proxies.Controls.StaticInteractionAreaProxy"));
            // Cab openings affect interior weather; service lids are independently operable without opening the cab.
            if (!car.Tender && entry.name != "electrical_cabinet_door") Add(moving.gameObject, "CCL.Types.Proxies.Weather.OpenableControlProxy");
            Line($"openable {entry.name}: {entry.kind}, {entry.travel[0]}..{entry.travel[1]}, closed-pose bounds preserved");
        }
        Line($"{car.Name}: {entries.Length} moving panels; door windows retain their moving-door parent");
    }
}
