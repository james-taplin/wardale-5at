// Authoring only: exported pages use CCL's existing native catalogue components.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using CCL.Types;
using CCL.Types.Catalog;
using CCL.Types.Catalog.Diagram;
using DVLangHelper.Data;
using UnityEditor;
using UnityEngine;

public static partial class Proto5ATBuild
{
    const string CatalogueRoot = "Assets/5AT/Catalogue";
    const string CataloguePrefix = "wardale5at/catalogue/";

    static U CatalogueAsset<U>(string path) where U : ScriptableObject
    {
        var asset = AssetDatabase.LoadAssetAtPath<U>(path);
        if (asset == null) { asset = ScriptableObject.CreateInstance<U>(); AssetDatabase.CreateAsset(asset, path); }
        return asset;
    }

    static void CatalogueRequire(bool ok, string message)
    {
        if (!ok) throw new InvalidOperationException("Catalogue: " + message);
    }

    static string CatalogueNumber(float value, string format = "N0")
    {
        return value.ToString(format, CultureInfo.GetCultureInfo("en-GB"));
    }

    static GameObject CatalogueDiagram(CarDef car)
    {
        var root = new GameObject(car.Id + " catalogue diagram", typeof(RectTransform));
        root.GetComponent<RectTransform>().sizeDelta = new Vector2(350, 150);
        try
        {
            for (int i = 0; i < car.Bogies.Length; i++)
            {
                var go = new GameObject(i == 0 ? "Leading bogie" : "Rear axle group", typeof(RectTransform));
                go.transform.SetParent(root.transform, false);
                var layout = go.AddComponent<BogieLayout>();
                layout.AutoAlign = false; layout.Pivots = car.Tender || i == 0;
                layout.Wheels = Enumerable.Repeat(!car.Tender && i == 1, car.Bogies[i].axles.Length).ToArray();
                go.transform.localPosition = new Vector3(i == 0 ? -105 : (car.Tender ? 105 : 55), -75, 0);
                layout.OnValidate();
            }
            Action<TechIcon,float,float,bool> add = (kind,x,y,flip) => {
                var go = new GameObject(kind.ToString(), typeof(RectTransform)); go.transform.SetParent(root.transform, false);
                var icon = go.AddComponent<TechnologyIcon>(); icon.AutoAlign = false; icon.Icon = kind; icon.Flip = flip;
                go.transform.localPosition = new Vector3(x,y,0);
            };
            add(TechIcon.CompressedAirBrakeSystem, -137.5f,25,false);
            if (car.Tender)
            {
                add(TechIcon.UnitEffect,0,25,false);
                add(TechIcon.SpecializedEquipment,-55,-30,false);
                add(TechIcon.ElectricPowerSupplyAndTransmission,82.5f,-30,false);
            }
            else
            {
                add(TechIcon.SteamEngine,-27.5f,25,false);
                add(TechIcon.MechanicalTransmission,-82.5f,-30,false);
                add(TechIcon.ClosedCab,137.5f,25,true);
            }
            return PrefabUtility.SaveAsPrefabAsset(root, CatalogueRoot + "/" + car.Id + "-diagram.prefab");
        }
        finally { UnityEngine.Object.DestroyImmediate(root); }
    }

    static VehicleDiagramExtras CatalogueDimensions(CarDef car, CustomCarVariant variant)
    {
        // Operational length comes from coupling planes. Width/height come from
        // the authored model meshes, excluding light cones and particle bounds.
        var model = variant.prefab.transform.Find("Model");
        CatalogueRequire(model != null, "missing model for " + car.Id);
        bool first = true; Bounds bounds = default(Bounds);
        foreach (var renderer in model.GetComponentsInChildren<MeshRenderer>(true))
        {
            if (first) { bounds = renderer.bounds; first = false; } else bounds.Encapsulate(renderer.bounds);
        }
        CatalogueRequire(!first, "missing model bounds for " + car.Id);
        return new VehicleDiagramExtras {
            Length = Mathf.RoundToInt((car.FrontFace - car.RearFace) * 1000),
            Width = Mathf.RoundToInt(bounds.size.x * 1000),
            Height = Mathf.RoundToInt((bounds.max.y - variant.prefab.transform.position.y) * 1000),
            HasFrontBumper = !car.DrawbarFront, HasRearBumper = !car.DrawbarRear
        };
    }

