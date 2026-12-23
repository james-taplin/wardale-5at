using System;
using System.Linq;
using UnityEngine;

public static partial class Proto5ATBuild
{
    // Native PitStop detects the MainTriggerCollider tag, supplied by CCL's
    // ServiceCollider.Start. BuildColliders replaces the wizard's tagged box,
    // so retain service identity explicitly on the existing collision volume.
    static void BuildNativeServiceAccess(CarDef car, GameObject root)
    {
        var collision = root.transform.Find("[colliders]/[collision]");
        var body = collision ? collision.GetComponentsInChildren<BoxCollider>(true)
            .Where(c => c.enabled && !c.isTrigger)
            .OrderByDescending(c => c.size.x * c.size.y * c.size.z).FirstOrDefault() : null;
        if (!body) throw new InvalidOperationException(car.Id + " has no existing collision box for native servicing");
        if (!body.GetComponent(T("CCL.Types.Components.ServiceCollider")))
            Add(body.gameObject, "CCL.Types.Components.ServiceCollider");

        if (car.Tender)
        {
            // Fixed water-crane target inside the rear-deck filler coaming.
            // tender.py: opening x +/-330 mm, u -12470..-13630 mm;
            // visible water plane 3188..3189 mm and lids start at 3191 mm.
            // A trigger on Laser_Pointer_Target participates in native filling
            // without adding walking, item, gadget or rigid-body obstruction.
            // Native water alignment checks this layer only: lid state does
            // not interlock service flow, matching the existing CCL example.
            var target = Child(root.transform, "[5AT water service receiver]",
                new Vector3(0f, 3.180f, -13.050f) - car.Origin).gameObject;
            var box = target.AddComponent<BoxCollider>();
            box.isTrigger = true; box.size = new Vector3(.64f, .016f, 1.14f);
            var layer = Add(target, "CCL.Types.Proxies.InteriorNonStandardLayerProxy");
            Set(layer, "Layer", 15); Set(layer, "includeChildren", false);
            var receiver = Add(target, "CCL.Types.Proxies.Resources.LocoResourceReceiverProxy");
            Set(receiver, "resourceType", 20); // BaseResourceType.Water.
        }
        Line(car.Id + ": native ServiceCollider on existing body box" +
            (car.Tender ? "; rear-deck water-crane receiver" : "; native station sand service uses existing sand container"));
    }

    static void ValidateNativeServiceAccess(CarDef car, GameObject root, Action<bool, string> check)
    {
        var service = root.GetComponentsInChildren(T("CCL.Types.Components.ServiceCollider"), true);
        check(service.Length == 1, car.Id + " exactly one native service detector");
        foreach (var component in service)
        {
            var box = component.GetComponent<BoxCollider>();
            check(box && box.enabled && !box.isTrigger &&
                box.transform.parent == root.transform.Find("[colliders]/[collision]"),
                car.Id + " service tag attaches to existing physical collision box");
        }
        var receivers = root.GetComponentsInChildren(T("CCL.Types.Proxies.Resources.LocoResourceReceiverProxy"), true)
            .Where(c => Get<int>(c, "resourceType") == 20).ToArray();
        check(receivers.Length == (car.Tender ? 1 : 0), car.Id + " water receiver belongs to tender only");
        foreach (var receiver in receivers)
        {
            var box = receiver.GetComponent<BoxCollider>();
            var layer = receiver.GetComponent(T("CCL.Types.Proxies.InteriorNonStandardLayerProxy"));
            check(box && box.enabled && box.isTrigger && layer && Get<int>(layer, "Layer") == 15,
                car.Id + " water target uses native laser layer and nonblocking trigger");
            var position = receiver.transform.localPosition + car.Origin;
            check((position - new Vector3(0f, 3.180f, -13.050f)).sqrMagnitude < .000001f &&
                box && (box.size - new Vector3(.64f, .016f, 1.14f)).sqrMagnitude < .000001f,
                car.Id + " water target lies inside existing filler coaming below lids");
        }
        // These direct-root markers are replaced with native PlugSocket prefabs
        // by installed CCL, not LocoResourceReceiver proxies. Their local +Y is
        // the outward mating axis for the existing native hose/cable trigger.
        foreach (string marker in new[] { "[charge be2]", "[fuel de2]" })
        {
            var sockets = root.transform.Cast<Transform>().Where(t => t.name == marker).ToArray();
            check(sockets.Length == (car.Tender ? 2 : 0),
                car.Id + " native direct-root socket marker count " + marker);
            foreach (var socket in sockets)
            {
                float side = Mathf.Sign(socket.localPosition.x);
                check(Vector3.Dot(socket.up, Vector3.right * side) > .999f && socket.localScale == Vector3.one,
                    car.Id + " socket mating axis faces outward at native scale " + marker + " " + side);
            }
        }
    }

    static void BuildChargeSockets(CarDef car, GameObject root)
    {
        // Charging access is tender-only; native resource sharing is unchanged.
        if (!car.Tender) { Line("Locomotive charge ports omitted; use tender access"); return; }
        foreach (int side in new[] { -1, 1 })
        {
            Vector3 position = new Vector3(side * 1.10f, .74f, -9.06f);
            var socket = Child(root.transform, "[charge be2]", position - car.Origin);
            socket.localRotation = Quaternion.FromToRotation(Vector3.up, Vector3.right * side);
        }
        Line("Two native charge sockets recessed behind tender forward battery doors");
    }

    static void ValidateServiceSockets(CarDef car, GameObject root, GameObject external, Action<bool, string> check)
    {
        var sockets = root.transform.Cast<Transform>().Where(t => t.name == "[charge be2]").ToArray();
        check(sockets.Length == (car.Tender ? 2 : 0), car.Id + " tender-only native charge access");
        foreach (var s in sockets)
        {
            int side = s.localPosition.x > 0 ? 1 : -1;
            Vector3 p = s.localPosition + car.Origin;
            check(Vector3.Dot(s.up, Vector3.right * side) > .999f, "charge socket faces outward");
            if (car.Tender)
            {
                var door = external.transform.Find("Openable battery_door_" + (side > 0 ? "RF" : "LF"));
                check(door != null, "tender socket has an opening battery door");
                if (door != null)
                {
                    var b = BoundsOf(door.gameObject);
                    check(b.Contains(new Vector3(b.center.x, s.position.y, s.position.z)) && Mathf.Abs(p.x) < 1.20f,
                        "tender socket projects inside closed door and is recessed");
                }
            }
        }
    }
}
