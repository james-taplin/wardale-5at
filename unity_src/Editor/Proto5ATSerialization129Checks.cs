using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Collections.Generic;
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    [Serializable] class Serialization129Row{public string root;public int[] lengths;public string[] target_paths;}
    [Serializable] class Serialization129Set{public Serialization129Row[] rows;}
    [Serializable] class Serialization129Snapshot{public string candidate_sha256;public Serialization129Set negative,candidate;}
    static void Serialization129Restore(CCL.Types.Proxies.ExplosionModelHandlerProxy proxy,Serialization129Row raw)
    {
        var restored=new List<GameObject>();
        foreach(string indexPath in raw.target_paths)
        {
            var target=proxy.transform;
            if(indexPath.Length>0)foreach(string index in indexPath.Split('/'))target=target.GetChild(int.Parse(index));
            restored.Add(target.gameObject);
        }
        var flags=BindingFlags.Instance|BindingFlags.NonPublic;
        proxy.GetType().GetField("affectedGosLengths",flags).SetValue(proxy,new List<int>(raw.lengths));
        proxy.GetType().GetField("affectedGos",flags).SetValue(proxy,restored);
    }
    static void Serialization129RestoreCandidate(CCL.Types.Proxies.ExplosionModelHandlerProxy proxy)
    {
        string receiptFile=Environment.GetEnvironmentVariable("PROTO_AO_RECEIPT");
        if(string.IsNullOrEmpty(receiptFile))return;
        string path=Path.Combine(Path.GetDirectoryName(receiptFile),"serialization-snapshot.json");
        if(!File.Exists(path))return;
        var snapshot=JsonUtility.FromJson<Serialization129Snapshot>(File.ReadAllText(path));
        var receipt=JsonUtility.FromJson<AO100Receipt>(File.ReadAllText(receiptFile));
        if(snapshot.candidate_sha256!=receipt.candidate_sha256)throw new Exception("Serialization snapshot hash mismatch");
        Serialization129Restore(proxy,snapshot.candidate.rows.Single(r=>r.root==proxy.name.Replace("(Clone)","")));
    }
    public static void CheckSerialization129()
    {
        string dir=Environment.GetEnvironmentVariable("PROTO_POLISH_CHECKS");Directory.CreateDirectory(dir);
        var result=new AO100ReviewResult{status="running"};int code=0;
        string managed=@"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed",ccl=@"B:\SteamLibrary\steamapps\common\Derail Valley\Mods\DVCustomCarLoader";
        ResolveEventHandler resolver=(s,e)=>{string n=new AssemblyName(e.Name).Name+".dll";foreach(string p in new[]{managed,ccl})if(File.Exists(Path.Combine(p,n)))return Assembly.LoadFrom(Path.Combine(p,n));return null;};
        AppDomain.CurrentDomain.AssemblyResolve+=resolver;
        try
        {
            Assembly.LoadFrom(Path.Combine(managed,"Assembly-CSharp.dll"));
            var importer=Assembly.LoadFrom(Path.Combine(ccl,"CCL.Importer.dll"));
            var import=importer.GetType("CCL.Importer.Processing.ModelProcessor",true).GetMethod("HandleCustomSerialization",BindingFlags.Static|BindingFlags.Public);
            AO100Require(import!=null,"Exact installed CCL ModelProcessor.HandleCustomSerialization is available",result);
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            var receipt=JsonUtility.FromJson<AO100Receipt>(File.ReadAllText(Environment.GetEnvironmentVariable("PROTO_AO_RECEIPT")));
            var snapshot=JsonUtility.FromJson<Serialization129Snapshot>(File.ReadAllText(Path.Combine(Path.GetDirectoryName(Environment.GetEnvironmentVariable("PROTO_AO_RECEIPT")),"serialization-snapshot.json")));
            AO100Require(snapshot.candidate_sha256==receipt.candidate_sha256,"Raw serialization snapshot belongs to exact candidate",result);
            // Negative control must reproduce the actual failure, not a synthetic array test.
            foreach(bool negative in new[]{true,false})
            {
                string path=negative?OutPath("build_out/polish129_geometry_clearance_v2/Wardale 5AT/ccl_bundle"):receipt.candidate;
                var bundle=AssetBundle.LoadFromFile(path,negative?0:receipt.candidate_crc);
                AO100Require(bundle,"Exported bundle loads: negative="+negative,result);
                try
                {
                    var pack=bundle.LoadAllAssets<CCL.Types.CustomCarPack>().Single();pack.AfterImport();
                    foreach(var variant in pack.Cars.SelectMany(c=>c.liveries))
                    {
                        variant.AfterImport();
                        var prefabs=new List<GameObject>();
                        foreach(var field in variant.GetType().GetFields(BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic))
                            if(field.FieldType==typeof(GameObject)){var p=field.GetValue(variant) as GameObject;if(p&&!prefabs.Contains(p))prefabs.Add(p);}
                        foreach(var property in variant.GetType().GetProperties(BindingFlags.Instance|BindingFlags.Public))
                            if(property.PropertyType==typeof(GameObject)&&property.GetIndexParameters().Length==0&&property.CanRead){var p=property.GetValue(variant,null) as GameObject;if(p&&!prefabs.Contains(p))prefabs.Add(p);}
                        AO100Require(prefabs.Contains(variant.prefab)&&prefabs.Count>=2,"Enumerated exported prefab roots for "+variant.id+": "+prefabs.Count,result);
                        foreach(var prefab in prefabs)
                        {
                            // Editor load invokes OnValidate and rewrites these private
                            // fields from stale editor-only materialSwaps. Restore the
                            // byte-exported fields before exercising the runtime method.
                            var clone=prefab;
                            try
                            {
                                bool expectedFailure=negative&&prefab==variant.prefab&&variant.id=="PROTO5AT";
                                foreach(var ep in clone.GetComponentsInChildren<CCL.Types.Proxies.ExplosionModelHandlerProxy>(true))
                                {
                                    var flags=BindingFlags.Instance|BindingFlags.NonPublic;
                                    var raw=(negative?snapshot.negative:snapshot.candidate).rows.Single(r=>r.root==prefab.name);
                                    Serialization129Restore(ep,raw);
                                    var lengths=(List<int>)ep.GetType().GetField("affectedGosLengths",flags).GetValue(ep);
                                    var targets=(List<GameObject>)ep.GetType().GetField("affectedGos",flags).GetValue(ep);
                                    result.checks.Add("Loaded serialized explosion data: lengths="+lengths.Sum()+" targets="+targets.Count+" active="+clone.activeSelf);
                                    int tenderTargets=!negative&&Environment.GetEnvironmentVariable("PROTO_TENDER132")=="1"?104:101;
                                    AO100Require(lengths.Sum()==(variant.id=="PROTO5AT"?(negative?413:408):tenderTargets)&&targets.Count==(variant.id=="PROTO5AT"?(negative?405:408):tenderTargets),"Exact on-disk private serialization retained before native import",result);
                                }
                                Exception failure=null;try{import.Invoke(null,new object[]{clone});}catch(TargetInvocationException e){failure=e.InnerException;}
                                if(expectedFailure)
                                {
                                    result.checks.Add("Negative-control observed exception: "+(failure==null?"NONE":failure.ToString()));
                                    AO100Require(failure is ArgumentException&&failure.StackTrace.Contains("ExplosionModelHandlerProxy.AfterImport")&&failure.StackTrace.Contains("DeserializeJaggedArray"),"Unrepaired locomotive reproduces exact CCL explosion deserialization failure",result);
                                }
                                else
                                {
                                    if(failure!=null)throw failure;
                                    AO100Require(true,"Exact CCL custom serialization passed: "+variant.id+" / "+prefab.name+" negative="+negative,result);
                                    foreach(var proxy in clone.GetComponentsInChildren<CCL.Types.Proxies.ExplosionModelHandlerProxy>(true))
                                    {
                                        int count=proxy.materialSwaps.Sum(m=>m.affectedGameObjects.Length);
                                        int tenderTargets=!negative&&Environment.GetEnvironmentVariable("PROTO_TENDER132")=="1"?104:101;
                                        AO100Require(count==(variant.id=="PROTO5AT"?408:tenderTargets),"Imported explosion group membership count "+variant.id+" = "+count,result);
                                        AO100Require(proxy.materialSwaps.All(m=>m.swapMaterial&&m.affectedGameObjects.All(g=>g)),"Imported explosion references all resolve "+variant.id,result);
                                    }
                                }
                            }
                            finally{/* Loaded objects are released with their bundle. */}
                        }
                    }
                }
                finally{bundle.Unload(true);}
            }
            result.status="passed_exact_CCL_custom_serialization_with_negative_control";
        }
        catch(Exception e){code=1;result.status="failed";result.exception=e.ToString();Debug.LogException(e);}
        finally{AppDomain.CurrentDomain.AssemblyResolve-=resolver;File.WriteAllText(Path.Combine(dir,"serialization-checks.json"),JsonUtility.ToJson(result,true));EditorApplication.Exit(code);}
    }
}