    static void ConfigureCatalogue()
    {
        Section("Wardale 5AT native catalogue"); Folder(CatalogueRoot);
        carFolder = Loco.Folder;
        var pack = (CustomCarPack)FindAsset("CustomCarPack");
        var terms = new List<ExtraTranslations.TermData>();
        foreach (var car in new[] { Loco, Tender })
        {
            carFolder = car.Folder;
            var type = (CustomCarType)FindAsset("CustomCarType");
            var variant = (CustomCarVariant)FindAsset("CustomCarVariant");
            type.NameTranslations = TranslationData.Default(car.Name); type.ForceValidation();
            variant.NameTranslations = TranslationData.Default(car.Name); variant.ForceValidation();
            var page = CatalogueAsset<CatalogPage>(CatalogueRoot + "/" + car.Id + "-page.asset");
            page.HeaderColour = new Color32(155,169,173,255);
            page.PageName = TranslationData.Default(car.Name);
            page.ConsistUnits = car.Tender ? "2/2" : "1/2";
            page.HasNickname = true; page.Nickname = TranslationData.Default("Proposed design / game adaptation");
            page.ProductionYears = ""; // The real 5AT was not built.
            page.Type = car.Tender ? VehicleType.Tender : VehicleType.Locomotive;
            page.Role1 = car.Tender ? VehicleRole.FuelSupply : VehicleRole.HeavyHauling;
            page.Role2 = VehicleRole.None;
            // No DV hauling trial or score calibration has yet established these.
            page.ShowLoadRatings = false; page.HidePrice = false;
            page.DiagramLayout = CatalogueDiagram(car); page.DiagramExtras = CatalogueDimensions(car, variant);
            var techs = car.Tender ? new[] {
                (TechIcon.UnitEffect, "Secondary unit", "Water and oil supply to Wardale 5AT"),
                (TechIcon.CompressedAirBrakeSystem, "Air brakes", "Train brake; no independent traction"),
                (TechIcon.SpecializedEquipment, "46,000 L water", "Tender tank capacity"),
                (TechIcon.SpecializedEquipment, CatalogueNumber(FuelLitres) + " L diesel oil", "7,000 kg at 0.85 kg/L"),
                (TechIcon.ElectricPowerSupplyAndTransmission, CatalogueNumber(TenderBatteryMJ,"0") + " MJ battery", "Auxiliary electrical supply; no traction motor"),
                (TechIcon.Generic, CatalogueNumber(car.Mass / 1000,"0.000") + " t base mass", "80.000 t with full water and oil"),
                (TechIcon.Generic, "Master oil shutoff / 40,000 tender", "200,000 engine + tender; 75,000 operating licence")
            } : new[] {
                (TechIcon.SteamEngine, "Oil-fired superheated steam", "21 bar gauge / 450 C steam design point"),
                (TechIcon.MechanicalTransmission, "2 cylinders / Walschaerts gear", "4-6-0; three coupled driving axles"),
                (TechIcon.CompressedAirBrakeSystem, "Self-lapping train air brake", "Separate independent locomotive brake"),
                (TechIcon.ClosedCab, "Enclosed cab", "Doors, sliding windows and roof hatch"),
                (TechIcon.Generic, CatalogueNumber(LocoBatteryMJ,"0") + " MJ battery / steam generator", "Auxiliary electrical supply; no traction motor"),
                (TechIcon.Generic, CatalogueNumber(car.Mass / 1000,"0.000") + " t base mass", "About 80.3 t with working boiler, sand and oil"),
                (TechIcon.UnitEffect, "200,000 complete engine + tender", "160,000 engine + 40,000 tender; 75,000 operating licence")
            };
            page.TechList = new TechList(); var entries = page.TechList.AllTechs.ToArray();
            for (int i=0;i<techs.Length;i++)
            {
                var entry = entries[i]; entry.Icon = techs[i].Item1;
                entry.Description = CataloguePrefix + car.Id + "/tech" + i + "/description";
                entry.Type = CataloguePrefix + car.Id + "/tech" + i + "/type";
                terms.Add(new ExtraTranslations.TermData { Term=entry.Description,Data=TranslationData.Default(techs[i].Item2) });
                terms.Add(new ExtraTranslations.TermData { Term=entry.Type,Data=TranslationData.Default(techs[i].Item3) });
            }
            foreach (var list in page.AllScoreLists)
            {
                list.TotalScoreDisplay = TotalScoreDisplay.None;
                foreach (var score in list.AllScores) { score.ScoreType = ScoreType.NotApplicable; score.Value = 0; }
            }
            page.OnValidate(); variant.CatalogPage = page;
            foreach (var asset in new UnityEngine.Object[] { type, variant, page }) EditorUtility.SetDirty(asset);
            Line(car.Name + ": " + page.ConsistUnits + "; dimensions mm " + page.DiagramExtras.Length + "/" + page.DiagramExtras.Width + "/" + page.DiagramExtras.Height);
        }
        if (pack.ExtraTranslations == null) pack.ExtraTranslations = CatalogueAsset<ExtraTranslations>(CatalogueRoot + "/translations.asset");
        var retained = (pack.ExtraTranslations.Terms ?? new ExtraTranslations.TermData[0]).Where(t => !t.Term.StartsWith(CataloguePrefix));
        pack.ExtraTranslations.Terms = retained.Concat(terms).ToArray(); pack.OnValidate();
        EditorUtility.SetDirty(pack.ExtraTranslations); EditorUtility.SetDirty(pack);
        AssetDatabase.SaveAssets(); carFolder = Loco.Folder;
    }

