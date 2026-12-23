// Editor-only exact-release clone audit. No prefab/scene saves or bundle export.
using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using CCL.Types;
using UnityEditor;
using UnityEngine;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    const string ServiceLifecycleSession100 = "5AT service lifecycle fixture active";
    const string ServiceTagBackup100 = "service-tagmanager-before.bin";
    static string ServiceOutput100() => Environment.GetEnvironmentVariable("PROTO_CHECK_OUT") ??
        OutPath("reference/cp90_beginner_report/service_audit");

    [InitializeOnLoadMethod]
    static void ResumeServiceLifecycle100()
    {
        if (SessionState.GetBool(ServiceLifecycleSession100, false))
            EditorApplication.playModeStateChanged += ServiceLifecycleState100;
    }

    // Run only as a fixture: native Start uses deferred Destroy and therefore
    // needs Play Mode. Native tag/layer names are temporarily supplied to the
    // empty Creator project and restored byte-for-byte before the editor exits.
    public static void CheckServiceLifecycle100()
    {
        string settings = Path.Combine(Directory.GetCurrentDirectory(), "ProjectSettings/TagManager.asset");
        string backup = Path.Combine(ServiceOutput100(), ServiceTagBackup100);
        Directory.CreateDirectory(Path.GetDirectoryName(backup));
        File.WriteAllBytes(backup, File.ReadAllBytes(settings));
        var manager = new SerializedObject(AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/TagManager.asset").Single());
        var tags = manager.FindProperty("tags");
        foreach (string name in new[] { "MainTriggerCollider", "LocoResourceReceiver" })
            if (!Enumerable.Range(0, tags.arraySize).Any(i => tags.GetArrayElementAtIndex(i).stringValue == name))
                tags.GetArrayElementAtIndex(tags.arraySize++).stringValue = name;
        manager.FindProperty("layers").GetArrayElementAtIndex(15).stringValue = "Laser_Pointer_Target";
        manager.ApplyModifiedPropertiesWithoutUndo(); AssetDatabase.SaveAssets();
        SessionState.SetBool(ServiceLifecycleSession100, true);
        EditorApplication.playModeStateChanged += ServiceLifecycleState100;
        EditorApplication.isPlaying = true;
    }

    static void ServiceLifecycleState100(PlayModeStateChange state)
    {
        if (state != PlayModeStateChange.EnteredPlayMode || !SessionState.GetBool(ServiceLifecycleSession100, false)) return;
        EditorApplication.playModeStateChanged -= ServiceLifecycleState100;
        CheckBeginnerService100();
    }

    public static void CheckBeginnerService100()
    {
        string output=ServiceOutput100();Directory.CreateDirectory(output);
        var report=new StringBuilder();int count=0,failures=0;
        Action<bool,string> check=(ok,text)=>{count++;if(!ok)failures++;report.AppendLine((ok?"PASS ":"FAIL ")+text);};
        AssetBundle bundle=null;
        string managed=@"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed";
        ResolveEventHandler resolve=(sender,args)=>{
            foreach(string directory in new[]{managed,@"B:\SteamLibrary\steamapps\common\Derail Valley\Mods\DVCustomCarLoader"}) {
                string path=Path.Combine(directory,new AssemblyName(args.Name).Name+".dll");
                if(File.Exists(path))return Assembly.LoadFrom(path);
            }return null;
        };
        AppDomain.CurrentDomain.AssemblyResolve+=resolve;
        try {
            Assembly.LoadFrom(Path.Combine(managed,"Assembly-CSharp.dll"));
            string candidate=Environment.GetEnvironmentVariable("PROTO_SERVICE_BUNDLE");
            bool exactCandidate=!string.IsNullOrEmpty(candidate);
            bundle=AssetBundle.LoadFromFile(exactCandidate?candidate:OutPath("build_out/release099/Wardale 5AT/ccl_bundle"));
            var pack=bundle.LoadAllAssets<CustomCarPack>().Single();pack.AfterImport();
            foreach(var variant in pack.Cars.SelectMany(c=>c.liveries).Where(v=>v.id=="PROTO5AT"||v.id=="PROTO5AT_tender")) {
                variant.AfterImport();var car=variant.id=="PROTO5AT"?Loco:Tender;
                var clone=Object.Instantiate(variant.prefab);clone.SetActive(false);
                try {
                    var meshes=clone.GetComponentsInChildren<MeshFilter>(true).Select(m=>(m,m.sharedMesh)).ToArray();
                    var colliders=clone.GetComponentsInChildren<Collider>(true).ToArray();
                    var boxes=colliders.OfType<BoxCollider>().Select(b=>(b,b.center,b.size,b.isTrigger,b.enabled)).ToArray();
                    var fuel=clone.transform.Cast<Transform>().Count(t=>t.name=="[fuel de2]");
                    check(clone.GetComponentsInChildren(T("CCL.Types.Components.ServiceCollider"),true).Length==(exactCandidate?1:0),
                        car.Id+(exactCandidate?" actual candidate has native service detector":" exact released bundle reproduces missing native service detector"));
                    if(!exactCandidate)BuildNativeServiceAccess(car,clone);
                    ValidateNativeServiceAccess(car,clone,check);
                    check(meshes.All(m=>m.Item1.sharedMesh==m.Item2),car.Id+" all visual meshes untouched");
                    check(boxes.All(b=>b.Item1.center==b.Item2&&b.Item1.size==b.Item3&&b.Item1.isTrigger==b.Item4&&b.Item1.enabled==b.Item5),
                        car.Id+" all pre-existing box collider geometry and flags untouched");
                    check(clone.GetComponentsInChildren<Collider>(true).Length==colliders.Length+(!exactCandidate&&car.Tender?1:0),
                        car.Id+(exactCandidate?" actual candidate inspected without collider mutation":" only tender gets one nonblocking target collider"));
                    check(clone.transform.Cast<Transform>().Count(t=>t.name=="[fuel de2]")==fuel,
                        car.Id+" diesel socket markers preserved");
                    if(Application.isPlaying) {
                        foreach(var service in clone.GetComponentsInChildren(T("CCL.Types.Components.ServiceCollider"),true)) {
                            service.GetType().GetMethod("Start",BF).Invoke(service,null);
                            check(service.CompareTag("MainTriggerCollider"),car.Id+" actual CCL ServiceCollider.Start assigns native station detection tag");
                        }
                    }
                    if(car.Tender) {
                        var receiver=clone.transform.Find("[5AT water service receiver]");
                        var authored=receiver.GetComponent<BoxCollider>();
                        var isolated=new GameObject("Isolated water receiver ray fixture");
                        try {
                            isolated.transform.SetPositionAndRotation(receiver.position,receiver.rotation);
                            var test=isolated.AddComponent<BoxCollider>();test.center=authored.center;test.size=authored.size;test.isTrigger=true;
                            isolated.layer=15;Physics.SyncTransforms();
                            RaycastHit hit;
                            check(test.Raycast(new Ray(isolated.transform.position+Vector3.up,-Vector3.up),out hit,2),
                                "native PhysX downward water ray hits target at authored mouth pose");
                            check(Math.Abs(hit.point.y-isolated.transform.position.y-authored.size.y*.5f)<.001f,
                                "target ray meets the intended upper filling surface");
                            if(Application.isPlaying) {
                                var native=isolated.AddComponent(T("LocoResourceReceiver"));
                                SetField(native,"resourceType",20);isolated.tag="LocoResourceReceiver";
                                int mask=LayerMask.GetMask("Laser_Pointer_Target");Physics.SyncTransforms();
                                check(mask==(1<<15),"native layer name resolves exact exported receiver layer");
                                check(Physics.Raycast(isolated.transform.position+Vector3.up,-Vector3.up,out hit,2,mask)&&hit.collider==test&&hit.collider.CompareTag("LocoResourceReceiver"),
                                    "native station mask and receiver tag accept the water mouth trigger");
                                check(Get<int>(native,"resourceType")==20,"native water receiver retains Water20 resource identity");
                                check(!Physics.Raycast(isolated.transform.position+Vector3.up+Vector3.right*.5f,-Vector3.up,out hit,2,mask),
                                    "native water service ray rejects neighboring deck outside filler mouth");
                            }
                        } finally{Object.DestroyImmediate(isolated);}
                    }
                } finally{Object.DestroyImmediate(clone);}
            }
            report.AppendLine("BOUNDARY: PROTO_SERVICE_BUNDLE checks actual candidate without repair mutation; default corrects in-memory clones of exact 0.9.9. Play Mode additionally executes actual CCL service Start and native water mask/tag/type checks. No full CCL import, PitStop trigger dispatch, service transaction, native save or game acceptance. Closed lids do not interlock native layer15-only filling.");
        } catch(Exception error){failures++;report.AppendLine(error.ToString());}
        finally{
            if(bundle)bundle.Unload(true);
            AppDomain.CurrentDomain.AssemblyResolve-=resolve;
            if(SessionState.GetBool(ServiceLifecycleSession100,false)) {
                string settings=Path.Combine(Directory.GetCurrentDirectory(),"ProjectSettings/TagManager.asset");
                string backup=Path.Combine(output,ServiceTagBackup100);
                if(File.Exists(backup))File.WriteAllBytes(settings,File.ReadAllBytes(backup));
                SessionState.SetBool(ServiceLifecycleSession100,false);
                report.AppendLine("Fixture TagManager restored byte-for-byte from pre-run settings");
            }
        }
        report.AppendLine("Checks: "+count+"; failures: "+failures);
        File.WriteAllText(Path.Combine(output,"source-clone-checks.txt"),report.ToString());
        EditorApplication.Exit(failures==0?0:1);
    }
}
