using System;
using System.Collections;
using System.IO;
using System.Reflection;
using System.Text;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    // Runs the installed native train-brake valve in isolation, not a full vehicle/coupled train.
    public static void CheckSelfLappingBrake()
    {
        var report = new StringBuilder(); int code = 0, checks = 0;
        string managed = @"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed";
        ResolveEventHandler resolver = (sender,e) => {
            string path=Path.Combine(managed,new AssemblyName(e.Name).Name+".dll");
            return File.Exists(path) ? Assembly.LoadFrom(path) : null;
        };
        AppDomain.CurrentDomain.AssemblyResolve += resolver;
        var holder=new GameObject("Native self-lapping brake bench");
        try {
            Assembly.LoadFrom(Path.Combine(managed,"DV.BrakeSystem.dll"));
            Action<bool,string> check=(ok,msg)=>{report.AppendLine((ok?"PASS ":"FAIL ")+msg);checks++;if(!ok)code=1;};
            carFolder="Assets/_CCL_CARS/PROTO 5AT";
            var type=FindAsset("CustomCarType");
            bool selfLap=Get<int>(type,"brakes.brakeValveType")==1;
            check(selfLap && Get<int>(type,"brakes.TrainBrakeCurveType")==0,"built engine selects self-lapping valve and linear handle curve");
            var bt=T("DV.Simulation.Brake.BrakeSystem");
            var brake=holder.AddComponent(bt);
            SetField(brake,"selfLappingController",selfLap);
            SetField(brake,"trainBrakeCutout",true); SetField(brake,"mainResVolume",1000f);
            var list=(IList)Activator.CreateInstance(typeof(System.Collections.Generic.List<>).MakeGenericType(bt));
            list.Add(brake);
            var set=Activator.CreateInstance(T("DV.Simulation.Brake.Brakeset"),BindingFlags.Instance|BindingFlags.NonPublic,null,new object[]{list},null);
            SetField(brake,"brakeset",set);
            var tick=bt.GetMethod("SimulateTrainBrake",BindingFlags.Instance|BindingFlags.NonPublic);
            Action<float,float> run=(seconds,dt)=>{for(int i=0;i<Mathf.RoundToInt(seconds/dt);i++)tick.Invoke(brake,new object[]{dt});};
            foreach(float dt in new[]{.02f,.1f,.5f})
            foreach(float position in new[]{0f,.25f,.5f,.75f,1f})
            foreach(float initial in new[]{3f,6.5f}) {
                SetField(set,"pipePressure",initial);
                bt.GetMethod("SetMainReservoirPressure").Invoke(brake,new object[]{9f});
                SetField(brake,"trainBrakePosition",position);
                run(60,dt);
                float pressure=(float)NativeField(set,"pipePressure"), target=6f-1.5f*position;
                run(30,dt);
                float held=(float)NativeField(set,"pipePressure");
                check(Mathf.Abs(pressure-target)<.001f && Mathf.Abs(held-target)<.001f,
                    "select and hold "+(target-1f)+" bar gauge; handle="+position+", initial="+initial+" bar absolute, dt="+dt);
            }
            SetField(brake,"trainBrakeCutout",false); SetField(set,"pipePressure",5.2f);
            SetField(brake,"trainBrakePosition",0f);run(30,.1f);
            check(Mathf.Abs((float)NativeField(set,"pipePressure")-5.2f)<.0001f,"cutout disables valve recharge");
            SetField(brake,"trainBrakePosition",1f);run(30,.1f);
            check(Mathf.Abs((float)NativeField(set,"pipePressure")-5.2f)<.0001f,"cutout disables valve exhaust");
        }
        catch(Exception e){code=1;report.AppendLine(e.ToString());}
        finally {Object.DestroyImmediate(holder);AppDomain.CurrentDomain.AssemblyResolve-=resolver;}
        report.AppendLine("Checks: "+checks+"; exit code: "+code+". Native valve bench; full game test pending.");
        File.WriteAllText(OutPath("build_out/native-selflap-checks.txt"),report.ToString());
        EditorApplication.Exit(code);
    }
}
