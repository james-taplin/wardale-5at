using System;
using System.Linq;
using UnityEngine;

public static partial class Proto5ATBuild
{
    static void BuildCabFallSafety(CarDef car,Transform root)
    {
        if(car.Tender)return;
        // Same supported contract as the stock steam locomotives. This trigger
        // protects VR room-scale movement; solid door collision separately
        // prevents walking out through closed cab doors in either mode.
        var safety=Child(root.Find("[colliders]/[walkable]"),"[fall safety]",new Vector3(0,1.36f,-3.875f));
        var box=safety.gameObject.AddComponent<BoxCollider>();
        box.size=new Vector3(2.40f,.16f,2.21f);box.isTrigger=true;
        Add(safety.gameObject,"CCL.Types.Proxies.TeleportArcPassThroughProxy");
        Line("Native cab fall-safety trigger fitted to the existing floor; no solid invisible platform added.");
    }
    static void ValidateAccessSafety(CarDef car,GameObject root,GameObject external,Action<bool,string> check)
    {
        string[] names=car.Tender?new[]{"oil_door_L","oil_door_R","battery_door_LF","battery_door_RF"}:new[]{"door_L","door_R","rear_door","electrical_cabinet_door"};
        foreach(string name in names) {
            var door=external.transform.Find("Openable "+name);
            var solid=door.GetComponentsInChildren<Collider>(true).Where(c=>c.GetComponent(T("CCL.Types.Proxies.InteriorNonStandardLayerProxy"))).ToArray();
            check(solid.Length==1&&solid[0].enabled&&!solid[0].isTrigger,car.Id+" "+name+" has a separate solid moving player collider");
            check(solid.Length==1&&Get<int>(solid[0].GetComponent(T("CCL.Types.Proxies.InteriorNonStandardLayerProxy")),"Layer")==11,car.Id+" "+name+" preserves native player collision layer");
        }
        if(car.Tender)return;
        var safety=root.transform.Find("[colliders]/[walkable]/[fall safety]");
        check(safety&&safety.GetComponent<BoxCollider>().isTrigger&&safety.GetComponent(T("CCL.Types.Proxies.TeleportArcPassThroughProxy")),"native cab fall-safety and teleport pass-through contract");
        foreach(int side in new[]{-1,1}) {
            var guard=root.transform.Find("[colliders]/[items]/Running gear guard "+side);
            var walking=root.transform.Find("[colliders]/[walkable]/Running gear guard "+side);
            check(guard.GetComponent(T("CCL.Types.Proxies.GrabberRaycastPassThroughProxy"))&&walking.GetComponent<BoxCollider>().enabled&&!walking.GetComponent<BoxCollider>().isTrigger,"running gear guard "+side+" retains walking collision while its item-layer envelope allows cap grab rays through");
            foreach(string category in new[]{"[walkable]","[items]"}){
                var rear=root.transform.Find("[colliders]/"+category+"/Running gear guard "+side+" under cab");
                var box=rear.GetComponent<BoxCollider>();
                check(box.enabled&&!box.isTrigger&&rear.localPosition.y+box.size.y*.5f<=1.361f,"rear "+category+" gear guard "+side+" stays below the 1.40 m cab deck");
            }
        }
    }
}
