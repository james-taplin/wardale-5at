using System;
using System.Linq;
using System.Text;
using UnityEngine;

public static partial class Proto5ATBuild
{
    // Engine-space metres (x lateral, y height, z forward); tender origin is
    // removed once when constructing the vehicle-local trigger and landing.
    // Native CustomFirstPersonController requires a BoxCollider and forward
    // pointing INTO the climb. It caps foot height at the trigger's upper end.
    class ClimbRoute
    {
        public string Name;
        public Vector3 Base, Forward, Landing;
        public float Top, Width, Depth;
        public ClimbRoute(string name, Vector3 bottom, float top, Vector3 forward,
            float width, float depth, Vector3 landing)
        { Name=name; Base=bottom; Top=top; Forward=forward; Width=width; Depth=depth; Landing=landing; }
    }

    static ClimbRoute[] ClimbRoutes(CarDef car)
    {
        if (car.Tender) return new[] {
            new ClimbRoute("Rear left",new Vector3(-1.40f,.20f,-13.795f),3.08f,Vector3.right,.60f,.70f,new Vector3(-1.07f,3.021f,-13.795f)),
            new ClimbRoute("Rear right",new Vector3(1.40f,.20f,-13.795f),3.08f,Vector3.left,.60f,.70f,new Vector3(1.07f,3.021f,-13.795f)),
            new ClimbRoute("Vestibule to tank top",new Vector3(-.30f,1.38f,-5.74f),3.80f,Vector3.left,.59f,.60f,new Vector3(-.64f,3.736f,-5.74f))
        };
        return new[] {
            new ClimbRoute("Cab left",new Vector3(-1.36f,.18f,-4.435f),1.47f,Vector3.right,.56f,.65f,new Vector3(-1.04f,1.4f,-4.435f)),
            new ClimbRoute("Cab right",new Vector3(1.36f,.18f,-4.435f),1.47f,Vector3.left,.56f,.65f,new Vector3(1.04f,1.4f,-4.435f)),
            new ClimbRoute("Front left running board",new Vector3(-1.36f,.22f,6.17f),1.99f,Vector3.right,.65f,.66f,new Vector3(-.95f,1.88f,6.10f)),
            new ClimbRoute("Front right running board",new Vector3(1.36f,.22f,6.17f),1.99f,Vector3.left,.65f,.66f,new Vector3(.95f,1.88f,6.10f))
        };
    }

    static void BuildClimbing(CarDef car, GameObject root)
    {
        Kill(root.transform.Find("[5AT ladders]"));
        // Native ladder entry resolves CharacterReparentTarget in its parents.
        // Setup_Walkable adds that target and moves this branch to the independent
        // interior. A car-root trigger has no target and clears the player's car.
        var walkable=root.transform.Find("[colliders]/[walkable]");
        if (!walkable) throw new InvalidOperationException("Missing native walkable branch for " + car.Id);
        Kill(walkable.Find("[5AT ladders]"));
        var parent=Child(walkable,"[5AT ladders]",Vector3.zero);
        foreach (var route in ClimbRoutes(car))
        {
            var pos=route.Base; pos.y=(route.Base.y+route.Top)*.5f;
            var ladder=Child(parent,route.Name,pos-car.Origin);
            ladder.localRotation=Quaternion.LookRotation(route.Forward,Vector3.up);
            var box=ladder.gameObject.AddComponent<BoxCollider>();
            box.isTrigger=true; box.size=new Vector3(route.Width,route.Top-route.Base.y,route.Depth);
            Add(ladder.gameObject,"CCL.Types.Components.Ladder");
            Line($"ladder: {route.Name}; feet {route.Base.y:F2}..{route.Top:F2}m; inward {V(route.Forward)}; landing {V(route.Landing)}");
        }
    }

    static void ValidateClimbing(CarDef car, GameObject root, Action<bool,string> check, StringBuilder details)
    {
        if (!car.Tender)
        {
            var bogie=root.transform.Find("BogieF/bogie_car");
            foreach (string name in new[] { "leading_bogie_frame_L", "leading_bogie_frame_R", "leading_bogie_centre" })
                check(bogie && bogie.Find(name),name+" follows native bogie swivel");
            var wheels=root.GetComponentsInChildren<Transform>().Where(t=>t.name.StartsWith("bogie_wheelset_")).ToArray();
            check(wheels.Length==2 && wheels.All(t=>t.parent.name=="[axle]" && t.parent.parent==bogie),"both leading wheelsets use native axle spin and bogie yaw");
        }
        var routes=ClimbRoutes(car);
        var parent=root.transform.Find("[colliders]/[walkable]/[5AT ladders]");
        check(parent && parent.childCount==routes.Length,car.Id+" every step route has one native ladder trigger");
        if (!parent) return;
        check(!root.transform.Find("[5AT ladders]"),car.Id+" ladder triggers inherit native walkable reparent ownership");
        Physics.SyncTransforms();
        var walkable=root.transform.Find("[colliders]/[walkable]").GetComponentsInChildren<Collider>().Where(c=>!c.isTrigger).ToArray();
        foreach (var route in routes)
        {
            var t=parent.Find(route.Name); var box=t ? t.GetComponent<BoxCollider>() : null;
            check(box && box.isTrigger && t.GetComponent(T("CCL.Types.Components.Ladder")),route.Name+" native ladder component and trigger BoxCollider");
            if (!box) continue;
            check(Vector3.Dot(t.up,Vector3.up)>.999f && Vector3.Dot(t.forward,route.Forward)>.999f,route.Name+" upright and points into the climb");
            var top=t.TransformPoint(box.center+Vector3.up*box.size.y*.5f);
            check(top.y>=route.Landing.y+.03f && top.y<=route.Landing.y+.15f,route.Name+" feet can rise above landing without excessive overshoot");
            var landing=route.Landing-car.Origin;
            var hits=walkable.Select(c=> { RaycastHit hit; return c.Raycast(new Ray(landing+Vector3.up*.20f,Vector3.down),out hit,.40f) ? (float?)hit.point.y : null; }).Where(y=>y.HasValue).Select(y=>y.Value).ToArray();
            check(hits.Any(y=>Mathf.Abs(y-route.Landing.y)<.06f),route.Name+" exit lands on an actual walkable surface");
            // Sample the standing capsule centreline above the landing; moving
            // cab doors are checked in game in their open position.
            bool overhead=walkable.Any(c=> { RaycastHit hit; return c.Raycast(new Ray(landing+Vector3.up*.10f,Vector3.up),out hit,1.72f); });
            check(!overhead,route.Name+" standing exit has no static overhead obstruction");
            // Check the outside approach as well as the landing: a rear buffer
            // can obstruct the body halfway up a perfectly valid ladder trigger.
            // The trigger starts just below the boarding floor to overlap the
            // grounded capsule. Begin above that floor for the obstruction ray.
            var approach=route.Base-car.Origin-route.Forward*.30f+Vector3.up*.08f;
            bool blocked=walkable.Any(c=> { RaycastHit hit; return c.Raycast(new Ray(approach,Vector3.up),out hit,route.Top-route.Base.y-.18f); });
            check(!blocked,route.Name+" outside ascent has no static obstruction below the exit");
            details.AppendLine("CLIMB "+route.Name+" landing surface heights: "+string.Join(",",hits.Select(y=>y.ToString("F3"))));
        }
    }
}
