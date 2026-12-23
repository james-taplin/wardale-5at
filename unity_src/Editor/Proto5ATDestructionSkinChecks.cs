// Editor-only combined explosion/prefab paint-initialization integration test.
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using CCL.Types;
using CCL.Types.Proxies;
using CCL.Types.Proxies.Customization;
using UnityEditor;
using UnityEngine;
using Object=UnityEngine.Object;

public sealed class Proto5ATSkinMessageFixture : MonoBehaviour
{
    public void BeforeSkinChange() { }
    public void AfterSkinChange() { }
}

public static partial class Proto5ATBuild
{
    static bool DestructionSameAppearance(Material actual,Material expected)
    {
        // Skin Manager accesses Renderer.material even for an unrecognized
        // burnt material, legitimately creating an identical instance. Compare
        // visible material inputs instead of mistaking identity for appearance.
        if(!actual||!expected||actual.shader!=expected.shader)return false;
        foreach(string property in expected.GetTexturePropertyNames())
            if(actual.GetTexture(property)!=expected.GetTexture(property)||actual.GetTextureScale(property)!=expected.GetTextureScale(property)||actual.GetTextureOffset(property)!=expected.GetTextureOffset(property))return false;
        foreach(string property in new[]{"_Color","_SpecColor","_EmissionColor"})
            if(expected.HasProperty(property)&&actual.GetColor(property)!=expected.GetColor(property))return false;
        foreach(string property in new[]{"_Glossiness","_GlossMapScale","_SpecularHighlights","_GlossyReflections"})
            if(expected.HasProperty(property)&&actual.GetFloat(property)!=expected.GetFloat(property))return false;
        return true;
    }

    static void DestructionSkinLayoutReport(CustomCarVariant variant)
    {
        var root=variant.prefab;
        var painted=root.GetComponents<TrainCarPaintProxy>().SelectMany(p=>p.Sets).SelectMany(s=>{s.AfterImport();return s.Replacements;})
            .Select(r=>r.Renderer).Where(r=>r).Distinct().ToArray();
        var lodMembers=new HashSet<Renderer>(root.GetComponentsInChildren<LODGroup>(true).SelectMany(g=>g.GetLODs()).SelectMany(l=>l.renderers));
        var animated=new HashSet<Transform>();
        foreach(var animator in root.GetComponentsInChildren<Animator>(true))
        {
            if(!animator.runtimeAnimatorController)continue;
            foreach(var clip in animator.runtimeAnimatorController.animationClips.Distinct())
            foreach(var binding in AnimationUtility.GetCurveBindings(clip).Where(b=>b.type==typeof(Transform)))
            {var target=animator.transform.Find(binding.path);if(target)animated.Add(target);}
        }
        int identity=painted.Count(r=>r.transform.localPosition==Vector3.zero&&r.transform.localRotation==Quaternion.identity&&r.transform.localScale==Vector3.one);
        destructionFixtureReport.AppendLine("LAYOUT "+variant.id+": painted root renderers="+painted.Length+"; LOD members="+painted.Count(lodMembers.Contains)+"; identity local transforms="+identity+"; directly animated paint leaves="+painted.Count(r=>animated.Contains(r.transform))+"; painted descendants of animated transforms="+painted.Count(r=>animated.Any(a=>r.transform.IsChildOf(a))));
    }

    static Component DestructionSkinPaint(GameObject root, Type nativePaint, Object theme, int area)
    {
        var source=root.GetComponents<TrainCarPaintProxy>().SingleOrDefault(p=>(int)p.targetArea==area);
        if(!source)return null;
        var paint=root.AddComponent(nativePaint);
        SetField(paint,"targetArea",Enum.ToObject(nativePaint.GetField("targetArea",BF).FieldType,area));
        SetField(paint,"currentTheme",theme);
        var setType=nativePaint.GetNestedType("MaterialSet");var refType=nativePaint.GetNestedType("RendererMaterialReplacement");
        var sets=Array.CreateInstance(setType,source.Sets.Count);
        for(int i=0;i<sets.Length;i++)
        {
            var src=source.Sets[i];src.AfterImport();var set=Activator.CreateInstance(setType);
            SetField(set,"originalMaterial",src.OriginalMaterial);
            var refs=Array.CreateInstance(refType,src.Replacements.Length);
            for(int j=0;j<refs.Length;j++)refs.SetValue(Activator.CreateInstance(refType,new object[]{src.Replacements[j].Renderer,src.Replacements[j].MaterialIndex}),j);
            SetField(set,"renderers",refs);sets.SetValue(set,i);
        }
        SetField(paint,"sets",sets);return paint;
    }

