using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEditor.Animations;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    [Serializable] class BearingMeshRow { public string part; public Vector3 pivot; public Vector3[] vertices,normals; public int[] triangles; }
    [Serializable] class BearingMeshRows { public BearingMeshRow[] meshes; }
    public static void ReviewBearings()
    {
        string dir=Environment.GetEnvironmentVariable("PROTO_CHECK_OUT");Directory.CreateDirectory(dir);int code=0,checks=0;
        bool baseline=Environment.GetEnvironmentVariable("PROTO_REVIEW_BUNDLE").Contains("installed029");
        var report=new StringBuilder();Action<bool,string> check=(ok,label)=>{checks++;report.AppendLine((ok?"PASS ":"FAIL ")+label);if(!ok)code=1;};
        try
        {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            var bundle=AssetBundle.LoadFromFile(Environment.GetEnvironmentVariable("PROTO_REVIEW_BUNDLE"));
            var pack=bundle.LoadAllAssets<CCL.Types.CustomCarPack>().Single();pack.AfterImport();
            var v=pack.Cars.Single(c=>c.id==Loco.Id).liveries.Single();
            var roots=v.AllPrefabs.Select(p=>Object.Instantiate(p)).ToArray();
            foreach(var r in roots)foreach(var a in r.GetComponentsInChildren<Animator>(true))a.enabled=false;
            foreach(var r in roots)foreach(var p in r.GetComponentsInChildren<ParticleSystem>(true))p.gameObject.SetActive(false);
            foreach(var r in roots)foreach(var l in r.GetComponentsInChildren<Light>(true))l.enabled=false;
            // Render the current native clean finish without relying on runtime scripts.
            var clean=pack.PaintSubstitutions.Single(p=>p.Paint=="DVRT_New").Substitutions;
            foreach(var r in roots)foreach(var renderer in r.GetComponentsInChildren<Renderer>(true))
                renderer.sharedMaterials=renderer.sharedMaterials.Select(m=>clean.FirstOrDefault(p=>p.Original==m)?.Substitute??m).ToArray();
            var key=new GameObject("Bearing diagnostic light").AddComponent<Light>();key.type=LightType.Directional;key.intensity=1.1f;key.transform.rotation=Quaternion.Euler(35,115,0);
            RenderSettings.ambientMode=UnityEngine.Rendering.AmbientMode.Flat;RenderSettings.ambientLight=new Color(.45f,.45f,.45f);
            var root=roots.First(r=>r.GetComponentsInChildren<MeshFilter>(true).Any(m=>m.name=="connecting_rod_R"));
            var wheel=root.GetComponentsInChildren<Animator>(true).Single(a=>a.name=="[anim] wheels");
            var controller=(AnimatorController)wheel.runtimeAnimatorController;
            var clips=controller.animationClips.Distinct().ToArray();
            foreach(int side in new[]{-1,1})foreach(int lod in new[]{0,1,2})
            {
                Func<string,MeshFilter> part=name=>{var m=root.GetComponentsInChildren<MeshFilter>(true).Single(f=>f.name==name+"_"+(side<0?"L":"R"));return lod==0?m:m.transform.Find("Visual LOD"+lod).GetComponent<MeshFilter>();};
                var rod=part("connecting_rod");var xh=part("crosshead_piston");var link=part("expansion_link");var ecc=part("eccentric_rod");
                float inner=rod.sharedMesh.vertices.Where(p=>p.y<.25f).Min(p=>Mathf.Abs(rod.transform.TransformPoint(p).x));
                float pin=xh.sharedMesh.vertices.Where(p=>p.y*p.y+p.z*p.z<.070f*.070f).Max(p=>Mathf.Abs(xh.transform.TransformPoint(p).x));
                float outer=rod.sharedMesh.vertices.Where(p=>Mathf.Abs(p.y)<.10f).Max(p=>Mathf.Abs(rod.transform.TransformPoint(p).x));
                float linkEnd=link.sharedMesh.vertices.Max(p=>Mathf.Abs(link.transform.TransformPoint(p).x));
                float eyeEnd=ecc.sharedMesh.vertices.Max(p=>Mathf.Abs(ecc.transform.TransformPoint(p).x));
                string tag="side "+side+" LOD"+lod;
                check(baseline?inner<1.043f:inner>1.053f,tag+" "+(baseline?"reproduces rod buried in guide":"small end clears the 1.043 m outer slipper plane"));
                check(pin>outer+.007f,tag+" gudgeon pin cap remains proud of the rod eye");
                check(baseline?Mathf.Abs(linkEnd-eyeEnd)<.0001f:linkEnd-eyeEnd>.014f,tag+" "+(baseline?"reproduces coplanar foot pin/eye":"foot pin is clearly proud of eccentric eye"));
            }
            if(!baseline)
            {
                float clearance=float.PositiveInfinity;
                foreach(var clip in clips)for(int phase=0;phase<48;phase++)
                {
                    clip.SampleAnimation(wheel.gameObject,clip.length*phase/48f);
                    foreach(var rod in root.GetComponentsInChildren<MeshFilter>(true).Where(m=>m.name.StartsWith("connecting_rod_")))
                    foreach(var mesh in rod.GetComponentsInChildren<MeshFilter>(true))
                        clearance=Mathf.Min(clearance,mesh.sharedMesh.vertices.Where(p=>p.y<.25f).Min(p=>Mathf.Abs(mesh.transform.TransformPoint(p).x))-1.043f);
                }
                check(clips.Length==9 && clearance>.010f,"all nine reverser clips x 48 phases x both sides x three LODs clear the slider by "+(clearance*1000).ToString("F2")+" mm");
                foreach(var boiler in root.GetComponentsInChildren<MeshFilter>(true).Where(m=>m.name=="boiler"))
                foreach(var m in boiler.GetComponentsInChildren<MeshFilter>(true))
                {
                    int corrected=0;float maxError=0;var ns=m.sharedMesh.normals;var ps=m.sharedMesh.vertices;
                    for(int i=0;i<ps.Length;i++)
                    {
                        var p=m.transform.TransformPoint(ps[i]);float z=p.z-6.490f,y=p.y-2.617f;
                        float surface=(p.x*p.x+y*y)/(.725f*.725f)+z*z/(.300f*.300f);
                        if(z<=.0001f||Mathf.Abs(surface-1)>.002f)continue;
                        var expected=new Vector3(p.x/(.725f*.725f),y/(.725f*.725f),z/(.300f*.300f)).normalized;
                        maxError=Mathf.Max(maxError,Vector3.Angle(expected,m.transform.TransformDirection(ns[i])));corrected++;
                    }
                    check(corrected>50 && maxError<.04f,m.name+" dome normals match the smooth ellipse; max error "+maxError.ToString("F3")+" degrees");
                }
                var flange=root.transform.Find("5AT model polish/Whistle backhead flange");
                check(flange && flange.GetComponent<Renderer>().bounds.max.z>=-2.7261f,"whistle flange overlaps the backhead front plane");
                check(root.transform.Find("5AT model polish/Whistle fixed pivot spindle") && root.transform.Find("5AT model polish/Whistle bearing cheek -1") && root.transform.Find("5AT model polish/Whistle bearing cheek 1"),"fixed whistle spindle and both bearing supports are exported");
            }
            foreach(int phase in new[]{0,25})
            {
                var clip=clips.Single(c=>c.name=="wheel_fwd75");clip.SampleAnimation(wheel.gameObject,clip.length*phase/100f);
                foreach(int side in new[]{-1,1})
                {
                    var xh=root.GetComponentsInChildren<MeshFilter>(true).Single(m=>m.name=="crosshead_piston_"+(side<0?"L":"R"));
                    var target=xh.transform.position;target.x=side*1.06f;
                    Capture(Path.Combine(dir,"crosshead_"+side+"_"+phase+".png"),target+new Vector3(side*2.2f,.10f,.4f),target,.34f);
                    Capture(Path.Combine(dir,"motion_"+side+"_"+phase+".png"),new Vector3(side*6,2,1.6f),new Vector3(side,1.25f,1.65f),1.4f);
                    var eccentric=root.GetComponentsInChildren<MeshFilter>(true).Single(m=>m.name=="eccentric_rod_"+(side<0?"L":"R"));
                    var joint=eccentric.transform.position;joint.x=side*1.25f;
                    Capture(Path.Combine(dir,"return_pin_"+side+"_"+phase+".png"),joint+new Vector3(side*1.1f,.06f,.1f),joint,.10f);
                    var end=eccentric.transform.TransformPoint(new Vector3(0,eccentric.sharedMesh.vertices.Max(p=>p.y)-.065f,0));end.x=side*1.24f;
                    Capture(Path.Combine(dir,"link_pin_"+side+"_"+phase+".png"),end+new Vector3(side*1.1f,.06f,.1f),end,.12f);
                }
            }
            clips.Single(c=>c.name=="wheel_fwd75").SampleAnimation(wheel.gameObject,0);
            var rows=root.GetComponentsInChildren<MeshFilter>(true).Where(m=>!m.name.StartsWith("Visual LOD") && (m.name.Contains("rod_")||m.name.Contains("lever_")||m.name.Contains("union_link")||m.name.Contains("crosshead")||m.name=="wheelset_driving"||m.name=="boiler"))
                .Select(m=>new BearingMeshRow{part=m.name,pivot=m.transform.position,vertices=m.sharedMesh.vertices.Select(m.transform.TransformPoint).ToArray(),normals=m.sharedMesh.normals.Select(m.transform.TransformDirection).ToArray(),triangles=m.sharedMesh.triangles}).ToArray();
            File.WriteAllText(Path.Combine(dir,"geometry.json"),JsonUtility.ToJson(new BearingMeshRows{meshes=rows},true));
            Capture(Path.Combine(dir,"whistle.png"),new Vector3(-.92f,3.48f,-3.28f),new Vector3(-.64f,3.42f,-2.78f),.12f);
            foreach(int lod in new[]{0,1,2})
            {
                foreach(var g in root.GetComponentsInChildren<LODGroup>(true))g.ForceLOD(lod);
                Capture(Path.Combine(dir,"nose_LOD"+lod+".png"),new Vector3(.3f,2.7f,9.7f),new Vector3(0,2.617f,6.55f),.92f);
            }
            foreach(var r in roots)Object.DestroyImmediate(r);bundle.Unload(true);
        }
        catch(Exception e){code=1;report.AppendLine(e.ToString());File.WriteAllText(Path.Combine(dir,"error.txt"),e.ToString());}
        report.AppendLine("BundleSHA256: "+BitConverter.ToString(System.Security.Cryptography.SHA256.Create().ComputeHash(File.ReadAllBytes(Environment.GetEnvironmentVariable("PROTO_REVIEW_BUNDLE")))).Replace("-","").ToLowerInvariant());
        report.AppendLine("Checks: "+checks+"; failures: "+(code==0?0:1));File.WriteAllText(Path.Combine(dir,"checks.txt"),report.ToString());
        EditorApplication.Exit(code);
    }
}
