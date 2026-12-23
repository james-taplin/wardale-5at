using System;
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
    const string FireViewPort="fiveATFireViewSignal.MUL_OUT";
    // Backhead face is Z=-2.730. Flame lies 3 mm clear of that face and the
    // ring's rear flange extends 6 mm into the plate, avoiding a floating rim.
    static readonly Vector3 FireWindowPosition=new Vector3(0,1.94f,-2.733f);
    static void BuildFireViewSignal(Transform sim)
    {
        var conn=sim.GetComponent(T(SimPrefix+"SimConnectionsDefinitionProxy"));
        Ports(sim,"fiveATFireViewConstants",("ZERO",3,100,0),("ONE",3,100,1));
        var temperature=PhysicsAffine(sim,conn,"fiveATFireViewTemperature","firebox.TEMPERATURE",1f/900,-500f/900);
        var quality=PhysicsFunction(sim,conn,"fiveATFireViewMinimum",1,temperature,"firebox.OXYGEN_AVAILABILITY","firebox.COMBUSTION_RATE_NORMALIZED","fiveATFireViewConstants.ONE");
        quality=PhysicsFunction(sim,conn,"fiveATFireViewPositive",0,quality,"fiveATFireViewConstants.ZERO");
        var glow=PhysicsAffine(sim,conn,"fiveATFireViewGlow",quality,.95f,.05f);
        NativeProduct(sim,conn,"fiveATFireViewSignal",glow,"firebox.FIRE_ON");
        // cp92 starter glow: .6 while the electric starter runs, 1 during the ignition trial.
        var starterRun=PhysicsAffine(sim,conn,"fiveATStarterGlowRun","oilValve.STARTER_RUN",.6f,0);
        var starterIgnition=PhysicsAffine(sim,conn,"fiveATStarterGlowIgnition","oilValve.IGNITION",.4f,0);
        NativeSum(sim,conn,"fiveATStarterGlow",starterRun,starterIgnition);
        SerializeDefinition(conn);
        Line("Sealed fire view: native temperature/combustion/oxygen indication; no power or simulation feedback.");
    }
    // Circular cross sections around local Z. Profiles run from the inner rear
    // throat outward, round the rim, then back inward, facing the cab (-Z).
    static Mesh FireWindowMesh(string name, Vector2[] profile, bool disc=false)
    {
        const int segments=48;
        var vertices=new List<Vector3>();var uv=new List<Vector2>();var triangles=new List<int>();
        if(disc) {
            vertices.Add(new Vector3(0,0,profile[0].y));uv.Add(new Vector2(.5f,.5f));
            for(int i=0;i<=segments;i++){float a=i*2*Mathf.PI/segments;var p=new Vector2(Mathf.Cos(a),Mathf.Sin(a));vertices.Add(new Vector3(p.x*profile[0].x,p.y*profile[0].x,profile[0].y));uv.Add(p*.5f+Vector2.one*.5f);}
            for(int i=0;i<segments;i++)triangles.AddRange(new[]{0,i+2,i+1});
        } else {
            for(int j=0;j<profile.Length;j++)for(int i=0;i<=segments;i++){float a=i*2*Mathf.PI/segments;vertices.Add(new Vector3(Mathf.Cos(a)*profile[j].x,Mathf.Sin(a)*profile[j].x,profile[j].y));uv.Add(new Vector2((float)i/segments,(float)j/(profile.Length-1)));}
            for(int j=0;j<profile.Length-1;j++)for(int i=0;i<segments;i++){int a=j*(segments+1)+i,b=a+segments+1;triangles.AddRange(new[]{a,a+1,b,a+1,b+1,b});}
        }
        var mesh=new Mesh{name=name};mesh.SetVertices(vertices);mesh.SetUVs(0,uv);mesh.SetTriangles(triangles,0);mesh.RecalculateNormals();mesh.RecalculateBounds();
        AssetDatabase.CreateAsset(mesh,Work+"/"+name+".asset");return mesh;
    }
    static MeshRenderer FirePart(Transform parent,string name,Mesh mesh,Material material)
    {
        var t=Child(parent,name,Vector3.zero);t.gameObject.AddComponent<MeshFilter>().sharedMesh=mesh;
        var r=t.gameObject.AddComponent<MeshRenderer>();r.sharedMaterial=material;r.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;return r;
    }
    static void BuildFireWindow(GameObject interior)
    {
        var shader=Shader.Find("5AT/Sealed Fire Window");
        if(!shader || ShaderUtil.ShaderHasError(shader))throw new InvalidOperationException("Fire-window shader missing or failed compilation");
        var root=Child(interior.transform,"Sealed fire viewing window",FireWindowPosition);
        var rim=LampMaterial("fire_window_rim",new Color(.14f,.16f,.17f),0);rim.SetFloat("_Metallic",.75f);rim.SetFloat("_Glossiness",.42f);
        var profile=new[]{new Vector2(.065f,0),new Vector2(.070f,-.025f),new Vector2(.077f,-.032f),new Vector2(.093f,-.032f),new Vector2(.098f,-.025f),new Vector2(.098f,.009f)};
        FirePart(root,"Refractory throat and retaining ring",FireWindowMesh("fire_window_ring",profile),rim);
        var fire=new Material(shader){name="fire_window_combustion"};AssetDatabase.CreateAsset(fire,Work+"/fire_window_combustion.mat");
        var renderer=FirePart(root,"Flame behind sealed glass",FireWindowMesh("fire_window_flame",new[]{new Vector2(.066f,0)},true),fire);
        var glass=new Material(Shader.Find("Standard")){name="fire_window_glass"};glass.SetColor("_Color",new Color(.20f,.24f,.25f,.10f));glass.SetFloat("_Glossiness",.92f);
        glass.SetFloat("_Mode",3);glass.SetInt("_SrcBlend",(int)UnityEngine.Rendering.BlendMode.One);glass.SetInt("_DstBlend",(int)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha);glass.SetInt("_ZWrite",0);
        glass.EnableKeyword("_ALPHAPREMULTIPLY_ON");glass.renderQueue=3000;AssetDatabase.CreateAsset(glass,Work+"/fire_window_glass.mat");
        FirePart(root,"Sealed refractory glass",FireWindowMesh("fire_window_glass",new[]{new Vector2(.072f,-.026f)},true),glass);
        // cp92: additive starter flame glow just in front of the main flame; the native
        // indicator lag fades dark -> ignition flash -> low starter flicker.
        var glowShader=Shader.Find("5AT/Starter Flame Glow");
        if(!glowShader || ShaderUtil.ShaderHasError(glowShader))throw new InvalidOperationException("Starter flame glow shader missing or failed compilation");
        var glowMaterial=new Material(glowShader){name="fire_window_starter_glow"};AssetDatabase.CreateAsset(glowMaterial,Work+"/fire_window_starter_glow.mat");
        var glowRenderer=FirePart(root,"Starter flame glow",FireWindowMesh("fire_window_starter_glow",new[]{new Vector2(.066f,-.004f)},true),glowMaterial);
        glowRenderer.receiveShadows=false;
        var glowIndicator=Add(glowRenderer.gameObject,"CCL.Types.Proxies.Indicators.IndicatorEmissionProxy");
        Set(glowIndicator,"binary",false);Set(glowIndicator,"minValue",0f);Set(glowIndicator,"maxValue",1f);Set(glowIndicator,"lag",.35f);Set(glowIndicator,"emissionColor",Color.white);
        Set(glowIndicator,"renderers",new List<Object>{glowRenderer});PortRead(glowRenderer.gameObject,"fiveATStarterGlow.OUT");
        var indicator=Add(renderer.gameObject,"CCL.Types.Proxies.Indicators.IndicatorEmissionProxy");
        Set(indicator,"binary",false);Set(indicator,"minValue",0f);Set(indicator,"maxValue",1f);Set(indicator,"lag",0f);Set(indicator,"emissionColor",Color.white);
        Set(indicator,"renderers",new List<Object>{renderer});PortRead(renderer.gameObject,FireViewPort);
        // Temperature/combustion already have native smoothing; shader supplies flicker.
        // No door, interaction, collider opening, flame trigger, particles or runtime script.
    }
    static void ValidateFireWindow(GameObject root,GameObject interior,Action<bool,string> check)
    {
        check(!interior.transform.Find("Controls/Control sight_hole"),"obsolete lower firedoor and viewing hatch removed");
        var window=interior.transform.Find("Sealed fire viewing window");
        check(window && window.Find("Flame behind sealed glass") && window.Find("Sealed refractory glass"),"sealed animated fire window retained below arm-height firing controls");
        if(window) {
            var flame=window.Find("Flame behind sealed glass");
            check(Get<string>(flame.GetComponent(T("CCL.Types.Proxies.Indicators.IndicatorPortReaderProxy")),"portId")==FireViewPort,"sealed window reads live native combustion state");
            check(window.localPosition==FireWindowPosition && interior.transform.Find("Controls/Control ignition_spray").position.y>window.position.y+.098f,"fire window sits centrally below existing firing controls");
            check(!window.GetComponentInChildren<Collider>() && !window.GetComponentsInChildren<Component>().Any(c=>c.GetType().Namespace!=null && c.GetType().Namespace.StartsWith("CCL.Types.Proxies.Controls")),"fire window is sealed and has no obsolete hatch interaction");
        }
        var controller=root.GetComponentInChildren(T("CCL.Types.Proxies.Controllers.CabLightsControllerProxy"),true);
        var so=new SerializedObject(controller);var lamps=so.FindProperty("lights");var renderers=so.FindProperty("lightRenderers");
        var lamp=(GameObject)lamps.GetArrayElementAtIndex(0).objectReferenceValue;
        check(lamp.GetComponent<Light>().enabled && !lamp.activeSelf,"cab light can be enabled by native GameObject switching and starts off");
        check(renderers.arraySize==1 && renderers.GetArrayElementAtIndex(0).objectReferenceValue,"modelled roof-lamp lens is wired to native cab controller");
        check(Get<string>(controller,"controlId")=="fiveATCabLight.EXT_IN" && Get<string>(controller,"powerFuseId")=="fiveATLighting.OUT","cab fixture follows cab switch and combined MAIN/LIGHTS breaker");
    }
    public static void CheckFireWindow()
    {
        string managed=@"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed",ccl=@"B:\SteamLibrary\steamapps\common\Derail Valley\Mods\DVCustomCarLoader";
        ResolveEventHandler resolve=(sender,e)=>{foreach(string dir in new[]{managed,ccl}){string p=Path.Combine(dir,new AssemblyName(e.Name).Name+".dll");if(File.Exists(p))return Assembly.LoadFrom(p);}return null;};
        AppDomain.CurrentDomain.AssemblyResolve+=resolve;var report=new StringBuilder();int code=0;
        try {
            Assembly.LoadFrom(Path.Combine(managed,"DV.Simulation.dll"));Assembly.LoadFrom(Path.Combine(ccl,"CCL.Importer.dll"));
            var prefab=AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_CCL_CARS/PROTO 5AT/PROTO5AT_template.prefab");
            var ids=prefab.transform.Find("[sim]").Cast<Transform>().Where(x=>x.name.StartsWith("fiveATFireView")).Select(x=>x.name).ToArray();
            var supplied=new Dictionary<string,float>{{"firebox.TEMPERATURE",1400},{"firebox.OXYGEN_AVAILABILITY",1},{"firebox.COMBUSTION_RATE_NORMALIZED",1},{"firebox.FIRE_ON",0}};
            using(var graph=new PhysicsGraph(prefab,ids,supplied)) {
                foreach(var s in new[]{("off",1400f,1f,1f,0f,0f),("hot",1400f,1f,1f,1f,1f),("low air",1400f,.1f,1f,1f,.145f),("low fuel",1400f,1f,.1f,1f,.145f),("cold ignition",500f,1f,1f,1f,.05f),("relight",1400f,1f,1f,1f,1f),("extinguished",1400f,1f,1f,0f,0f)}) {
                    NativeSet(graph.ports["firebox.TEMPERATURE"],s.Item2);NativeSet(graph.ports["firebox.OXYGEN_AVAILABILITY"],s.Item3);NativeSet(graph.ports["firebox.COMBUSTION_RATE_NORMALIZED"],s.Item4);NativeSet(graph.ports["firebox.FIRE_ON"],s.Item5);
                    for(int i=0;i<3;i++)graph.Tick(.02f);float actual=graph.Read(FireViewPort);bool ok=Mathf.Abs(actual-s.Item6)<.0001f;
                    report.AppendLine((ok?"PASS ":"FAIL ")+s.Item1+" -> "+actual);if(!ok)code=1;
                }
            }
        }catch(Exception e){report.AppendLine(e.ToString());code=1;}
        finally {AppDomain.CurrentDomain.AssemblyResolve-=resolve;}
        string outputDir=Environment.GetEnvironmentVariable("PROTO_CHECK_OUT")??OutPath("build_out/fire-window-checks");Directory.CreateDirectory(outputDir);
        report.AppendLine("exit code: "+code);File.WriteAllText(Path.Combine(outputDir,"native-fire-window-checks.txt"),report.ToString());EditorApplication.Exit(code);
    }
    public static void ReviewFireWindow()
    {
        string dir=Environment.GetEnvironmentVariable("PROTO_CHECK_OUT")??OutPath("renders/fire_window_review");Directory.CreateDirectory(dir);int code=0;
        try {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            string folder="Assets/_CCL_CARS/PROTO 5AT/PROTO5AT";
            var body=Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(folder+"_template.prefab"));body.transform.Find("[interior LOD]").gameObject.SetActive(false);
            var interior=Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(folder+"_interior.prefab"));
            Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(folder+"_interactables.prefab"));
            foreach(var ps in Object.FindObjectsOfType<ParticleSystem>())ps.gameObject.SetActive(false);
            RenderSettings.ambientMode=UnityEngine.Rendering.AmbientMode.Flat;RenderSettings.ambientLight=new Color(.5f,.52f,.55f);
            var light=new GameObject("Review fill").AddComponent<Light>();light.type=LightType.Directional;light.transform.rotation=Quaternion.Euler(25,150,0);light.intensity=.6f;
            var flame=interior.transform.Find("Sealed fire viewing window/Flame behind sealed glass").GetComponent<Renderer>();
            foreach(var state in new[]{("off",0f),("weak",.145f),("hot",1f)}) {
                var block=new MaterialPropertyBlock();block.SetColor("_EmissionColor",Color.white*state.Item2);block.SetFloat("_PreviewTime",1.2f);flame.SetPropertyBlock(block);
                Capture(Path.Combine(dir,state.Item1+".png"),FireWindowPosition+new Vector3(0,0,-1.17f),FireWindowPosition,.23f);
                if(state.Item1=="hot")Capture(Path.Combine(dir,"cab_hot.png"),new Vector3(-.25f,2.85f,-4.55f),new Vector3(0,2.60f,-2.60f),0);
            }
            foreach(var state in new[]{("weak",.145f),("hot",1f)})for(int frame=0;frame<16;frame++){
                var block=new MaterialPropertyBlock();block.SetColor("_EmissionColor",Color.white*state.Item2);block.SetFloat("_PreviewTime",frame*.08f);flame.SetPropertyBlock(block);
                Capture(Path.Combine(dir,state.Item1+"_frame_"+frame.ToString("D2")+".png"),FireWindowPosition+new Vector3(0,0,-1.17f),FireWindowPosition,.13f);
            }
            var control=body.GetComponentInChildren(T("CCL.Types.Proxies.Controllers.CabLightsControllerProxy"),true);
            var so=new SerializedObject(control);var lamp=(GameObject)so.FindProperty("lights").GetArrayElementAtIndex(0).objectReferenceValue;
            var lens=(Renderer)so.FindProperty("lightRenderers").GetArrayElementAtIndex(0).objectReferenceValue;
            foreach(bool on in new[]{false,true}){lamp.SetActive(on);lens.sharedMaterial=(Material)so.FindProperty(on?"lightsLit":"lightsUnlit").objectReferenceValue;Capture(Path.Combine(dir,on?"cab_lamp_on.png":"cab_lamp_off.png"),new Vector3(.35f,3.1f,-3.9f),new Vector3(0,3.68f,-4.45f),.30f);}
        }catch(Exception e){File.WriteAllText(Path.Combine(dir,"review-error.txt"),e.ToString());code=1;}
        EditorApplication.Exit(code);
    }
}