    static IEnumerator DestructionSkinReapplyRoutine()
    {
        string game=@"B:\SteamLibrary\steamapps\common\Derail Valley";
        var native=Assembly.LoadFrom(Path.Combine(game,"DerailValley_Data/Managed/Assembly-CSharp.dll"));
        var things=Assembly.LoadFrom(Path.Combine(game,"DerailValley_Data/Managed/DV.ThingTypes.dll"));
        var sm=Assembly.LoadFrom(Path.Combine(game,"Mods/SkinManagerMod/SkinManagerMod.dll"));
        // Its native callbacks do not need mod startup; set the same settings
        // input as the separate, already validated panel discovery fixture.
        var settings=sm.GetType("SkinManagerMod.Main",true).GetProperty("Settings",BF);
        settings.GetSetMethod(true).Invoke(null,new[]{Activator.CreateInstance(settings.PropertyType)});
        var carType=native.GetType("TrainCar",true);
        var paintType=native.GetType("DV.Customization.Paint.TrainCarPaint",true);
        var themeType=native.GetType("DV.Customization.Paint.PaintTheme",true);
        var subType=themeType.GetNestedType("Substitution");
        var customType=sm.GetType("SkinManagerMod.CustomPaintTheme",true);
        var skinType=sm.GetType("SkinManagerMod.Skin",true);
        var skinTextureType=sm.GetType("SkinManagerMod.SkinTexture",true);
        var baseTheme=sm.GetType("SMShared.Json.BaseTheme",true);
        var dataType=sm.GetType("SkinManagerMod.CarMaterialData",true);
        var cache=(IDictionary)dataType.GetField("_liveryToMaterialsMap",BF).GetValue(null);
        var patches=sm.GetType("SkinManagerMod.Patches.TrainCarPatches",true);
        var before=patches.GetMethod("BeforeInitializePaint",BF);var after=patches.GetMethod("AfterInitializePaint",BF);
        var initialize=carType.GetMethod("InitializeObjectPaint",BF);
        var path=AssetDatabase.FindAssets("t:CustomCarPack",new[]{"Assets/_CCL_CARS/PROTO 5AT"}).Select(AssetDatabase.GUIDToAssetPath).Single();
        var pack=AssetDatabase.LoadAssetAtPath<CustomCarPack>(path);pack.AfterImport();
        foreach(var paint in pack.PaintSubstitutions)paint.AfterImport();
        destructionFixtureReport.AppendLine("Generated candidate source "+path+" version "+pack.Version);
        destructionFixtureReport.AppendLine("This test executes the actual Skin Manager postfix after native exploded-prefab paint initialization. Baseline expects the supplied scorch art to remain applied; failures identify a second integration defect after the null-reference correction.");
        foreach(var variant in pack.Cars.SelectMany(c=>c.liveries)){variant.AfterImport();DestructionSkinLayoutReport(variant);}
        foreach(var variant in pack.Cars.SelectMany(c=>c.liveries))
        foreach(string name in new[]{"DVRT","DVRT_New","Null"})
        foreach(bool explicitSkin in new[]{false,true})
        {
            variant.AfterImport();var sourceProxy=variant.prefab.GetComponent<ExplosionModelHandlerProxy>();sourceProxy.AfterImport();
            foreach(var set in variant.prefab.GetComponentsInChildren<MaterialSet>(true))set.AfterImport();
            var holder=new GameObject("Inactive exploded skin fixture");holder.SetActive(false);
            var root=Object.Instantiate(variant.prefab,holder.transform);root.AddComponent<Proto5ATSkinMessageFixture>();
            var proxy=root.GetComponent<ExplosionModelHandlerProxy>();proxy.AfterImport();
            // This fixture focuses on paint/prefab callbacks. Import deletion
            // is tested separately; all authored references are still present.
            var handler=StateNativeHandler(root,proxy);
            var car=root.AddComponent(carType);
            var livery=ScriptableObject.CreateInstance(things.GetType("DV.ThingTypes.TrainCarLivery",true));
            SetField(livery,"id",variant.id);SetField(livery,"prefab",variant.prefab);SetField(livery,"interiorPrefab",variant.interiorPrefab);
            var parentField=livery.GetType().GetField("parentType",BF);var parent=ScriptableObject.CreateInstance(parentField.FieldType);
            SetField(parent,"id",variant.id);parentField.SetValue(livery,parent);SetField(car,"carLivery",livery);
            cache[variant.id]=Activator.CreateInstance(dataType,new object[]{livery});
            var theme=ScriptableObject.CreateInstance(customType);theme.name=name;
            var substitutions=(IList)customType.GetField("CCLSubstitutions",BF).GetValue(theme);
            foreach(var source in pack.PaintSubstitutions.Single(p=>p.Paint==name).Substitutions)
            {
                var row=Activator.CreateInstance(subType);SetField(row,"original",source.Original);SetField(row,"substitute",source.Substitute);substitutions.Add(row);
            }
            var nativeSubs=Array.CreateInstance(subType,substitutions.Count);substitutions.CopyTo(nativeSubs,0);themeType.GetField("substitutions",BF).SetValue(theme,nativeSubs);
            if(explicitSkin)
            {
                var skin=skinType.GetMethod("Default",new[]{typeof(string),baseTheme}).Invoke(null,new[]{(object)variant.id,Enum.Parse(baseTheme,"DVRT")});
                var textures=(IList)skinType.GetField("SkinTextures",BF).GetValue(skin);
                foreach(var source in pack.PaintSubstitutions.Single(p=>p.Paint==name).Substitutions.Where(s=>s.Original.name=="5AT_"+(variant.id==Loco.Id?"engine":"tender")+"_surface"))
                foreach(string prop in new[]{"_MainTex","_MetallicGlossMap","_BumpMap"})
                {
                    var texture=(Texture2D)source.Substitute.GetTexture(prop);
                    textures.Add(Activator.CreateInstance(skinTextureType,new object[]{texture.name,texture,null}));
                }
                customType.GetMethod("AddSkin").Invoke(theme,new[]{skin});
            }
            var exterior=DestructionSkinPaint(root,paintType,theme,0);var interior=DestructionSkinPaint(root,paintType,theme,1);
            SetField(car,"<PaintExterior>k__BackingField",exterior);SetField(car,"<PaintInterior>k__BackingField",interior);
            ((Behaviour)exterior).enabled=false;if(interior)((Behaviour)interior).enabled=false;
            handler.GetType().GetMethod("HandleExplosionModelChange",BF).Invoke(handler,null);SetField(car,"isExploded",true);
            var expected=proxy.materialSwaps.SelectMany(g=>g.affectedGameObjects.Select(go=>new{renderer=go.GetComponent<Renderer>(),material=g.swapMaterial})).ToArray();
            string label=variant.id+" "+name+(explicitSkin?" explicit2K":" fallback");
            DestructionCheck(expected.All(r=>r.renderer.sharedMaterial==r.material),label+" native initial scorch is complete");
            foreach(var item in new[]{(prefab:variant.explodedInteriorPrefab,field:"loadedInterior"),(prefab:variant.explodedExternalInteractablesPrefab,field:"loadedExternalInteractables")})
            {
                if(!item.prefab)continue;
                var clone=Object.Instantiate(item.prefab,root.transform);
                // These are public auto-properties with private setters, not
                // fields. Match the installed TrainCar contract explicitly.
                carType.GetProperty(item.field,BF).GetSetMethod(true).Invoke(car,new object[]{clone});
                before.Invoke(null,new object[]{clone});initialize.Invoke(car,new object[]{clone,null,null});after.Invoke(null,new object[]{car});
                var changed=expected.Where(r=>!DestructionSameAppearance(r.renderer.sharedMaterial,r.material)).ToArray();
                destructionFixtureReport.AppendLine("INFO "+label+" "+item.field+": scorch targets overwritten="+changed.Length+" of "+expected.Length);
                DestructionCheck(changed.Length==0,label+" "+item.field+" paint initialization retains scorch appearance");
                foreach(var row in changed.Take(5))destructionFixtureReport.AppendLine("OVERWRITTEN "+AnimationUtility.CalculateTransformPath(row.renderer.transform,root.transform)+" -> "+row.renderer.sharedMaterial.name);
            }
            DestructionCheck((bool)NativeField(car,"isExploded")&&!((Behaviour)exterior).enabled,label+" callback retains native exploded flag and disabled exterior painter");
            Object.Destroy(holder);Object.Destroy(theme);Object.Destroy(livery);Object.Destroy(parent);
            int frame=Time.frameCount;while(Time.frameCount<frame+2)yield return null;
        }
    }
}
