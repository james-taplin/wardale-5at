// Editor-only geometry and installed native interaction investigation.
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    public static void CheckAccessSafety() { EditorApplication.update+=StartAccessSafety; }
    static void StartAccessSafety()
    {
        if(EditorApplication.isCompiling||EditorApplication.isUpdating)return;
        EditorApplication.update-=StartAccessSafety;
        string output=Environment.GetEnvironmentVariable("PROTO_CHECK_OUT");Directory.CreateDirectory(output);
        bool fixedData=Environment.GetEnvironmentVariable("PROTO_ACCESS_FIXED")=="1";
        var report=new StringBuilder();int checks=0,failures=0;
        Action<bool,string> check=(ok,msg)=>{checks++;if(!ok)failures++;report.AppendLine((ok?"PASS ":"FAIL ")+msg);};
        ResolveEventHandler resolve=(s,e)=>{
            string name=new AssemblyName(e.Name).Name+".dll";
            foreach(string f in new[]{@"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed",@"B:\SteamLibrary\steamapps\common\Derail Valley\Mods\DVCustomCarLoader"}) {
                string p=Path.Combine(f,name);if(File.Exists(p))return Assembly.LoadFrom(p);
            }return null;
        };
        AppDomain.CurrentDomain.AssemblyResolve+=resolve;
        try {
            Assembly.LoadFrom(@"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed\Assembly-CSharp.dll");
            Assembly.LoadFrom(@"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed\DV.Interaction.dll");
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            foreach(var car in new[]{Loco,Tender}) {
                string folder="Assets/_CCL_CARS/"+(car.Tender?"PROTO 5AT tender":"PROTO 5AT")+"/";
                var root=Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(folder+car.Id+"_template.prefab"));
                var ext=Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(folder+car.Id+"_interactables.prefab"));
                foreach(var ps in root.GetComponentsInChildren<ParticleSystem>(true))ps.gameObject.SetActive(false);
                foreach(var anim in root.GetComponentsInChildren<Animator>(true))anim.enabled=false;
                foreach(var c in root.GetComponentsInChildren<Collider>(true))c.gameObject.layer=31;
                foreach(var c in ext.GetComponentsInChildren<Collider>(true))c.gameObject.layer=13;
                var walk=root.transform.Find("[colliders]/[walkable]");walk.gameObject.SetActive(true);
                foreach(var t in walk.GetComponentsInChildren<Transform>(true))t.gameObject.layer=11;
                var items=root.transform.Find("[colliders]/[items]");items.gameObject.SetActive(true);
                foreach(var t in items.GetComponentsInChildren<Transform>(true))t.gameObject.layer=12;
                foreach(var proxy in ext.GetComponentsInChildren(T("CCL.Types.Proxies.InteriorNonStandardLayerProxy"),true))proxy.gameObject.layer=Get<int>(proxy,"Layer");
                foreach(var proxy in root.GetComponentsInChildren(T("CCL.Types.Proxies.GrabberRaycastPassThroughProxy"),true))proxy.gameObject.AddComponent(T("DV.Interaction.GrabberRaycastPassThrough"));
                Physics.SyncTransforms();
                string[] doors=car.Tender?new[]{"oil_door_L","oil_door_R","battery_door_LF","battery_door_RF"}:new[]{"door_L","door_R","rear_door","electrical_cabinet_door"};
                foreach(string name in doors) {
                    var door=ext.transform.Find("Openable "+name);var grip=door.Find("collider").GetComponent<BoxCollider>();
                    var solid=door.GetComponentsInChildren<BoxCollider>(true).SingleOrDefault(c=>c.gameObject.layer==11&&!c.isTrigger);
                    bool expected=fixedData||name=="rear_door";
                    check((solid!=null)==expected,car.Id+" "+name+": "+(expected?"separate solid player collider":"baseline missing player collider reproduced"));
                    var axes=new[]{Vector3.right,Vector3.up,Vector3.forward};int normal=Enumerable.Range(0,3).OrderBy(i=>grip.size[i]).First();
                    Vector3 n=grip.transform.TransformDirection(axes[normal]);Vector3 centre=grip.transform.TransformPoint(grip.center);
                    foreach(int sign in new[]{-1,1}) {
                        bool hit=Physics.RaycastAll(centre+n*sign*.8f,-n*sign,1.6f,1<<11,QueryTriggerInteraction.Ignore).Any(h=>h.collider.transform.IsChildOf(door));
                        check(hit==expected,car.Id+" "+name+": closed panel "+(expected?"blocks":"fails to block")+" side "+sign);
                    }
                    if(solid) {
                        var lever=door.GetComponent(T("CCL.Types.Proxies.Controls.LeverProxy"));var rest=door.localRotation;
                        float angle=Get<bool>(lever,"invertDirection")?Get<float>(lever,"jointLimitMin"):Get<float>(lever,"jointLimitMax");
                        door.localRotation=rest*Quaternion.AngleAxis(angle,Get<Vector3>(lever,"jointAxis"));Physics.SyncTransforms();
                        check(solid.transform.IsChildOf(door)&&solid.enabled&&!solid.isTrigger,car.Id+" "+name+": solid follows the fully opened native hinge");
                        check(!Physics.RaycastAll(centre+n*.8f,-n,1.6f,1<<11,QueryTriggerInteraction.Ignore).Any(h=>h.collider.transform.IsChildOf(door)),car.Id+" "+name+": fully open panel clears its original aperture");
                        door.localRotation=rest;Physics.SyncTransforms();
                        check(grip.gameObject.layer==13,car.Id+" "+name+": grip stays on Interactable");
                        var nativeHandle=door.gameObject.AddComponent(T("DV.Interaction.GrabHandlerHingeJoint"));
                        var handleColliders=nativeHandle.GetType().GetField("interactionColliders").GetValue(nativeHandle);
                        handleColliders.GetType().GetMethod("Add").Invoke(handleColliders,new object[]{grip});
                        var doorRaycaster=new GameObject("Door native raycaster").AddComponent(T("DV.Interaction.GrabberRaycasterDV"));
                        doorRaycaster.GetType().GetField("sphereCastMask").SetValue(doorRaycaster,(LayerMask)205533185);
                        int grabSides=0;foreach(int sign in new[]{-1,1})if(ReferenceEquals(doorRaycaster.GetType().GetMethod("RaycastPassThrough").Invoke(doorRaycaster,new object[]{new Ray(centre+n*sign*.8f,-n*sign)}),nativeHandle))grabSides++;
                        check(grabSides>0,car.Id+" "+name+": native grabber can still select the closed door");
                        if(name=="door_L"||name=="door_R"||name=="rear_door")check(grabSides==2,name+": cab entry door is grabbable from both sides");
                        Object.DestroyImmediate(doorRaycaster.gameObject);
                        if(name=="door_L"||name=="door_R"||name=="rear_door") {
                            foreach(int sign in new[]{-1,1}) {
                                var start=centre+n*sign*.8f;
                                check(Physics.CapsuleCastAll(start-Vector3.up*.40f,start+Vector3.up*.40f,.23f,-n*sign,1.6f,1<<11,QueryTriggerInteraction.Ignore).Any(h=>h.collider.transform.IsChildOf(door)),name+": closed door blocks a 460 mm walking capsule from side "+sign);
                            }
                        }
                    }
                }
                if(!car.Tender) {
                    var safety=walk.GetComponentsInChildren<Collider>(true).Where(c=>c.name=="[fall safety]").ToArray();
                    check(fixedData?safety.Length>0:safety.Length==0,fixedData?"cab has native fall-safety trigger":"baseline missing native fall-safety trigger reproduced");
                    foreach(var c in safety)check(c.isTrigger&&c.gameObject.layer==11,"fall-safety shape is a Train_Walkable trigger, not a solid invisible platform");
                    if(fixedData)foreach(float x in new[]{-.95f,0,.95f})foreach(float z in new[]{-4.7f,-3.8f,-3f}) {
                        var hits=new RaycastHit[3];
                        int n=Physics.RaycastNonAlloc(new Vector3(x,3.05f,z),Vector3.down,hits,5f,1<<11,QueryTriggerInteraction.Collide);
                        check(hits.Take(n).Any(h=>h.collider.name=="[fall safety]"&&h.collider.isTrigger),"native three-hit nonalloc safety ray reaches trigger at "+x+","+z);
                    }
                    AccessOilRays(root,ext,fixedData,check,report);
                }
                Object.DestroyImmediate(ext);Object.DestroyImmediate(root);
            }
        }catch(Exception e){failures++;report.AppendLine("EXCEPTION "+e);}
        finally{AppDomain.CurrentDomain.AssemblyResolve-=resolve;}
        report.AppendLine("Checks: "+checks+"; failures: "+failures+". Generated prefabs, physics rays and installed GrabberRaycasterDV. No complete game drive or VR device test.");
        File.WriteAllText(Path.Combine(output,"checks.txt"),report.ToString());EditorApplication.Exit(failures==0?0:1);
    }
    static void AccessOilRays(GameObject root,GameObject ext,bool fixedData,Action<bool,string> check,StringBuilder report)
    {
        var providers=root.GetComponentsInChildren(T("CCL.Types.Proxies.Util.PositionSyncProviderProxy"),true).Where(x=>OilTags.Contains(Get<string>(x,"syncTag"))).ToDictionary(x=>Get<string>(x,"syncTag"));
        var raycaster=new GameObject("Installed native grabber raycaster").AddComponent(T("DV.Interaction.GrabberRaycasterDV"));
        // Exact serialized NonVrGrab mask from installed sharedassets4.assets:
        // 0,12,13,22,26,27. Train_Walkable (11) is NOT in this mask.
        raycaster.GetType().GetField("sphereCastMask").SetValue(raycaster,(LayerMask)205533185);
        var grab=raycaster.GetType().GetMethod("RaycastPassThrough");
        var handles=new Dictionary<string,Component>();var colliders=new Dictionary<string,BoxCollider>();
        foreach(string tag in OilTags) {
            var p=new GameObject("Native cup interaction shape "+tag);var handle=p.AddComponent(T("DV.Interaction.GrabHandlerHingeJoint"));
            var cap=new GameObject("collider");cap.transform.SetParent(p.transform,false);cap.transform.localPosition=new Vector3(0,.02f,0);cap.layer=13;
            var c=cap.AddComponent<BoxCollider>();c.size=Vector3.one*.05f;
            var set=handle.GetType().GetField("interactionColliders").GetValue(handle);set.GetType().GetMethod("Add").Invoke(set,new object[]{c});
            handles[tag]=handle;colliders[tag]=c;
        }
        // Compare obstructing collision faces with actual visible render faces.
        // A cup hidden behind the real floor is not an invisible-guard defect.
        Func<Vector3,string> vertexKey=v=>Mathf.Round(v.x*10000)+","+Mathf.Round(v.y*10000)+","+Mathf.Round(v.z*10000);
        Func<Vector3[],string> faceKey=vs=>string.Join(";",vs.Select(vertexKey).OrderBy(x=>x));
        var visibleFaces=new HashSet<string>();
        foreach(var mf in root.GetComponentsInChildren<MeshFilter>(true).Where(m=>m.gameObject.activeInHierarchy&&m.GetComponent<Renderer>()&&m.GetComponent<Renderer>().enabled&&!m.transform.IsChildOf(root.transform.Find("[interior LOD]")))) {
            var vs=mf.sharedMesh.vertices;var ts=mf.sharedMesh.triangles;
            for(int i=0;i<ts.Length;i+=3)visibleFaces.Add(faceKey(new[]{mf.transform.TransformPoint(vs[ts[i]]),mf.transform.TransformPoint(vs[ts[i+1]]),mf.transform.TransformPoint(vs[ts[i+2]])}));
        }
        int blocked=0,reached=0,crouched=0,visibleObstructions=0;var causes=new Dictionary<string,int>();var perCup=OilTags.ToDictionary(x=>x,x=>0);var explained=new HashSet<string>();
        var wheel=root.transform.Find("Model/5AT/engine/[anim] wheels");
        foreach(var pair in WheelClips) {
            var clip=AssetDatabase.LoadAssetAtPath<AnimationClip>(Work+"/Clips/"+pair.clip+".anim");
            for(int phase=0;phase<24;phase++) {
                clip.SampleAnimation(wheel.gameObject,clip.length*phase/24f);
                foreach(string tag in OilTags)handles[tag].transform.position=providers[tag].transform.position;
                Physics.SyncTransforms();
                foreach(string tag in OilTags) {
                    int side=tag.Contains("_L_")?-1:1;var target=colliders[tag].bounds.center;
                    Vector3 eye=new Vector3(side*1.80f,1.65f,target.z+.25f);
                    var ray=new Ray(eye,(target-eye).normalized);
                    var result=grab.Invoke(raycaster,new object[]{ray});
                    if(!ReferenceEquals(result,handles[tag])) {
                        // A real cab wheelwell can occlude a standing eye at the
                        // top of the rear crank orbit. Test normal crouching too;
                        // do not make the whole visible cab ray-transparent.
                        eye.y=1.0f;ray=new Ray(eye,(target-eye).normalized);
                        result=grab.Invoke(raycaster,new object[]{ray});
                        if(ReferenceEquals(result,handles[tag]))crouched++;
                    }
                    if(ReferenceEquals(result,handles[tag])){reached++;perCup[tag]++;}
                    else {
                        blocked++;var hit=raycaster.GetType().GetProperty("CurrentlyHit").GetValue(raycaster);
                        var collider=(Collider)hit.GetType().GetField("collider").GetValue(hit);
                        string name=collider?collider.name:"no collider";if(!causes.ContainsKey(name))causes[name]=0;causes[name]++;
                        if(collider is MeshCollider) {
                            RaycastHit detail;if(collider.Raycast(ray,out detail,4)) {
                                var mesh=((MeshCollider)collider).sharedMesh;var triangles=mesh.triangles;var vertices=mesh.vertices;
                                var tri=Enumerable.Range(0,3).Select(k=>collider.transform.TransformPoint(vertices[triangles[detail.triangleIndex*3+k]])).ToArray();
                                if(visibleFaces.Contains(faceKey(tri)))visibleObstructions++;
                                if(explained.Add(tag))report.AppendLine("BLOCK DETAIL "+tag+" clip="+pair.clip+" phase="+phase+" target="+target.ToString("F4")+" eye="+eye.ToString("F4")+" hit="+detail.point.ToString("F4")+" triangle matches visible face="+visibleFaces.Contains(faceKey(tri)));
                            }
                        }
                    }
                }
            }
        }
        report.AppendLine("OIL exact native mask 205533185: reached="+reached+" blocked="+blocked+" crouched approaches="+crouched+"; causes="+string.Join(", ",causes.Select(x=>x.Key+"="+x.Value)));
        foreach(var row in perCup){report.AppendLine(row.Key+" reached="+row.Value+"/216");check(fixedData?row.Value>0:row.Value<216,row.Key+": "+(fixedData?"has accessible stationary servicing poses":"baseline access obstruction reproduced"));}
        if(fixedData)check(visibleObstructions==blocked,"every remaining blocked approach matches a real rendered cab face; no unexplained invisible obstruction ("+visibleObstructions+"/"+blocked+")");
        if(fixedData) {
            // Causal reversal on the same imported-layer geometry: remove only
            // the two native pass-through markers, then retry each cup.
            foreach(var guard in root.GetComponentsInChildren<Transform>(true).Where(t=>t.name.StartsWith("Running gear guard")&&t.gameObject.layer==12)) {
                var pass=guard.GetComponent(T("DV.Interaction.GrabberRaycastPassThrough"));if(pass)Object.DestroyImmediate(pass);
            }
            foreach(string tag in OilTags) {
                var target=colliders[tag].bounds.center;int side=tag.Contains("_L_")?-1:1;
                var eye=new Vector3(side*1.8f,1.0f,target.z+.25f);var ray=new Ray(eye,(target-eye).normalized);
                check(!ReferenceEquals(grab.Invoke(raycaster,new object[]{ray}),handles[tag]),tag+": removing only item-guard pass-through restores the cap-opening obstruction");
            }
        }
        foreach(var h in handles.Values)Object.DestroyImmediate(h.gameObject);Object.DestroyImmediate(raycaster.gameObject);
    }
}
