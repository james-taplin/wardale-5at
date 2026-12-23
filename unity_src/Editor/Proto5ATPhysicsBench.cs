using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using UnityEditor;
using UnityEngine;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    public static void PhysicsBench()
    {
        string managed=@"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed";
        ResolveEventHandler resolve=(sender,e)=>{string p=Path.Combine(managed,new AssemblyName(e.Name).Name+".dll");return File.Exists(p)?Assembly.LoadFrom(p):null;};
        AppDomain.CurrentDomain.AssemblyResolve+=resolve; int code=0;
        var csv=new StringBuilder("flow_limit,speed_kmh,cutoff,throttle,pressure_abs,temp_C,step_s,force_kN,power_kW,steam_kg_s,chest_bar\n");
        try {
            Assembly.LoadFrom(Path.Combine(managed,"DV.Simulation.dll"));
            var prefab=AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_CCL_CARS/PROTO 5AT/PROTO5AT_template.prefab");
            var audit=new StringBuilder();
            foreach(var c in prefab.transform.Find("[sim]").GetComponentsInChildren<Component>(true))
                if(c && !(c is Transform)) audit.AppendLine(c.name+" "+c.GetType().FullName+"\n"+EditorJsonUtility.ToJson(c,true));
            File.WriteAllText(OutPath("build_out/physics-baseline-definitions.txt"),audit.ToString());
            foreach(float limit in new[]{4.5f,6f,9f,12f})
            foreach(float speed in new[]{2f,20f,60f,113f,167f,180f,200f})
            foreach(float cut in new[]{.15f,.255f,.4f,.6f,.75f})
                csv.AppendLine(NativeSteamPoint(limit,speed,cut,1,22,450,.02f));
        } catch(Exception e){code=1;csv.AppendLine(e.ToString());}
        finally {AppDomain.CurrentDomain.AssemblyResolve-=resolve;}
        File.WriteAllText(OutPath("build_out/physics-native-sweep.csv"),csv.ToString());
        EditorApplication.Exit(code);
    }
    static string NativeSteamPoint(float flow,float speed,float cut,float throttle,float pressure,float temp,float step)
    {
        var go=new GameObject("Native steam bench");
        try {
            var def=go.AddComponent(T("LocoSim.Definitions.ReciprocatingSteamEngineDefinition"));
            SetField(def,"ID","bench");SetField(def,"numCylinders",2);SetField(def,"cylinderBore",Mathf.Sqrt(.45f*.45f-.09f*.09f));
            SetField(def,"pistonStroke",.8f);SetField(def,"minCutoff",.05f);SetField(def,"maxCutoff",.75f);
            SetField(def,"throttleMaxFlow",flow);SetField(def,"steamChestVolume",1000f);
            var sim=def.GetType().GetMethod("InstantiateImplementation").Invoke(def,null);
            float rpm=speed/3.6f/(2*Mathf.PI*.94f)*60;
            foreach(var pair in new[]{("throttleControl",throttle),("reverserControl",(cut-.05f)/.70f),("cylinderCockControl",0f),("intakePressure",pressure),("intakeTemperature",temp),("intakeQuality",1f),("crankRpm",rpm),("lubricationNormalized",1f)}) {
                var reference=NativeField(sim,pair.Item1);reference.GetType().GetMethod("SetPortReference").Invoke(reference,new[]{NativePort(pair.Item1,pair.Item2)});
            }
            var param=Activator.CreateInstance(T("LocoSim.Implementations.SimGameParams"),false,false,false,1f,1f);
            sim.GetType().GetMethod("SetGameParams",BF).Invoke(sim,new[]{param});
            var tick=sim.GetType().GetMethod("Tick");float force=0,steam=0,chest=0;int count=0;
            for(int i=0;i<Mathf.RoundToInt(90/step);i++){
                tick.Invoke(sim,new object[]{step});
                if(i*step>=30){force+=NativeValue(NativeField(sim,"torqueOut"))/.94f/1000;steam+=NativeValue(NativeField(sim,"intakeFlowReadOut"));chest+=NativeValue(NativeField(sim,"steamChestPressureReadOut"));count++;}
            }
            force/=count;steam/=count;chest/=count;
            return string.Join(",",new[]{flow,speed,cut,throttle,pressure,temp,step,force,force*speed/3.6f,steam,chest}.Select(v=>v.ToString("G9",System.Globalization.CultureInfo.InvariantCulture)));
        } finally{Object.DestroyImmediate(go);}
    }
}


