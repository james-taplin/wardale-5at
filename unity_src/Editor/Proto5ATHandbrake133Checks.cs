// Native handbrake source/support and bounded regression fixture; Editor only.
using System;
using System.IO;
using System.Linq;
using System.Collections;
using System.Collections.Generic;
using System.Reflection;
using System.Reflection.Emit;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    public static void ExportHandbrake133Support()
    {
        int code=0;try{
            string dir=Environment.GetEnvironmentVariable("PROTO_CHECK_OUT");Directory.CreateDirectory(dir);
            const string folder="Assets/5AT/Handbrake133Support";Directory.CreateDirectory(folder);AssetDatabase.Refresh();
            var go=new GameObject("Native handwheel schema");go.SetActive(false);go.AddComponent<CCL.Types.Proxies.Controls.WheelProxy>();
            var prefab=PrefabUtility.SaveAsPrefabAsset(go,folder+"/wheel.prefab");Object.DestroyImmediate(go);AssetDatabase.SaveAssets();
            var build=new AssetBundleBuild{assetBundleName="handbrake133_support",assetNames=new[]{AssetDatabase.GetAssetPath(prefab)}};
            if(!BuildPipeline.BuildAssetBundles(dir,new[]{build},BuildAssetBundleOptions.ChunkBasedCompression,BuildTarget.StandaloneWindows64))throw new Exception("Wheel schema support failed");
        }catch(Exception e){code=1;Debug.LogException(e);}EditorApplication.Exit(code);
    }
    public static void CheckHandbrake133()
    {
        int code=0;var checks=new List<string>();string output=Environment.GetEnvironmentVariable("PROTO_CHECK_OUT");Directory.CreateDirectory(output);
        ResolveEventHandler resolver=(sender,e)=>{string file=new AssemblyName(e.Name).Name+".dll";foreach(var dir in new[]{@"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed",@"B:\SteamLibrary\steamapps\common\Derail Valley\Mods\DVCustomCarLoader"}){string p=Path.Combine(dir,file);if(File.Exists(p))return Assembly.LoadFrom(p);}return null;};
        AppDomain.CurrentDomain.AssemblyResolve+=resolver;
        Action<bool,string> require=(ok,msg)=>{checks.Add((ok?"PASS ":"FAIL ")+msg);if(!ok)throw new Exception(msg);};
        try{
            var assembly=Assembly.LoadFrom(@"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed\Assembly-CSharp.dll");
            foreach(string name in new[]{"DV.CabControls.Spec.dll","DV.Interaction.dll","DV.Simulation.dll"})Assembly.LoadFrom(@"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed\"+name);
            var importer=Assembly.LoadFrom(@"B:\SteamLibrary\steamapps\common\Derail Valley\Mods\DVCustomCarLoader\CCL.Importer.dll");
            var bundle=AssetBundle.LoadFromFile(Environment.GetEnvironmentVariable("PROTO_REVIEW_BUNDLE"));require(bundle,"Candidate bundle loads");
            var pack=bundle.LoadAllAssets<CCL.Types.CustomCarPack>().Single();pack.AfterImport();int count=0;
            foreach(var car in pack.Cars)foreach(var variant in car.liveries)foreach(var root in variant.AllPrefabs.Where(p=>p))foreach(var feeder in root.GetComponentsInChildren<CCL.Types.Proxies.Controls.HandbrakeFeederProxy>(true)){
                var spec=feeder.GetComponent<CCL.Types.Proxies.Controls.WheelProxy>();require(spec,"Native continuous WheelProxy exists "+root.name+"/"+feeder.name);
                require(!feeder.GetComponent<CCL.Types.Proxies.Controls.LeverProxy>(),"No stepped LeverProxy remains");
                require(!spec.useSpring&&!spec.useHaptics,"No detent spring or notch haptics");
                require(spec.useLimits&&spec.jointLimitMin==-170&&spec.jointLimitMax==170,"Original 340 degree travel retained");
                require(spec.colliderGameObjects.Length==1&&spec.colliderGameObjects[0]&&spec.nonVrStaticInteractionArea,"Original grip and desktop area retained");count++;
                foreach(string mode in new[]{"DV.CabControls.NonVR.WheelNonVR","DV.CabControls.VRTK.WheelVRTK"}){
                    var holder=new GameObject("Handbrake test body");holder.SetActive(false);holder.AddComponent<Rigidbody>().isKinematic=true;
                    var wheel=new GameObject("Handbrake test wheel");wheel.transform.SetParent(holder.transform,false);wheel.AddComponent<BoxCollider>().size=Vector3.one*.2f;
                    try{
                        var nativeSpec=wheel.AddComponent(T("DV.CabControls.Spec.Wheel"));
                        // CCL's global mapper needs unrelated game-world services.
                        // Copy its documented same-name scalar fields here; this
                        // fixture exercises native input/feeder logic, not a full
                        // train-world proxy replacement or headset session.
                        foreach(var field in typeof(CCL.Types.Proxies.Controls.WheelProxy).GetFields(BindingFlags.Public|BindingFlags.Instance)){
                            var dest=nativeSpec.GetType().GetField(field.Name,BF);if(dest!=null&&dest.FieldType.IsAssignableFrom(field.FieldType))dest.SetValue(nativeSpec,field.GetValue(spec));
                        }
                        SetField(nativeSpec,"colliderGameObjects",new[]{wheel});SetField(nativeSpec,"nonVrStaticInteractionArea",null);
                        var impl=wheel.AddComponent(assembly.GetType(mode,true));
                        var baseType=assembly.GetType("DV.CabControls.WheelBase",true);
                        // Base initialization creates real native joint/value logic without
                        // requiring a headset/controller singleton in the Editor fixture.
                        var direct=new DynamicMethod("NativeWheelBaseAwake133",typeof(void),new[]{typeof(object)},typeof(Proto5ATBuild),true);var il=direct.GetILGenerator();il.Emit(OpCodes.Ldarg_0);il.Emit(OpCodes.Castclass,baseType);il.Emit(OpCodes.Call,baseType.GetMethod("Awake",BF|BindingFlags.DeclaredOnly));il.Emit(OpCodes.Ret);((Action<object>)direct.CreateDelegate(typeof(Action<object>)))(impl);
                        // The real implementations' IsGrabbed needs their private handler.
                        // Create the actual native handler/interactable while inactive.
                        if(mode.Contains("VRTK")){
                            var interactable=wheel.AddComponent(assembly.GetType("DV.CabControls.VRTK.VRTK_ControlImplBaseInteractableObject",true));
                            impl.GetType().GetField("interactable",BF).SetValue(impl,interactable);
                        }else{
                            var handlerType=T("DV.Interaction.GrabHandlerHingeJoint");var handler=wheel.AddComponent(handlerType);impl.GetType().GetField("grabHandler",BF).SetValue(impl,handler);
                        }
                        require(!wheel.GetComponent(assembly.GetType("SteppedJoint",true)),"No SteppedJoint in "+mode);
                        var joint=wheel.GetComponent<HingeJoint>();require(joint&&!joint.useSpring,"Native free wheel has no return-to-zero spring "+mode);
                        var set=baseType.GetMethod("SetValue",BF);var feed=wheel.AddComponent(T("DV.Simulation.Brake.HandbrakeFeeder"));
                        float seen=0;Action<float> callback=value=>seen=value;feed.GetType().GetMethod("Init").Invoke(feed,new object[]{0f,callback});feed.GetType().GetMethod("SetupControlChangedListeners").Invoke(feed,null);
                        foreach(float value in new[]{0f,.173f,.647f,1f,0f}){
                            var args=set.GetParameters().Length==2?new object[]{value,Enum.ToObject(set.GetParameters()[1].ParameterType,0)}:new object[]{value};set.Invoke(impl,args);
                            float actual=(float)baseType.GetProperty("Value").GetValue(impl,null);require(Mathf.Abs(actual-value)<.00001f,"Continuous handbrake value "+value+" "+mode);
                            float angle=Mathf.Lerp(-170,170,value);require(Quaternion.Angle(wheel.transform.localRotation,Quaternion.AngleAxis(angle,spec.jointAxis))<.02f,"Correct wheel angle "+value+" "+mode);
                            require(Mathf.Abs(seen-value)<.00001f,"HandbrakeFeeder passes value "+value+" "+mode);
                        }
                        baseType.GetMethod("FireUngrabbed",BF|BindingFlags.DeclaredOnly).Invoke(impl,null);
                        require(!joint.useSpring,"Release does not enable a return spring "+mode);
                        feed.GetType().GetMethod("Deinit").Invoke(feed,null);
                    }finally{Object.DestroyImmediate(holder);}
                }
            }
            require(count==4,"Both handbrakes and both destruction counterparts checked");bundle.Unload(true);
        }catch(Exception e){code=1;checks.Add(e.ToString());Debug.LogException(e);}finally{AppDomain.CurrentDomain.AssemblyResolve-=resolver;File.WriteAllLines(Path.Combine(output,"handbrake-checks.txt"),checks);EditorApplication.Exit(code);}
    }
}
