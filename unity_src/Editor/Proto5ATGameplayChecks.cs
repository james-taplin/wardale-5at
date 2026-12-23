using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using UnityEditor;
using UnityEngine;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    public static void CheckGameplayPolish()
    {
        string dir=Environment.GetEnvironmentVariable("PROTO_CHECK_OUT")??OutPath("build_out/cp34_gameplay");Directory.CreateDirectory(dir);
        var report=new StringBuilder();int count=0,code=0;
        Action<bool,string> check=(ok,msg)=>{count++;report.AppendLine((ok?"PASS ":"FAIL ")+msg);if(!ok)code=1;};
        string managed=@"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed",ccl=@"B:\SteamLibrary\steamapps\common\Derail Valley\Mods\DVCustomCarLoader";
        ResolveEventHandler resolver=(s,e)=>{foreach(string f in new[]{managed,ccl,Path.Combine(managed,"UnityModManager")}){string p=Path.Combine(f,new AssemblyName(e.Name).Name+".dll");if(File.Exists(p))return Assembly.LoadFrom(p);}return null;};
        AppDomain.CurrentDomain.AssemblyResolve+=resolver;
        try
        {
            Assembly.LoadFrom(Path.Combine(managed,"Assembly-CSharp.dll"));Assembly.LoadFrom(Path.Combine(managed,"DV.Simulation.dll"));Assembly.LoadFrom(Path.Combine(ccl,"CCL.Importer.dll"));
            string folder="Assets/_CCL_CARS/PROTO 5AT/";
            var loco=AssetDatabase.LoadAssetAtPath<GameObject>(folder+"PROTO5AT_template.prefab");
            var cab=AssetDatabase.LoadAssetAtPath<GameObject>(folder+"PROTO5AT_interior.prefab");
            var extra=AssetDatabase.LoadAssetAtPath<GameObject>(folder+"PROTO5AT_interactables.prefab");
            var hud=AssetDatabase.LoadAssetAtPath<Object>(folder+"PROTO5AT_hud.asset");
            check(Convert.ToInt32(NativeField(NativeField(NativeField(hud,"CustomHUDSettings"),"BasicControls"),"Speedometer"))==1,"F4 numeric speedometer slot enabled");
            var speed=(Component)NativeField(cab.GetComponent(T("CCL.Types.Proxies.Controls.LocoIndicatorReaderProxy")),"speed");
            check(speed.name=="Indicator needle_speedometer" && Get<string>(speed.GetComponent(T("CCL.Types.Proxies.Indicators.IndicatorPortReaderProxy")),"portId")=="traction.WHEEL_SPEED_KMH_EXT_IN","F4 and physical dash share km/h indicator");
            CheckNativeHudPercentages(cab,check);
            var holder=new GameObject("Native km/h reader");holder.SetActive(false);
            try
            {
                var gauge=holder.AddComponent(T("IndicatorGauge"));SetField(gauge,"needle",holder.transform);
                foreach(string field in new[]{"minValue","maxValue","minAngle","maxAngle","rotationAxis"})SetField(gauge,field,NativeField(speed,field));
                var reader=holder.AddComponent(T("DV.Simulation.Ports.IndicatorPortReader"));
                var port=NativePort("speed.KMH",0,"READONLY_OUT");reader.GetType().GetMethod("Init").Invoke(reader,new[]{port,null,null});
                foreach(float kmh in new[]{0f,12f,60f,113f,200f})
                {
                    NativeSet(port,kmh);check(Mathf.Abs((float)gauge.GetType().GetProperty("Value").GetValue(gauge)-kmh)<.001f,"native speed value "+kmh+" km/h");
                    check(Quaternion.Angle(holder.transform.localRotation,Quaternion.AngleAxis(kmh/200*270,Get<Vector3>(speed,"rotationAxis")))<.01f,"dash needle agrees at "+kmh+" km/h");
                }
                reader.GetType().GetMethod("Deinit").Invoke(reader,null);
            }finally{Object.DestroyImmediate(holder);}
            foreach(string name in new[]{"dynamo","sander"})
            {
                var tr=cab.transform.Find("Controls/Control "+name);
                check(tr.GetComponent(T("CCL.Types.Proxies.Controls.ToggleSwitchProxy")) && tr.GetComponent(T("CCL.Types.Proxies.Controls.ToggleSwitchUseKeyboardInputProxy")),name+" native latching click and keyboard toggle");
                holder=new GameObject("Native "+name);holder.SetActive(false);
                try{var toggle=holder.AddComponent(T("DV.CabControls.NonVR.ToggleSwitchNonVR"));for(int i=0;i<4;i++){T("DV.CabControls.ToggleSwitchBase").GetMethod("Use").Invoke(toggle,null);check((float)toggle.GetType().GetProperty("Value").GetValue(toggle)==(i%2==0?1:0),name+" click latches "+(i%2==0?"on":"off"));}}
                finally{Object.DestroyImmediate(holder);}
            }
            var selector=cab.transform.Find("Controls/Control headlight_front");var lever=selector.GetComponent(T("CCL.Types.Proxies.Controls.LeverProxy"));
            Vector3 axis=Get<Vector3>(lever,"jointAxis");
            var points=selector.GetComponentsInChildren<MeshFilter>().SelectMany(m=>m.sharedMesh.vertices.Select(v=>selector.InverseTransformPoint(m.transform.TransformPoint(v)))).ToArray();
            // The grip is a symmetric bar. Track its upper end, not the
            // average of opposite ends (which is exactly on the rotation axis).
            float top=points.Max(p=>p.y);
            var tip=points.Where(p=>p.y>top-.001f).ToArray();
            Vector3 grip=tip.Aggregate(Vector3.zero,(a,b)=>a+b)/tip.Length;
            report.AppendLine("Visible selector upper end="+grip+" axis="+axis);
            Vector3 rear=selector.TransformPoint(Quaternion.AngleAxis(Get<float>(lever,"jointLimitMin"),axis)*grip),front=selector.TransformPoint(Quaternion.AngleAxis(Get<float>(lever,"jointLimitMax"),axis)*grip);
            check(front.z>rear.z,"forward physical switch throw increases front-light command; delta "+(front.z-rear.z));
            check(!cab.transform.Find("Controls/Control sight_hole") && cab.transform.Find("Sealed fire viewing window"),"obsolete lower hatch absent; sealed live fire window retained");
            foreach(string name in new[]{"oil_burner","atomiser","ignition_spray"}){var t=cab.transform.Find("Controls/Control "+name);check(Mathf.Abs(t.position.x)<=.18f&&t.position.y>=2.1f,"central accessible firing control "+name+" at "+t.position);}
            check(!loco.transform.Find("[particles]").GetComponentsInChildren<Transform>(true).Any(t=>t.name.Contains("Dynamo")),"no turbine/dynamo plume emitter");
            CheckNativeBoilerCrash(loco,check);
            CheckNativeCabAcoustics(loco,extra,check);
            // Verify the actual authored loop contains audible and silent halves.
            byte[] wav=File.ReadAllBytes("Assets/5AT/Electrical/5AT_buzzer.wav");int samples=(wav.Length-44)/2;double on=0,off=0;
            for(int i=0;i<samples;i++){double value=BitConverter.ToInt16(wav,44+i*2);if(i<samples/2)on+=value*value;else off+=value*value;}
            check(samples==22050&&on>1e9&&off==0,"buzzer has 0.5 s tone / 0.5 s exact silence at 22050 Hz");
            var sound=AssetDatabase.LoadAssetAtPath<GameObject>(folder+"PROTO5AT_Sound.prefab");
            var buzzer=sound.GetComponentsInChildren<AudioSource>(true).Single(s=>s.clip&&s.clip.name=="5AT_buzzer");
            check(buzzer.loop,"pulsed clip loops continuously while powered toggle is on");
        }
        catch(Exception e){code=1;report.AppendLine(e.ToString());}
        finally{AppDomain.CurrentDomain.AssemblyResolve-=resolver;}
        report.AppendLine("Checks: "+count+"; exit code: "+code+". Isolated native behavior, full in-game crash/audio acceptance pending.");
        File.WriteAllText(Path.Combine(dir,"checks.txt"),report.ToString());EditorApplication.Exit(code);
    }
    static void CheckNativeHudPercentages(GameObject cab,Action<bool,string> check)
    {
        foreach(string name in new[]{"regulator","reverser"})
        {
            var control=cab.transform.Find("Controls/Control "+name);
            var proxy=control.GetComponent(T("CCL.Types.Proxies.Controls.PercentageControlNamesProxy"));
            Vector2 range=(Vector2)NativeField(proxy,"minMaxPercentages");
            check(range==new Vector2(name=="reverser"?-100:0,100),name+" exports native percentage range "+range);
            var holder=new GameObject("Native "+name+" HUD names");holder.SetActive(false);
            try
            {
                var impl=holder.AddComponent(T(name=="reverser"?"CCL.Importer.Implementations.Controls.ScrewNonVR":"DV.CabControls.NonVR.LeverNonVR"));
                var formatter=holder.AddComponent(T("DV.HUD.PercentageControlNames"));
                SetField(formatter,"minMaxPercentages",range);SetField(formatter,"implBase",impl);
                T(name=="reverser"?"CCL.Importer.Implementations.Controls.ScrewBase":"DV.CabControls.LeverBase").GetField(name=="reverser"?"_names":"nameHolder",BF).SetValue(impl,formatter);
                foreach(float value in new[]{0f,.2f,.5f,.8f,1f})
                {
                    T("DV.CabControls.ControlImplBase").GetField("<Value>k__BackingField",BF).SetValue(impl,value);
                    var actual=impl.GetType().GetMethod("GetCurrentPositionName").Invoke(impl,null);
                    string expected=Mathf.Lerp(range.x,range.y,value).ToString("F0");
                    check((string)actual.GetType().GetField("Item1").GetValue(actual)==expected&&(string)actual.GetType().GetField("Item2").GetValue(actual)=="%",name+" native HUD names at "+value+" -> "+expected+" %");
                }
            }finally{Object.DestroyImmediate(holder);}
        }
    }
    static void CheckNativeBoilerCrash(GameObject loco,Action<bool,string> check)
    {
        var damage=loco.GetComponentInChildren(T("CCL.Types.Proxies.Controllers.DamageControllerProxy"),true);
        check(((IEnumerable)NativeField(damage,"bodyHealthStateExternalInPortIds")).Cast<string>().Contains("boiler.BODY_HEALTH_EXT_IN"),"native crash/body damage feeds boiler health");
        var explosion=loco.GetComponentsInChildren(T("CCL.Types.Proxies.Controllers.ExplosionActivationOnSignalProxy"),true).Single(e=>Get<string>(e,"explosionSignalPortId")=="boiler.IS_BROKEN");
        check(Get<bool>(explosion,"explodeTrainCar")&&(Transform)NativeField(explosion,"explosionAnchor")!=null,"boiler failure drives anchored full train-car explosion");
        var proxy=loco.transform.Find("[sim]/boiler").GetComponent(T("CCL.Types.Proxies.Simulation.Steam.BoilerDefinitionProxy"));
        var holder=new GameObject("Native pressure-vessel damage bench");holder.SetActive(false);
        try
        {
            foreach(var row in new[]{(22f,1f,true,false),(22f,.90f,true,false),(22f,.75f,true,true),(14f,.50f,true,true),(1f,0f,true,false),(22f,.25f,false,false),(29f,1f,true,true)})
            {
                var def=MapNativeDefinition(proxy,holder);SetField(def,"spawnPressure",row.Item1);
                var boiler=def.GetType().GetMethod("InstantiateImplementation").Invoke(def,null);
                var gp=Activator.CreateInstance(T("LocoSim.Implementations.SimGameParams"),row.Item3,true,true,1f,1f);boiler.GetType().GetMethod("SetGameParams").Invoke(boiler,new[]{gp});
                var port=NativeField(boiler,"bodyHealthStateExtIn");NativeSet(port,row.Item2);
                // Actual native damage function; all vessel thermodynamics and
                // threshold evaluation come from the installed game assembly.
                boiler.GetType().GetMethod("SimulateDamage",BF).Invoke(boiler,new object[]{.02f});
                bool broken=(float)NativeField(boiler,"isBrokenReadOut").GetType().GetProperty("Value").GetValue(NativeField(boiler,"isBrokenReadOut"))==1;
                check(broken==row.Item4,"native boiler "+row.Item1+" bar absolute / health "+row.Item2+" / failures "+row.Item3+" -> broken "+broken);
                Object.DestroyImmediate(def);
            }
        }finally{Object.DestroyImmediate(holder);}
    }
    static void CheckNativeCabAcoustics(GameObject loco,GameObject extra,Action<bool,string> check)
    {
        var proxy=loco.GetComponentInChildren(T("CCL.Types.Proxies.InternalExternalSnapshotSwitcherDoorsAndWindowsProxy"),true);
        check(proxy!=null,"door/window-aware native audio switcher exported");
        var box=(BoxCollider)NativeField((Component)NativeField(proxy,"trigger"),"box");
        check(box.isTrigger&&!box.enabled&&box.size.x>2.4f,"audio camera volume covers cab without blocking movement");
        var openings=extra.GetComponentsInChildren(T("CCL.Types.Proxies.Weather.OpenableControlProxy"),true);
        check(openings.Length>=6&&!openings.Any(o=>o.name.Contains("electrical")),"all crew openings included, electrical cabinet excluded ("+openings.Length+")");
        var holder=new GameObject("Native cab acoustics bench");holder.SetActive(false);
        try
        {
            var nativeCamera=holder.AddComponent(T("DV.CameraTrigger"));var nativeBox=holder.AddComponent<BoxCollider>();nativeBox.center=box.transform.localPosition;nativeBox.size=box.size;nativeBox.enabled=false;SetField(nativeCamera,"box",nativeBox);
            foreach(var row in new[]{(new Vector3(0,2.8f,-3.8f),true),(new Vector3(1.6f,2.8f,-3.8f),false),(new Vector3(0,2.8f,-5.3f),false)})check((bool)nativeCamera.GetType().GetMethod("IsPointInside").Invoke(nativeCamera,new object[]{row.Item1})==row.Item2,"native camera containment "+row.Item1);
            nativeCamera.GetType().GetField("<IsMainCameraInside>k__BackingField",BF).SetValue(nativeCamera,true);
            var controller=holder.AddComponent(T("DV.Openables.DoorsAndWindowsController"));
            var controls=new List<Component>();var entries=Array.CreateInstance(T("DV.Openables.OpenableControl"),openings.Length);
            for(int i=0;i<openings.Length;i++)
            {
                var go=new GameObject(openings[i].name);go.transform.SetParent(holder.transform,false);
                var control=go.AddComponent(T("DV.CabControls.NonVR.ToggleSwitchNonVR"));controls.Add(control);
                var open=go.AddComponent(T("DV.Openables.OpenableControl"));SetField(open,"closedAtZero",Get<bool>(openings[i],"closedAtZero"));entries.SetValue(open,i);
            }
            SetField(controller,"entries",entries);controller.GetType().GetMethod("Start",BF).Invoke(controller,null);
            var switcher=holder.AddComponent(T("DV.InternalExternalSnapshotSwitcherDoorsAndWindows"));SetField(switcher,"trigger",nativeCamera);
            switcher.GetType().GetField("doorsAndWindowsController",BF).SetValue(switcher,controller);
            Func<bool> inside=()=> (bool)switcher.GetType().GetMethod("IsInside").Invoke(switcher,null);
            check(inside(),"all closed enables native muffled snapshot");
            for(int i=0;i<controls.Count;i++)
            {
                T("DV.CabControls.ToggleSwitchBase").GetMethod("Use").Invoke(controls[i],null);check(!inside(),openings[i].name+" open restores outside audio");
                T("DV.CabControls.ToggleSwitchBase").GetMethod("Use").Invoke(controls[i],null);check(inside(),openings[i].name+" reclosed restores muffling");
            }
            var broken=holder.AddComponent(T("DV.Damage.WindowsBreakingController"));SetField(broken,"windowsBroken",true);switcher.GetType().GetField("windowsBreakingController",BF).SetValue(switcher,broken);check(!inside(),"broken windows defeat acoustic sealing");
        }finally{Object.DestroyImmediate(holder);}
    }
}
