using System;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    static void ValidateCabRegressions(GameObject root,GameObject extra,GameObject interior,Action<bool,string> check,StringBuilder report)
    {
        foreach(string name in new[]{"reverser","blower","oil_burner","atomiser","feed_pump"})
        {
            var tr=interior.transform.Find("Controls/Control "+name);
            check(!Get<bool>(tr.GetComponent(T("CCL.Types.Components.Controls.Screw")),"ZeroCenterOfMass"),name+" avoids CCL pre-grab initialization failure");
            check(tr && tr.GetComponent(T("CCL.Types.Components.Controls.Screw")),name+" has a physical multi-turn control");
            if(!tr) continue;
            var col=tr.Find("collider").GetComponent<Collider>();
            check(tr.GetComponentsInChildren<MeshRenderer>().Any(x=>x.bounds.Intersects(col.bounds)),name+" grip overlaps its visible wheel");
        }
        foreach(string name in new[]{"brake_cutout","cab_light","battery_breaker","compressor","cylinder_cocks","lubricator","warning_buzzer","dynamo","sander"})
            check(interior.transform.Find("Controls/Control "+name).GetComponent(T("CCL.Types.Proxies.Controls.ToggleSwitchProxy")),name+" uses a native click toggle");
        check(root.transform.Find("[sim]/fiveATLightSelector") && !root.transform.Find("[sim]/fiveATFrontLights") && !root.transform.Find("[sim]/fiveATRearLights"),"one persisted directional lamp selector replaces independent controls");
        check(!interior.transform.Find("Controls/Control headlight_rear") && Get<int>(interior.transform.Find("Controls/Control headlight_front").GetComponent(T("CCL.Types.Proxies.Controls.LeverProxy")),"notches")==7,"one physical seven-position light control");
        check(Mathf.Abs(interior.transform.Find("Controls/Control battery_breaker").position.y-2.88f)<.001f,"raised main breaker at 2.88 m rail height");
        // cp92: MAIN is the only switchable fuse; branch fuse models stay as static fittings.
        foreach(string name in new[]{"fuse_lights","fuse_compressor","fuse_buzzer"})
            check(!interior.transform.Find("Controls/Control "+name) && root.GetComponentsInChildren<Transform>(true).Any(t=>t.name=="ctl_"+name),"branch fuse "+name+" is a static fitting with no control");
        var distanceGate=root.transform.Find("5AT lighting/Cab light distance gate");
        var lamp=distanceGate.Find("Cab light");
        check(lamp.GetComponent(T("CCL.Types.Proxies.VFX.ItemLightProxy")) && lamp.GetComponent<Light>().enabled && !lamp.gameObject.activeSelf,"cab lamp has its ItemLight reference before native initialization");
        var optimizer=root.GetComponentInChildren(T("CCL.Types.Proxies.Headlights.CarLightsOptimizerProxy"),true);
        var targets=new SerializedObject(optimizer).FindProperty("cabLights");
        check(targets.arraySize==1 && targets.GetArrayElementAtIndex(0).objectReferenceValue==distanceGate.gameObject,
            "cab distance optimizer targets a separate ancestor, matching native locomotives");
        foreach(var mat in interior.GetComponentsInChildren<Renderer>(true).SelectMany(x=>x.sharedMaterials).Where(x=>x && (x.name=="5AT_cab_surface" || x.name=="5AT_instruments")).Distinct())
            check(mat.shader.name=="5AT/Dry Interior",mat.name+" bypasses exterior rain shader substitution");
        var shell=root.transform.Find("Model/5AT/engine/cab_shell");
        var colliders=root.transform.Find("[colliders]/[walkable]").GetComponentsInChildren<Collider>();
        Physics.SyncTransforms();
        foreach(float x in new[]{-.63f,0,.63f,-1.12f,1.12f})
        foreach(float z in new[]{-4.85f,-4.5f,-3.75f})
        {
            var ray=new Ray(new Vector3(x,1.7f,z),Vector3.down);
            check(colliders.Any(c=>c.Raycast(ray,out var hit,.4f)),"continuous cab floor at "+x+","+z);
        }
    }
    public static void InspectRegressionBaseline()
    {
        var report=new StringBuilder();
        foreach(var car in new[]{Loco,Tender})
        foreach(string suffix in new[]{"template","interactables"})
        {
            var root=Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_CCL_CARS/"+car.Name+"/"+car.Id+"_"+suffix+".prefab"));
            root.transform.position=car.Origin;
            foreach(var ps in root.GetComponentsInChildren<ParticleSystem>(true).Where(x=>x.name.Contains("CylCock")))
            {
                var sh=ps.shape;var vel=ps.velocityOverLifetime;var main=ps.main;
                report.AppendLine(ps.name+" position="+ps.transform.position+" shape="+sh.shapeType+" shape rotation="+sh.rotation+" shape position="+sh.position+" velocity="+vel.enabled+" space="+vel.space+" x="+vel.x.constant+" y="+vel.y.constant+" z="+vel.z.constant+" sim="+main.simulationSpace);
            }
            if(car.Tender) foreach(var mr in root.GetComponentsInChildren<MeshRenderer>(true).Where(x=>x.bounds.center.z>-6.5f && x.bounds.center.y<2.2f))
                report.AppendLine("TENDER "+mr.name+" "+mr.bounds);
            if(car.Tender)
            {
                var cam=new GameObject("Nub trace").AddComponent<Camera>();cam.transform.position=new Vector3(-1.8f,3.5f,-3.1f);
                cam.transform.LookAt(new Vector3(.15f,2.25f,-5.65f));cam.orthographic=true;cam.orthographicSize=1.6f;cam.aspect=1.6f;
                var ray=cam.ViewportPointToRay(new Vector3(735f/1600,1-588f/1000,0));
                foreach(var mf in root.GetComponentsInChildren<MeshFilter>(true))
                {
                    var c=mf.gameObject.AddComponent<MeshCollider>();c.sharedMesh=mf.sharedMesh;
                    Physics.SyncTransforms();
                    if(c.Raycast(ray,out var hit,20)) report.AppendLine("NUB RAY "+mf.name+" hit="+hit.point+" triangle="+hit.triangleIndex);
                    Object.DestroyImmediate(c);
                }
                Object.DestroyImmediate(cam.gameObject);
            }
            Object.DestroyImmediate(root);
        }
        File.WriteAllText(OutPath("reference/cp21_report/prefab-baseline.txt"),report.ToString());
        EditorApplication.Exit(0);
    }
}
