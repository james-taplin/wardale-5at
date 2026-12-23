using System;
using System.Linq;
using System.IO;
using UnityEditor;
using UnityEngine;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    [Serializable]class ReachPose {public int frame;public float angle;}
    [Serializable]class ReachPoses {public ReachPose[] poses;}
    static void FixReachRodRotation(AnimationClip clip)
    {
        var bindings=AnimationUtility.GetCurveBindings(clip).Where(b=>b.path=="reach_rod"&&b.propertyName.StartsWith("localEulerAngles")).ToArray();
        if(bindings.Length!=3)throw new InvalidOperationException("Reach rod requires three Euler rotation curves");
        // Original authoring keys are every two frames. The FBX bake contains
        // intermediate poses already corrupted by the atan2 +/-180 jump, so
        // converting its sampled rotations cannot repair the source crossing.
        var poses=JsonUtility.FromJson<ReachPoses>(File.ReadAllText(OutPath("export/reach_rod_pose.json"))).poses;
        var times=poses.Select(p=>(p.frame-1000)/30f).ToArray();
        var keys=new Keyframe[4][];for(int i=0;i<4;i++)keys[i]=new Keyframe[times.Length];
        Quaternion previous=Quaternion.identity;
        for(int i=0;i<times.Length;i++){
            float angle=poses[i].angle;
            // The rod runs backwards from weighshaft to cab; unwrap about
            // 180 degrees. FBX's mesh-axis basis contributes -90 degrees.
            if(angle<0)angle+=360;
            var q=Quaternion.AngleAxis(angle-90,Vector3.right);
            if(i>0&&Quaternion.Dot(previous,q)<0)q=new Quaternion(-q.x,-q.y,-q.z,-q.w);
            for(int j=0;j<4;j++)keys[j][i]=new Keyframe(times[i],q[j]);previous=q;
        }
        foreach(var b in bindings)AnimationUtility.SetEditorCurve(clip,b,null);
        for(int j=0;j<4;j++){
            var curve=new AnimationCurve(keys[j]);for(int i=0;i<keys[j].Length;i++){
                AnimationUtility.SetKeyLeftTangentMode(curve,i,AnimationUtility.TangentMode.Linear);
                AnimationUtility.SetKeyRightTangentMode(curve,i,AnimationUtility.TangentMode.Linear);
            }
            AnimationUtility.SetEditorCurve(clip,EditorCurveBinding.FloatCurve("reach_rod",typeof(Transform),"m_LocalRotation."+"xyzw"[j]),curve);
        }
        clip.EnsureQuaternionContinuity();
        Line("Reach rod: "+times.Length+" quaternion samples preserve key poses without Euler flips");
    }
}
