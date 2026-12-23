// Targeted exported repair checks. Never installs or modifies gameplay assets.
using System;
using System.IO;
using System.Linq;
using System.Reflection;
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using CCL.Types;
using CCL.Types.Proxies;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    // AO chart seams may duplicate visual vertices while the protected collision
    // mesh remains original. Compare every triangle corner, not object identity.
    static bool Repair124SameTrianglePositions(Mesh a,Mesh b)
    {
        if(!a||!b)return false;var av=a.vertices;var bv=b.vertices;var at=a.triangles;var bt=b.triangles;
        if(at.Length!=bt.Length||a.subMeshCount!=b.subMeshCount)return false;
        for(int s=0;s<a.subMeshCount;s++)if(a.GetIndexCount(s)!=b.GetIndexCount(s))return false;
        for(int i=0;i<at.Length;i++)if(av[at[i]]!=bv[bt[i]])return false;
        return true;
    }
    public static void CheckRepair124()
    {
        string file=Environment.GetEnvironmentVariable("PROTO_REPAIR124_BUNDLE");string output=Environment.GetEnvironmentVariable("PROTO_REPAIR124_CHECKS")??OutPath("reference/cp124_combined_v2/checks");Directory.CreateDirectory(output);
        var report=new AO100ReviewResult{status="running"};AssetBundle bundle=null,native=null;GameObject root=null;Component handler=null;int code=0;string oldFull=Environment.GetEnvironmentVariable("PROTO_AO_FULL"),oldPaint=Environment.GetEnvironmentVariable("PROTO_AO_PAINT");
        string managed=@"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed";
        ResolveEventHandler resolver=(sender,args)=>{foreach(string dir in new[]{managed,Path.Combine(managed,"UnityModManager"),@"B:\SteamLibrary\steamapps\common\Derail Valley\Mods\DVCustomCarLoader"}){string dll=Path.Combine(dir,new AssemblyName(args.Name).Name+".dll");if(File.Exists(dll))return Assembly.LoadFrom(dll);}return null;};
        AppDomain.CurrentDomain.AssemblyResolve+=resolver;
        try {
            Assembly.LoadFrom(Path.Combine(managed,"Assembly-CSharp.dll"));
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);native=AssetBundle.LoadFromFile(OutPath("reference/cp106_artwork/native_lenses/native_DM3_inspection_only"));var shader=native.LoadAllAssets<Shader>().Single(s=>s.name=="Standard");bundle=AssetBundle.LoadFromFile(file);if(!bundle)throw new Exception("Repair candidate failed load");var pack=bundle.LoadAllAssets<CustomCarPack>().Single();pack.AfterImport();
            Environment.SetEnvironmentVariable("PROTO_AO_FULL","1");Environment.SetEnvironmentVariable("PROTO_AO_PAINT",null);root=AO100Spawn(pack,shader,"ao_on");
            var fronts=root.GetComponentsInChildren<MeshRenderer>(true).Where(r=>r.name.StartsWith("Artwork106_front_shell_LOD")).ToArray();AO100Require(fronts.Length==3,"Three front render LODs remain",report);
            foreach(var r in fronts){AO100Require(r.sharedMaterials.Length==2&&r.GetComponent<MeshFilter>().sharedMesh.subMeshCount==2,"Paint and independent grey well have matching native material slots "+r.name,report);AO100Require(r.sharedMaterials[1].name=="5AT124 inner well dark grey"&&!r.sharedMaterials[1].mainTexture,"Inner grey surfaces do not depend on replaceable paint atlas "+r.name,report);}
            var caps=root.GetComponentsInChildren<MeshRenderer>(true).Where(r=>r.name.StartsWith("Artwork124_black_tread_caps_LOD")).ToArray();AO100Require(caps.Length==3,"Two mirrored caps share one renderer per LOD",report);
            foreach(var r in caps)AO100Require(r.sharedMaterial.name=="5AT124 black plastic treads"&&!r.sharedMaterial.mainTexture,"Black plastic is independent of paint themes "+r.name,report);
            var groups=root.GetComponentsInChildren<LODGroup>(true).Where(g=>g.GetLODs().Any(l=>l.renderers.Contains(caps[0]))).ToArray();AO100Require(groups.Length==1,"Native exterior LOD group owns cap renderers",report);for(int i=0;i<3;i++)AO100Require(groups[0].GetLODs()[i].renderers.Contains(caps.Single(r=>r.name.EndsWith("LOD"+i))),"Cap bound to correct native LOD"+i,report);
            var cap0=caps.Single(r=>r.name.EndsWith("LOD0")).GetComponent<MeshFilter>();var colliders=root.GetComponentsInChildren<MeshCollider>(true).Where(c=>c.name.StartsWith("Artwork124 plastic tread ")).ToArray();AO100Require(colliders.Length==2,"Caps have native walk and item receivers",report);Physics.SyncTransforms();
            foreach(var c in colliders){AO100Require(Repair124SameTrianglePositions(c.sharedMesh,cap0.sharedMesh)&&!c.convex&&!c.isTrigger,"Cap collider uses actual fitted geometry "+c.name,report);int hits=0;var v=cap0.sharedMesh.vertices;var t=cap0.sharedMesh.triangles;for(int i=0;i<t.Length&&hits<12;i+=3){var a=cap0.transform.TransformPoint(v[t[i]]);var b=cap0.transform.TransformPoint(v[t[i+1]]);var d=cap0.transform.TransformPoint(v[t[i+2]]);var n=Vector3.Cross(b-a,d-a);if(n.sqrMagnitude<1e-14f)continue;n/=Mathf.Sqrt(n.sqrMagnitude);var p=(a+b+d)/3;RaycastHit hit;if(c.Raycast(new Ray(p+n*.02f,-n),out hit,.04f)&&Vector3.Distance(hit.point,p)<.0001f)hits++;}AO100Require(hits==12,"Twelve native triangle ray hits "+c.name,report);}
            var loco=root.transform.Find("PROTO5AT_template(Clone)").gameObject;var proxy=loco.GetComponent<ExplosionModelHandlerProxy>();Serialization129RestoreCandidate(proxy);proxy.AfterImport();var observed=fronts.Cast<Renderer>().Concat(caps).ToArray();var original=observed.Select(r=>r.sharedMaterials.ToArray()).ToArray();handler=StateNativeHandler(loco,proxy);handler.GetType().GetMethod("HandleExplosionModelChange",BF).Invoke(handler,null);
            foreach(var r in observed)AO100Require(r.sharedMaterial.name.StartsWith("SOL_Exploded_"),"Actual native destruction swaps repaired surface "+r.name,report);
            handler.GetType().GetMethod("RevertToUnexplodedModel",BF).Invoke(handler,null);for(int i=0;i<observed.Length;i++)AO100Require(observed[i].sharedMaterials.SequenceEqual(original[i]),"Native repair restores complete paint/grey/plastic material array "+observed[i].name,report);
            Object.DestroyImmediate(handler);handler=null;report.status="targeted_native_repair_contract_checks_passed";report.checks.Add("Static exported-bundle native method/collider tests; live radio/save/weather/VR/gameplay acceptance remains outside this fixture");
        }catch(Exception e){code=1;report.status="failed";report.exception=e.ToString();Debug.LogException(e);}
        finally{AppDomain.CurrentDomain.AssemblyResolve-=resolver;if(handler)Object.DestroyImmediate(handler);if(root)Object.DestroyImmediate(root);if(bundle)bundle.Unload(true);if(native)native.Unload(true);Environment.SetEnvironmentVariable("PROTO_AO_FULL",oldFull);Environment.SetEnvironmentVariable("PROTO_AO_PAINT",oldPaint);File.WriteAllText(Path.Combine(output,"repair-contracts.json"),JsonUtility.ToJson(report,true));EditorApplication.Exit(code);}
    }
}
