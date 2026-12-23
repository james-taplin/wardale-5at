using System;
using System.Collections;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    const string ParticleControllerType="CCL.Types.Proxies.VFX.ParticlesPortReadersControllerProxy";
    static void RemoveParticleEmitter(Transform particles,Transform emitter)
    {
        foreach(var controller in particles.GetComponentsInChildren(T(ParticleControllerType),true).Concat(particles.GetComponentsInParent(T(ParticleControllerType),true)).Distinct())
        {
            int removed=0;
            foreach(string field in new[]{"particlePortReaders","particleColorPortReaders"})
            {
                var readers=(IList)NativeField(controller,field);
                for(int i=readers.Count-1;i>=0;i--)
                {
                    var parent=(GameObject)NativeField(readers[i],"particlesParent");
                    if(!parent || parent.transform==emitter || parent.transform.IsChildOf(emitter)){readers.RemoveAt(i);removed++;}
                }
            }
            // CCL exports private parallel arrays, then reconstructs its readers
            // from those arrays before invoking DoFieldReplacing at game load.
            controller.GetType().GetMethod("OnValidate").Invoke(controller,null);
            EditorUtility.SetDirty(controller);
            Line("Removed "+removed+" particle reader references for "+emitter.name);
        }
        Kill(emitter);
    }
    static void ValidateParticleImport(GameObject root,Action<bool,string> check)
    {
        foreach(var controller in root.GetComponentsInChildren(T(ParticleControllerType),true))
        {
            try
            {
                controller.GetType().GetMethod("AfterImport").Invoke(controller,null);
                foreach(string field in new[]{"particlePortReaders","particleColorPortReaders"})
                {
                    var readers=(IList)NativeField(controller,field);
                    foreach(var reader in readers)check((GameObject)NativeField(reader,"particlesParent"),root.name+" "+field+" has live emitter reference");
                }
                controller.GetType().GetMethod("DoFieldReplacing").Invoke(controller,null);
                check(true,root.name+" CCL particle DoFieldReplacing completes without exception");
            }
            catch(Exception e){check(false,root.name+" CCL particle import: "+e.GetBaseException().Message);}
        }
    }
    public static void CheckParticleImport()
    {
        string dir=Environment.GetEnvironmentVariable("PROTO_CHECK_OUT")??OutPath("build_out/particle-import-checks");Directory.CreateDirectory(dir);
        var report=new StringBuilder();int code=0,count=0;
        Action<bool,string> check=(ok,msg)=>{count++;report.AppendLine((ok?"PASS ":"FAIL ")+msg);if(!ok)code=1;};
        try
        {
            foreach(var car in new[]{Loco,Tender})
            {
                string folder="Assets/_CCL_CARS/"+(car.Tender?"PROTO 5AT tender":"PROTO 5AT");
                var root=Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(folder+"/"+car.Id+"_template.prefab"));
                try
                {
                    ValidateParticleImport(root,check);
                    if(!car.Tender)check(!root.transform.Find("[particles]").GetComponentsInChildren<Transform>(true).Any(t=>t.name.Contains("Dynamo")),"turbine plume remains absent");
                }
                finally{Object.DestroyImmediate(root);}
            }
        }
        catch(Exception e){code=1;report.AppendLine(e.ToString());}
        report.AppendLine("Checks: "+count+"; exit code: "+code+". Actual CCL particle reconstruction and replacement methods.");
        File.WriteAllText(Path.Combine(dir,"checks.txt"),report.ToString());EditorApplication.Exit(code);
    }
}
