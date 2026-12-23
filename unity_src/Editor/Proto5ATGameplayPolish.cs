using System;
using System.Linq;
using UnityEditor;
using UnityEngine;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    static Vector3 FiringOffset(string name)
    {
        if(name=="ctl_oil_burner")return new Vector3(-.600f,.300f,0);
        if(name=="ctl_atomiser")return new Vector3(-.530f,.300f,0);
        if(name=="ctl_ignition_spray")return new Vector3(-.215f,.160f,0);
        return Vector3.zero;
    }
    static void RelocateFiringControls(Transform body)
    {
        Kill(body.Find("ctl_sight_hole"));
        foreach(string name in new[]{"ctl_oil_burner","ctl_atomiser","ctl_ignition_spray"})
            body.Find(name).position+=FiringOffset(name);
    }
    static void RelocateFiringFrames()
    {
        foreach(string name in new[]{"ctl_oil_burner","ctl_atomiser","ctl_ignition_spray"})
        {
            var f=controlFrames[name];var p=Vec(f.position)+FiringOffset(name);
            f.position=new[]{p.x,p.y,p.z};
        }
    }
    static void BuildEnclosedCabAudio(GameObject root)
    {
        var volume=Child(root.transform,"5AT enclosed cab audio",new Vector3(0,2.57f,-3.86f));
        var box=volume.gameObject.AddComponent<BoxCollider>();
        box.size=new Vector3(2.48f,2.28f,2.18f);box.isTrigger=true;
        // CameraTrigger samples the box geometrically; disable its physics shape.
        box.enabled=false;
        var trigger=Add(volume.gameObject,"CCL.Types.Proxies.CameraTriggerProxy");Set(trigger,"box",box);
        var switcher=Add(volume.gameObject,"CCL.Types.Proxies.InternalExternalSnapshotSwitcherDoorsAndWindowsProxy");
        Set(switcher,"trigger",trigger);
        Line("Native enclosed-cab audio snapshot: camera inside, all cab openings closed, windows intact.");
    }
    static void ConfigureBoilerCrashRisk(GameObject root,Transform sim)
    {
        var boiler=Named(sim,"boiler","CCL.Types.Proxies.Simulation.Steam.BoilerDefinitionProxy");
        // Gameplay balance: pressure vessel tolerates normal service, but body
        // damage sharply reduces its pressure margin. Native difficulty still applies.
        var curve=new AnimationCurve(new Keyframe(0,.08f),new Keyframe(.25f,.30f),
            new Keyframe(.50f,.60f),new Keyframe(.75f,.92f),new Keyframe(.90f,1.10f),new Keyframe(1,1.25f));
        for(int i=0;i<curve.length;i++)
        {
            AnimationUtility.SetKeyLeftTangentMode(curve,i,AnimationUtility.TangentMode.Linear);
            AnimationUtility.SetKeyRightTangentMode(curve,i,AnimationUtility.TangentMode.Linear);
        }
        Set(boiler,"explosionPressureThreshold",curve);SerializeDefinition(boiler);
        var explosions=root.GetComponentsInChildren(T("CCL.Types.Proxies.Controllers.ExplosionActivationOnSignalProxy"),true);
        var explosion=explosions.Single(x=>Get<string>(x,"explosionSignalPortId")=="boiler.IS_BROKEN");
        Set(explosion,"explodeTrainCar",true);
        Set(explosion,"bodyDamagePercentage",1f);Set(explosion,"wheelsDamagePercentage",.65f);
        Set(explosion,"mechanicalPTDamagePercentage",1f);Set(explosion,"electricalPTDamagePercentage",1f);
        Line("Boiler explosion: native IS_BROKEN signal, physical anchor, full car explosion; damage-dependent pressure margin.");
    }
}
