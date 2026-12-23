// Controlled collision/moving-interior investigation, not a full game drive.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Reflection.Emit;
using System.Text;
using CCL.Types;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    public static void CheckMovingCab(){EditorApplication.update+=StartMovingCabChecks;}
    static void StartMovingCabChecks()
    {
        if(EditorApplication.isCompiling||EditorApplication.isUpdating)return;
        EditorApplication.update-=StartMovingCabChecks;
        string output=Environment.GetEnvironmentVariable("PROTO_CHECK_OUT");Directory.CreateDirectory(output);
        var report=new StringBuilder();int checks=0,failures=0;
        Action<bool,string> check=(ok,label)=>{checks++;if(!ok)failures++;report.AppendLine((ok?"PASS ":"FAIL ")+label);};
        ResolveEventHandler resolve=(s,e)=>{
            string dll=new AssemblyName(e.Name).Name+".dll";
            foreach(string folder in new[]{@"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed",@"B:\SteamLibrary\steamapps\common\Derail Valley\Mods\DVCustomCarLoader"}){
                string path=Path.Combine(folder,dll);if(File.Exists(path))return Assembly.LoadFrom(path);
            }return null;
        };
        AppDomain.CurrentDomain.AssemblyResolve+=resolve;
        AssetBundle bundle=null;bool oldAutoSync=Physics.autoSyncTransforms;Physics.autoSyncTransforms=false;
        try{
            Assembly.LoadFrom(@"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed\Assembly-CSharp.dll");
            Assembly.LoadFrom(@"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed\DV.CharacterController.dll");
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            bundle=AssetBundle.LoadFromFile(Environment.GetEnvironmentVariable("PROTO_MOTION_BUNDLE"));
            var pack=bundle.LoadAllAssets<CustomCarPack>().Single();pack.AfterImport();
            foreach(var car in pack.Cars.SelectMany(c=>c.liveries)){
                car.AfterImport();bool tender=car.id.EndsWith("_tender");
                var body=Object.Instantiate(car.prefab);body.SetActive(false);
                var interior=new GameObject(car.id+" controlled native interior");
                var rb=interior.AddComponent<Rigidbody>();rb.isKinematic=true;rb.useGravity=false;
                var nativeCols=body.AddComponent(T("TrainCarColliders"));
                SetField(nativeCols,"interior",interior.transform);SetField(nativeCols,"carColliderRoot",body.transform.Find("[colliders]"));
                nativeCols.GetType().GetMethod("Setup_Walkable",BF).Invoke(nativeCols,null);
                var walk=interior.transform.Find("[walkable]");walk.gameObject.SetActive(true);
                foreach(var t in walk.GetComponentsInChildren<Transform>(true))t.gameObject.layer=11;
                check(walk.GetComponent(T("DV.CharacterReparentTarget"))&&
                    (Transform)T("DV.CharacterReparentTarget").GetField("target").GetValue(walk.GetComponent(T("DV.CharacterReparentTarget")))==interior.transform,
                    car.id+" native walkable setup supplies the correct player-carry target");
                var sync=body.AddComponent(T("TrainCarInteriorPhysics"));
                SetField(sync,"interior",interior.transform);SetField(sync,"interiorRb",rb);SetField(sync,"syncColliders",true);
                var syncMethod=sync.GetType().GetMethod("SyncPosition");
                var external=Object.Instantiate(car.externalInteractablesPrefab,interior.transform);
                foreach(var ps in external.GetComponentsInChildren<ParticleSystem>(true))ps.gameObject.SetActive(false);
                foreach(var c in external.GetComponentsInChildren<Collider>(true))c.enabled=false;
                foreach(var proxy in external.GetComponentsInChildren(T("CCL.Types.Proxies.InteriorNonStandardLayerProxy"),true)){
                    if(Get<int>(proxy,"Layer")!=11)continue;
                    foreach(var c in proxy.GetComponents<Collider>()){c.enabled=true;c.gameObject.layer=11;}
                }
                Physics.SyncTransforms();
                foreach(var c in walk.GetComponentsInChildren<Collider>(true))
                    report.AppendLine("COLLIDER "+car.id+" "+c.name+" active="+c.gameObject.activeInHierarchy+" solid="+!c.isTrigger+" bounds="+c.bounds);
                CheckRenderedFloorCoverage(body,walk,tender,report,check);
                var points=tender?new[]{new Vector3(-.25f,1.36f,3.95f),new Vector3(.25f,1.36f,3.95f),new Vector3(0,1.36f,4.35f)}:
                    new[]{new Vector3(-.95f,1.36f,-3.35f),new Vector3(.95f,1.36f,-3.35f),new Vector3(-.9f,1.36f,-4.4f),new Vector3(.9f,1.36f,-4.4f),new Vector3(0,1.36f,-4.75f)};
                foreach(var start in points){
                    var floorHits=Physics.RaycastAll(start+Vector3.up*.6f,Vector3.down,1.2f,1<<11,QueryTriggerInteraction.Ignore).Where(h=>h.normal.y>.5f).OrderByDescending(h=>h.point.y).ToArray();
                    report.AppendLine("FLOOR "+car.id+" "+start+" hits="+string.Join(";",floorHits.Select(h=>h.collider.name+"@"+h.point.y)));
                    check(floorHits.Length>0,car.id+" standing position "+start+" has solid floor support");
                    if(floorHits.Length==0)continue;
                    Vector3 foot=start;foot.y=floorHits[0].point.y;
                    foreach(float speed in new[]{0f,20f,40f,80f,120f,167f})foreach(int fps in new[]{15,30,60,120})foreach(float radius in new[]{0f,150f}){
                        body.transform.SetPositionAndRotation(Vector3.zero,Quaternion.identity);syncMethod.Invoke(sync,null);Physics.SyncTransforms();
                        var player=new GameObject("Controlled native-size player capsule");player.layer=9;player.transform.position=foot;
                        var cc=player.AddComponent<CharacterController>();cc.radius=.15f;cc.skinWidth=.08f;cc.height=1.46f;cc.center=Vector3.up*.81f;cc.stepOffset=.4f;cc.slopeLimit=60;cc.minMoveDistance=1e-7f;
                        // Native DV deliberately includes both components: the
                        // body is kinematic/no-gravity; FPC selects extrapolation.
                        var playerBody=player.AddComponent<Rigidbody>();playerBody.isKinematic=true;playerBody.useGravity=false;playerBody.mass=1;playerBody.interpolation=RigidbodyInterpolation.Extrapolate;
                        var provider=player.AddComponent(MovingCabProviderType());
                        var fpsController=player.AddComponent(T("CustomFirstPersonController"));SetField(fpsController,"provider",provider);SetField(fpsController,"capsule",cc);SetField(fpsController,"directionDevice",player.transform);
                        var input=player.AddComponent(T("LocomotionInputWrapper"));SetField(input,"provider",provider);SetField(input,"inputEnabled",false);SetField(fpsController,"playerInput",input);
                        var nativeMovement=fpsController.GetType().GetMethod("CharacterMovement",BF);
                        var carry=player.AddComponent(T("CharacterReparenting"));
                        SetField(carry,"charController",cc);SetField(carry,"fpsController",fpsController);SetField(carry,"walkableLayer",11);
                        var cameraHolder=new GameObject("Controlled carry camera").transform;cameraHolder.position=player.transform.position+Vector3.up*1.62f;SetField(carry,"cameraHolder",cameraHolder);
                        bool parented=(bool)carry.GetType().GetMethod("TryToReparentOnFloorChange").Invoke(carry,new object[]{floorHits[0].collider.gameObject});
                        Physics.SyncTransforms();bool hitFloor=(cc.Move(Vector3.down*.2f)&CollisionFlags.Below)!=0;
                        float maxDrop=0,maxDrift=0;int grounded=0;
                        for(int step=0;step<120;step++){
                            // Native FPC Update precedes the interior's LateUpdate.
                            // In particular, use its real idle capsule-disable
                            // branch rather than inventing a per-frame Move.
                            nativeMovement.Invoke(fpsController,null);
                            float dist=speed/3.6f*(step+1)/fps;float angle=radius==0?0:dist/radius;
                            body.transform.SetPositionAndRotation(radius==0?new Vector3(0,0,dist):new Vector3(radius*(1-Mathf.Cos(angle)),0,radius*Mathf.Sin(angle)),Quaternion.Euler(0,angle*Mathf.Rad2Deg,0));
                            syncMethod.Invoke(sync,null);
                            if(!cc.enabled||cc.isGrounded)grounded++;
                            Vector3 local=interior.transform.InverseTransformPoint(player.transform.position);
                            maxDrop=Mathf.Max(maxDrop,foot.y-local.y);maxDrift=Mathf.Max(maxDrift,new Vector2(local.x-foot.x,local.z-foot.z).magnitude);
                        }
                        check(parented&&player.transform.parent==interior.transform&&hitFloor&&!cc.enabled&&maxDrop<.15f&&maxDrift<.25f,car.id+" "+start+" "+speed+"kmh "+fps+"fps R="+radius+" drop="+maxDrop+" drift="+maxDrift+" idle-supported="+grounded+"/120");
                        Object.DestroyImmediate(player);
                        Object.DestroyImmediate(cameraHolder.gameObject);
                    }
                    body.transform.SetPositionAndRotation(Vector3.zero,Quaternion.identity);syncMethod.Invoke(sync,null);Physics.SyncTransforms();
                }
                Object.DestroyImmediate(interior);Object.DestroyImmediate(body);
            }
        }catch(Exception e){failures++;report.AppendLine("EXCEPTION "+e);}
        finally{if(bundle)bundle.Unload(true);Physics.autoSyncTransforms=oldAutoSync;AppDomain.CurrentDomain.AssemblyResolve-=resolve;}
        report.AppendLine("Checks: "+checks+"; failures: "+failures+". Exact release bundle, rendered floor coverage, native floor reparenting/FPC.CharacterMovement idle branch/interior SyncPosition and native-dimension player-layer-9 PhysX controller. autoSyncTransforms=false; no extra per-step Physics.SyncTransforms. Initial floor contact supplied explicitly; provider UI/input callbacks stubbed. Simulated speed/frame poses, not complete gameplay, walking, leaning, VR head movement, LOD or hardware.");
        File.WriteAllText(Path.Combine(output,"moving-cab.txt"),report.ToString());EditorApplication.Exit(failures==0?0:1);
    }
    static Type movingCabProvider;
    static Type MovingCabProviderType()
    {
        if(movingCabProvider!=null)return movingCabProvider;
        Type parent=T("ACharacterControllerProvider");
        var assembly=AssemblyBuilder.DefineDynamicAssembly(new AssemblyName("FiveATMovingCabFixture"),AssemblyBuilderAccess.Run);
        var type=assembly.DefineDynamicModule("Fixture").DefineType("FiveATMovingCabFixtureProvider",TypeAttributes.Public,parent);
        foreach(var method in parent.GetMethods(BindingFlags.Instance|BindingFlags.Public).Where(m=>m.IsAbstract)){
            var impl=type.DefineMethod(method.Name,MethodAttributes.Public|MethodAttributes.Virtual|MethodAttributes.HideBySig,method.ReturnType,method.GetParameters().Select(p=>p.ParameterType).ToArray());var il=impl.GetILGenerator();
            if(method.Name=="get_MovablePlatformLayer")il.Emit(OpCodes.Ldc_I4,11);
            else if(method.Name=="get_WaterLevel")il.Emit(OpCodes.Ldc_R4,-100f);
            else if(method.Name=="get_IsGameLoaded"||method.Name=="get_IsInCar")il.Emit(OpCodes.Ldc_I4_1);
            else if(method.ReturnType!=typeof(void)){
                if(method.ReturnType.IsValueType){var local=il.DeclareLocal(method.ReturnType);il.Emit(OpCodes.Ldloca_S,local);il.Emit(OpCodes.Initobj,method.ReturnType);il.Emit(OpCodes.Ldloc,local);}
                else il.Emit(OpCodes.Ldnull);
            }
            il.Emit(OpCodes.Ret);type.DefineMethodOverride(impl,method);
        }
        return movingCabProvider=type.CreateType();
    }
    static void CheckRenderedFloorCoverage(GameObject body,Transform walk,bool tender,StringBuilder report,Action<bool,string> check)
    {
        var visible=new GameObject("Rendered floor comparison shapes");
        foreach(var mf in body.GetComponentsInChildren<MeshFilter>(true).Where(m=>m.sharedMesh&&m.GetComponent<Renderer>())){
            bool active=true;for(var p=mf.transform;p&&p!=body.transform;p=p.parent)if(!p.gameObject.activeSelf){active=false;break;}if(!active)continue;
            var shape=new GameObject(mf.name);shape.layer=29;shape.transform.SetParent(visible.transform);shape.transform.SetPositionAndRotation(mf.transform.position,mf.transform.rotation);shape.transform.localScale=mf.transform.lossyScale;shape.AddComponent<MeshCollider>().sharedMesh=mf.sharedMesh;
        }
        Physics.SyncTransforms();int surfaces=0,gaps=0,above=0,missingSafety=0;
        for(float x=tender?-.8f:-1.2f;x<=(tender?.8f:1.2f)+.001f;x+=.1f)
        for(float z=tender?3.7f:-4.9f;z<=(tender?4.6f:-2.8f)+.001f;z+=.1f){
            Vector3 origin=new Vector3(x,1.95f,z);
            // Actual deck plane is 1.40 m. Restrict to that plane so rivets,
            // running gear and curved wheelwell tops are not called cab floor.
            var render=Physics.RaycastAll(origin,Vector3.down,.8f,1<<29,QueryTriggerInteraction.Ignore).Where(h=>h.normal.y>.7f&&Mathf.Abs(h.point.y-1.4f)<.03f).OrderByDescending(h=>h.point.y).ToArray();
            if(render.Length==0)continue;surfaces++;
            if(!tender){var safetyHits=new RaycastHit[3];int count=Physics.RaycastNonAlloc(new Vector3(x,3.02f,z),Vector3.down,safetyHits,5,1<<11,QueryTriggerInteraction.Collide);
                if(!safetyHits.Take(count).Any(h=>h.collider.isTrigger&&h.collider.name=="[fall safety]"))missingSafety++;
            }
            var hits=Physics.RaycastAll(origin,Vector3.down,.8f,1<<11,QueryTriggerInteraction.Ignore).Where(h=>h.normal.y>.7f).ToArray();
            if(!hits.Any(h=>Mathf.Abs(h.point.y-render[0].point.y)<.015f)){gaps++;if(gaps<10)report.AppendLine("RENDER FLOOR GAP "+origin+" visible="+render[0].point.y);}
            if(hits.Any(h=>h.point.y>render[0].point.y+.06f)){above++;if(above<8)report.AppendLine("COLLISION ABOVE FLOOR "+origin+" visible="+render[0].point.y+" blockers="+string.Join(";",hits.Where(h=>h.point.y>render[0].point.y+.06f).Select(h=>h.collider.name+"@"+h.point.y)));}
        }
        check(surfaces>0&&gaps==0,(tender?"tender":"cab")+" rendered near-floor coverage: "+surfaces+" samples, "+gaps+" missing collision, "+above+" extra upper blockers");
        if(!tender&&Environment.GetEnvironmentVariable("PROTO_MOTION_REQUIRE_CLEAR_CAB")=="1")check(above==0,"cab deck has no extra invisible collision above its visible floor");
        if(!tender){report.AppendLine("NATIVE VR SAFETY COVERAGE: "+(surfaces-missingSafety)+"/"+surfaces+" floor samples");if(Environment.GetEnvironmentVariable("PROTO_MOTION_REQUIRE_CLEAR_CAB")=="1")check(missingSafety==0,"native three-hit VR safety query covers all sampled cab deck positions");}
        foreach(float x in new[]{-.75f,.75f})if(tender){
            var render=Physics.RaycastAll(new Vector3(x,1.96f,3.95f),Vector3.down,1.2f,1<<29,QueryTriggerInteraction.Ignore);
            report.AppendLine("EARLIER TENDER SAMPLE x="+x+" horizontal rendered hits="+string.Join(";",render.Where(h=>h.normal.y>.5f).Select(h=>h.point.y.ToString("F4"))));
        }
        Object.DestroyImmediate(visible);Physics.SyncTransforms();
    }
}
