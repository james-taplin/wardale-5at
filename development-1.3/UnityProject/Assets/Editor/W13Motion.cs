// Writes where every rod and wheel is through a whole turn, for each saved gear position, so clearances can be checked outside Unity.
using System;using System.IO;using System.Linq;using System.Text;using System.Globalization;
using UnityEditor;using UnityEngine;

public static class W13Motion
{
    public static void Run()
    {
        int code=0;try{
            const string clips="Assets/Wardale5AT/AnimationSource/Clips/";int steps=48;var c=CultureInfo.InvariantCulture;var b=new StringBuilder();
            var root=(GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Wardale5AT/Content/Prefabs/PROTO5AT_template.prefab"));
            var wheels=root.GetComponentsInChildren<Transform>(true).First(t=>t.name=="[anim] wheels");var gear=root.GetComponentsInChildren<Transform>(true).First(t=>t.name=="[anim] reverser");
            var rev=AssetDatabase.LoadAssetAtPath<AnimationClip>(clips+"reverser.anim");
            foreach(var name in new[]{"wheel_rev100","wheel_rev75","wheel_rev50","wheel_rev25","wheel_mid","wheel_fwd25","wheel_fwd50","wheel_fwd75","wheel_fwd100"}){
                var clip=AssetDatabase.LoadAssetAtPath<AnimationClip>(clips+name+".anim");if(!clip){b.AppendLine("missing "+name);continue;}
                float g=name=="wheel_mid"?0:float.Parse(name.Substring(9),c)/100*(name[6]=='r'?-1:1);rev.SampleAnimation(gear.gameObject,(g+1)/2*rev.length);
                for(int i=0;i<steps;i++){clip.SampleAnimation(wheels.gameObject,clip.length*i/steps);
                    foreach(var t in wheels.Cast<Transform>().Concat(gear.Cast<Transform>())){var m=root.transform.worldToLocalMatrix*t.localToWorldMatrix;b.Append(name+"\t"+i+"\t"+t.name);for(int r=0;r<3;r++)for(int k=0;k<4;k++)b.Append("\t"+m[r,k].ToString("R",c));b.Append("\n");}}
            }
            File.WriteAllText(Environment.GetEnvironmentVariable("W13_OUT"),b.ToString());Debug.Log("W13 motion written, reverser clip "+rev.length+" s");
        }catch(Exception e){code=1;Debug.LogException(e);}EditorApplication.Exit(code);
    }
}
