// Editor-only checks of the native CCL rear-door collider and swept doorway.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    static void ValidateRearDoorCollision(GameObject extra, Action<bool,string> check)
    {
        var door=extra.transform.Find("Openable rear_door");
        var solid=door.Find("Rear door walkable");
        check(solid!=null,"rear door has a separate moving player collider");
        if(!solid)return;
        var box=solid.GetComponent<BoxCollider>();
        var proxy=solid.GetComponent(T("CCL.Types.Proxies.InteriorNonStandardLayerProxy"));
        check(box && box.enabled && !box.isTrigger,"rear door player collider is enabled and solid");
        check(proxy && Get<int>(proxy,"Layer")==11 && !Get<bool>(proxy,"includeChildren"),"rear door uses native CCL Train_Walkable layer preservation");
        var grip=door.Find("collider").GetComponent<BoxCollider>();
        check(box.size==grip.size && solid.localPosition==grip.transform.localPosition,"rear door player collider covers the actual moving panel");
        var control=door.GetComponent(T("CCL.Types.Proxies.Controls.LeverProxy"));
        var objects=(IEnumerable<GameObject>)NativeField(control,"colliderGameObjects");
        check(!objects.Contains(solid.gameObject) && objects.Contains(grip.gameObject),"player collider stays independent of grip-layer changes");
        check(Get<float>(control,"jointLimitMin")==0 && Get<float>(control,"jointLimitMax")==100,"rear door retains its native 0..100 degree hinge travel");
    }

    public static void ReviewRearDoor()
    {
        string output=Environment.GetEnvironmentVariable("PROTO_CHECK_OUT");Directory.CreateDirectory(output);
        bool baseline=Environment.GetEnvironmentVariable("PROTO_REAR_DOOR_BASELINE")=="1";
        var report=new StringBuilder();int count=0,failures=0;
        Action<bool,string> check=(ok,label)=>{count++;report.AppendLine((ok?"PASS ":"FAIL ")+label);if(!ok)failures++;};
        try
        {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            var extra=Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_CCL_CARS/PROTO 5AT/PROTO5AT_interactables.prefab"));
            var door=extra.transform.Find("Openable rear_door");
            var control=door.GetComponent(T("CCL.Types.Proxies.Controls.LeverProxy"));
            var solid=door.Find("Rear door walkable");
            check(baseline?!solid:solid!=null,baseline?"0.2.7 reproduces missing player collider":"0.2.8 moving rear-door player collider exists");
            if(!baseline)ValidateRearDoorCollision(extra,check);
            // The installed importer first assigns Interactable recursively,
            // then preserves the layer selected by InteriorNonStandardLayerProxy.
            foreach(var t in extra.GetComponentsInChildren<Transform>(true))t.gameObject.layer=13;
            foreach(var proxy in extra.GetComponentsInChildren(T("CCL.Types.Proxies.InteriorNonStandardLayerProxy"),true))
                proxy.gameObject.layer=Get<int>(proxy,"Layer");
            var grip=door.Find("collider").GetComponent<BoxCollider>();
            check(grip.gameObject.layer==13,"door remains grabbable on the separate interaction layer");
            Vector3 start=new Vector3(0,0,-4.0f),direction=Vector3.back;
            Func<bool> obstructed=()=>Physics.CapsuleCastAll(start+new Vector3(0,1.65f,0),start+new Vector3(0,2.70f,0),.25f,direction,1.6f,1<<11,QueryTriggerInteraction.Ignore).Any(h=>h.collider.transform.IsChildOf(door));
            var rest=door.localRotation;var axis=Get<Vector3>(control,"jointAxis");
            Physics.SyncTransforms();
            check(baseline?!obstructed():obstructed(),baseline?"closed door fails to block a 500 mm walking capsule":"closed door blocks a 500 mm walking capsule toward tender");
            if(!baseline)
            {
                check(Physics.CapsuleCastAll(new Vector3(0,1.65f,-5.6f),new Vector3(0,2.70f,-5.6f),.25f,Vector3.forward,1.6f,1<<11,QueryTriggerInteraction.Ignore).Any(h=>h.collider.transform.IsChildOf(door)),"closed door blocks the same capsule from the tender side");
                door.localRotation=rest*Quaternion.AngleAxis(20,axis);Physics.SyncTransforms();
                check(obstructed(),"partially opened rear door still obstructs passage");
                door.localRotation=rest*Quaternion.AngleAxis(100,axis);Physics.SyncTransforms();
                check(!obstructed(),"fully opened rear door clears the walking capsule");
                check(solid.parent==door,"solid collider follows the hinge rather than remaining in doorway");
                door.localRotation=rest;Physics.SyncTransforms();
                check(obstructed(),"reclosed rear door blocks passage again");
            }
            RaycastHit hit;
            check(grip.Raycast(new Ray(new Vector3(0,2,-4.0f),Vector3.back),out hit,1.6f),"unchanged grab collider is reachable from the cab");
            report.AppendLine("Door pivot: "+door.position+"; grip size: "+grip.size+"; hinge axis: "+axis);
        }
        catch(Exception e){failures++;report.AppendLine("EXCEPTION "+e);}
        report.AppendLine("Checks: "+count+"; failures: "+failures);
        File.WriteAllText(Path.Combine(output,"checks.txt"),report.ToString());EditorApplication.Exit(failures==0?0:1);
    }
}
