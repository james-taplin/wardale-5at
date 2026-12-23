// One registered variant per vehicle; native DVRT/DVRT New paint selects the finish.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using CCL.Types;
using CCL.Types.Proxies.Customization;
using DVLangHelper.Data;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    static GameObject BaseLiveryPrefab(GameObject original, string path, Dictionary<Material,Material> materials)
    {
        if (!original) return null;
        var root = PrefabUtility.LoadPrefabContents(AssetDatabase.GetAssetPath(original));
        try
        {
            root.name = Path.GetFileNameWithoutExtension(path);
            foreach(var renderer in root.GetComponentsInChildren<Renderer>(true))
                renderer.sharedMaterials = renderer.sharedMaterials.Select(m => m && materials.ContainsKey(m) ? materials[m] : m).ToArray();
            foreach(var set in root.GetComponents<MaterialSet>())
            {
                if(set.OriginalMaterial && materials.ContainsKey(set.OriginalMaterial))set.OriginalMaterial=materials[set.OriginalMaterial];
                set.OnValidate();
            }
            return PrefabUtility.SaveAsPrefabAsset(root,path);
        }
        finally{PrefabUtility.UnloadPrefabContents(root);}
    }

    static void BuildBaseLiveries()
    {
        Section("Single-vehicle CCL entries; retained exterior artwork");
        var clean = new Dictionary<Material,Material>();
        string cleanFolder=Work+"/DVRT_New";Folder(cleanFolder);
        foreach(string group in new[]{"engine","tender"})
        {
            // Skin Manager indexes a livery's base materials by name and treats
            // that base as DVRT. Keep the dirty base and pristine alternative on
            // the same canonical name so moving-panel fallback recognizes both.
            var original=PaintAtlas(group);var blue=new Material(original);blue.name=original.name;
            AssetDatabase.CreateAsset(blue,cleanFolder+"/"+blue.name+".mat");clean.Add(original,blue);
            const string folder="Assets/5AT/BaseLiveries/DVRT";
            original.mainTexture=SurfaceTexture("5AT_"+group+"_albedo",true,false,BuiltInSize,false,folder);
            original.SetTexture("_MetallicGlossMap",SurfaceTexture("5AT_"+group+"_metallic",false,false,BuiltInSize,false,folder));
            original.SetTexture("_BumpMap",SurfaceTexture("5AT_"+group+"_normal",false,true,BuiltInSize,false,folder));EditorUtility.SetDirty(original);
        }
        foreach(var car in new[]{Loco,Tender})
        {
            carFolder=car.Folder;
            var type=(CustomCarType)FindAsset("CustomCarType");
            var blue=(CustomCarVariant)FindAsset("CustomCarVariant");
            blue.NameTranslations=TranslationData.Default(car.Name);blue.ForceValidation();EditorUtility.SetDirty(blue);
            // Duplicating this variant for paint created four spawn entries and
            // four catalogue pages. Repaints already target these original IDs.
            type.liveries=new List<CustomCarVariant>{blue};type.ForceValidation();EditorUtility.SetDirty(type);
            Line(car.Id+": one registered vehicle variant; exterior paints remain in the existing repaint system");
        }
        carFolder=Loco.Folder;
        var pack=(CustomCarPack)FindAsset("CustomCarPack");
        var pristine=pack.PaintSubstitutions.Single(p=>p.Paint=="DVRT_New");
        pristine.Substitutions=clean.Select(pair=>new PaintSubstitutions.Substitution{Original=pair.Key,Substitute=pair.Value})
            .Concat(new[]{new PaintSubstitutions.Substitution{Original=PaintAtlas("cab"),Substitute=PaintAtlas("cab")}}).ToArray();
        pristine.OnValidate();EditorUtility.SetDirty(pristine);
        var paint=ScriptableObject.CreateInstance<PaintSubstitutions>();paint.Paint="DVRT";
        paint.Substitutions=clean.Keys.Select(original=>new PaintSubstitutions.Substitution{Original=original,Substitute=original})
            .Concat(new[]{new PaintSubstitutions.Substitution{Original=PaintAtlas("cab"),Substitute=PaintAtlas("cab")}}).ToArray();
        paint.OnValidate();AssetDatabase.CreateAsset(paint,Work+"/5AT_DVRT_Paint.asset");
        pack.PaintSubstitutions=pack.PaintSubstitutions.Concat(new[]{paint}).ToArray();
        pack.OnValidate();EditorUtility.SetDirty(pack);
        Line("Two native paint themes: DVRT New = clean blue; DVRT = dirty black. No additional vehicle registrations.");
    }

    static void CheckExportedBaseLiveries(string path)
    {
        var bundle=AssetBundle.LoadFromFile(path);if(!bundle)throw new Exception("Cannot reopen native livery bundle");
        var report=new List<string>();int count=0;
        Action<bool,string> check=(ok,label)=>{report.Add((ok?"PASS ":"FAIL ")+label);count++;if(!ok)throw new Exception(label);};
        try
        {
            var pack=bundle.LoadAllAssets<CustomCarPack>().Single();pack.AfterImport();
            check(pack.Cars.Sum(t=>t.liveries.Count)==2,"exactly two native spawnable variants: engine and tender");
            // Imported FBX subasset materials are dependencies, not top-level bundle assets.
            var mats=pack.Cars.SelectMany(t=>t.liveries).SelectMany(v=>v.AllPrefabs)
                .SelectMany(p=>p.GetComponentsInChildren<Renderer>(true)).SelectMany(r=>r.sharedMaterials)
                .Concat(pack.PaintSubstitutions.SelectMany(s=>s.Substitutions).SelectMany(s=>new[]{s.Original,s.Substitute}))
                .Where(m=>m).Distinct().ToArray();
            var blueEngine=PaintFinishMaterial(pack,"engine",false);
            var blackEngine=PaintFinishMaterial(pack,"engine",true);
            check(blueEngine.mainTexture!=blackEngine.mainTexture,"blue and black engine artwork are independent bundle textures");
            foreach(var car in new[]{Loco,Tender})
            {
                var type=pack.Cars.Single(t=>t.id==car.Id);check(type.liveries.Count==1,car.Id+" has one registered vehicle variant");
                foreach(bool black in new[]{false})
                {
                    string id=car.Id+(black?"_DVRT":"");string name=car.Name;
                    var variant=type.liveries.Single(v=>v.id==id);variant.AfterImport();
                    check(variant.parentType==type && variant.NameTranslations.Items.Any(i=>i.Value==name),id+" parent type and display name survive export");
                    if(!car.Tender)check(variant.TrainsetLiveries.SequenceEqual(new[]{Loco.Id+(black?"_DVRT":""),Tender.Id+(black?"_DVRT":"")}),id+" uses matching engine/tender finish");
                    var expected=PaintFinishMaterial(pack,car.Tender?"tender":"engine",true);
                    var opposite=PaintFinishMaterial(pack,car.Tender?"tender":"engine",false);
                    check(expected.color==Color.white && expected.shader.name=="Standard",id+" opaque Standard exterior retains neutral tint");
                    foreach(string property in new[]{"_MainTex","_MetallicGlossMap","_BumpMap"})
                    {
                        var texture=expected.GetTexture(property) as Texture2D;
                        check(texture && texture.width==BuiltInSize && texture.height==BuiltInSize,id+" "+property+" is bundled at "+BuiltInSize);
                    }
                    var prefabs=variant.AllPrefabs.ToArray();
                    check(prefabs.SelectMany(p=>p.GetComponentsInChildren<Renderer>(true)).Any(r=>r.sharedMaterials.Contains(expected)),id+" native renderer uses its complete exterior material");
                    check(prefabs.SelectMany(p=>p.GetComponentsInChildren<Renderer>(true)).All(r=>!r.sharedMaterials.Contains(opposite)),id+" no opposite-finish material leaks into any prefab/LOD");
                    foreach(var prefab in prefabs)
                    foreach(var set in prefab.GetComponents<MaterialSet>())
                    {
                        set.AfterImport();
                        check(set.OriginalMaterial!=opposite,id+" "+prefab.name+" paint set retains its correct base");
                        check(set.Replacements.All(r=>r.Renderer && r.Renderer.sharedMaterials[r.MaterialIndex]==set.OriginalMaterial),id+" "+prefab.name+" paint slots survive serialization");
                    }
                    check(black?variant.CatalogPage==null:variant.CatalogPage!=null,id+" catalogue attachment produces one page per vehicle type");
                }
            }
            check(pack.Cars.SelectMany(t=>t.liveries).Count(v=>v.CatalogPage)==2,"exactly two vehicle catalogue registrations using the original saved vehicle IDs");
            foreach(string group in new[]{"engine","tender"})
            foreach(string property in new[]{"_MainTex","_MetallicGlossMap","_BumpMap"})
            {
                var map=PaintFinishMaterial(pack,group,true).GetTexture(property) as Texture2D;
                check(map && map.width==BuiltInSize && map.height==BuiltInSize,"retained DVRT "+group+" "+property+" artwork at "+BuiltInSize+" without registering a duplicate vehicle");
            }
            check(pack.PaintSubstitutions.Select(s=>s.Paint).OrderBy(s=>s).SequenceEqual(new[]{"DVRT","DVRT_New","Null"}),"two livery themes plus native Null sand-can appearance");
            foreach(string group in new[]{"engine","tender","cab"})
            {
                var original=PaintFinishMaterial(pack,group,true);
                var clean=pack.PaintSubstitutions.Single(s=>s.Paint=="DVRT_New").Substitutions.Single(s=>s.Original==original);
                var dirty=pack.PaintSubstitutions.Single(s=>s.Paint=="DVRT").Substitutions.Single(s=>s.Original==original);
                check(clean.Substitute==PaintFinishMaterial(pack,group,false),"DVRT New selects clean "+group+" material");
                check(dirty.Substitute==original,"DVRT selects "+(group=="cab"?"protected cab":"dirty black "+group));
                check(clean.Substitute.name==original.name,group+" pristine and dirty materials retain their canonical lookup name");
            }
            report.Add("Checks: "+count+"; exit code: 0. Native CCL assets reloaded; in-game appearance acceptance pending.");
            File.WriteAllLines(Path.Combine(outDir,"base-livery-checks.txt"),report);Line(report.Last());
        }
        finally
        {
            if(!File.Exists(Path.Combine(outDir,"base-livery-checks.txt")))File.WriteAllLines(Path.Combine(outDir,"base-livery-checks.txt"),report);
            bundle.Unload(true);
        }
    }
    static Material PaintFinishMaterial(CustomCarPack pack,string group,bool black)
    {
        return pack.PaintSubstitutions.Single(p=>p.Paint==(black?"DVRT":"DVRT_New")).Substitutions.Single(p=>p.Original.name=="5AT_"+group+"_surface").Substitute;
    }
}
