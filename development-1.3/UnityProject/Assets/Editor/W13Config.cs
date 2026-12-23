// The 1.3 settings: damage, clean-up, batteries, and small faults the car loader reports. Safe to run again.
using System;using System.Linq;using System.Collections.Generic;
using UnityEditor;using UnityEngine;
using CCL.Types;using CCL.Types.Components;using CCL.Types.Proxies.Resources;

public static class W13Config
{
    const string Config="Assets/Wardale5AT/Content/Configuration/";
    static readonly string[] Helpers={"[walkable]","[items]","[camera dampening]"};
    static T Asset<T>(string name) where T:UnityEngine.Object{return AssetDatabase.FindAssets(name,new[]{Config.TrimEnd('/')}).Select(g=>AssetDatabase.LoadAssetAtPath<T>(AssetDatabase.GUIDToAssetPath(g))).Single(a=>a&&a.name==name);}
    static void Battery(GameObject root,float megajoules){var b=root.GetComponentsInChildren<ResourceContainerProxy>(true).Single(r=>r.ID=="fiveATCharge");b.capacity=b.defaultValue=megajoules;}
    // Helper objects the loader wants switched off in the prefab; it copies them itself.
    static void HelpersOff(GameObject root){foreach(var t in root.GetComponentsInChildren<Transform>(true).Where(t=>Helpers.Contains(t.name)))t.gameObject.SetActive(false);}
    // A wheel has no "notch" sound, only a lever has: the loader logged an error for it at every load.
    static void WheelSounds(GameObject root)
    {
        foreach(var g in root.GetComponentsInChildren<SoundGrabber>(true)){
            g.AfterImport();if(!g.ScriptToAffect||g.ScriptToAffect.GetType().GetField("notch")!=null)continue;
            var keep=g.Replacements.Where(r=>r.FieldName!="notch").ToArray();if(keep.Length==g.Replacements.Length)continue;Debug.Log("W13 "+root.name+": no notch sound on "+g.name);g.Replacements=keep;g.OnValidate();}
    }
    public static void Build()
    {
        W13Sound.Edit("PROTO5AT_template",r=>Battery(r,12),HelpersOff);W13Sound.Edit("PROTO5AT_tender_template",r=>Battery(r,24),HelpersOff);
        foreach(var p in new[]{"PROTO5AT_interactables","PROTO5AT_exploded_interactables","PROTO5AT_tender_interactables","PROTO5AT_exploded_tender_interactables","PROTO5AT_tender_exploded_interactables","PROTO5AT_interior","PROTO5AT_exploded_interior"})
            if(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Wardale5AT/Content/Prefabs/"+p+".prefab"))W13Sound.Edit(p,WheelSounds);
        // Health as on the game's S282 and its tender, and kept from being cleared away while either half is in use.
        var engine=Asset<CustomCarType>("PROTO5AT_cartype");engine.damage.wheelsHP=2000;engine.damage.mechanicalPowertrainHP=2500;engine.unusedCarDeletePreventionMode=(CustomCarType.UnusedCarDeletePreventionMode)12;
        var tender=Asset<CustomCarType>("PROTO5AT_tender_cartype");tender.damage.wheelsHP=1000;tender.unusedCarDeletePreventionMode=(CustomCarType.UnusedCarDeletePreventionMode)11;
        var pack=Asset<CustomCarPack>("PROTO5AT_pack");pack.Author="JimTaplin";pack.HomePage="https://www.nexusmods.com/derailvalley/mods/1770";
        foreach(var a in new UnityEngine.Object[]{engine,tender,pack})EditorUtility.SetDirty(a);engine.ForceValidation();tender.ForceValidation();AssetDatabase.SaveAssets();Debug.Log("W13 settings written");
    }
    public static void Run(){int code=0;try{Build();}catch(Exception e){code=1;Debug.LogException(e);}EditorApplication.Exit(code);}
}
