// The vehicle catalogue pages, their texts and icons. Safe to run again. Every number is explained in MEASUREMENTS.md.
using System;using System.IO;using System.Linq;using System.Collections.Generic;
using UnityEditor;using UnityEngine;
using CCL.Types;using CCL.Types.Catalog;using CCL.Types.Catalog.Diagram;using DVLangHelper.Data;

public static class W13Page
{
    const string Config="Assets/Wardale5AT/Content/Configuration",Pictures="Assets/Wardale5AT/Content/Textures/W13/Page/";
    static T Asset<T>(string name) where T:UnityEngine.Object{return AssetDatabase.FindAssets(name,new[]{Config}).Select(g=>AssetDatabase.LoadAssetAtPath<T>(AssetDatabase.GUIDToAssetPath(g))).Single(a=>a&&a.name==name);}
    static CatalogScore S(int v,ScoreType t=ScoreType.Score){return new CatalogScore{ScoreType=t,Value=v};}
    static CatalogScore Shared(int v){return S(Math.Abs(v),v>0?ScoreType.PositiveSharedEffect:ScoreType.NegativeSharedEffect);}
    static LoadRating Load(int t,TonnageRating r){return new LoadRating{Tonnage=t,Rating=r};}
    static TechEntry Tech(TechIcon i,string what,string kind){return new TechEntry{Icon=i,Description=what,Type=kind};}
    // The game holds these texts in every language, so they are used wherever they say what the 5AT has.
    const string Steam="vc/techtype/steam",Gear="vc/techdesc/mech_trans/s282a",GearType="vc/techtype/mech_trans",Lap="vc/techdesc/air_brake/selflap",Air="vc/techtype/air_brake",Seat="vc/techdesc/cab_open/s282a",Cab="vc/techtype/cab_closed",Power="vc/techtype/electric_power",Heat="vc/techtype/heat_management",Fuel="vc/role/fuel_supply";
    static Sprite Icon(string name)
    {
        string from=Path.Combine(Environment.GetEnvironmentVariable("W13_ICONS")??"",name+".png"),to=Pictures+name+".png";Directory.CreateDirectory(Pictures);if(File.Exists(from))File.Copy(from,to,true);AssetDatabase.ImportAsset(to);
        var i=(TextureImporter)AssetImporter.GetAtPath(to);i.textureType=TextureImporterType.Sprite;i.spriteImportMode=SpriteImportMode.Single;i.mipmapEnabled=true;i.alphaIsTransparency=true;i.textureCompression=TextureImporterCompression.Uncompressed;i.npotScale=TextureImporterNPOTScale.None;i.SaveAndReimport();return AssetDatabase.LoadAssetAtPath<Sprite>(to);
    }
    static void Body(string id)
    {
        W13Sound.Edit(id+"-diagram",r=>{foreach(var t in r.GetComponentsInChildren<TechnologyIcon>(true)){var p=(RectTransform)t.transform;if(t.Icon==TechIcon.MechanicalTransmission)p.anchoredPosition=new Vector2(0,-30);if(t.Icon==TechIcon.SpecializedEquipment)p.anchoredPosition=new Vector2(-55,-30);}});
    }
    public static void Build()
    {
        var words=Asset<ExtraTranslations>("translations");words.AfterImport();var terms=words.Terms.Where(t=>!t.Term.StartsWith("wardale5at/catalogue/")).ToList();
        string Say(string key,string english){string k="wardale5at/catalogue/"+key;terms.Add(new ExtraTranslations.TermData{Term=k,Data=TranslationData.Default(english)});return k;}

        var e=Asset<CatalogPage>("PROTO5AT-page");e.AfterImport();e.HeaderColour=new Color(.475f,.604f,.894f);e.PageName=TranslationData.Default("Wardale 5AT");e.ConsistUnits="1/2";e.HasNickname=false;e.Nickname=TranslationData.Default("Advanced Technology Class 5");e.ProductionYears="2000-2006";
        e.Type=VehicleType.Locomotive;e.Role1=VehicleRole.LightHauling;e.Role2=VehicleRole.None;e.ShowLoadRatings=true;e.LoadFlat=Load(1500,TonnageRating.Medium);e.LoadIncline=Load(400,TonnageRating.Medium);e.LoadInclineWet=Load(300,TonnageRating.Bad);
        e.TechList=new TechList{Tech1=Tech(TechIcon.SteamEngine,Say("PROTO5AT/steam","21 bar Oil Burner Superheated"),Steam),Tech2=Tech(TechIcon.MechanicalTransmission,Gear,GearType),Tech3=Tech(TechIcon.HeatManagement,Say("PROTO5AT/heat","Feedwater Heaters, Firing Fan"),Heat),Tech4=Tech(TechIcon.CompressedAirBrakeSystem,Lap,Air),
            Tech5=Tech(TechIcon.ElectricPowerSupplyAndTransmission,Say("PROTO5AT/power","Steam Dynamo, 2x Battery"),Power),Tech6=Tech(TechIcon.ClosedCab,Seat,Cab),Tech7=Tech(TechIcon.UnitEffect,"vc/techdesc/unit/primary","vc/techdesc/unit/primary_score")};
        e.EaseOfOperation=new EaseOfOperationScore{TotalScoreDisplay=TotalScoreDisplay.Average,LearningSimplicity=S(1),BrakeOperation=S(4),WarningSystems=S(4),MisuseTolerance=S(3),RemoteConnectivity=S(1),ControlsLayout=S(3),ItemStorage=S(3),ReversingComfort=S(2),LightingOperation=S(3),SoundComfort=S(2)};
        e.Maintenance=new MaintenanceScore{TotalScoreDisplay=TotalScoreDisplay.Average,EnergyEconomy=S(1),RepairEconomy=S(3),SanderAdjustability=S(5),WheelsLifetime=S(4),PowertrainLifetime=S(5),CollisionToughness=S(5)};
        e.Hauling=new HaulingScore{TotalScoreDisplay=TotalScoreDisplay.Average,LoadRating=S(3),TopSpeed=S(5),AdhesionControl=S(3),HeatManagement=S(5),Range=S(5),CruiseDrivingEase=S(4),HillclimbDrivingEase=S(2),DynamicBraking=S(2)};
        e.Shunting=new ShuntingScore{TotalScoreDisplay=TotalScoreDisplay.Average,Visibility=S(1),Responsiveness=S(3),ShuntAcceleration=S(4),AccelerationDrivingEase=S(4),SoloBraking=S(3),CompressorStrength=S(2),Compactness=S(1),OutsideAccess=S(3)};

        // No quote marks in any text: the car loader's own writer does not escape them and the page would not load.
        var t0=Asset<CatalogPage>("PROTO5AT_tender-page");t0.AfterImport();t0.HeaderColour=e.HeaderColour;t0.PageName=TranslationData.Default("Wardale 5AT Tender");t0.ConsistUnits="2/2";t0.HasNickname=false;t0.ProductionYears=e.ProductionYears;t0.Type=VehicleType.Tender;t0.Role1=VehicleRole.FuelSupply;t0.Role2=VehicleRole.None;t0.ShowLoadRatings=false;
        t0.TechList=new TechList{Tech1=Tech(TechIcon.SpecializedEquipment,Say("PROTO5AT_tender/supplies","46,000 l Water, 8,235 l Oil"),Fuel),Tech2=Tech(TechIcon.ElectricPowerSupplyAndTransmission,Say("PROTO5AT_tender/power","Battery"),Power),Tech3=Tech(TechIcon.UnitEffect,"vc/techdesc/unit/secondary","vc/techdesc/unit/secondary_score"),Tech4=new TechEntry(),Tech5=new TechEntry(),Tech6=new TechEntry(),Tech7=new TechEntry()};
        CatalogScore No()=>S(0,ScoreType.None);var none=TotalScoreDisplay.None;
        t0.EaseOfOperation=new EaseOfOperationScore{TotalScoreDisplay=none,LearningSimplicity=No(),BrakeOperation=No(),WarningSystems=No(),MisuseTolerance=No(),RemoteConnectivity=No(),ControlsLayout=No(),ItemStorage=Shared(1),ReversingComfort=Shared(-3),LightingOperation=No(),SoundComfort=No()};
        t0.Maintenance=new MaintenanceScore{TotalScoreDisplay=none,EnergyEconomy=No(),RepairEconomy=No(),SanderAdjustability=No(),WheelsLifetime=No(),PowertrainLifetime=No(),CollisionToughness=No()};
        t0.Hauling=new HaulingScore{TotalScoreDisplay=none,LoadRating=No(),TopSpeed=No(),AdhesionControl=No(),HeatManagement=No(),Range=Shared(5),CruiseDrivingEase=No(),HillclimbDrivingEase=No(),DynamicBraking=No()};
        t0.Shunting=new ShuntingScore{TotalScoreDisplay=none,Visibility=Shared(-3),Responsiveness=No(),ShuntAcceleration=No(),AccelerationDrivingEase=No(),SoloBraking=Shared(-1),CompressorStrength=No(),Compactness=Shared(-2),OutsideAccess=Shared(-2)};

        foreach(var s in terms.SelectMany(q=>q.Data.Items).Concat(e.PageName.Items).Concat(e.Nickname.Items).Concat(t0.PageName.Items))if(s.Value.Contains("\""))throw new Exception("quote mark in: "+s.Value);
        words.Terms=terms.ToArray();words.OnValidate();e.OnValidate();t0.OnValidate();Body("PROTO5AT");Body("PROTO5AT_tender");
        var engine=Asset<CustomCarVariant>("PROTO5AT_livery");engine.icon=Icon("5AT_icon_engine");var tender=Asset<CustomCarVariant>("PROTO5AT_tender_livery");tender.icon=Icon("5AT_icon_tender");
        foreach(var a in new UnityEngine.Object[]{words,e,t0,engine,tender})EditorUtility.SetDirty(a);AssetDatabase.SaveAssets();Debug.Log("W13 pages written, "+terms.Count+" texts");
    }
    public static void Run(){int code=0;try{Build();}catch(Exception x){code=1;Debug.LogException(x);}EditorApplication.Exit(code);}
}
