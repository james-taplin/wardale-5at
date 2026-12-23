// Render and clearance inspection of the exported pack; never saves car assets.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using CCL.Types;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    public static void ReviewUndercarriage()
    {
        string output=Environment.GetEnvironmentVariable("PROTO_CHECK_OUT");Directory.CreateDirectory(output);
        var report=new StringBuilder();int checks=0,failures=0;
        Action<bool,string> check=(ok,label)=>{checks++;report.AppendLine((ok?"PASS ":"FAIL ")+label);if(!ok)failures++;};
        AssetBundle bundle=null;
        try
        {
            using(var sha=SHA256.Create())using(var stream=File.OpenRead(Environment.GetEnvironmentVariable("PROTO_REVIEW_BUNDLE")))
                report.AppendLine("BundleSHA256: "+BitConverter.ToString(sha.ComputeHash(stream)).Replace("-","").ToLowerInvariant());
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            bundle=AssetBundle.LoadFromFile(Environment.GetEnvironmentVariable("PROTO_REVIEW_BUNDLE"));
            var pack=bundle.LoadAllAssets<CustomCarPack>().Single();pack.AfterImport();
            var roots=new List<GameObject>();
            foreach(var car in pack.Cars)
            {
                var r=Object.Instantiate(car.liveries.Single().prefab);roots.Add(r);
                r.transform.position=car.id==Tender.Id?Tender.Origin+Vector3.back*TenderStandOff:Vector3.zero;
                foreach(var a in r.GetComponentsInChildren<Animator>(true))a.enabled=false;
                foreach(var p in r.GetComponentsInChildren<ParticleSystem>(true))p.gameObject.SetActive(false);
                foreach(var l in r.GetComponentsInChildren<Light>(true))l.enabled=false;
                var meshes=r.GetComponentsInChildren<MeshFilter>(true);
                var additions=meshes.Where(m=>m.sharedMesh.name.StartsWith("5AT mainframe infill")||m.sharedMesh.name.StartsWith("5AT leading frame infill")||m.transform.GetComponentInParent(T("CCL.Types.Proxies.Indicators.IndicatorSliderProxy"))!=null&&m.name.Contains("brake")||m.sharedMesh.name.EndsWith("_carrier")||m.sharedMesh.name.EndsWith("_anchor")||m.sharedMesh.name.EndsWith("_pull_rods")).ToArray();
                foreach(var m in additions)
                {
                    bool uvFree=true;for(int c=0;c<8;c++){var uv=new List<Vector2>();m.sharedMesh.GetUVs(c,uv);uvFree&=uv.Count==0;}
                    check(uvFree&&m.sharedMesh.normals.Length==m.sharedMesh.vertexCount,r.name+" "+m.name+" UV-free mesh with explicit normals");
                    check(!m.GetComponent<Collider>()&&!m.GetComponent<Rigidbody>(),r.name+" "+m.name+" is visual only");
                }
                report.AppendLine(r.name+" renderers "+r.GetComponentsInChildren<Renderer>(true).Length+"; added mesh triangles "+additions.Sum(m=>m.sharedMesh.triangles.Length/3));
            }
            var engine=roots.Single(r=>r.GetComponentsInChildren<Animator>(true).Any(a=>a.name=="[anim] wheels"));
            var tender=roots.Single(r=>r!=engine);
            var matte=engine.GetComponentsInChildren<MeshRenderer>(true).SelectMany(r=>r.sharedMaterials).First(m=>m.name=="5AT_underframe_matte");
            check(matte.shader.name=="5AT/Matte Underframe"&&matte.GetFloat("_Glossiness")==0,"all structural steel uses the UV-free non-glossy shader");
            check(matte.GetTexturePropertyNames().Length==0,"structural material has no texture or UV dependency");
            CheckUnderFrameMotion(engine,check,report);
            CheckUnderBogieEnvelope(engine,check,report);
            var key=new GameObject("Undercarriage review light").AddComponent<Light>();key.type=LightType.Directional;key.intensity=1.1f;key.transform.rotation=Quaternion.Euler(35,115,0);
            var fill=new GameObject("Undercarriage fill").AddComponent<Light>();fill.type=LightType.Directional;fill.intensity=.3f;fill.transform.rotation=Quaternion.Euler(25,-60,0);
            RenderSettings.ambientMode=UnityEngine.Rendering.AmbientMode.Flat;RenderSettings.ambientLight=new Color(.40f,.42f,.45f);
            var groups=roots.SelectMany(r=>r.GetComponentsInChildren<LODGroup>(true)).ToArray();
            foreach(string paint in new[]{"DVRT","DVRT_New"})
            {
                var substitutes=pack.PaintSubstitutions.Single(p=>p.Paint==paint).Substitutions;
                foreach(var r in roots)foreach(var renderer in r.GetComponentsInChildren<Renderer>(true))
                    renderer.sharedMaterials=renderer.sharedMaterials.Select(m=>{
                        var original=pack.PaintSubstitutions.SelectMany(p=>p.Substitutions).FirstOrDefault(p=>p.Substitute==m)?.Original??m;
                        return substitutes.FirstOrDefault(p=>p.Original==original)?.Substitute??m;}).ToArray();
                foreach(var group in groups)group.ForceLOD(0);
                Capture(Path.Combine(output,paint+"_right.png"),new Vector3(8.5f,1.4f,.2f),new Vector3(0,1.0f,.2f),3.35f);
                Capture(Path.Combine(output,paint+"_left.png"),new Vector3(-8.5f,1.4f,.2f),new Vector3(0,1.0f,.2f),3.35f);
                Capture(Path.Combine(output,paint+"_low_front.png"),new Vector3(7.6f,1.2f,8.5f),new Vector3(0,.95f,1.7f),3.35f);
                Capture(Path.Combine(output,paint+"_cab_bearers.png"),new Vector3(3f,.9f,-6.4f),new Vector3(0,1.05f,-4.1f),1.35f);
                Capture(Path.Combine(output,paint+"_leading.png"),new Vector3(3.1f,.9f,5.35f),new Vector3(0,.54f,4.763f),1.15f);
                Capture(Path.Combine(output,paint+"_tender.png"),Tender.Origin+new Vector3(3.3f,1.15f,3.2f),Tender.Origin+new Vector3(0,.70f,2.6965f),1.30f);
            }
            foreach(int lod in new[]{0,1,2})
            {
                foreach(var g in groups)g.ForceLOD(lod);
                Capture(Path.Combine(output,"frame_lod"+lod+".png"),new Vector3(3.8f,.3f,4.4f),new Vector3(0,.94f,.4f),2.35f);
            }
            foreach(var g in groups)g.ForceLOD(0);
            Capture(Path.Combine(output,"matte_steel_detail.png"),new Vector3(.32f,.45f,1.30f),new Vector3(.535f,.74f,1.12f),.25f);
            var sliders=roots.SelectMany(r=>r.GetComponentsInChildren(T("CCL.Types.Proxies.Indicators.IndicatorSliderProxy"),true)).Where(c=>c.name.Contains("axle")).ToArray();
            var gradientEvidence=JsonUtility.FromJson<StockBrakeGradientEvidence>(File.ReadAllText(OutPath("reference/cp54_undercarriage/native_brakes/stock_brake_gradient.json")));
            var gradient=new Gradient();gradient.SetKeys(gradientEvidence.colourKeys.Select(k=>new GradientColorKey(k.color,k.time)).ToArray(),gradientEvidence.alphaKeys.Select(k=>new GradientAlphaKey(k.alpha,k.time)).ToArray());
            var shoes=roots.SelectMany(r=>r.GetComponentsInChildren<Renderer>(true)).Where(r=>r.name.EndsWith("brake blocks")).ToArray();
            foreach(float pressure in new[]{1f,1.5f})
            {
                foreach(var s in sliders)((Transform)NativeField(s,"pointer")).localPosition=Vector3.Lerp((Vector3)NativeField(s,"startPosition"),(Vector3)NativeField(s,"endPosition"),Mathf.InverseLerp(1,1.5f,pressure));
                Capture(Path.Combine(output,"shoe_"+(pressure==1?"released":"applied")+".png"),new Vector3(3.0f,1.03f,1.05f),new Vector3(.74f,.88f,1.12f),.49f);
            }
            foreach(float t in new[]{0f,.5f,1f})
            {
                var block=new MaterialPropertyBlock();block.SetColor("_EmissionColor",gradient.Evaluate(t));foreach(var s in shoes)s.SetPropertyBlock(block);
                Capture(Path.Combine(output,"brakes_heat_"+t.ToString("F1",System.Globalization.CultureInfo.InvariantCulture)+".png"),new Vector3(7.5f,1.5f,2.7f),new Vector3(0,.85f,.4f),3.1f);
            }
            foreach(var s in shoes)s.SetPropertyBlock(null);
            // Frame-only diagnostic reveals joins otherwise concealed by body/wheel discs.
            var hidden=engine.GetComponentsInChildren<MeshRenderer>(true).Where(r=>!r.sharedMaterials.Any(m=>m&&(m.name=="5AT_underframe_matte"||m.name=="5AT_brake_shoe_native"))).ToArray();
            foreach(var r in hidden)r.enabled=false;
            Capture(Path.Combine(output,"frame_only.png"),new Vector3(4.5f,3.3f,5.5f),new Vector3(0,1,.6f),3.25f);
            report.AppendLine("Renders are Editor lighting and posed proxies, not game-runtime proof. Native movement/heat is covered separately. Exact frame detail is a plausible visual interpretation of Wardale's design, not a manufacturing drawing.");
        }
        catch(Exception e){failures++;report.AppendLine(e.ToString());}
        finally{if(bundle)bundle.Unload(true);report.AppendLine("Checks: "+checks+"; failures: "+failures);File.WriteAllText(Path.Combine(output,"undercarriage_checks.txt"),report.ToString());EditorApplication.Exit(failures==0?0:1);}
    }

    static void CheckUnderFrameMotion(GameObject engine,Action<bool,string> check,StringBuilder report)
    {
        var wheel=engine.GetComponentsInChildren<Animator>(true).Single(a=>a.name=="[anim] wheels");
        var clips=wheel.runtimeAnimatorController.animationClips.Distinct().ToArray();
        var rods=wheel.GetComponentsInChildren<MeshFilter>(true).Where(m=>m.name.StartsWith("connecting_rod_")||m.name.StartsWith("coupling_rod")||m.name.StartsWith("eccentric_rod_")||m.name.StartsWith("radius_rod_")||m.name.StartsWith("combination_lever_")).SelectMany(m=>m.GetComponentsInChildren<MeshFilter>(true)).Distinct().ToArray();
        var fixedParts=engine.GetComponentsInChildren<MeshFilter>(true).Where(m=>m.sharedMesh.name.StartsWith("5AT mainframe infill")||m.sharedMesh.name.EndsWith("_shoe")||m.sharedMesh.name.EndsWith("_carrier")||m.sharedMesh.name.EndsWith("_anchor")||m.sharedMesh.name.EndsWith("_pull_rods")).ToArray();
        var colliders=fixedParts.Where(m=>!m.name.StartsWith("Visual LOD")).Select(m=>{var c=m.gameObject.AddComponent<MeshCollider>();c.sharedMesh=m.sharedMesh;return c;}).ToArray();
        int crossings=0,poses=0,edges=0;var hits=new HashSet<string>();
        foreach(var clip in clips)for(int phase=0;phase<48;phase++)
        {
            clip.SampleAnimation(wheel.gameObject,clip.length*phase/48f);Physics.SyncTransforms();poses++;
            foreach(var m in rods)
            {
                var renderer=m.GetComponent<Renderer>();var candidates=colliders.Where(c=>c.bounds.Intersects(renderer.bounds)).ToArray();if(candidates.Length==0)continue;
                var v=m.sharedMesh.vertices;var ts=m.sharedMesh.triangles;var seen=new HashSet<ulong>();
                for(int i=0;i<ts.Length;i++)
                {
                    int a=ts[i],b=ts[i-i%3+(i+1)%3];ulong id=((ulong)Mathf.Min(a,b)<<32)|(uint)Mathf.Max(a,b);if(!seen.Add(id))continue;
                    Vector3 from=m.transform.TransformPoint(v[a]),to=m.transform.TransformPoint(v[b]),d=to-from;float length=d.magnitude;if(length<.001f)continue;d/=length;edges++;
                    foreach(var c in candidates)
                    if(c.Raycast(new Ray(from+d*.0002f,d),out var h,length-.0004f)||c.Raycast(new Ray(to-d*.0002f,-d),out h,length-.0004f))
                    {crossings++;if(hits.Count<30)hits.Add(clip.name+" phase "+phase+" "+m.name+" crosses "+c.name+" at "+h.point);}
                }
            }
        }
        foreach(string hit in hits)report.AppendLine("CLEARANCE "+hit);
        check(clips.Length==9&&rods.Length>=10&&poses==432,"nine actual reverser clips sampled at 48 phases on both sides and all rod LODs");
        check(crossings==0,"sampled rod triangle edges clear the new fixed structure and brake assemblies; "+edges+" candidate edges, "+crossings+" crossings");
        foreach(var c in colliders)Object.DestroyImmediate(c);
        clips.Single(c=>c.name=="wheel_fwd75").SampleAnimation(wheel.gameObject,0);
    }

    static void CheckUnderBogieEnvelope(GameObject engine,Action<bool,string> check,StringBuilder report)
    {
        var bogie=engine.transform.Find("BogieF/bogie_car");var pos=bogie.localPosition;var rotation=bogie.localRotation;
        var moving=bogie.GetComponentsInChildren<MeshFilter>(true).Where(m=>m.name=="5AT leading frame additions"||m.sharedMesh.name.EndsWith("_shoe")||m.sharedMesh.name.EndsWith("_carrier")||m.sharedMesh.name.EndsWith("_anchor")||m.sharedMesh.name.EndsWith("_pull_rods")).ToArray();
        var targets=engine.GetComponentsInChildren<MeshFilter>(true).Where(m=>m.name=="chassis_R"||m.name=="chassis_L"||m.name=="5AT mainframe additions").Select(m=>{var c=m.gameObject.AddComponent<MeshCollider>();c.sharedMesh=m.sharedMesh;return c;}).ToArray();
        int crossings=0,poses=0;var samples=new HashSet<string>();
        foreach(float yaw in new[]{-12f,0f,12f})foreach(float lateral in new[]{-.1016f,0f,.1016f})foreach(float vertical in new[]{-.10f,0f,.10f})
        {
            bogie.localPosition=pos+new Vector3(lateral,vertical,0);bogie.localRotation=rotation*Quaternion.Euler(0,yaw,0);Physics.SyncTransforms();poses++;
            foreach(var m in moving)
            {
                var candidates=targets.Where(c=>c.bounds.Intersects(m.GetComponent<Renderer>().bounds)).ToArray();if(candidates.Length==0)continue;
                var vertices=m.sharedMesh.vertices;var triangles=m.sharedMesh.triangles;
                for(int i=0;i<triangles.Length;i++)
                {
                    Vector3 a=m.transform.TransformPoint(vertices[triangles[i]]),b=m.transform.TransformPoint(vertices[triangles[i-i%3+(i+1)%3]]),d=b-a;float length=d.magnitude;if(length<.001f)continue;d/=length;
                    foreach(var c in candidates)
                    if(c.Raycast(new Ray(a+d*.0002f,d),out var h,length-.0004f)||c.Raycast(new Ray(b-d*.0002f,-d),out h,length-.0004f))
                    {crossings++;if(samples.Count<20)samples.Add("yaw "+yaw+" x "+lateral+" y "+vertical+" "+m.name+" / "+c.name+" at "+h.point);}
                }
            }
        }
        foreach(var s in samples)report.AppendLine("BOGIE ENVELOPE "+s);
        check(poses==27&&crossings==0,"leading additions clear existing main chassis/cylinders across 27 diagnostic poses: +/-12 degrees yaw, +/-101.6 mm lateral, +/-100 mm vertical; crossings "+crossings);
        bogie.localPosition=pos;bogie.localRotation=rotation;foreach(var c in targets)Object.DestroyImmediate(c);Physics.SyncTransforms();
        report.AppendLine("Bogie envelope is a conservative visual sweep; it is not a measured live track/suspension trace.");
    }
}
