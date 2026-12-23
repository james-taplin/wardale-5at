// Editor-only measurement/review of the reported cab assembly joints.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    static Vector3[] CabJointVertices(MeshFilter mf)=>mf.sharedMesh.vertices.Select(mf.transform.TransformPoint).ToArray();
    static int IgnitionPlaqueFaces(MeshFilter mf)
    {
        var v=CabJointVertices(mf);int found=0;
        foreach(int sub in Enumerable.Range(0,mf.sharedMesh.subMeshCount))
        {
            var t=mf.sharedMesh.GetTriangles(sub);
            for(int i=0;i<t.Length;i+=3)
                if(new[]{v[t[i]],v[t[i+1]],v[t[i+2]]}.All(p=>Mathf.Abs(p.x)<.0801f && p.y>1.961f && p.y<1.999f && Mathf.Abs(p.z+2.747f)<.001f))found++;
        }
        return found;
    }
    public static void ReviewCabJoints()
    {
        string output=Environment.GetEnvironmentVariable("PROTO_CHECK_OUT");Directory.CreateDirectory(output);
        bool baseline=Environment.GetEnvironmentVariable("PROTO_CAB_JOINT_BASELINE")=="1";
        var report=new StringBuilder();int count=0,code=0;
        Action<bool,string> check=(ok,label)=>{count++;report.AppendLine((ok?"PASS ":"FAIL ")+label);if(!ok)code=1;};
        try
        {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            const string folder="Assets/_CCL_CARS/PROTO 5AT/PROTO5AT";
            var body=Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(folder+"_template.prefab"));
            body.transform.Find("[interior LOD]").gameObject.SetActive(false);
            var cab=Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(folder+"_interior.prefab"));
            Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(folder+"_interactables.prefab"));
            foreach(var p in Object.FindObjectsOfType<ParticleSystem>())p.gameObject.SetActive(false);
            foreach(var light in Object.FindObjectsOfType<Light>())light.enabled=false;
            RenderSettings.ambientMode=UnityEngine.Rendering.AmbientMode.Flat;RenderSettings.ambientLight=new Color(.48f,.50f,.52f);
            var key=new GameObject("Cab joint review fill").AddComponent<Light>();key.type=LightType.Directional;key.intensity=.9f;key.transform.rotation=Quaternion.Euler(30,145,0);
            var meshes=body.GetComponentsInChildren<MeshFilter>(true);
            foreach(string name in new[]{"chassis_R","chassis_L","boiler","cab_shell","cab_instrument_art"})
            {
                var filters=meshes.Where(m=>m.name==name || (m.name.StartsWith("Visual LOD") && m.transform.parent.name==name)).ToArray();
                check(filters.Length==(name=="cab_instrument_art"?1:3),name+" "+(name=="cab_instrument_art"?"uses its single always-visible artwork mesh":"measured at all three LODs"));
                foreach(var mf in filters)
                {
                    var v=CabJointVertices(mf);string label=name+"/"+mf.name;
                    if(name.StartsWith("chassis_"))
                    {
                        var top=v.Where(p=>p.z< -2.699f && p.z> -5.001f && Mathf.Abs(p.x)>.559f && Mathf.Abs(p.x)<.596f && p.y>1.33f && p.y<1.40f).ToArray();
                        check(top.Length>0,label+" rear frame seating edge exists");
                        if(top.Length>0){float gap=1.36f-top.Max(p=>p.y);report.AppendLine(label+" frame/floor gap metres: "+gap.ToString("F6"));check(baseline?gap>.019f:gap<=-.004f,label+" "+(baseline?"reproduces open under-cab joint":"frame overlaps underside of cab floor"));}
                    }
                    if(name=="boiler")
                    {
                        var edge=v.Where(p=>Mathf.Abs(p.z+2.730f)<.0002f && p.y<2.051f).ToArray();
                        check(edge.Length>0,label+" lower backhead edge exists");
                        float gap=edge.Min(p=>p.y)-1.40f,width=edge.Where(p=>p.y<1.451f).Max(p=>Mathf.Abs(p.x));
                        report.AppendLine(label+" floor gap metres: "+gap.ToString("F6")+"; lower half-width: "+width.ToString("F6"));
                        check(baseline?gap>.049f:gap<=-.004f,label+" "+(baseline?"reproduces open backhead/floor joint":"backhead overlaps cab floor"));
                        check(baseline?width<.601f:width>=.634f,label+" "+(baseline?"reproduces lower-side undersize":"backhead closes into wheelwell/front lining"));
                    }
                    if(name=="cab_instrument_art")
                    {int faces=IgnitionPlaqueFaces(mf);report.AppendLine(label+" ignition plaque triangles: "+faces);check(baseline?faces>0:faces==0,label+" "+(baseline?"ignition plaque present before requested removal":"ignition plaque removed"));}
                }
            }
            var window=cab.transform.Find("Sealed fire viewing window");
            float rear=window.Find("Refractory throat and retaining ring").GetComponent<Renderer>().bounds.max.z;
            float standOff=-2.73f-rear;
            report.AppendLine("Window rear mounting stand-off metres: "+standOff.ToString("F6"));
            check(baseline?standOff>.090f:standOff<=-.005f,baseline?"reproduces detached viewport":"viewport mounting ring overlaps backhead plate");
            var ignition=cab.transform.Find("Controls/Control ignition_spray");
            check(ignition && Mathf.Abs(ignition.position.y-2.135f)<.001f,"arm-height ignition control retains its original height");
            if(!baseline)CheckModelPolishGeometry(body,check);
            var flame=window.Find("Flame behind sealed glass").GetComponent<Renderer>();
            var block=new MaterialPropertyBlock();block.SetColor("_EmissionColor",Color.white);block.SetFloat("_PreviewTime",1.2f);flame.SetPropertyBlock(block);
            for(int lod=0;lod<3;lod++)
            {
                foreach(var g in Object.FindObjectsOfType<LODGroup>())g.ForceLOD(lod);
                Capture(Path.Combine(output,"floor_lod"+lod+".png"),new Vector3(-.12f,1.90f,-3.8f),new Vector3(.05f,1.53f,-2.74f),.43f);
                Capture(Path.Combine(output,"undercab_lod"+lod+".png"),new Vector3(-1.8f,1.345f,-3.80f),new Vector3(0,1.345f,-3.80f),.12f);
                Capture(Path.Combine(output,"viewport_side_lod"+lod+".png"),new Vector3(.46f,2.04f,-2.89f),new Vector3(0,1.95f,-2.74f),.20f);
            }
            foreach(var g in Object.FindObjectsOfType<LODGroup>())g.ForceLOD(0);
            Capture(Path.Combine(output,"backhead.png"),new Vector3(-.25f,2.80f,-4.55f),new Vector3(0,2.25f,-2.75f),0);
            // Isolate the floor/frame contact for a clear side section. Changes
            // below exist only in the disposable review scene, never the pack.
            foreach(var g in Object.FindObjectsOfType<LODGroup>())g.enabled=false;
            foreach(var mf in meshes.Where(m=>m.name=="cab_shell" || (m.name.StartsWith("Visual LOD") && m.transform.parent.name=="cab_shell")))
            {
                var mesh=Object.Instantiate(mf.sharedMesh);var v=CabJointVertices(mf);
                for(int sub=0;sub<mesh.subMeshCount;sub++)
                {
                    var input=mesh.GetTriangles(sub);var keep=new List<int>();
                    for(int i=0;i<input.Length;i+=3)
                        if(new[]{v[input[i]],v[input[i+1]],v[input[i+2]]}.All(p=>p.y>=1.359f && p.y<=1.401f))keep.AddRange(new[]{input[i],input[i+1],input[i+2]});
                    mesh.SetTriangles(keep,sub);
                }
                mesh.RecalculateBounds();mf.sharedMesh=mesh;
            }
            foreach(var r in Object.FindObjectsOfType<Renderer>())r.enabled=false;
            for(int lod=0;lod<3;lod++)
            {
                foreach(var mf in meshes)
                {
                    string part=mf.name.StartsWith("Visual LOD")?mf.transform.parent.name:mf.name;
                    bool wanted=new[]{"cab_shell","chassis_R","chassis_L"}.Contains(part) && (lod==0?mf.name==part:mf.name=="Visual LOD"+lod);
                    var renderer=mf.GetComponent<Renderer>();if(renderer)renderer.enabled=wanted;
                }
                Capture(Path.Combine(output,"frame_floor_section_lod"+lod+".png"),new Vector3(-1.10f,1.355f,-4.0f),new Vector3(0,1.355f,-4.0f),.08f);
            }
        }
        catch(Exception e){code=1;report.AppendLine(e.ToString());}
        report.AppendLine("Checks: "+count+"; exit code: "+code+". "+(baseline?"Expected defect reproduction on unchanged 0.2.6.":"Editor measurements/renders; next-game inspection still required."));
        File.WriteAllText(Path.Combine(output,"checks.txt"),report.ToString());EditorApplication.Exit(code);
    }
}
