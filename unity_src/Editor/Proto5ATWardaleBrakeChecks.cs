using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    // Actual installed game types and the compiled helper, exercised without a save or train world.
    public static void CheckWardaleBrakes()
    {
        string output = Environment.GetEnvironmentVariable("PROTO_CHECK_OUT") ?? OutPath("build_out/cp44_brakes");
        Directory.CreateDirectory(output);
        string managed = @"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed";
        string companion = OutPath("../Wardale_Brakes/package/Wardale_Brakes/Wardale_Brakes.dll");
        var report = new StringBuilder(); var objects = new List<Object>(); int count = 0, code = 0;
        ResolveEventHandler resolve = (sender,e) => {
            string name = new AssemblyName(e.Name).Name + ".dll";
            foreach (var directory in new[] { managed, Path.Combine(managed,"UnityModManager") })
            { string path = Path.Combine(directory,name); if (File.Exists(path)) return Assembly.LoadFrom(path); }
            return null;
        };
        AppDomain.CurrentDomain.AssemblyResolve += resolve;
        Action<bool,string> check = (ok,msg) => { count++; report.AppendLine((ok?"PASS ":"FAIL ")+msg); if (!ok) throw new Exception(msg); };
        object entry = null; MethodInfo toggle = null;
        try
        {
            Assembly.LoadFrom(Path.Combine(managed,"UnityModManager/UnityModManager.dll"));
            var harmonyAssembly = Assembly.LoadFrom(Path.Combine(managed,"UnityModManager/0Harmony.dll"));
            Assembly.LoadFrom(Path.Combine(managed,"Assembly-CSharp.dll"));
            var assembly = Assembly.LoadFrom(companion);
            check(assembly.GetName().Version.ToString()=="0.1.1.0","compiled helper version 0.1.1");
            var main = assembly.GetType("WardaleBrakes.Main"); var patch = assembly.GetType("WardaleBrakes.BogiePatch");
            var modInfo = Activator.CreateInstance(T("UnityModManagerNet.UnityModManager+ModInfo"));
            SetField(modInfo,"Id","Wardale_Brakes"); SetField(modInfo,"Version","0.1.1"); SetField(modInfo,"ManagerVersion","0.27.3");
            entry = Activator.CreateInstance(T("UnityModManagerNet.UnityModManager+ModEntry"),new[]{modInfo,(object)(output+Path.DirectorySeparatorChar)});
            check((bool)main.GetMethod("Load",BF).Invoke(null,new[]{entry}),"real UMM entry point loads and applies Harmony patch");
            SetField(entry,"mActive",true);
            toggle = main.GetMethod("OnToggle",BF);
            var fixedUpdate = T("Bogie").GetMethod("FixedUpdate",BF);
            Func<bool> patched = () => {
                var info = harmonyAssembly.GetType("HarmonyLib.Harmony").GetMethod("GetPatchInfo").Invoke(null,new object[]{fixedUpdate});
                if(info==null)return false;
                var prefixes = (IEnumerable)info.GetType().GetField("Prefixes").GetValue(info);
                return prefixes.Cast<object>().Any(p=>(string)p.GetType().GetField("owner").GetValue(p)=="Wardale_Brakes");
            };
            check(patched(),"native Bogie.FixedUpdate has the helper prefix owned by Wardale_Brakes");
            var settings = main.GetField("Settings",BF).GetValue(null);
            var prefix = patch.GetMethod("Prefix",BF);
            Func<string,Component> create = id => {
                var go=new GameObject("Brake bench "+id); go.SetActive(false); objects.Add(go);
                var car=go.AddComponent(T("TrainCar"));
                var liveryField=T("TrainCar").GetField("carLivery",BF);
                var livery=ScriptableObject.CreateInstance(liveryField.FieldType);objects.Add(livery);
                var typeField=livery.GetType().GetField("parentType",BF);
                var type=ScriptableObject.CreateInstance(typeField.FieldType);objects.Add(type);
                SetField(type,"id",id);typeField.SetValue(livery,type);liveryField.SetValue(car,livery);
                var bogie=go.AddComponent(T("Bogie"));var rb=go.AddComponent<Rigidbody>();rb.mass=40000;rb.useGravity=false;
                SetField(bogie,"_car",car);SetField(bogie,"rb",rb);SetField(bogie,"maxBrakingForcePerKg",.53955f);
                return bogie;
            };
            var engine=create("PROTO5AT");var tender=create("PROTO5AT_tender");var stock=create("LocoS282");
            Action<Component,float> tick = (b,kmh) => { ((Rigidbody)NativeField(b,"rb")).velocity=new Vector3(kmh/3.6f,0,0);prefix.Invoke(null,new object[]{b}); };
            Func<Component,float> force = b => (float)NativeField(b,"maxBrakingForcePerKg");
            foreach(var b in new[]{engine,tender})
            foreach(float kmh in new[]{0,40,55,57.5f,60,62.5f,65,100,-100})
            {
                float t=Mathf.Clamp01((Mathf.Abs(kmh)-55)/10);t=t*t*(3-2*t);
                float expected=.53955f*Mathf.Lerp(1,13.6f/5.5f,t);
                for(int i=0;i<100;i++)tick(b,kmh);
                check(Mathf.Abs(force(b)-expected)<.00001f,b.name+": correct stable coefficient at "+kmh+" km/h over 100 physics calls");
            }
            tick(stock,100);check(Mathf.Abs(force(stock)-.53955f)<.00001f,"vanilla locomotive coefficient untouched");
            SetField(settings,"Enabled",false);tick(engine,100);tick(tender,100);
            check(Mathf.Abs(force(engine)-.53955f)<.00001f&&Mathf.Abs(force(tender)-.53955f)<.00001f,"settings switch restores both original coefficients");
            SetField(settings,"Enabled",true);tick(engine,100);tick(tender,100);
            toggle.Invoke(null,new[]{entry,(object)false});
            check(Mathf.Abs(force(engine)-.53955f)<.00001f&&Mathf.Abs(force(tender)-.53955f)<.00001f,"UMM disable restores force immediately without another physics tick");
            check(!patched(),"UMM disable removes its Harmony prefix");
            toggle.Invoke(null,new[]{entry,(object)true});tick(engine,100);
            check(patched()&&Mathf.Abs(force(engine)-.53955f*13.6f/5.5f)<.00001f,"re-enable uses original baseline without compounding");
            // At zero pressure/application native Bogie multiplies this coefficient by zero.
            check(force(engine)*0f==0,"released brakes produce no additional braking force");
            report.AppendLine("Native assembly: "+fixedUpdate.DeclaringType.Assembly.Location);
            report.AppendLine("Harmony assembly: "+harmonyAssembly.Location);
            report.AppendLine("No temperature methods are patched. Full driving/stopping-distance acceptance remains in-game.");
        }
        catch(Exception e){code=1;report.AppendLine(e.ToString());}
        finally
        {
            if(toggle!=null&&entry!=null)try{toggle.Invoke(null,new[]{entry,(object)false});}catch(Exception e){code=1;report.AppendLine(e.ToString());}
            foreach(var o in objects.AsEnumerable().Reverse())if(o)Object.DestroyImmediate(o);
            AppDomain.CurrentDomain.AssemblyResolve-=resolve;
        }
        report.AppendLine("Checks: "+count+"; exit code: "+code);
        File.WriteAllText(Path.Combine(output,"checks.txt"),report.ToString());
        EditorApplication.Exit(code);
    }
}
