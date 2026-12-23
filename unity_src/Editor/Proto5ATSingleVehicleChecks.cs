using System;
using System.Collections;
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
    public static void CheckSingleVehicleEntries()
    {
        string output=Environment.GetEnvironmentVariable("PROTO_CHECK_OUT");Directory.CreateDirectory(output);
        string managed=@"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed",ccl=@"B:\SteamLibrary\steamapps\common\Derail Valley\Mods\DVCustomCarLoader";
        var report=new StringBuilder();var objects=new List<Object>();int count=0,code=0;AssetBundle bundle=null;
        Action<bool,string> check=(ok,label)=>{count++;report.AppendLine((ok?"PASS ":"FAIL ")+label);if(!ok)throw new Exception(label);};
        ResolveEventHandler resolve=(s,e)=>{foreach(string dir in new[]{managed,ccl,Path.Combine(managed,"UnityModManager")}){string p=Path.Combine(dir,new AssemblyName(e.Name).Name+".dll");if(File.Exists(p))return Assembly.LoadFrom(p);}return null;};
        AppDomain.CurrentDomain.AssemblyResolve+=resolve;
        try
        {
            bundle=AssetBundle.LoadFromFile(OutPath("build_out/release024_fire_window_fuel_cut_v3/Wardale 5AT/ccl_bundle"));
            var before=bundle.LoadAllAssets<CCL.Types.CustomCarPack>().Single();before.AfterImport();
            check(before.Cars.Sum(c=>c.liveries.Count)==4 && before.Cars.SelectMany(c=>c.liveries).Count(v=>v.CatalogPage)==4,"0.2.4 baseline reproduces four registered spawn variants and four catalogue registrations");
            bundle.Unload(true);
            bundle=AssetBundle.LoadFromFile(Environment.GetEnvironmentVariable("PROTO_REVIEW_BUNDLE"));
            var pack=bundle.LoadAllAssets<CCL.Types.CustomCarPack>().Single();pack.AfterImport();
            check(pack.Cars.Length==2 && pack.Cars.All(c=>c.liveries.Count==1),"release registers one engine variant and one tender variant");
            Assembly.LoadFrom(Path.Combine(managed,"Assembly-CSharp.dll"));Assembly.LoadFrom(Path.Combine(ccl,"CCL.Importer.dll"));
            var mapper=T("CCL.Importer.Mapper").GetProperty("M").GetValue(null);
            var map=mapper.GetType().GetMethod("Map",new[]{typeof(object),typeof(object),typeof(Type),typeof(Type)});
            var variants=new List<Object>();
            foreach(var car in new[]{Loco,Tender})
            {
                var source=pack.Cars.Single(c=>c.id==car.Id).liveries.Single();source.AfterImport();
                var native=ScriptableObject.CreateInstance(T("CCL.Importer.Types.CCL_CarVariant"));objects.Add(native);
                map.Invoke(mapper,new object[]{source,native,source.GetType(),native.GetType()});variants.Add(native);
                check((string)NativeField(native,"id")==car.Id,car.Id+" original saved vehicle ID survives actual CCL variant mapping");
                check(((IEnumerable)NativeField(NativeField(native,"NameTranslations"),"Items")).Cast<object>().Any(i=>(string)NativeField(i,"Value")==car.Name),car.Id+" native radio name is "+car.Name);
                check(!(bool)NativeField(native,"isHidden"),car.Id+" is natively visible without a menu patch");
                var page=NativeField(native,"CatalogPage") as CCL.Types.Catalog.CatalogPage;check(page!=null,car.Id+" native catalogue attachment survives mapping");page.AfterImport();
                check(page.PageName.Items.Any(i=>i.Value==car.Name),car.Id+" catalogue title is "+car.Name);
            }
            check(variants.Count==2 && variants.Count(v=>!(bool)NativeField(v,"isHidden"))==2,"native radio enumeration receives exactly two visible 5AT liveries");
            check(variants.Count(v=>NativeField(v,"CatalogPage") as Object)==2,"native CCL catalogue registration receives exactly two pages");
            check(pack.Cars.Single(c=>c.id==Loco.Id).liveries.Single().TrainsetLiveries.SequenceEqual(new[]{Loco.Id,Tender.Id}),"original engine/tender trainset IDs retained");
            report.AppendLine("Actual exported variants passed through installed CCL AutoMapper. Full parent mapping/world UI is not run; source structure matches installed G-29/Dreyfuss single-variant packs. No radio or repaint DLL is shipped. Next-game radio/catalogue/repaint acceptance pending.");
        }
        catch(Exception e){code=1;report.AppendLine(e.ToString());}
        finally{foreach(var o in objects.AsEnumerable().Reverse())if(o)Object.DestroyImmediate(o);bundle?.Unload(true);AppDomain.CurrentDomain.AssemblyResolve-=resolve;}
        report.AppendLine("Checks: "+count+"; exit code: "+code);File.WriteAllText(Path.Combine(output,"checks.txt"),report.ToString());EditorApplication.Exit(code);
    }
}
