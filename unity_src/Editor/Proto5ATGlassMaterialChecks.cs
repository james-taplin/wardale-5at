// Editor-only checks of installed native collider ownership and Skin Manager.
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using CCL.Types;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    public static void CheckGlassAndMaterialContracts()
    {
        var report = new StringBuilder(); int checks = 0, failures = 0;
        Action<bool,string> check = (ok,label) => { checks++; if (!ok) failures++; report.AppendLine((ok?"PASS ":"FAIL ")+label); };
        string output = Environment.GetEnvironmentVariable("PROTO_CHECK_OUT"); Directory.CreateDirectory(output);
        string game = @"B:\SteamLibrary\steamapps\common\Derail Valley";
        string managed = Path.Combine(game,"DerailValley_Data/Managed");
        ResolveEventHandler resolve = (s,e) => {
            string dll = new AssemblyName(e.Name).Name+".dll";
            foreach(string folder in new[]{managed,Path.Combine(managed,"UnityModManager"),Path.Combine(game,"Mods/SkinManagerMod"),Path.Combine(game,"Mods/DVLangHelper"),Path.Combine(game,"Mods/DVCustomCarLoader")})
            { string path=Path.Combine(folder,dll);if(File.Exists(path))return Assembly.LoadFrom(path); }
            return null;
        };
        AppDomain.CurrentDomain.AssemblyResolve += resolve;
        AssetBundle baseline = null; GameObject body = null, interior = null, controllerHolder = null;
        try
        {
            var native = Assembly.LoadFrom(Path.Combine(managed,"Assembly-CSharp.dll"));
            var things = Assembly.LoadFrom(Path.Combine(managed,"DV.ThingTypes.dll"));
            string bundlePath = Environment.GetEnvironmentVariable("PROTO_BASELINE_BUNDLE");
            baseline = AssetBundle.LoadFromFile(bundlePath);
            var oldPack = baseline.LoadAllAssets<CustomCarPack>().Single(); oldPack.AfterImport();
            var oldEngine = oldPack.Cars.SelectMany(c=>c.liveries).Single(v=>v.id==Loco.Id);oldEngine.AfterImport();
            var legacyCab = oldEngine.AllPrefabs.SelectMany(p=>p.GetComponentsInChildren<MeshRenderer>(true)).SelectMany(r=>r.sharedMaterials).First(m=>m && m.name=="5AT_cab_surface");
            check(!legacyCab.HasProperty("_OcclusionMap"),"released 0.9.5 cab shader has no occlusion property");
            var sm = Assembly.LoadFrom(Path.Combine(game,"Mods/SkinManagerMod/SkinManagerMod.dll"));
            var settings = sm.GetType("SkinManagerMod.Main",true).GetProperty("Settings",BF);
            settings.GetSetMethod(true).Invoke(null,new[]{Activator.CreateInstance(settings.PropertyType)});
            var skinType=sm.GetType("SkinManagerMod.Skin",true);var baseTheme=sm.GetType("SMShared.Json.BaseTheme",true);
            var skin=skinType.GetMethod("Default",new[]{typeof(string),baseTheme}).Invoke(null,new[]{(object)Loco.Id,Enum.Parse(baseTheme,"DVRT")});
            var texture=(Texture2D)legacyCab.GetTexture("_MetallicGlossMap");
            var skinTexture=Activator.CreateInstance(sm.GetType("SkinManagerMod.SkinTexture",true),new object[]{texture.name,texture,null});
            ((IList)skinType.GetField("SkinTextures",BF).GetValue(skin)).Add(skinTexture);
            var pair=Activator.CreateInstance(sm.GetType("SkinManagerMod.TexturePropNamePair",true),new object[]{texture.name,"_MetallicGlossMap"});
            var apply=sm.GetType("SkinManagerMod.TextureUtility",true).GetMethod("ApplySkinProvidedTexture",BF);
            Func<Material,string,bool,int> capture=(material,label,readMissing)=>{
                int count=0;Application.LogCallback callback=(message,stack,type)=>{
                    if(message.Contains("_OcclusionMap")){count++;report.AppendLine(label+" DIAGNOSTIC "+type+": "+message+"\n"+stack);}
                };
                var previous=Application.GetStackTraceLogType(LogType.Warning);Application.SetStackTraceLogType(LogType.Warning,StackTraceLogType.Full);
                Application.logMessageReceived+=callback;
                try{
                    // First read before Skin Manager can store an unknown
                    // property; Unity's diagnostic is a missing READ warning.
                    if(readMissing)material.GetTexture("_OcclusionMap");
                    else apply.Invoke(null,new[]{(object)material,skin,pair});
                }
                finally{Application.logMessageReceived-=callback;Application.SetStackTraceLogType(LogType.Warning,previous);}
                return count;
            };
            var legacy = new Material(legacyCab);
            int legacyCount=capture(legacy,"BASELINE READ",true);
            check(legacyCount>0,"directly reading absent occlusion on released cab shader reproduces the exact player diagnostic");
            int legacyAssignment=capture(legacy,"BASELINE SKIN MANAGER ASSIGNMENT",false);
            check(legacyAssignment==0,"installed Skin Manager metallic assignment does not itself reproduce the warning in this Editor; old runtime caller remains unknown");
            Object.DestroyImmediate(legacy);
            // An old bundle can contain a shader with the same name. Read the
            // current project asset explicitly, rather than Shader.Find.
            var candidate = new Material(AssetDatabase.LoadAssetAtPath<Shader>("Assets/5AT/Shaders/5ATDryInterior.shader"));
            bool expectedFixed=Environment.GetEnvironmentVariable("PROTO_EXPECT_OCCLUSION_FIX")=="1";
            bool declaredBeforeAssignment=candidate.HasProperty("_OcclusionMap");
            int fixedCount=capture(candidate,"CURRENT READ",true);
            check(expectedFixed?declaredBeforeAssignment && fixedCount==0:!declaredBeforeAssignment && fixedCount>0,
                expectedFixed?"current cab compatibility property accepts same installed caller without warning":"current source baseline reproduces the same missing-property call");
            int fixedAssignment=capture(candidate,"CURRENT SKIN MANAGER ASSIGNMENT",false);
            check(fixedAssignment==0,"current shader accepts installed Skin Manager metallic-map assignment without warning");
            check(candidate.GetTexture("_MetallicGlossMap")==texture,"actual supplied metallic texture still binds");Object.DestroyImmediate(candidate);

            var packPath=AssetDatabase.FindAssets("t:CustomCarPack",new[]{"Assets/_CCL_CARS/PROTO 5AT"}).Select(AssetDatabase.GUIDToAssetPath).Single();
            var pack=AssetDatabase.LoadAssetAtPath<CustomCarPack>(packPath);pack.AfterImport();
            var engine=pack.Cars.SelectMany(c=>c.liveries).Single(v=>v.id==Loco.Id);engine.AfterImport();
            body=Object.Instantiate(engine.prefab);body.SetActive(false);
            var proxy=body.GetComponent(T(DamageGlassProxy));
            var panes=(GameObject[])NativeField(proxy,"windowColliders");
            bool expectFixedGlass=Environment.GetEnvironmentVariable("PROTO_EXPECT_GLASS_FIX")=="1";
            int outside=panes.Count(p=>!DamageHasAncestorNamed(p.transform,"[walkable]") && !DamageHasAncestorNamed(p.transform,"[items]"));
            check(expectFixedGlass?outside==0:outside==panes.Length,expectFixedGlass?"all dedicated glass belongs to native walkable/item branches":"released glass is outside native collider branches (reproduced cause)");
            var car=body.AddComponent(native.GetType("TrainCar",true));
            var nativeLivery=ScriptableObject.CreateInstance(things.GetType("DV.ThingTypes.TrainCarLivery",true));
            nativeLivery.GetType().GetField("id",BF).SetValue(nativeLivery,Loco.Id);
            nativeLivery.GetType().GetField("interiorPrefab",BF).SetValue(nativeLivery,engine.interiorPrefab);
            car.GetType().GetField("carLivery",BF).SetValue(car,nativeLivery);
            body.AddComponent<Rigidbody>().useGravity=false;
            interior=new GameObject("Native glass fixture kinematic interior");interior.AddComponent<Rigidbody>().isKinematic=true;
            var colliders=body.AddComponent(native.GetType("TrainCarColliders",true));
            SetField(colliders,"car",car);SetField(colliders,"interior",interior.transform);SetField(colliders,"carColliderRoot",body.transform.Find("[colliders]"));
            colliders.GetType().GetMethod("Setup_Walkable",BF).Invoke(colliders,null);
            colliders.GetType().GetMethod("Setup_ItemsEnvironment",BF).Invoke(colliders,null);
            foreach(var pane in panes)
            {
                var mesh=pane.GetComponent<MeshCollider>();
                var rb=mesh.GetComponentsInParent<Rigidbody>(true).FirstOrDefault();
                check(expectFixedGlass?rb && rb.isKinematic:rb && !rb.isKinematic,pane.name+(expectFixedGlass?" exact non-convex pane has native kinematic owner":" released non-convex pane still has unsupported dynamic owner"));
                check(mesh && !mesh.convex && mesh.sharedMesh && !mesh.isTrigger,pane.name+" retains exact glass-only solid mesh");
            }
            if(expectFixedGlass)
            {
                var walk=panes.Where(p=>DamageHasAncestorNamed(p.transform,"[walkable]")).Select(p=>p.GetComponent<MeshCollider>().sharedMesh).OrderBy(m=>m.name).ToArray();
                var items=panes.Where(p=>DamageHasAncestorNamed(p.transform,"[items]")).Select(p=>p.GetComponent<MeshCollider>().sharedMesh).OrderBy(m=>m.name).ToArray();
                check(walk.Length==4 && walk.SequenceEqual(items),"both native layers retain the same four exact grouped glass shapes");
            }
            Func<MeshCollider,Ray> probe=mesh=>{
                var points=mesh.sharedMesh.vertices;var triangles=mesh.sharedMesh.triangles;
                for(int i=0;i<triangles.Length;i+=3){
                    var a=mesh.transform.TransformPoint(points[triangles[i]]);
                    var b=mesh.transform.TransformPoint(points[triangles[i+1]]);
                    var c=mesh.transform.TransformPoint(points[triangles[i+2]]);
                    var normal=Vector3.Cross(b-a,c-a);if(normal.sqrMagnitude<1e-10f)continue;normal.Normalize();
                    return new Ray((a+b+c)/3f+normal*.1f,-normal);
                }
                throw new InvalidOperationException("No nondegenerate glass face: "+mesh.name);
            };
            Func<GameObject,bool> blocks=pane=>Physics.RaycastAll(probe(pane.GetComponent<MeshCollider>()),.2f).Any(hit=>hit.collider==pane.GetComponent<MeshCollider>());
            Physics.SyncTransforms();
            if(expectFixedGlass)foreach(var pane in panes)check(blocks(pane),pane.name+" actual intact pane blocks physics ray");
            controllerHolder=new GameObject("Native window break fixture");controllerHolder.SetActive(false);
            var controller=controllerHolder.AddComponent(native.GetType("DV.Damage.WindowsBreakingController",true));
            foreach(string field in new[]{"windowsRenderGO","brokenWindowsRenderGO","windowColliders"})SetField(controller,field,NativeField(proxy,field));
            controller.GetType().GetMethod("BreakWindowsLogicPart",BF).Invoke(controller,null);
            check(panes.All(p=>!p.activeSelf),"installed native break logic disables all dedicated walkable/item glazing");
            Physics.SyncTransforms();
            if(expectFixedGlass)check(panes.All(p=>!blocks(p)),"broken pane shapes no longer block physics rays");
            // RepairWindows also prepares new fragments; supply the authored
            // prefab, as the real controller does, rather than emulating it.
            SetField(controller,"brokenWindowsPrefab",NativeField(proxy,"brokenWindowsPrefab"));
            controller.GetType().GetMethod("RepairWindows",BF).Invoke(controller,null);
            check(panes.All(p=>p.activeSelf),"installed native repair restores all dedicated glazing");
            Physics.SyncTransforms();
            if(expectFixedGlass)check(panes.All(blocks),"repair restores actual pane physics blocking on both native layers");
            Object.DestroyImmediate(nativeLivery);
        }
        catch(Exception e){failures++;report.AppendLine("EXCEPTION "+e);}
        finally
        {
            if(controllerHolder)Object.DestroyImmediate(controllerHolder);
            if(body)Object.DestroyImmediate(body);
            if(interior)Object.DestroyImmediate(interior);
            if(baseline)baseline.Unload(true);
            AppDomain.CurrentDomain.AssemblyResolve-=resolve;
        }
        report.AppendLine("Checks: "+checks+"; failures: "+failures);
        report.AppendLine("Installed native collider setup, window break/repair and Skin Manager texture assignment executed in an isolated Editor fixture. Not an in-game spawn, crash, save/load or renderer-appearance acceptance test.");
        File.WriteAllText(Path.Combine(output,"glass-material-contracts.txt"),report.ToString());Debug.Log(report.ToString());EditorApplication.Exit(failures==0?0:1);
    }
}
