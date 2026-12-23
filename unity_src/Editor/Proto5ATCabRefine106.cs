// Exported-bundle cab review. Editor-only; never installs assets.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Reflection;
using System.Runtime.Serialization;
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using Object=UnityEngine.Object;
public static partial class Proto5ATBuild
{
    [Serializable]class Cab106Review{public string status,bundle,limitation;public List<string>checks=new List<string>();}
    static object Cab106Get(Component c,string name){var f=c.GetType().GetField(name,BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic);if(f==null)throw new Exception(c.GetType().Name+" missing "+name);return f.GetValue(c);}
    static readonly BindingFlags Cab106Flags=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance;
    static Type Cab106Type(string n){return AppDomain.CurrentDomain.GetAssemblies().Select(a=>a.GetType(n,false)).First(t=>t!=null);}
    static FieldInfo Cab106Field(object x,string n){for(var type=x.GetType();type!=null;type=type.BaseType){var f=type.GetField(n,Cab106Flags);if(f!=null)return f;}throw new Exception(x.GetType()+" missing "+n);}
    static object Cab106Read(object x,string n){return Cab106Field(x,n).GetValue(x);}
    static void Cab106Set(object x,string n,object v){Cab106Field(x,n).SetValue(x,v);}
    static object Cab106Raw(Type t){return FormatterServices.GetUninitializedObject(t);}
    static object Cab106Raw(string t){return Cab106Raw(Cab106Type(t));}
    static object Cab106Call(object x,string n,params object[]args){return x.GetType().GetMethod(n,Cab106Flags).Invoke(x,args);}
    static object Cab106Port(Type t,float value){var p=Cab106Raw(t);Cab106Set(p,"value",value);return p;}
    static void Cab106PortValue(object p,float v){p.GetType().GetProperty("Value").SetValue(p,v);}
    static void Cab106Native(GameObject root,MonoBehaviour[]all,Component gauge,Component reader,Component lightControl,Component control,Component power,Action<bool,string>require)
    {
        string managed=@"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed";
        AppDomain.CurrentDomain.AssemblyResolve+=(s,e)=>{string p=Path.Combine(managed,new AssemblyName(e.Name).Name+".dll");return File.Exists(p)?Assembly.LoadFrom(p):null;};
        Assembly.LoadFrom(Path.Combine(managed,"DV.Simulation.dll"));Assembly.LoadFrom(Path.Combine(managed,"Assembly-CSharp.dll"));
        var fixture=new GameObject("Cab106 isolated native fixture");fixture.SetActive(false);
        var actualLight=fixture.AddComponent(Cab106Type("DV.Simulation.Cars.CabLightsController"));
        foreach(string n in new[]{"lights","lightRenderers","lightsLit","lightsUnlit","lightsOnControlThreshold"})Cab106Set(actualLight,n,Cab106Get(lightControl,n));
        var def=Activator.CreateInstance(Cab106Type("LocoSim.Definitions.ExternalControlDefinition"));Cab106Set(def,"ID","fiveATCubby");Cab106Set(def,"defaultValue",Cab106Get(control,"defaultValue"));Cab106Set(def,"saveState",Cab106Get(control,"saveState"));
        var external=Cab106Call(def,"InstantiateImplementation");var sw=Cab106Read(external,"controlExtIn");require((float)Cab106Read(sw,"value")==0&&!(bool)external.GetType().GetProperty("HasSaveData").GetValue(external),"Actual native ExternalControl initializes off and has no save data");
        var tenderPort=Cab106Port(sw.GetType(),0);Cab106Set(tenderPort,"valueType",Cab106Read(sw,"valueType"));Cab106Set(actualLight,"controlPort",tenderPort);var fuse=Cab106Raw(Cab106Field(actualLight,"powerFuse").FieldType);Cab106Set(actualLight,"powerFuse",fuse);
        var consumer=fixture.AddComponent(Cab106Type("DV.Simulation.Controllers.BroadcastPortValueConsumer"));Cab106Set(consumer,"consumerPort",tenderPort);Cab106Set(consumer,"connectionTag","FIVE_AT_CUBBY");Cab106Set(consumer,"disconnectedValue",0f);Cab106Set(consumer,"propagateConsumerValueChangeBackToProvider",false);
        require((bool)Cab106Call(consumer,"IsCompatible","FIVE_AT_CUBBY",Cab106Read(sw,"valueType")),"Native broadcast accepts matching CUBBY tag/value type");Cab106Call(consumer,"Connect",sw);
        var fuseProxy=all.Single(c=>c.GetType().Name=="FuseControllerDefinitionProxy"&&(string)Cab106Get(c,"fuseId")=="fiveATLightFuse.POWER");var fc=Cab106Raw("LocoSim.Implementations.FuseController");
        foreach(string n in new[]{"setThreshold","isActiveWhenOverThreshold"})Cab106Set(fc,n,Cab106Get(fuseProxy,n));
        var fr=Cab106Raw(Cab106Field(fc,"fuseRef").FieldType);fr.GetType().GetFields(Cab106Flags).Single(f=>f.FieldType==fuse.GetType()).SetValue(fr,fuse);Cab106Set(fc,"fuseRef",fr);
        var pr=Cab106Raw(Cab106Field(fc,"controllingPort").FieldType);var supply=Cab106Port(Cab106Field(pr,"port").FieldType,0);Cab106Set(pr,"port",supply);Cab106Set(fc,"controllingPort",pr);
        var load=Cab106Raw("LocoSim.Implementations.PowerFunction");Cab106Set(load,"multiplier",Cab106Get(power,"multiplier"));Cab106Set(load,"exponent",Cab106Get(power,"exponent"));var watts=Cab106Port(Cab106Field(load,"output").FieldType,0);Cab106Set(load,"output",watts);
        var lights=(GameObject[])Cab106Get(lightControl,"lights");var renderers=(Renderer[])Cab106Get(lightControl,"lightRenderers");
        foreach(float main in new[]{0f,1f,0f,1f})foreach(float request in new[]{0f,1f,0f,1f})
        {
            Cab106PortValue(supply,main);Cab106Call(fc,"Tick",.1f);Cab106PortValue(sw,request);Cab106Call(actualLight,"UpdateLightState");Cab106Call(load,"OnInPortUpdated",request);bool expected=main>.5f&&request>.5f;
            require(lights.All(g=>g.activeSelf==expected)&&renderers.All(r=>r.sharedMaterial==(Material)Cab106Get(lightControl,expected?"lightsLit":"lightsUnlit")),"Actual native CUBBY main="+main+" switch="+request);
            require(Mathf.Abs((float)Cab106Read(watts,"value")-7*request)<.001f,"Actual native CUBBY PowerFunction request="+request+" watts="+Cab106Read(watts,"value"));
            float draw=(float)Cab106Call(fr,"ProcessInput",(float)Cab106Read(watts,"value"));require(Mathf.Abs(draw-7*request*main)<.001f,"Actual native downstream FuseReference incremental cubby draw supply="+main+" switch="+request+" watts="+draw);
        }
        var distance=lights.Single().transform.parent.gameObject;
        require(all.Any(c=>c.GetType().Name=="CarLightsOptimizerProxy"&&((GameObject[])Cab106Get(c,"cabLights")).Contains(distance)),"Native distance optimizer owns a separate cubby ancestor gate");
        distance.SetActive(false);distance.SetActive(true);require(lights.All(g=>g.activeSelf),"Powered cubby state survives far/near gate cycle");
        Cab106Call(consumer,"Disconnect");Cab106Call(actualLight,"UpdateLightState");require(lights.All(g=>!g.activeSelf),"Native tender broadcast disconnect extinguishes cubby light");distance.SetActive(false);distance.SetActive(true);require(lights.All(g=>!g.activeSelf),"Disconnected cubby cannot relight after proximity cycle");
        var ng=gauge.gameObject.AddComponent(Cab106Type("IndicatorGauge"));foreach(string n in new[]{"needle","minValue","maxValue","minAngle","maxAngle","rotationAxis","unclamped"})Cab106Set(ng,n,Cab106Get(gauge,n));
        var nr=gauge.gameObject.AddComponent(Cab106Type("DV.Simulation.Ports.IndicatorPortReader"));foreach(string n in new[]{"portId","fuseId","valueMultiplier","valueOffset","useAbsoluteValue","useZeroAsDefaultValue"})Cab106Set(nr,n,Cab106Get(reader,n));
        var water=Cab106Port(sw.GetType(),1);Cab106Call(nr,"Init",water,null,null);
        foreach(float value in new[]{1f,.5f,0f,.2f,1f}){Cab106PortValue(water,value);var expected=Quaternion.AngleAxis(Mathf.Lerp((float)Cab106Get(gauge,"minAngle"),(float)Cab106Get(gauge,"maxAngle"),value),(Vector3)Cab106Get(gauge,"rotationAxis"));require(Quaternion.Angle(((Transform)Cab106Get(gauge,"needle")).localRotation,expected)<.01f,"Actual native reader/gauge normalized water="+value);}
        Cab106Call(nr,"Deinit");
        // Suppress only the game-global listener cleanup in this process-only
        // fixture; it has no AppUtil/session. No runtime asset receives this.
        var unload=AppDomain.CurrentDomain.GetAssemblies().SelectMany(a=>{try{return a.GetTypes();}catch(ReflectionTypeLoadException e){return e.Types.Where(t=>t!=null).ToArray();}catch{return new Type[0];}}).FirstOrDefault(t=>t.Name=="UnloadWatcher");if(unload!=null){var uf=unload.GetField("isUnloading",BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Static);if(uf!=null)uf.SetValue(null,true);}
    }
    public static void ReviewCabRefine106Prototype()
    {
        int code=0;AssetBundle bundle=null,native=null;GameObject root=null;Cubemap reviewSky=null;var report=new Cab106Review();
        string dir=Environment.GetEnvironmentVariable("PROTO_ARTWORK106_CAB_VIEWS")??OutPath("reference/cp106_artwork/cab/refined_views");Directory.CreateDirectory(dir);
        string full=Environment.GetEnvironmentVariable("PROTO_AO_FULL");
        try
        {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            string path=Environment.GetEnvironmentVariable("PROTO_ARTWORK106_CAB_BUNDLE")??OutPath("build_out/artwork106_cab_refined_v3/Wardale 5AT/ccl_bundle");report.bundle=path;
            native=AssetBundle.LoadFromFile(OutPath(AO100Dir+"/support/ao100_native_review_only"));var stock=native.LoadAllAssets<Shader>().Single(x=>x.name=="Standard");
            bundle=AssetBundle.LoadFromFile(path);if(!bundle)throw new Exception("Cab bundle failed to reload");
            Environment.SetEnvironmentVariable("PROTO_AO_FULL","1");root=AO100Spawn(bundle.LoadAllAssets<CCL.Types.CustomCarPack>().Single(),stock,"ao_off");
            var all=root.GetComponentsInChildren<MonoBehaviour>(true).Where(x=>x).ToArray();
            Action<bool,string>require=(pass,msg)=>{if(!pass)throw new Exception(msg);report.checks.Add(msg);};
            var control=all.Single(c=>c.GetType().Name=="ExternalControlDefinitionProxy"&&(string)Cab106Get(c,"ID")=="fiveATCubby");
            require(Convert.ToSingle(Cab106Get(control,"defaultValue"))==0&&!Convert.ToBoolean(Cab106Get(control,"saveState")),"CUBBY resets off on load");
            var power=all.Single(c=>c.GetType().Name=="PowerFunctionDefinitionProxy"&&(string)Cab106Get(c,"ID")=="fiveATCubbyLoad");require(Convert.ToSingle(Cab106Get(power,"multiplier"))==7,"CUBBY native load is 7 watts");
            var lightControl=all.Single(c=>c.name=="Artwork106 CUBBY native lighting");require((string)Cab106Get(lightControl,"controlId")=="fiveATCubby.SWITCH"&&(string)Cab106Get(lightControl,"powerFuseId")=="fiveATLightFuse.POWER","CUBBY uses tender broadcast and existing native MAIN power fuse");
            var gauge=all.Single(c=>c.name=="Artwork106 tender WATER needle"&&c.GetType().Name=="IndicatorGaugeProxy");var needle=(Transform)Cab106Get(gauge,"needle");
            require(needle&&Convert.ToSingle(Cab106Get(gauge,"minValue"))==0&&Convert.ToSingle(Cab106Get(gauge,"maxValue"))==1,"Water gauge references a valid native needle and normalized range");
            var reader=all.Single(c=>c.name==gauge.name&&c.GetType().Name=="IndicatorPortReaderProxy");require((string)Cab106Get(reader,"portId")=="water.NORMALIZED"&&(string)Cab106Get(reader,"fuseId")=="","Water gauge reads tender resource directly without electrical gating");
            foreach(var c in all.Where(c=>c.name.Contains("CUBBY")||c.name.Contains("WATER")||c.name=="Cab106 rear door glass"))
            {
                var m=c.GetType().GetMethod("Validate",new[]{typeof(string).MakeByRefType(),typeof(string).MakeByRefType()});if(m==null)continue;var args=new object[]{null,null};var value=m.Invoke(c,args);require(!value.ToString().ToLowerInvariant().Contains("fail"),c.GetType().Name+" native self-validation: "+value+" "+args[0]);
            }
            var glass=root.GetComponentsInChildren<Transform>(true).Single(x=>x.name=="Cab106 rear door glass");require(glass.GetComponent<BoxCollider>()&&!glass.GetComponent<MeshCollider>(),"Rear glass uses a legal native BoxCollider");require(glass.GetComponents<Component>().Any(c=>c&&c.GetType().Name=="WindowProxy"),"Rear glass has native rain-window proxy");
            var breaking=all.Single(c=>c.GetType().Name=="WindowsBreakingControllerProxy");var windows=(GameObject[])Cab106Get(breaking,"windowColliders");require(!windows.Any(g=>g&&g.name==glass.name),"No unsafe cross-prefab rear-glass break-controller reference");
            Cab106Native(root,all,gauge,reader,lightControl,control,power,require);
            RenderSettings.ambientMode=UnityEngine.Rendering.AmbientMode.Flat;RenderSettings.ambientLight=new Color(.42f,.44f,.48f);
            reviewSky=new Cubemap(32,TextureFormat.RGBA32,true);foreach(CubemapFace face in new[]{CubemapFace.PositiveX,CubemapFace.NegativeX,CubemapFace.PositiveY,CubemapFace.NegativeY,CubemapFace.PositiveZ,CubemapFace.NegativeZ}){var pixels=new Color[1024];for(int y=0;y<32;y++)for(int x=0;x<32;x++){float up=face==CubemapFace.PositiveY?1:face==CubemapFace.NegativeY?0:(y+.5f)/32;pixels[y*32+x]=Color.Lerp(new Color(.18f,.19f,.20f),new Color(.58f,.61f,.65f),up);}reviewSky.SetPixels(pixels,face);}reviewSky.Apply(true,false);RenderSettings.defaultReflectionMode=UnityEngine.Rendering.DefaultReflectionMode.Custom;RenderSettings.customReflection=reviewSky;RenderSettings.reflectionIntensity=.7f;
            var cameraGO=new GameObject("Cab106 review camera");var camera=cameraGO.AddComponent<Camera>();camera.cullingMask=1<<29;camera.clearFlags=CameraClearFlags.SolidColor;camera.backgroundColor=new Color(.07f,.08f,.10f);camera.nearClipPlane=.025f;camera.farClipPlane=60;camera.renderingPath=RenderingPath.DeferredShading;
            var keyGO=new GameObject("Cab106 studio fill");var key=keyGO.AddComponent<Light>();key.type=LightType.Directional;key.intensity=.65f;key.cullingMask=1<<29;key.transform.rotation=Quaternion.Euler(40,135,0);
            Action<string,AO100View>capture=(filename,view)=>{var im=AO100Capture(camera,view,1600,1200);File.WriteAllBytes(Path.Combine(dir,filename+".png"),im.EncodeToPNG());Object.DestroyImmediate(im);};
            capture("rear_door_window_and_cubby_switch",new AO100View("rear",new Vector3(0,2.65f,-3.75f),new Vector3(.08f,2.45f,-4.95f),1.08f));
            var lamp=root.GetComponentsInChildren<Light>(true).Single(x=>x.name=="Artwork106 CUBBY downward light");lamp.enabled=true;
            for(int state=0;state<2;state++){lamp.gameObject.SetActive(state==1);foreach(var r in (Renderer[])Cab106Get(lightControl,"lightRenderers"))r.sharedMaterial=(Material)Cab106Get(lightControl,state==1?"lightsLit":"lightsUnlit");capture("cubby_studio_forced_"+(state==1?"on":"off"),new AO100View("cubby",new Vector3(0,2.70f,-5.45f),new Vector3(0,2.61f,-6.44f),1.0f));}
            float min=Convert.ToSingle(Cab106Get(gauge,"minAngle")),max=Convert.ToSingle(Cab106Get(gauge,"maxAngle"));var axis=(Vector3)Cab106Get(gauge,"rotationAxis");
            foreach(float f in new[]{0f,.5f,1f}){needle.localRotation=Quaternion.AngleAxis(Mathf.Lerp(min,max,f),axis);capture("water_gauge_native_formula_"+Mathf.RoundToInt(f*100),new AO100View("gauge",new Vector3(0,2.75f,-5.9f),new Vector3(0,2.75f,-6.365f),.16f));}
            key.transform.rotation=Quaternion.LookRotation(new Vector3(.55f,-.3f,1f));key.intensity=1.3f;
            capture("cab_control_visuals",new AO100View("controls",new Vector3(-.15f,2.62f,-4.15f),new Vector3(0,2.55f,-2.8f),.8f));
            capture("cab_floor_control_visuals",new AO100View("floor controls",new Vector3(-.2f,2.4f,-4.05f),new Vector3(-.2f,1.82f,-3.1f),.55f));
            // Neutral raking-light comparison isolates geometry quality from
            // absent studio environment reflections on polished cab materials.
            Object.DestroyImmediate(root);root=null;bundle.Unload(true);bundle=null;
            key.intensity=1.3f;key.transform.rotation=Quaternion.LookRotation(new Vector3(.55f,-.3f,1f));RenderSettings.ambientLight=new Color(.18f,.18f,.18f);
            foreach(string state in new[]{"baseline","candidate"})
            {
                bundle=AssetBundle.LoadFromFile(state=="baseline"?OutPath("build_out/release101_beta/Wardale 5AT/ccl_bundle"):path);root=AO100Spawn(bundle.LoadAllAssets<CCL.Types.CustomCarPack>().Single(),stock,"ao_off");
                foreach(var choice in new[]{new[]{"handwheel","ctl_oil_burner"},new[]{"regulator","ctl_regulator"},new[]{"brake_grip","ctl_train_brake"},new[]{"whistle_grip","ctl_whistle"},new[]{"tender_handbrake","tender_ctl_handbrake"}})
                {
                    var source=root.GetComponentsInChildren<MeshFilter>(true).First(x=>(x.name==choice[1]||(x.transform.parent&&x.transform.parent.name==choice[1]))&&x.GetComponent<Renderer>()&&x.GetComponent<Renderer>().enabled);
                    var display=new GameObject("Cab106 isolated control clay");display.layer=29;display.AddComponent<MeshFilter>().sharedMesh=source.sharedMesh;var renderer=display.AddComponent<MeshRenderer>();
                    var clay=new Material(stock);clay.SetColor("_Color",new Color(.42f,.45f,.48f));clay.SetFloat("_Metallic",0);clay.SetFloat("_Glossiness",.32f);renderer.sharedMaterials=Enumerable.Repeat(clay,source.sharedMesh.subMeshCount).ToArray();
                    display.transform.rotation=source.transform.rotation;display.transform.localScale=source.transform.lossyScale;var bounds=renderer.bounds;display.transform.position-=bounds.center;bounds=renderer.bounds;
                    root.SetActive(false);float size=Mathf.Max(bounds.extents.x,bounds.extents.y,bounds.extents.z)*1.22f;
                    capture("geometry_"+choice[0]+"_"+state,new AO100View("control clay",choice[0]=="tender_handbrake"?new Vector3(-.22f,.45f,-.4f):new Vector3(-.18f,.12f,-.50f),Vector3.zero,size));root.SetActive(true);Object.DestroyImmediate(display);Object.DestroyImmediate(clay);
                }
                Object.DestroyImmediate(root);root=null;bundle.Unload(true);bundle=null;
            }
            report.status="export_reload_and_native_isolated_methods_pass";report.limitation="Actual installed native ExternalControl, Broadcast consumer, FuseController, CabLightsController, PowerFunction and IndicatorPortReader/IndicatorGauge methods tested in isolated fixtures. Studio image lamp states forced. Continuous in-game input, actual save, rain, damage/repair and streaming acceptance remain required.";
            File.WriteAllText(Path.Combine(dir,"README.txt"),report.limitation);Object.DestroyImmediate(keyGO);Object.DestroyImmediate(cameraGO);
        }
        catch(Exception e){code=1;report.status="failed";report.limitation=e.ToString();Debug.LogException(e);}
        finally{File.WriteAllText(Path.Combine(dir,"review.json"),JsonUtility.ToJson(report,true));Environment.SetEnvironmentVariable("PROTO_AO_FULL",full);if(root)Object.DestroyImmediate(root);if(bundle)bundle.Unload(true);if(native)native.Unload(true);if(reviewSky)Object.DestroyImmediate(reviewSky);EditorApplication.Exit(code);}
    }
}
