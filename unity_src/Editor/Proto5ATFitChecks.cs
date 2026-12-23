using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using UnityEngine;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    static void CheckAssemblyFit(string dir)
    {
        var report=new StringBuilder();int checks=0,failures=0;
        Action<bool,string> check=(ok,msg)=>{checks++;if(!ok)failures++;report.AppendLine((ok?"PASS ":"FAIL ")+msg);};
        var roots=UnityEngine.SceneManagement.SceneManager.GetActiveScene().GetRootGameObjects();
        var engine=roots.Single(x=>x.name=="PROTO5AT_template(Clone)");
        var tender=roots.Single(x=>x.name=="PROTO5AT_tender_template(Clone)");
        var cab=roots.Single(x=>x.name=="PROTO5AT_interior(Clone)");
        var extra=roots.Single(x=>x.name=="PROTO5AT_tender_interactables(Clone)");
        Physics.SyncTransforms();
        foreach(var name in new[]{"regulator","reverser","lubricator","oil_burner","atomiser"})
        {
            var control=cab.transform.Find("Controls/Control "+name);var grip=control.Find("collider").GetComponent<Collider>();
            int clear=0,total=0;
            foreach(float x in new[]{-.7f,0f,.7f})foreach(float y in new[]{2.6f,2.85f,3.1f})
            {
                Vector3 eye=new Vector3(x,y,-3.85f),delta=grip.bounds.center-eye;
                bool blocked=engine.transform.Find("[colliders]/[walkable]").GetComponentsInChildren<Collider>()
                    .Any(c=>c.Raycast(new Ray(eye,delta.normalized),out var hit,delta.magnitude-.025f));
                if(!blocked)clear++;total++;
            }
            check(clear>0,name+" grip reachable past cab shell: "+clear+"/"+total+" sampled sightlines; centre="+grip.bounds.center);
        }
        var master=extra.transform.Find("Control oil_master/collider").GetComponent<Collider>();
        Vector3 masterEye=new Vector3(0,2.8f,-5.7f),masterDelta=master.bounds.center-masterEye;
        check(!tender.transform.Find("[colliders]/[walkable]").GetComponentsInChildren<Collider>()
            .Any(c=>c.Raycast(new Ray(masterEye,masterDelta.normalized),out var hit,masterDelta.magnitude-.025f)),"tender oil shutoff reachable from vestibule");
        string managed=@"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed";
        string ccl=@"B:\SteamLibrary\steamapps\common\Derail Valley\Mods\DVCustomCarLoader";
        ResolveEventHandler resolver=(sender,e)=>{string name=new AssemblyName(e.Name).Name+".dll";foreach(string path in new[]{managed,ccl})if(File.Exists(Path.Combine(path,name)))return Assembly.LoadFrom(Path.Combine(path,name));return null;};
        AppDomain.CurrentDomain.AssemblyResolve+=resolver;
        var temporary=new List<Component>();Vector3 rest=tender.transform.position;
        try
        {
            Assembly.LoadFrom(Path.Combine(ccl,"CCL.Importer.dll"));
            var targets=Object.FindObjectsOfType(T("CCL.Types.Components.CoupledAttachmentTag")).Cast<Component>().ToDictionary(c=>Get<string>(c,"Tag"),c=>c.transform);
            var proxies=Object.FindObjectsOfType(T("CCL.Types.Components.CoupledAttachment")).Cast<Component>().ToArray();
            foreach(var proxy in proxies)
            {
                var actual=Add(proxy.gameObject,"CCL.Importer.Components.CoupledAttachmentInternal");temporary.Add(actual);
                var moved=(Transform)NativeField(proxy,"MovedObject");SetField(actual,"MovedObject",moved);SetField(actual,"Mode",0);
                SetField(actual,"_target",targets[Get<string>(proxy,"ConnectionTag")]);
            }
            Vector3 joint=new Vector3(0,1.05f,Loco.RearFace);
            foreach(float yaw in new[]{-8f,-4f,0f,4f,8f})foreach(float pitch in new[]{-2f,0f,2f})
            {
                var q=Quaternion.Euler(pitch,yaw,0);tender.transform.rotation=q;tender.transform.position=joint+q*(rest-joint);
                foreach(var actual in temporary)actual.GetType().GetMethod("Update",BF).Invoke(actual,null);
                var a=targets["5AT_DRAWBAR_ENGINE"];var b=targets["5AT_DRAWBAR_TENDER"];
                float distance=Vector3.Distance(a.position,b.position);
                check(.58f-distance>.08f && Vector3.Dot(a.Find("Drawbar moving sleeve").forward,(b.position-a.position).normalized)>.999f,
                    "native attachment follows yaw="+yaw+" pitch="+pitch+"; drawbar overlap="+(.58f-distance).ToString("F3")+" m");
                var plate=tender.transform.Find("5AT articulated connection/Gangway hinge/Moving fall plate");
                var col=tender.transform.Find("[colliders]/[walkable]/Gangway hinge/Moving fall plate collider");
                check(Vector3.Distance(plate.position,col.position)<.0001f && Quaternion.Angle(plate.rotation,col.rotation)<.001f &&
                    Vector3.Distance(plate.position,targets["5AT_GANGWAY_ENGINE"].position)<.48f,
                    "moving gangway floor matches visual and reaches landing at "+yaw+","+pitch);
            }
            tender.transform.rotation=Quaternion.identity;tender.transform.position=rest;
            foreach(var actual in temporary)actual.GetType().GetMethod("Update",BF).Invoke(actual,null);
        }
        finally{foreach(var c in temporary)Object.DestroyImmediate(c);AppDomain.CurrentDomain.AssemblyResolve-=resolver;}
        report.AppendLine("Checks: "+checks+"; failures: "+failures);
        File.WriteAllText(Path.Combine(dir,"fit-and-access-checks.txt"),report.ToString());
        if(failures>0)throw new Exception("Fit/access failures: "+failures);
    }
}
