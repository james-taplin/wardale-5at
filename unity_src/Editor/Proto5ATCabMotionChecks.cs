using System;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    public static void CheckCabMotion()
    {
        var dir=Environment.GetEnvironmentVariable("PROTO_CHECK_OUT");Directory.CreateDirectory(dir);
        var report=new StringBuilder();int failures=0;
        Action<bool,string> check=(ok,msg)=>{report.AppendLine((ok?"PASS ":"FAIL ")+msg);if(!ok)failures++;};
        var prefab=AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_CCL_CARS/PROTO 5AT/PROTO5AT_template.prefab");
        var root=Object.Instantiate(prefab);root.SetActive(false);
        var group=root.transform.Find("Model/5AT/engine/[anim] reverser");
        var clip=AssetDatabase.LoadAssetAtPath<AnimationClip>(Work+"/Clips/reverser.anim");
        var rod=group.Find("reach_rod");Quaternion previous=Quaternion.identity;float worst=0,at=0;
        for(int i=0;i<=2000;i++){
            float time=clip.length*i/2000f;clip.SampleAnimation(group.gameObject,time);
            if(i>0){var a=previous*Vector3.up;var b=rod.localRotation*Vector3.up;float angle=Mathf.Atan2(Vector3.Cross(a,b).magnitude,Vector3.Dot(a,b))*Mathf.Rad2Deg;if(angle>worst){worst=angle;at=i/2000f*2-1;}}
            previous=rod.localRotation;
        }
        report.AppendLine("Reach rod worst adjacent step="+worst+" degrees at reverser="+at);
        check(worst<2f,"Reach rod stays continuous throughout cutoff including +/-60 percent");
        bool baseline=Environment.GetEnvironmentVariable("PROTO_BASELINE")=="1";
        if(!baseline){
            var poses=JsonUtility.FromJson<ReachPoses>(File.ReadAllText(OutPath("export/reach_rod_pose.json"))).poses;
            float poseError=0;foreach(var pose in poses){clip.SampleAnimation(group.gameObject,(pose.frame-1000)/30f);float angle=pose.angle<0?pose.angle+360:pose.angle;poseError=Mathf.Max(poseError,Quaternion.Angle(rod.localRotation,Quaternion.AngleAxis(angle-90,Vector3.right)));}
            check(poseError<.1f,"All 51 original reach-rod authoring poses preserved; max error "+poseError+" degrees");
            foreach(var mf in root.GetComponentsInChildren<MeshFilter>(true).Where(m=>m.sharedMesh.name.StartsWith("cab_fittings")&&!m.sharedMesh.name.Contains("extra"))){
                bool seat=false;var m=mf.sharedMesh;var v=m.vertices;
                foreach(int index in m.triangles){var p=mf.transform.TransformPoint(v[index]);seat|=Mathf.Abs(p.x)>=.7899f&&Mathf.Abs(p.x)<=1.2751f&&p.y>=1.6999f&&p.y<=2.4501f&&p.z>=-3.5601f&&p.z<=-3.1799f;}
                check(!seat,"No referenced seat faces in "+m.name);
            }
            check(root.transform.Find("5AT model polish/cylinder cocks mounting foot"),"Cylinder-cock mounting enclosure exists");
        }
        Object.DestroyImmediate(root);
        report.AppendLine("Failures: "+failures);File.WriteAllText(Path.Combine(dir,"checks.txt"),report.ToString());
        EditorApplication.Exit(baseline?0:failures>0?1:0);
    }
}
