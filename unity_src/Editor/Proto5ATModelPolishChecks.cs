using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    public static void InspectModelPolish()
    {
        string dir=Environment.GetEnvironmentVariable("PROTO_CHECK_OUT")??OutPath("build_out/cp31_baseline"); Directory.CreateDirectory(dir);
        var report=new StringBuilder(); int code=0;
        string managed=@"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed", ccl=@"B:\SteamLibrary\steamapps\common\Derail Valley\Mods\DVCustomCarLoader";
        ResolveEventHandler resolve=(sender,e)=>{foreach(string f in new[]{managed,ccl,Path.Combine(managed,"UnityModManager")}){string p=Path.Combine(f,new AssemblyName(e.Name).Name+".dll");if(File.Exists(p))return Assembly.LoadFrom(p);}return null;};
        AppDomain.CurrentDomain.AssemblyResolve+=resolve;
        try
        {
            Assembly.LoadFrom(Path.Combine(managed,"Assembly-CSharp.dll")); Assembly.LoadFrom(Path.Combine(managed,"DV.Simulation.dll")); Assembly.LoadFrom(Path.Combine(ccl,"CCL.Importer.dll"));
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            foreach(var car in new[]{Loco,Tender})
            {
                string folder="Assets/_CCL_CARS/"+car.Name;
                var prefab=AssetDatabase.LoadAssetAtPath<GameObject>(folder+"/"+car.Id+"_template.prefab");
                var holder=new GameObject("Port inspection");
                foreach(string name in car.Tender?new[]{"fiveATLights"}:new[]{"fiveATLightSelector","fiveATLightSignal"})
                {
                    var proxy=prefab.transform.Find("[sim]/"+name).GetComponents<Component>().First(c=>c&&c.GetType().GetField("ID")!=null);
                    var def=MapNativeDefinition(proxy,holder);var impl=def.GetType().GetMethod("InstantiateImplementation").Invoke(def,null);
                    foreach(var p in (System.Collections.IEnumerable)impl.GetType().GetMethod("GetAllPorts").Invoke(impl,null))report.AppendLine(car.Id+" PORT "+NativeField(p,"id")+" type="+NativeField(p,"valueType"));
                }
                Object.DestroyImmediate(holder);
                foreach(string suffix in new[]{"_template","_interior","_interactables"})
                {
                    var asset=AssetDatabase.LoadAssetAtPath<GameObject>(folder+"/"+car.Id+suffix+".prefab"); if(!asset)continue;
                    var root=Object.Instantiate(asset); if(car.Tender)root.transform.position=car.Origin;
                    foreach(var group in root.GetComponentsInChildren<LODGroup>())group.ForceLOD(0);
                    if(suffix=="_template") Kill(root.transform.Find("[interior LOD]"));
                    foreach(var r in root.GetComponentsInChildren<MeshRenderer>(true).Where(r=>r.name!="Visual LOD1"&&r.name!="Visual LOD2"))
                        report.AppendLine(car.Id+suffix+" MESH "+r.name+" min="+V(r.bounds.min)+" max="+V(r.bounds.max));
                }
            }
            RenderSettings.ambientMode=UnityEngine.Rendering.AmbientMode.Flat; RenderSettings.ambientLight=new Color(.7f,.7f,.7f);
            var light=new GameObject("Polish review light").AddComponent<Light>(); light.type=LightType.Directional;light.intensity=1.2f;light.transform.rotation=Quaternion.Euler(40,-30,0);
            Capture(Path.Combine(dir,"backhead.png"),new Vector3(0,2.6f,-4.3f),new Vector3(.25f,2.18f,-2.7f),0);
            Capture(Path.Combine(dir,"roof.png"),new Vector3(0,2.6f,-4.3f),new Vector3(0,3.84f,-3.65f),0);
            Capture(Path.Combine(dir,"side_door.png"),new Vector3(.5f,2.45f,-4.43f),new Vector3(1.3f,2.3f,-4.43f),1.02f);
            Capture(Path.Combine(dir,"rear_door.png"),new Vector3(0,2.5f,-3.65f),new Vector3(0,2.4f,-5f),1.05f);
            Capture(Path.Combine(dir,"front_seam.png"),new Vector3(3,1.65f,8.7f),new Vector3(.9f,1.25f,6.7f),.7f);
            Capture(Path.Combine(dir,"gear.png"),new Vector3(4,1.35f,.2f),new Vector3(1,1.1f,.2f),.7f);
            var engineRoot=Object.FindObjectsOfType<Transform>().First(t=>t.name=="PROTO5AT_template(Clone)").gameObject;
            if(engineRoot.transform.Find("5AT model polish"))
            {
                int checks=0;Action<bool,string> check=(ok,msg)=>{checks++;report.AppendLine((ok?"PASS ":"FAIL ")+msg);if(!ok)code=1;};
                CheckModelPolishGeometry(engineRoot,check);
                report.AppendLine("Model polish checks: "+checks+"; exit code: "+code);
                check(!Object.FindObjectsOfType<Transform>().Any(t=>t.name=="Control sight_hole"),"obsolete viewing hatch removed");
                Capture(Path.Combine(dir,"firing_controls.png"),new Vector3(0,2.8f,-3.65f),new Vector3(0,2.36f,-2.76f),0);
                foreach(var t in Object.FindObjectsOfType<Transform>().Where(t=>new[]{"Openable door_R","Openable door_L","Openable rear_door","Openable roof_hatch"}.Contains(t.name)))
                {
                    var lever=t.GetComponent(T("CCL.Types.Proxies.Controls.LeverProxy"));
                    t.localRotation=Quaternion.AngleAxis(Get<float>(lever,"jointLimitMin")+Get<float>(lever,"jointLimitMax"),Get<Vector3>(lever,"jointAxis"));
                }
                Capture(Path.Combine(dir,"doors_open.png"),new Vector3(0,2.8f,-3.6f),new Vector3(.15f,2.5f,-5f),0);
                Capture(Path.Combine(dir,"roof_open.png"),new Vector3(0,2.6f,-4.3f),new Vector3(0,3.84f,-3.65f),0);
                report.AppendLine("Final model polish checks: "+checks+"; exit code: "+code);
            }
        }
        catch(Exception e){code=1;report.AppendLine(e.ToString());}
        finally{AppDomain.CurrentDomain.AssemblyResolve-=resolve;File.WriteAllText(Path.Combine(dir,"inspection.txt"),report.ToString());EditorApplication.Exit(code);}
    }

    static void CheckModelPolishGeometry(GameObject root,Action<bool,string> check)
    {
        var floors=root.transform.Find("[colliders]/[walkable]").GetComponentsInChildren<Collider>();Physics.SyncTransforms();
        foreach(float x in new[]{-.6f,0,.6f})foreach(float y in new[]{1.85f,2.4f,3.1f})
            check(floors.Any(c=>c.Raycast(new Ray(new Vector3(x,y,-3.8f),Vector3.forward),out var hit,1.2f)),"backhead player collision at "+x+","+y);
        foreach(int side in new[]{-1,1})foreach(float z in new[]{-2.578f,0,2.134f,3.8105f,4.763f,5.7155f})foreach(float y in new[]{.4f,1.2f})
            check(floors.Any(c=>c.Raycast(new Ray(new Vector3(side*2f,y,z),Vector3.left*side),out var hit,1.3f)),"running gear player collision side "+side+" axle "+z+" height "+y);
        foreach(float z in new[]{-4.7f,-4.1f,-3.5f})
            check(!floors.Any(c=>c.Raycast(new Ray(new Vector3(0,1.9f,z),Vector3.forward),out var hit,.20f)),"central cab aisle clear at "+z);
        foreach(string name in new[]{"ignition_spray","atomiser","oil_burner","damper","blowdown"})
        {
            var t=Object.FindObjectsOfType<Transform>().Single(x=>x.name=="Control "+name);var grip=t.Find("collider").GetComponent<Collider>();
            foreach(float eyeY in new[]{2.10f,2.95f})
            {
                var eye=new Vector3(.1f,eyeY,-3.65f);var direction=(grip.bounds.center-eye).normalized;var ray=new Ray(eye,direction);
                bool found=grip.Raycast(ray,out var hit,2f);
                float obstruction=float.PositiveInfinity;foreach(var c in floors)if(c.Raycast(ray,out var b,2f))obstruction=Mathf.Min(obstruction,b.distance);
                check(found&&hit.distance<obstruction+.002f,name+" visible interaction ray from "+(eyeY<2.5f?"crouched":"standing")+" eye; grip="+hit.distance+" obstruction="+obstruction);
            }
        }
        var detail=root.transform.Find("5AT model polish");
        foreach(var r in detail.GetComponentsInChildren<MeshFilter>().Where(x=>x.name.Contains("rebate")))
        {
            var c=r.gameObject.AddComponent<MeshCollider>();c.sharedMesh=r.sharedMesh;Physics.SyncTransforms();
            bool rear=r.name.StartsWith("Rear");float centerY=rear?2.349f:2.1615f,halfW=rear?.330f:.305f,halfH=rear?.951f:.9385f;
            foreach(int side in new[]{-1,1})foreach(float f in new[]{-.7f,0,.7f})
            {
                Vector3 p=rear?new Vector3(side*(halfW-.006f),centerY+halfH*f,-4.8f):new Vector3(r.name.EndsWith("-1")?-1.1f:1.1f,centerY+halfH*f,-4.435f+side*(halfW-.004f));
                Vector3 d=rear?Vector3.back:Vector3.right*Mathf.Sign(p.x);
                check(c.Raycast(new Ray(p,d),out var hit,.5f),r.name+" jamb blocks daylight "+side+","+f);
            }
            foreach(float f in new[]{-.7f,0,.7f})
            {
                Vector3 p=rear?new Vector3(halfW*f,centerY+halfH-.006f,-4.8f):new Vector3(r.name.EndsWith("-1")?-1.1f:1.1f,centerY+halfH-.004f,-4.435f+halfW*f);
                check(c.Raycast(new Ray(p,rear?Vector3.back:Vector3.right*Mathf.Sign(p.x)),out var hit,.5f),r.name+" header blocks daylight "+f);
            }
            Object.DestroyImmediate(c);
        }
        var label=root.GetComponentsInChildren<MeshFilter>().Single(m=>m.name=="cab_instrument_art");
        check(label.sharedMesh.vertices.Select(v=>label.transform.TransformPoint(v)).Count(p=>p.x>.0924f&&p.x<.2476f&&p.y>2.5024f&&p.y<2.5376f)>=4,"atomiser label sits above grey wheel clear of wheel housing");
        check(detail.Find("damper mounting foot")&&detail.Find("blowdown mounting foot"),"both low levers have permanent backhead mounting feet");
        var source=AssetDatabase.LoadAssetAtPath<GameObject>(Loco.Fbx).GetComponentsInChildren<MeshFilter>(true).ToDictionary(m=>m.sharedMesh.name,m=>m.sharedMesh);
        foreach(var mf in Object.FindObjectsOfType<MeshFilter>().Where(m=>m.sharedMesh&&m.sharedMesh.name.EndsWith("_model_polish")).GroupBy(m=>m.sharedMesh).Select(g=>g.First()))
        {
            string name=mf.sharedMesh.name.Replace("_model_polish","");Mesh before;
            if(!source.TryGetValue(name,out before))continue;
            check(before.uv.SequenceEqual(mf.sharedMesh.uv),"original painted UV coordinates retained: "+name);
            check(before.vertexCount==mf.sharedMesh.vertexCount&&before.subMeshCount==mf.sharedMesh.subMeshCount,"original vertex and material-slot count retained: "+name);
        }
    }
}

