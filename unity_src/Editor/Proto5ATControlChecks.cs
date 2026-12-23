using System;
using System.IO;
using System.Reflection;
using System.Reflection.Emit;
using System.Text;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    // Runs installed CCL code in an editor-only harness. No runtime patch is shipped.
    public static void CheckControlStartup()
    {
        var report = new StringBuilder(); int code = 0, checks = 0;
        string managed = @"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed";
        string ccl = @"B:\SteamLibrary\steamapps\common\Derail Valley\Mods\DVCustomCarLoader";
        ResolveEventHandler resolver = (sender,e) => {
            string name = new AssemblyName(e.Name).Name + ".dll";
            foreach (string dir in new[]{managed,ccl}) if(File.Exists(Path.Combine(dir,name))) return Assembly.LoadFrom(Path.Combine(dir,name));
            return null;
        };
        AppDomain.CurrentDomain.AssemblyResolve += resolver;
        try
        {
            Assembly.LoadFrom(Path.Combine(ccl,"CCL.Importer.dll"));
            var baseType=T("CCL.Importer.Implementations.Controls.ScrewBase");
            // Direct base call matches the first statement in ScrewNonVR.Awake.
            var call=new DynamicMethod("RunActualScrewBaseAwake",typeof(void),new[]{typeof(object)},typeof(Proto5ATBuild),true);
            var il=call.GetILGenerator(); il.Emit(OpCodes.Ldarg_0);il.Emit(OpCodes.Castclass,baseType);
            il.Emit(OpCodes.Call,baseType.GetMethod("Awake",BF|BindingFlags.DeclaredOnly));il.Emit(OpCodes.Ret);
            var awake=(Action<object>)call.CreateDelegate(typeof(Action<object>));
            Action<bool,string> check=(ok,msg)=>{report.AppendLine((ok?"PASS ":"FAIL ")+msg);checks++;if(!ok)code=1;};
            foreach(bool old in new[]{true,false})
            {
                var parent=new GameObject("Control startup bench"); parent.SetActive(false);
                parent.AddComponent<Rigidbody>().isKinematic=true;
                var control=new GameObject("Screw under test");control.transform.SetParent(parent.transform,false);
                try
                {
                    var spec=Add(control,"CCL.Importer.Components.Controls.ScrewInternal");
                    SetField(spec,"ZeroCenterOfMass",old);SetField(spec,"Mass",.3f);SetField(spec,"Revolutions",2);
                    control.AddComponent<BoxCollider>().size=Vector3.one*.1f;
                    var impl=Add(control,"CCL.Importer.Implementations.Controls.ScrewNonVR");
                    Exception failure=null;try{awake(impl);}catch(Exception e){failure=e;}
                    report.AppendLine("ZeroCenterOfMass="+old+" result="+(failure==null?"completed":failure.ToString()));
                    if(old) check(failure is NullReferenceException && !control.GetComponent<HingeJoint>(),"old setting reproduces missing grab handler before joint creation");
                    else {
                        check(failure==null,"corrected setting completes actual CCL base initialization");
                        check(control.GetComponent<HingeJoint>() && (bool)baseType.GetField("_initialised",BF).GetValue(impl),"corrected control has initialized joint for HUD/keyboard scroll");
                    }
                }
                finally {Object.DestroyImmediate(parent);}
            }
        }
        catch(Exception e){code=1;report.AppendLine(e.ToString());}
        finally{AppDomain.CurrentDomain.AssemblyResolve-=resolver;}
        report.AppendLine("Checks: "+checks+"; exit code: "+code);
        File.WriteAllText(OutPath("build_out/native-control-startup-checks.txt"),report.ToString());
        EditorApplication.Exit(code);
    }
}
