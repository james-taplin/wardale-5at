using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using UnityEditor;
using UnityEngine;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    public static void CheckCareerNative()
    {
        string output=Environment.GetEnvironmentVariable("PROTO_CHECK_OUT");Directory.CreateDirectory(output);
        string package=Environment.GetEnvironmentVariable("PROTO_REVIEW_PACKAGE");
        string game=@"B:\SteamLibrary\steamapps\common\Derail Valley",managed=Path.Combine(game,"DerailValley_Data/Managed"),mods=Path.Combine(game,"Mods");
        var report=new StringBuilder();var objects=new List<Object>();int count=0,code=0;AssetBundle bundle=null;
        Action<bool,string> check=(ok,label)=>{count++;report.AppendLine((ok?"PASS ":"FAIL ")+label);if(!ok)throw new Exception(label);};
        ResolveEventHandler resolve=(s,e)=>{foreach(string dir in new[]{managed,Path.Combine(managed,"UnityModManager"),Path.Combine(mods,"DVCustomCarLoader"),Path.Combine(mods,"DVCustomLicences"),Path.Combine(mods,"LocoOwnership")}){string p=Path.Combine(dir,new AssemblyName(e.Name).Name+".dll");if(File.Exists(p))return Assembly.LoadFrom(p);}return null;};
        AppDomain.CurrentDomain.AssemblyResolve+=resolve;
        try
        {
            ExportCareerLicense(package);
            outDir=Path.GetDirectoryName(package);
            CheckExportedCareer(Path.Combine(package,"ccl_bundle"));
            Assembly.LoadFrom(Path.Combine(managed,"Assembly-CSharp.dll"));Assembly.LoadFrom(Path.Combine(mods,"DVCustomCarLoader/CCL.Importer.dll"));
            Assembly.LoadFrom(Path.Combine(mods,"DVCustomLicences/CL.Common.dll"));var licenses=Assembly.LoadFrom(Path.Combine(mods,"DVCustomLicences/CL.Game.dll"));
            var json=Assembly.LoadFrom(Path.Combine(managed,"Newtonsoft.Json.dll"));
            var deserialize=json.GetType("Newtonsoft.Json.JsonConvert").GetMethod("DeserializeObject",new[]{typeof(string),typeof(Type)});
            var definition=deserialize.Invoke(null,new object[]{File.ReadAllText(Path.Combine(package,"License/license.json")),T("CL.Common.CustomLicense")});
            check((string)NativeField(definition,"Identifier")==CareerLicenseId && (float)NativeField(definition,"Price")==CareerLicensePrice,"real Custom Licenses JSON parser reads the Wardale ID and 75,000 price");
            var nativeLicense=(Object)licenses.GetType("CL.Game.Extensions").GetMethod("ToGeneralV2",BF).Invoke(null,new[]{definition});objects.Add(nativeLicense);
            check((string)NativeField(nativeLicense,"id")==CareerLicenseId && (float)NativeField(nativeLicense,"price")==75000,"real Custom Licenses conversion creates the correct native general licence");
            check((float)NativeField(nativeLicense,"insuranceFeeQuotaIncrease")==0 && (float)NativeField(nativeLicense,"bonusTimeDecreasePercentage")==0,"no unrequested copay or bonus-time changes");
            check((string)NativeField(definition,"RequiredGeneralLicenseId")=="" && (string)NativeField(definition,"RequiredJobLicenseId")=="","licence has no additional unrequested prerequisites");
            bundle=AssetBundle.LoadFromFile(Path.Combine(package,"ccl_bundle"));var pack=bundle.LoadAllAssets<CCL.Types.CustomCarPack>().Single();pack.AfterImport();
            var ownership=Assembly.LoadFrom(Path.Combine(mods,"LocoOwnership/LocoOwnership.dll"));
            var unitPrice=ownership.GetType("LocoOwnership.Shared.PricesCalc").GetMethod("GetUnitCatalogPrice",BF);
            var mapper=T("CCL.Importer.Mapper").GetProperty("M").GetValue(null);var map=mapper.GetType().GetMethod("Map",new[]{typeof(object),typeof(object),typeof(Type),typeof(Type)});
            float total=0;
            foreach(var source in pack.Cars)
            {
                var variant=source.liveries.Single();variant.AfterImport();
                var native=ScriptableObject.CreateInstance(T("CCL.Importer.Types.CCL_CarVariant"));objects.Add(native);
                map.Invoke(mapper,new object[]{variant,native,variant.GetType(),native.GetType()});
                var parent=ScriptableObject.CreateInstance(T("DV.ThingTypes.TrainCarType_v2"));objects.Add(parent);SetField(parent,"id",source.id);
                // Full car-type import uses stock brake/health defaults from the
                // loaded world. Supply the exact exported price fields only.
                var damageField=parent.GetType().GetField("damage",BF);var damage=Activator.CreateInstance(damageField.FieldType);
                foreach(string field in new[]{"bodyPrice","wheelsPrice","mechanicalPowertrainPrice","electricalPowertrainPrice"})SetField(damage,field,NativeField(source.damage,field));
                damageField.SetValue(parent,damage);SetField(native,"parentType",parent);
                var go=new GameObject("Native ownership price "+source.id);go.SetActive(false);objects.Add(go);var car=go.AddComponent(T("TrainCar"));SetField(car,"carLivery",native);
                float price=(float)unitPrice.Invoke(null,new object[]{car});total+=price;
                check(price==(source.id==Loco.Id?160000:40000),source.id+" actual installed Loco Ownership unit calculation = "+price);
            }
            check(total==200000,"actual ownership unit prices total 200,000 for the complete consist");
            var loco=pack.Cars.Single(c=>c.id==Loco.Id).liveries.Single();loco.AfterImport();
            foreach(var group in loco.LocoSpawnGroups)
                check(CCL.Types.LocoSpawnGroup.TrackToSpawnerName[group.Track]==(group.Track==CCL.Types.SpawnTrack.CitySouth?"LocoSpawnerCS":"LocoSpawnerCW1"),group.Track+" resolves to the standard city locomotive spawner");
            report.AppendLine("Installed Loco Ownership 1.6.1 unit pricing executed. Maintainer's fetched 1.7.0 PricesCalc.cs independently confirms the identical four-field sum; 1.7.0 transactions were not executed. Native licence conversion tested without injecting into the running game. Full career spawning, licence purchase, complete-set transaction and booklet rendering need next-launch acceptance.");
        }
        catch(Exception e){code=1;report.AppendLine(e.ToString());}
        finally{foreach(var o in objects.AsEnumerable().Reverse())if(o)Object.DestroyImmediate(o);bundle?.Unload(true);AppDomain.CurrentDomain.AssemblyResolve-=resolve;}
        report.AppendLine("Checks: "+count+"; exit code: "+code);File.WriteAllText(Path.Combine(output,"checks.txt"),report.ToString());EditorApplication.Exit(code);
    }
}
