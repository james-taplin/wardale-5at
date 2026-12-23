using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    [Serializable] class BrakePlan102 {public string name;public Vector3 centre,size,grip;}
    [Serializable] class CabPlan102 {public float trainLift=TrainBrakeLift102;public Color green=AncillaryEmission102;public Vector2 pedalScale=PedalScale102;public Vector3 labelPosition;public Quaternion labelRotation;public List<BrakePlan102> brakes=new List<BrakePlan102>();}
    public static void PrepareCabPolish102()
    {
        int code=0;AssetBundle bundle=null;GameObject root=null;string dir=OutPath(Cab102Dir);Directory.CreateDirectory(dir);Directory.CreateDirectory(Cab102Assets);
        try
        {
            AssetDatabase.Refresh();EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            bundle=AssetBundle.LoadFromFile(OutPath("build_out/ao100_candidate/Wardale 5AT/ccl_bundle"));
            root=AO100Spawn(bundle.LoadAllAssets<CCL.Types.CustomCarPack>().Single(),Shader.Find("Standard"),"ao_on");
            var cab=root.transform.Find("PROTO5AT_interior(Clone)");var controls=cab.Find("Controls");var plan=new CabPlan102();
            foreach(string name in new[]{"train_brake","independent_brake"})
            {var c=controls.Find("Control "+name);var b=BrakeGripBounds102(c);plan.brakes.Add(new BrakePlan102{name=name,centre=b.center,size=b.size,grip=c.Find("Interaction "+name).localPosition});}
            var temporary=new List<MeshCollider>();foreach(var f in root.GetComponentsInChildren<MeshFilter>(false))
            {
                if(f.transform.IsChildOf(controls)||f.name.Contains("label")||f.name.Contains("Plate"))continue;
                if(!f.GetComponentsInParent<Transform>(true).Any(t=>t.name.StartsWith("cab_shell")||t.name.StartsWith("cab_floor")))continue;
                var c=f.gameObject.AddComponent<MeshCollider>();c.sharedMesh=f.sharedMesh;temporary.Add(c);
            }
            Physics.SyncTransforms();var hit=Physics.RaycastAll(new Vector3(-.47f,1.67f,-3.43f),Vector3.down,.5f).Where(h=>temporary.Contains(h.collider)).OrderBy(h=>h.distance).FirstOrDefault();
            if(!hit.collider)throw new Exception("Floor label requires a measured real cab floor hit");
            plan.labelPosition=new Vector3(-.47f,hit.point.y-.010f,-3.43f);plan.labelRotation=Quaternion.LookRotation(Vector3.down,Vector3.forward);
            File.WriteAllText(Path.Combine(dir,"patch-plan.json"),JsonUtility.ToJson(plan,true));
            foreach(var c in temporary)Object.DestroyImmediate(c);
            var mesh=controls.Find("Control sander").GetComponentInChildren<MeshFilter>().sharedMesh;PedalTextures102(mesh);
            var supportRoot=new GameObject("Cab102 spindle support");supportRoot.AddComponent<MeshFilter>().sharedMesh=BrakeSpacerMesh102();supportRoot.AddComponent<MeshRenderer>().sharedMaterial=BrakeSpacerMaterial102();
            string supportPath=Cab102Assets+"/spindle.prefab";PrefabUtility.SaveAsPrefabAsset(supportRoot,supportPath);Object.DestroyImmediate(supportRoot);AssetDatabase.SaveAssets();
            string[] assets={supportPath,Cab102Assets+"/5AT_sander_worn_stripes_albedo.png",Cab102Assets+"/5AT_sander_worn_stripes_metal.png"};
            if(!BuildPipeline.BuildAssetBundles(dir,new[]{new AssetBundleBuild{assetBundleName="cab102_support",assetNames=assets}},BuildAssetBundleOptions.ChunkBasedCompression,BuildTarget.StandaloneWindows64))throw new Exception("Cab102 support export failed");
            File.WriteAllText(Path.Combine(dir,"prepare.txt"),"PASS measured floor and brake bounds; native UV0 paint maps and spindle support exported. No gameplay bundle or installation changed.");
        }
        catch(Exception e){code=1;File.WriteAllText(Path.Combine(dir,"prepare.txt"),e.ToString());Debug.LogException(e);}
        finally{if(root)Object.DestroyImmediate(root);if(bundle)bundle.Unload(true);EditorApplication.Exit(code);}
    }
    public static void ReviewCabPolish102()
    {
        int code=0;AssetBundle bundle=null,native=null;GameObject root=null;string dir=OutPath(Cab102Dir+"/review");Directory.CreateDirectory(dir);var log=new List<string>();
        Action<bool,string> check=(ok,s)=>{log.Add((ok?"PASS ":"FAIL ")+s);if(!ok)throw new Exception(s);};
        ResolveEventHandler resolver=(s,e)=>{string n=new AssemblyName(e.Name).Name+".dll";foreach(string d in new[]{@"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed",@"B:\SteamLibrary\steamapps\common\Derail Valley\Mods\DVCustomCarLoader"}){string p=Path.Combine(d,n);if(File.Exists(p))return Assembly.LoadFrom(p);}return null;};
        AppDomain.CurrentDomain.AssemblyResolve+=resolver;
        try
        {
            Assembly.LoadFrom(@"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed\Assembly-CSharp.dll");
            Assembly.LoadFrom(@"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed\DV.Simulation.dll");
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);native=AssetBundle.LoadFromFile(OutPath(AO100Dir+"/support/ao100_native_review_only"));var stock=native.LoadAllAssets<Shader>().Single(s=>s.name=="Standard");
            var receipt=JsonUtility.FromJson<AO100Receipt>(File.ReadAllText(OutPath("build_out/cab102_candidate/candidate-receipt.json")));
            bundle=AssetBundle.LoadFromFile(receipt.baseline);root=AO100Spawn(bundle.LoadAllAssets<CCL.Types.CustomCarPack>().Single(),stock,"ao_on");
            var oldControls=root.transform.Find("PROTO5AT_interior(Clone)/Controls");var oldTrain=oldControls.Find("Control train_brake");var oldInd=oldControls.Find("Control independent_brake");var oldA=oldTrain.Find("collider").GetComponent<BoxCollider>();var oldB=oldInd.Find("collider").GetComponent<BoxCollider>();bool reproduced=false;
            for(int i=0;i<=110&&!reproduced;i++)for(int j=0;j<=90&&!reproduced;j++)
            {oldTrain.localRotation=Quaternion.AngleAxis(i,Vector3.down);oldInd.localRotation=Quaternion.AngleAxis(j,Vector3.down);reproduced=Physics.ComputePenetration(oldA,oldA.transform.position,oldA.transform.rotation,oldB,oldB.transform.position,oldB.transform.rotation,out _,out _);}
            check(reproduced,"Frozen baseline reproduces the brake grip collision");Object.DestroyImmediate(root);root=null;bundle.Unload(true);bundle=null;
            bundle=AssetBundle.LoadFromFile(receipt.candidate,receipt.candidate_crc);check(bundle,"Actual candidate loads with native CRC");root=AO100Spawn(bundle.LoadAllAssets<CCL.Types.CustomCarPack>().Single(),stock,"ao_on");
            var cab=root.transform.Find("PROTO5AT_interior(Clone)");var controls=cab.Find("Controls");var train=controls.Find("Control train_brake");var independent=controls.Find("Control independent_brake");
            var a=train.Find("collider").GetComponent<BoxCollider>();var b=independent.Find("collider").GetComponent<BoxCollider>();int samples=0;float minGap=float.PositiveInfinity;
            for(int i=0;i<=110;i++)for(int j=0;j<=90;j++)
            {
                train.localRotation=Quaternion.AngleAxis(i,Vector3.down);independent.localRotation=Quaternion.AngleAxis(j,Vector3.down);
                bool overlaps=Physics.ComputePenetration(a,a.transform.position,a.transform.rotation,b,b.transform.position,b.transform.rotation,out _,out _);
                if(overlaps)throw new Exception("Brake physical colliders overlap at "+i+" / "+j);samples++;minGap=Mathf.Min(minGap,a.bounds.min.y-b.bounds.max.y);
            }
            train.localRotation=independent.localRotation=Quaternion.identity;Physics.SyncTransforms();check(samples==10101,"All 10101 one-degree angle pairs clear; vertical gap "+minGap.ToString("F4")+" m");
            foreach(var c in new[]{train,independent})
            {
                var expected=BrakeGripBounds102(c);var box=c.Find("collider").GetComponent<BoxCollider>();
                check(Vector3.Distance(expected.size,box.size)<.0001f,"Full visible lever grab bounds "+c.name);
                var spec=c.GetComponent(T("CCL.Types.Proxies.Controls.LeverProxy"));var grip=(Transform)NativeField(spec,"interactionPoint");check(grip&&grip.name=="Grip point 102","Original handle pull point retained "+c.name);
                var point=c.TransformPoint(expected.center);RaycastHit hit;check(box.Raycast(new Ray(point+Vector3.up*.3f,Vector3.down),out hit,.6f),"Ray reaches lever arm as well as grip "+c.name);
                check(Get<float>(spec,"jointSpring")==30&&Get<float>(spec,"jointDamper")==.5f&&Get<float>(spec,"rigidbodyMass")==.5f,"Brake interaction tuning retained "+c.name);
            }
            var caption=cab.Find(BurnerLabelRoot+"/SANDER");check(Vector3.Dot(caption.forward,Vector3.down)>.999f&&caption.position.z<-3.3f,"SANDER caption lies behind pedal facing upward");
            var foot=controls.Find("Control sander").GetComponentInChildren<Renderer>();check(foot.sharedMaterial.name=="5AT_sander_worn_stripes"&&foot.sharedMaterial.mainTexture.name=="5AT_sander_worn_stripes_albedo","Private striped pedal material exported");
            check(foot.sharedMaterial.mainTextureScale==PedalScale102&&foot.sharedMaterial.mainTexture.wrapMode==TextureWrapMode.Repeat,"Native repeat/material transform improves pedal density without changing mesh UVs");
            var loco=root.transform.Find("PROTO5AT_template(Clone)");var explosion=loco.GetComponent<CCL.Types.Proxies.ExplosionModelHandlerProxy>();explosion.AfterImport();
            var fallback=loco.Find("[interior LOD]/Controls");var spindle=fallback.Find("Train brake spindle spacer 102").GetComponent<Renderer>();var fallbackFoot=fallback.Find("Control sander").GetComponentInChildren<Renderer>(true);var originalSpindle=spindle.sharedMaterial;var originalFoot=fallbackFoot.sharedMaterial;
            var nativeHandler=StateNativeHandler(loco.gameObject,explosion);nativeHandler.GetType().GetMethod("HandleExplosionModelChange",BF).Invoke(nativeHandler,null);
            check(spindle.sharedMaterial.name.StartsWith("SOL_Exploded_")&&fallbackFoot.sharedMaterial!=originalFoot,"Native exploded state covers new spindle and striped fallback pedal");
            nativeHandler.GetType().GetMethod("RevertToUnexplodedModel",BF).Invoke(nativeHandler,null);check(spindle.sharedMaterial==originalSpindle&&fallbackFoot.sharedMaterial==originalFoot,"Native repair restores new spindle and original private striped material");Object.DestroyImmediate(nativeHandler);loco.gameObject.SetActive(true);
            // Exercise the actual native indicator writer, including off/on MPBs.
            var lamps=cab.Find("Ancillary status").GetComponentsInChildren(T("CCL.Types.Proxies.Indicators.IndicatorEmissionProxy"),true);
            foreach(var proxy in lamps)
            {
                // Isolate the unchanged native writer from CCL's whole-assembly
                // AutoMapper bootstrap; copy its exported named fields directly.
                var writer=proxy.gameObject.AddComponent(T("IndicatorEmission"));
                foreach(string field in new[]{"minValue","maxValue","lag"})SetField(writer,field,Get<float>(proxy,field));
                SetField(writer,"binary",Get<bool>(proxy,"binary"));SetField(writer,"emissionColor",NativeField(proxy,"emissionColor"));SetField(writer,"renderers",proxy.GetComponentsInChildren<Renderer>());
                writer.GetType().GetMethod("Awake",BF)?.Invoke(writer,null);
                var set=writer.GetType().GetProperty("Value",BF);if(set==null)throw new Exception("Native Indicator.Value setter not found");
                var renderers=proxy.GetComponentsInChildren<Renderer>();var renderer=renderers.Single();var mpb=new MaterialPropertyBlock();
                foreach(float value in new[]{0f,1f})
                {set.SetValue(writer,value,null);renderer.GetPropertyBlock(mpb);var actual=mpb.GetColor("_EmissionColor");var expected=value==0?Color.black:AncillaryEmission102;check(Vector3.Distance(new Vector3(actual.r,actual.g,actual.b),new Vector3(expected.r,expected.g,expected.b))<.001f,"Native green lamp off/on property block "+proxy.transform.parent.name+" = "+value);}
            }
            var camera=new GameObject("Cab102 camera").AddComponent<Camera>();camera.cullingMask=1<<29;camera.clearFlags=CameraClearFlags.SolidColor;camera.backgroundColor=new Color(.06f,.07f,.08f);camera.nearClipPlane=.015f;camera.farClipPlane=100;camera.allowHDR=true;camera.renderingPath=UnityEngine.RenderingPath.DeferredShading;
            var key=new GameObject("Cab102 key").AddComponent<Light>();key.cullingMask=1<<29;key.type=LightType.Directional;key.transform.rotation=Quaternion.Euler(35,-40,0);key.shadows=LightShadows.Soft;
            foreach(string lighting in new[]{"day","night"})
            {
                RenderSettings.ambientMode=UnityEngine.Rendering.AmbientMode.Flat;RenderSettings.ambientLight=lighting=="day"?new Color(.48f,.48f,.48f):new Color(.035f,.035f,.035f);RenderSettings.reflectionIntensity=0;key.intensity=lighting=="day"?1:.035f;
                var views=new[]{new AO100View("brakes",new Vector3(-.82f,2.75f,-3.85f),new Vector3(-.30f,2.24f,-3.14f),.47f),new AO100View("pedal",new Vector3(-.70f,2.03f,-3.85f),new Vector3(-.47f,1.43f,-3.27f),.29f),new AO100View("green_lamps",new Vector3(.65f,2.35f,-3.75f),new Vector3(.6f,2.15f,-2.8f),.32f)};
                foreach(string pose in new[]{"released","both_applied"})
                {
                    train.localRotation=Quaternion.AngleAxis(pose=="released"?0:110,Vector3.down);independent.localRotation=Quaternion.AngleAxis(pose=="released"?0:90,Vector3.down);
                    foreach(var view in views){var image=AO100Capture(camera,view);File.WriteAllBytes(Path.Combine(dir,lighting+"_"+pose+"_"+view.name+".png"),image.EncodeToPNG());Object.DestroyImmediate(image);}
                }
            }
            log.Add("PASS static exported views; no game bloom, continuous mouse/VR or stopping-force acceptance claimed");
        }
        catch(Exception e){code=1;log.Add(e.ToString());Debug.LogException(e);}
        finally{if(root)Object.DestroyImmediate(root);if(bundle)bundle.Unload(true);if(native)native.Unload(true);AppDomain.CurrentDomain.AssemblyResolve-=resolver;File.WriteAllLines(Path.Combine(dir,"checks.txt"),log);EditorApplication.Exit(code);}
    }
}