    static void CheckExportedCatalogue(string path)
    {
        var bundle = AssetBundle.LoadFromFile(path);
        CatalogueRequire(bundle != null, "could not reopen exported bundle");
        var evidence = new List<string>(); int count = 0;
        Action<bool,string> check = (ok,message) => { CatalogueRequire(ok,message); evidence.Add("PASS " + message); count++; };
        try
        {
            var packs = bundle.LoadAllAssets<CustomCarPack>(); check(packs.Length == 1,"exactly one exported CCL pack");
            var pack = packs[0]; pack.AfterImport();
            check(pack.PackId == "PROTO5AT" && pack.Version == Version && pack.PackName == Loco.Name,"stable pack ID; Wardale name; " + Version);
            check(pack.Cars.Length == 2,"engine and separate tender present");
            var keys = new HashSet<string>(pack.ExtraTranslations.Terms.Select(t => t.Term));
            foreach (var car in new[] { Loco,Tender })
            {
                var type = pack.Cars.Single(t => t.id == car.Id);
                check(type.NameTranslations.Items.Any(i=>i.Value==car.Name),car.Id + " translated in-game type name");
                check(Mathf.Abs(type.mass-car.Mass)<.1f,car.Id + " base mass preserved");
                var variant = type.liveries.Single(v=>v.id==car.Id);
                check(variant.NameTranslations.Items.Any(i=>i.Value==car.Name),car.Id + " translated in-game vehicle name");
                var page = variant.CatalogPage; check(page!=null,car.Id + " catalogue page attached to variant"); page.AfterImport();
                check(page.PageName.Items.Any(i=>i.Value==car.Name) && page.ConsistUnits==(car.Tender?"2/2":"1/2"),car.Id + " page identity survives serialization");
                check(page.Type==(car.Tender?VehicleType.Tender:VehicleType.Locomotive),car.Id + " vehicle kind");
                var groups = page.DiagramLayout.GetComponentsInChildren<BogieLayout>();
                check(groups.Sum(g=>g.Wheels.Length)==(car.Tender?4:5),car.Id + " correct abstracted axle count");
                check(groups.Sum(g=>g.Wheels.Count(w=>w))==(car.Tender?0:3),car.Id + " correct powered axle count");
                check(groups.Count(g=>g.Pivots)==(car.Tender?2:1),car.Id + " correct pivoting bogies");
                check(page.DiagramLayout.GetComponentsInChildren<TechnologyIcon>().Any(t=>t.Icon==(car.Tender?TechIcon.UnitEffect:TechIcon.SteamEngine)),car.Id + " power/supply diagram present");
                check(page.TechList.AllTechs.Count(t=>t.Icon!=TechIcon.None)==7,car.Id + " seven technology entries");
                check(page.TechList.AllTechs.All(t=>keys.Contains(t.Description)&&keys.Contains(t.Type)),car.Id + " all technology strings registered");
                check(page.DiagramExtras.Width>2000 && page.DiagramExtras.Width<4000 && page.DiagramExtras.Height>3000 && page.DiagramExtras.Height<5000,car.Id + " plausible model-derived dimensions");
                check(page.DiagramExtras.HasFrontBumper==!car.DrawbarFront && page.DiagramExtras.HasRearBumper==!car.DrawbarRear,car.Id + " drawbar and buffer ends correct");
                if (!car.Tender) check(variant.TrainsetLiveries.SequenceEqual(new[]{Loco.Id,Tender.Id}),"saved trainset and skin lookup IDs preserved");
            }
            evidence.Add("Checks: " + count + "; exit code: 0. Exported native assets reloaded; not an in-game page render.");
            File.WriteAllLines(Path.Combine(outDir,"catalogue-checks.txt"),evidence);
            Line(evidence.Last());
        }
        finally { bundle.Unload(true); }
    }
}
