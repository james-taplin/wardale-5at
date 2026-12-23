using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    // Index order is a save-data contract: left front/middle/rear, then right.
    static readonly string[] OilTags = { "5AT_Oil_L_F", "5AT_Oil_L_M", "5AT_Oil_L_R", "5AT_Oil_R_F", "5AT_Oil_R_M", "5AT_Oil_R_R" };

    static void BuildRodOilCups(GameObject exterior, GameObject external, Transform body)
    {
        var oil = exterior.GetComponentInChildren(T("CCL.Types.Proxies.Simulation.Steam.ManualOilingPointsDefinitionProxy"), true);
        if (!oil) throw new InvalidOperationException("Missing manual oiling simulation");
        Set(oil, "OilingPointCount", 6);
        oil.GetType().GetMethod("OnValidate", BF).Invoke(oil, null);
        var holder = Child(external.transform, "ManualOilingPoints", Vector3.zero);
        int index = 0;
        foreach (string side in new[] { "L", "R" })
        foreach (var end in new[] { ("front", 2.134f), ("rear", 0f), ("rear", -2.578f) })
        {
            string tag = OilTags[index++];
            var rod = body.GetComponentsInChildren<Transform>().Single(x => x.name == "coupling_rod_" + end.Item1 + "_" + side);
            // Rods translate without rotating. Their object origin is the driving crankpin.
            float bearingPlane=end.Item1=="rear"?.920f:.900f;
            var rayOrigin = new Vector3((side == "L" ? -1 : 1)*bearingPlane, 3f, rod.position.z + end.Item2);
            var mesh = rod.GetComponent<MeshFilter>().sharedMesh;
            var surface = rod.gameObject.AddComponent<MeshCollider>(); surface.sharedMesh = mesh;
            Physics.SyncTransforms();
            if (!surface.Raycast(new Ray(rayOrigin, Vector3.down), out var hit, 3f))
                throw new InvalidOperationException("No bearing top beneath " + tag + " at " + rayOrigin);
            Object.DestroyImmediate(surface);
            // A flat 80 mm seat bridges the crown of the circular bearing. Its
            // lower 16 mm intersects the bearing; the cup rests 4 mm above the crown.
            var pad = GameObject.CreatePrimitive(PrimitiveType.Cube);
            pad.name = "Oil seat " + tag;
            Object.DestroyImmediate(pad.GetComponent<Collider>());
            pad.transform.SetParent(rod, true);
            pad.transform.SetPositionAndRotation(hit.point - Vector3.up * .006f, Quaternion.identity);
            pad.transform.localScale = new Vector3(.08f / rod.lossyScale.x, .02f / rod.lossyScale.y, .08f / rod.lossyScale.z);
            pad.GetComponent<MeshRenderer>().sharedMaterial = AssetDatabase.LoadAssetAtPath<Material>("Assets/5AT/Models/Materials/cast_iron.mat");
            var seat = hit.point + Vector3.up * .004f;
            var provider = Child(rod, tag, rod.InverseTransformPoint(seat));
            Set(Add(provider.gameObject, "CCL.Types.Proxies.Util.PositionSyncProviderProxy"), "syncTag", tag);
            var cup = Child(holder, tag, seat);
            var point = Add(cup.gameObject, "CCL.Types.Components.ManualOilingPoint");
            Set(point, "SyncTag", tag); Set(point, "CupModel", 0);
            Line($"oil cup {index - 1}: {tag}, source {rod.name}, seat {V(seat)}");
        }
    }

    static void ValidateFeedback(CarDef car, GameObject root, GameObject extra, GameObject interior, Action<bool, string> check, StringBuilder details)
    {
        check(!extra.GetComponentsInChildren<Transform>(true).Any(x => x.name.StartsWith("[brake ")), car.Id + " no donor brake fitting markers");
        foreach (var obj in new[] { extra, interior }.Where(x => x != null))
        foreach (var lever in obj.GetComponentsInChildren(T("CCL.Types.Proxies.Controls.LeverProxy"), true))
        {
            bool stepped = Get<bool>(lever, "useSteppedJoint");
            float step = Get<float>(lever, "scrollWheelHoverScroll");
            check(step >= 1 && (stepped || step >= Get<float>(lever, "jointLimitMax") - Get<float>(lever, "jointLimitMin")), lever.name + " usable native scroll increment");
            if (stepped)
            {
                int taps = Get<int>(lever, "notches") - 1;
                details.AppendLine($"INPUT {lever.name}: {taps} taps for full travel; native repeat target ~{.25f + Math.Max(0, taps - 2) * .125f:F2}s plus frame/physics latency");
            }
        }
        if (car.Tender) return;
        Physics.SyncTransforms();
        var cab = root.transform.Find("[cab]");
        var arrival = cab.position;
        var floors = root.transform.Find("[colliders]/[walkable]").GetComponentsInChildren<Collider>();
        RaycastHit floorHit = default;
        bool floor = floors.Any(c => c.Raycast(new Ray(arrival + Vector3.up * .4f, Vector3.down), out floorHit, .5f) && Mathf.Abs(floorHit.point.y - arrival.y) < .005f);
        check(floor, "cab arrival rests on an actual walkable floor within 5 mm");
        var trigger = cab.GetComponentInChildren<BoxCollider>();
        check(trigger && trigger.isTrigger, "cab destination has a trigger volume");
        ValidateRoofOpening(root, extra, check);
        // Reproduce the pointer's first-hit problem independently of render bounds.
        foreach (int side in new[] { -1, 1 })
        {
            var ray = new Ray(new Vector3(side * 5f, 2.3f, -3.55f), new Vector3(-side, 0, 0));
            bool entry = trigger.Raycast(ray, out var target, 10f);
            float shell = float.PositiveInfinity;
            foreach (var col in floors)
                if (col.Raycast(ray, out var obstruction, 10f)) shell = Mathf.Min(shell, obstruction.distance);
            check(entry && target.distance < shell, "cab target is encountered before shell from side " + side);
            details.AppendLine($"CAB side {side}: target {target.distance:F3}m, shell {shell:F3}m");
        }
        var particles = root.transform.Find("[particles]");
        foreach (var group in particles.Cast<Transform>().Where(x => x.name.StartsWith("CylCock")))
        {
            check(group.localPosition == Vector3.zero && Quaternion.Angle(group.localRotation, Quaternion.identity) < .01f, group.name + " container has no duplicate offset/rotation");
            foreach (Transform emitter in group)
            {
                var p = root.transform.InverseTransformPoint(emitter.position);
                var f = root.transform.InverseTransformDirection(emitter.forward);
                bool steam = emitter.name.Contains("Steam"), rear = emitter.name.EndsWith("RL") || emitter.name.EndsWith("RR");
                check(Mathf.Abs(Mathf.Abs(p.x) - 1.292f) < .001f && Mathf.Abs(p.z - (rear ? 4.2697f : 5.1697f)) < .001f && p.y < .9f,
                    emitter.name + " at the cylinder underside in car coordinates");
                check(steam ? Mathf.Abs(f.x) > .95f && Mathf.Sign(f.x)==Mathf.Sign(p.x) && f.y < 0 && Mathf.Abs(f.z)<.001f : f.y < -.99f, emitter.name + " discharge axis");
            }
        }
        var cups = extra.GetComponentsInChildren(T("CCL.Types.Components.ManualOilingPoint"), true);
        var providers = root.GetComponentsInChildren(T("CCL.Types.Proxies.Util.PositionSyncProviderProxy"), true).Where(x => OilTags.Contains(Get<string>(x, "syncTag"))).ToArray();
        check(cups.Select(x => Get<string>(x, "SyncTag")).SequenceEqual(OilTags), "six cups in stable save order");
        check(providers.Length == 6 && providers.Select(x => Get<string>(x, "syncTag")).Distinct().Count() == 6, "six unique moving oil providers");
        var oil = root.GetComponentInChildren(T("CCL.Types.Proxies.Simulation.Steam.ManualOilingPointsDefinitionProxy"), true);
        check(Get<int>(oil, "OilingPointCount") == 6, "simulation has exactly six oiling points");
        SweepOilCups(root, providers, check, details);
    }

    static void SweepOilCups(GameObject root, Component[] providers, Action<bool, string> check, StringBuilder details)
    {
        var wheelGroup = root.transform.Find("Model/5AT/engine/[anim] wheels");
        var meshes = root.GetComponentsInChildren<MeshFilter>().Where(x => !x.name.StartsWith("Oil seat ") && !x.transform.IsChildOf(root.transform.Find("[interior LOD]"))).ToArray();
        var obstacles = meshes.Select(x => { var c = x.gameObject.AddComponent<MeshCollider>(); c.sharedMesh = x.sharedMesh; return c; }).ToArray();
        var probe = new GameObject("Oil cup clearance envelope").AddComponent<BoxCollider>();
        probe.size = new Vector3(.07f, .09f, .07f);
        var collisions = new HashSet<string>(); float maxUprightError = 0, maxOrbitError = 0;
        try
        {
            foreach (var pair in WheelClips)
            {
                var clip = AssetDatabase.LoadAssetAtPath<AnimationClip>(Work + "/Clips/" + pair.clip + ".anim");
                if (!clip) throw new InvalidOperationException("Missing oil sweep clip " + pair.clip);
                for (int frame = 0; frame < 48; frame++)
                {
                    clip.SampleAnimation(wheelGroup.gameObject, clip.length * frame / 48f);
                    Physics.SyncTransforms();
                    foreach (var provider in providers)
                    {
                        var seat = provider.transform;
                        string tag = Get<string>(provider, "syncTag");
                        // Providers sit on non-rotating coupling rods. Runtime native cups
                        // use position-only sync, preserving the upright consumer rotation.
                        var pad = seat.parent.Find("Oil seat " + tag);
                        maxUprightError = Mathf.Max(maxUprightError, Vector3.Angle(pad.up, Vector3.up));
                        maxOrbitError = Mathf.Max(maxOrbitError, Vector3.Distance(seat.position, pad.position + pad.up * .01f));
                        probe.transform.SetPositionAndRotation(seat.position + Vector3.up * .046f, Quaternion.identity);
                        Physics.SyncTransforms();
                        foreach (var other in obstacles)
                        {
                            if (!probe.bounds.Intersects(other.bounds)) continue;
                            if (Physics.ComputePenetration(probe, probe.transform.position, Quaternion.identity, other, other.transform.position, other.transform.rotation, out var direction, out float distance) && distance > .001f)
                                collisions.Add(tag + " / " + other.name);
                        }
                    }
                }
            }
        }
        finally
        {
            foreach (var col in obstacles) Object.DestroyImmediate(col);
            Object.DestroyImmediate(probe.gameObject);
        }
        details.AppendLine($"OIL SWEEP 9 reverser clips x 48 phases x 6 cups: maximum seat separation {maxOrbitError * 1000:F3} mm, tilt {maxUprightError:F3} deg; contacts {string.Join(", ", collisions)}");
        check(maxOrbitError < .001f && maxUprightError < .1f, "oil cups remain seated upright throughout every sampled wheel cycle");
        check(collisions.Count == 0, "oil cup 70 x 90 x 70 mm envelopes clear model meshes over full motion");
    }

    static void ValidateRoofOpening(GameObject root, GameObject extra, Action<bool, string> check)
    {
        foreach (string group in new[] { "[walkable]", "[items]" })
        {
            var shell = root.transform.Find("[colliders]/" + group + "/mc_cab_shell").GetComponent<MeshCollider>();
            int blocked = 0;
            foreach (float x in new[] { -.38f, 0f, .38f })
            foreach (float z in new[] { -4f, -3.625f, -3.25f })
                if (shell.Raycast(new Ray(new Vector3(x, 4.2f, z), Vector3.down), out var hit, .8f)) blocked++;
            check(blocked == 0, group + " roof hatch aperture is open at nine interior samples");
            check(shell.Raycast(new Ray(new Vector3(.50f, 4.2f, -3.625f), Vector3.down), out var edge, .8f), group + " roof remains solid beside opening");
        }
        var mount = extra.GetComponentsInChildren<Transform>().Single(x => x.name == "Openable roof_hatch");
        var hatchLever = mount.GetComponent(T("CCL.Types.Proxies.Controls.LeverProxy"));
        check(Mathf.Abs(Get<float>(hatchLever, "jointLimitMin") + 25f) < .001f && root.GetComponentsInChildren<Transform>().Any(x => x.name == "roof_hatch_hinges"), "roof hatch limited to 25 degrees with visible hinge/stop hardware");
        var visual = mount.GetComponentsInChildren<MeshFilter>().Single(x => x.name == "roof_hatch");
        var panel = visual.gameObject.AddComponent<MeshCollider>(); panel.sharedMesh = visual.sharedMesh;
        var initial = mount.localRotation;
        try
        {
            // Vent opens towards the rear; at 25 degrees its lid still overlaps
            // the aperture from directly overhead, so test a rearward sightline.
            var ray = new Ray(new Vector3(0, 3.45f, -3.6f), new Vector3(0, 1, -1).normalized);
            Physics.SyncTransforms();
            check(panel.Raycast(ray, out var closedHit, 1.3f), "closed hatch covers the opening from inside the cab");
            var lever = mount.GetComponent(T("CCL.Types.Proxies.Controls.LeverProxy"));
            mount.localRotation = initial * Quaternion.AngleAxis(Get<float>(lever, "jointLimitMin"), Get<Vector3>(lever, "jointAxis"));
            Physics.SyncTransforms();
            check(!panel.Raycast(ray, out var openHit, 1.3f), "raised hatch exposes the opening from inside the cab");
        }
        finally { mount.localRotation = initial; Object.DestroyImmediate(panel); }
    }
}
