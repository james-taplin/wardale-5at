using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using CCL.Types;
using UnityEditor;
using UnityEngine;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    const string CareerLicenseId="WARDALE5AT";
    const float CareerLicensePrice=75000;
    const float CareerEnginePrice=160000;
    const float CareerTenderPrice=40000;
    [Serializable] class CareerLicenseFile { public string Identifier;public float Price;public int LicenseType; }
    static float CareerVehiclePrice(CustomCarType car)=>car.damage.bodyPrice+car.damage.wheelsPrice+car.damage.mechanicalPowertrainPrice+car.damage.electricalPowertrainPrice;

    static void ConfigureCareerIntegration()
    {
        Section("Standard CCL career spawning, licence and ownership prices");
        foreach(var car in new[]{Loco,Tender})
        {
            carFolder=car.Folder;
            var type=(CustomCarType)FindAsset("CustomCarType");
            var variant=(CustomCarVariant)FindAsset("CustomCarVariant");
            type.GeneralLicense=car.Tender?"":CareerLicenseId;
            // Native catalogue and Loco Ownership both sum these repair values.
            // Change prices only, preserving every damage/health/physics parameter.
            type.damage.bodyPrice=car.Tender?35000:120000;
            type.damage.wheelsPrice=car.Tender?5000:20000;
            type.damage.mechanicalPowertrainPrice=car.Tender?0:20000;
            type.damage.electricalPowertrainPrice=0;
            variant.LocoSpawnGroups=car.Tender?new LocoSpawnGroup[0]:new[]{
                new LocoSpawnGroup(SpawnTrack.CitySouth,new[]{Tender.Id}),
                new LocoSpawnGroup(SpawnTrack.CityWest,new[]{Tender.Id})};
            type.ForceValidation();variant.ForceValidation();EditorUtility.SetDirty(type);EditorUtility.SetDirty(variant);
            Line(car.Name+": catalogue/ownership price "+CareerVehiclePrice(type)+"; licence "+type.GeneralLicense);
        }
        carFolder=Loco.Folder;
        var pack=(CustomCarPack)FindAsset("CustomCarPack");
        pack.AdditionalDependencies=pack.AdditionalDependencies.Concat(new[]{"DVCustomLicenses"}).Distinct().ToList();
        pack.OnValidate();EditorUtility.SetDirty(pack);AssetDatabase.SaveAssets();
        Line("City South/West: normal locomotive spawners only, complete engine+tender group. Passenger platforms/storage untouched.");
    }

    static void ExportCareerLicense(string package)
    {
        string dir=Path.Combine(package,"License");Directory.CreateDirectory(dir);
        File.Copy(OutPath("career/License/license.json"),Path.Combine(dir,"license.json"),true);
        // User rejected the preview artwork. Custom Licenses accepts a missing
        // optional icon, so ship the licence definition without artwork.
    }

    static void CheckExportedCareer(string path)
    {
        var report=new List<string>();int count=0;var bundle=AssetBundle.LoadFromFile(path);
        Action<bool,string> check=(ok,label)=>{count++;report.Add((ok?"PASS ":"FAIL ")+label);if(!ok)throw new Exception(label);};
        try
        {
            var pack=bundle.LoadAllAssets<CustomCarPack>().Single();pack.AfterImport();
            check(pack.Cars.Length==2 && pack.Cars.All(c=>c.liveries.Count==1),"only two canonical vehicle entries remain");
            check(pack.AdditionalDependencies.Contains("DVCustomLicenses"),"standard custom licence dependency exported");
            foreach(var car in new[]{Loco,Tender})
            {
                var type=pack.Cars.Single(c=>c.id==car.Id);var variant=type.liveries.Single();variant.AfterImport();
                check(CareerVehiclePrice(type)==(car.Tender?CareerTenderPrice:CareerEnginePrice),car.Id+" native catalogue/ownership component total");
                check(type.GeneralLicense==(car.Tender?"":CareerLicenseId),car.Id+" appropriate licence requirement");
                check(!variant.CatalogPage.HidePrice,car.Id+" catalogue price visible");
                if(car.Tender)check(variant.LocoSpawnGroups.Length==0,"no independently spawned orphan tender");
                else
                {
                    check(variant.TrainsetLiveries.SequenceEqual(new[]{Loco.Id,Tender.Id}),"ownership trainset uses retained engine/tender IDs");
                    check(variant.LocoSpawnGroups.Select(g=>g.Track).SequenceEqual(new[]{SpawnTrack.CitySouth,SpawnTrack.CityWest}),"only supported City South/West locomotive spawn tracks");
                    check(variant.LocoSpawnGroups.All(g=>g.AdditionalLiveries.SequenceEqual(new[]{Tender.Id})),"both city spawns include the matching tender");
                    check(variant.LocoSpawnGroups.All(g=>!g.IsDisallowedSpawn() && !g.IsDE2ExclusiveSpawn()),"neither city group occupies a disallowed or DE2-exclusive spawn");
                }
            }
            check(pack.Cars.Sum(CareerVehiclePrice)==200000,"complete engine/tender catalogue price is 200,000");
            var json=JsonUtility.FromJson<CareerLicenseFile>(File.ReadAllText(Path.Combine(Path.GetDirectoryName(path),"License/license.json")));
            check(json.Identifier==CareerLicenseId && json.Price==CareerLicensePrice && json.LicenseType==0,"shipped general licence ID/75,000 price/type");
            check(!File.Exists(Path.Combine(Path.GetDirectoryName(path),"License/icon.png")),"no rejected licence icon artwork shipped");
            report.Add("Checks: "+count+"; exit code: 0. Exported data checked; actual career spawns, licence purchase and ownership transaction require a fresh game launch.");
            File.WriteAllLines(Path.Combine(outDir,"career-checks.txt"),report);
        }
        finally{bundle.Unload(true);if(!File.Exists(Path.Combine(outDir,"career-checks.txt")))File.WriteAllLines(Path.Combine(outDir,"career-checks.txt"),report);}
    }
}
