// Editor-only 0.9.8 burner integration checks. Never included in the player pack.
using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using UnityEditor;
using UnityEngine;

public static partial class Proto5ATBuild
{
    static readonly string[] Burner098Nodes = {
        "oilValve", "atomizerValve", "atomizer", "fiveATAtomisingPressure", "fiveATGatedOilFeed", "fiveATProvedMainFeed", "fiveATMainFuelAvailable", "oilBurner",
        "fiveATStarterConstants", "fiveATStarterFuelAvailable", "fiveATStartingBurner", "fiveATFanSpeed", "fiveATStarterSound", "fiveATPhysics", "fiveATBurnerAir",
        "fiveATBurnerDamper", "fiveATDampedBurnerAir", "fiveATCombustionAir", "fiveATDamperRatio", "fiveATActualCombustionAir", "firebox", "boiler", "exhaust", "steamConsumptionCalculator",
        "fiveATAtomiserPressureRatio", "fiveATAtomiserPositivePressure", "fiveATAtomiserLimitedPressure", "fiveATAtomiserSteamCapacity", "fiveATAtomiserSteamFlow",
        "fiveATSteamTotal", "fiveATBoilerHeat", "fiveATStartupBoilerHeat", "fiveATFuse", "fiveATAux", "fiveATCharge", "fiveATBattery",
        "fiveATPowerSum", "fiveATPower", "fiveATBus", "dynamo", "fiveATDynamoCharger"
    };

    static Dictionary<string, float> Burner098Supplies(GameObject prefab)
    {
        // Omitted systems are explicit zero-valued boundary conditions. Sources owned by
        // selected components retain their actual constructor/default values and events.
        var selected = new HashSet<string>(Burner098Nodes);
        var values = new Dictionary<string, float>();
        var conn = prefab.transform.Find("[sim]").GetComponent(T(SimPrefix + "SimConnectionsDefinitionProxy"));
        foreach (var row in (IEnumerable)NativeField(conn, "portReferenceConnections")) {
            string source = (string)NativeField(row, "portId");
            if (!selected.Contains(source.Split('.')[0])) values[source] = 0;
        }
        foreach (var pair in (IEnumerable)T("Wardale5AT.Burner").GetProperty("ReferenceConnections").GetValue(null, null)) {
            string source = (string)pair.GetType().GetProperty("Value").GetValue(pair, null);
            if (!selected.Contains(source.Split('.')[0])) values[source] = 0;
        }
        values["fiveATOilSupply.MASTER"] = 1;
        values["tenderCoal.AMOUNT"] = FuelLitres;
        values["tenderCoal.CONSUME_EXT_IN"] = 0;
        values["blower.EXT_IN"] = .3f;
        values["oilValve.EXT_IN"] = 0;
        values["atomizerValve.EXT_IN"] = 0;
        values["coalDumpControl.EXT_IN"] = .5f;
        values["steamEngine.MAX_FLOW"] = 12;
        values["waterDetector.STATE_EXT_IN"] = 0;
        values["injector.EXT_IN"] = 0;
        values["blowdown.EXT_IN"] = 0;
        values["traction.FORWARD_SPEED_EXT_IN"] = 0;
        values["fiveATCylinderSteamMass.OUT"] = 0;
        values["compressor.STEAM_CONSUMPTION"] = 0;
        values["whistle.EXT_IN"] = 0;
        values["damper.EXT_IN"] = 1;
        values["tenderWater.AMOUNT"] = 46000;
        values["tenderWater.CONSUME_EXT_IN"] = 0;
        values["dynamoControl.EXT_IN"] = 0;
        values["fiveATPoweredAuxLoad.OUTPUT"] = 15;
        return values;
    }

    static PhysicsGraph Burner098Graph(GameObject prefab, float startupSetting = 1, float pressure = 1)
    {
        var boiler = Named(prefab.transform.Find("[sim]"), "boiler", "CCL.Types.Proxies.Simulation.Steam.BoilerDefinitionProxy");
        float crown = Get<float>(boiler, "crownSheetNormalizedWaterLevel");
        var g = new PhysicsGraph(prefab, Burner098Nodes, Burner098Supplies(prefab), (id, def) => {
            if (id == "oilValve") SetField(def, "MinimumWaterLevel", crown);
            if (id == "boiler") {
                SetField(def, "spawnPressure", pressure);
                SetField(def, "spawnWaterLevel", 5000f * (1.04f + pressure * (.00943f - pressure * .000129f)));
            }
        }, false, true, startupSetting);
        g.Fuse("fiveATFuse.MAIN", true);
        g.Fuse("fiveATFuse.AUX", true);
        return g;
    }

    sealed class Burner098Ledger : IDisposable
    {
        readonly PhysicsGraph graph;
        readonly object fuelPort;
        readonly Action<float> fuelEvent;
        public double FuelLitresUsed { get; private set; }
        public double SteamKg { get; private set; }
        public double PowerJoules { get; private set; }
        public Burner098Ledger(PhysicsGraph graph)
        {
            this.graph = graph; fuelPort = graph.ports["tenderCoal.CONSUME_EXT_IN"];
            // Both actual CCL stokers write the shared consume port. Reading only its
            // final value would omit the earlier writer during burner overlap.
            fuelEvent = value => { if (value > 0) FuelLitresUsed += value; };
            fuelPort.GetType().GetEvent("ValueUpdatedInternally").AddEventHandler(fuelPort, fuelEvent);
        }
        public void Tick(float dt, NativeSharingBench sharing = null)
        {
            graph.Tick(dt);
            if (sharing != null) sharing.Tick(dt);
            SteamKg += graph.Read("fiveATSteamTotal.OUT") * dt;
            PowerJoules += graph.Read("fiveATPower.OUTPUT") * dt;
            NativeSet(fuelPort, 0);
            NativeSet(graph.ports["tenderWater.CONSUME_EXT_IN"], 0);
            NativeSet(graph.ports["tenderCoal.AMOUNT"], Mathf.Max(0, FuelLitres - (float)FuelLitresUsed));
        }
        public void Run(float seconds, float dt = .05f, NativeSharingBench sharing = null)
        { for (int i = 0; i < Mathf.RoundToInt(seconds / dt); i++) Tick(dt, sharing); }
        public void Dispose() { fuelPort.GetType().GetEvent("ValueUpdatedInternally").RemoveEventHandler(fuelPort, fuelEvent); }
    }

    static object Burner098Json(object sim, string json)
    {
        Type type = sim.GetType().GetMethod("SetSaveStateData").GetParameters()[0].ParameterType;
        return type.GetMethod("Parse", new[] { typeof(string) }).Invoke(null, new object[] { json });
    }

    static void Burner098Integration(GameObject prefab, Action<bool, string> check)
    {
        using (var g = Burner098Graph(prefab))
        using (var meter = new Burner098Ledger(g)) {
            meter.Run(1);
            check(Math.Abs(g.Read("boiler.PRESSURE") - 1) < .01f && g.Read("boiler.TEMPERATURE") > 95,
                "native fresh boiler is saturated atmospheric water, not a fabricated 20 C state");
            check(g.Read("oilValve.FAN_SPEED") > .25f && g.Read("oilValve.FAN_WATTS") > 40,
                "battery-powered fan spins and draws power at atmospheric boiler pressure");
            check(g.Read("exhaust.STEAM_CONSUMPTION") == 0,
                "electric fan does not consume steam through the retired steam-blower contribution");
            float chargeBefore = g.Read("fiveATCharge.AMOUNT"); double startFuel = meter.FuelLitresUsed;
            NativeSet(g.ports["firebox.IGNITION_EXT_IN"], 1); meter.Run(1);
            check(g.Read("oilValve.STATE") == 1 && meter.FuelLitresUsed == startFuel,
                "START request enters airflow purge with zero fuel admission");
            meter.Run(8);
            check(g.Read("oilValve.STATE") == 3 && g.Read("firebox.FIRE_ON") == 1,
                "actual CCL metered starter ignites and reaches proved Running state");
            check(meter.FuelLitresUsed > 0 && meter.FuelLitresUsed < StartingFuelLitresPerSecond * 9.1f,
                "starting fuel is continuously metered at no more than the 1 MW rate, without a full-buffer dump");
            check(g.Read("fiveATStartingBurner.STOKING_NORMALIZED") > .99f && g.Read("oilBurner.STOKING_NORMALIZED") == 0,
                "cold start runs only the pressure-atomising starter; unready main burner remains isolated");
            check(g.Read("fiveATCharge.AMOUNT") < chargeBefore && g.Read("oilValve.PUMP_WATTS") >= 250,
                "running starter and fan consume actual finite battery charge");
            double beforeCut = meter.FuelLitresUsed;
            NativeSet(g.ports["fiveATOilSupply.MASTER"], 0); meter.Run(.2f);
            check(meter.FuelLitresUsed == beforeCut && g.Read("firebox.FIRE_ON") == 0 && g.Read("firebox.COAL_LEVEL") == 0,
                "closing tender master immediately isolates both fuel paths and extinguishes the virtual buffer");
            check(g.Read("oilValve.STATE") == 4, "fuel loss produces a latched lockout");
            var sim = g.sims["oilValve"];
            object lockout = sim.GetType().GetMethod("GetSaveStateData").Invoke(sim, null);
            check((bool)sim.GetType().GetProperty("HasSaveData").GetValue(sim, null), "burner native SimComponent declares save data");
            sim.GetType().GetMethod("SetSaveStateData").Invoke(sim, new[] { lockout });
            NativeSet(g.ports["fiveATOilSupply.MASTER"], 1); meter.Run(.3f);
            check(g.Read("oilValve.STATE") == 4 && meter.FuelLitresUsed == beforeCut,
                "saved lockout survives restore and reopening the tender supply does not restart firing");
            sim.GetType().GetMethod("SetSaveStateData").Invoke(sim, new[] { Burner098Json(sim, "{\"val\":0.37}") });
            check(Math.Abs(g.Read("oilValve.EXT_IN") - .37f) < .00001f,
                "legacy oilValve/val save restores the cab fuel-wheel position");
            meter.Run(.3f);
            check(g.Read("oilValve.STATE") == 0 && meter.FuelLitresUsed == beforeCut,
                "legacy restore never resumes an unproved electric starting sequence");
        }

        using (var g = Burner098Graph(prefab))
        using (var meter = new Burner098Ledger(g)) {
            meter.Run(1); NativeSet(g.ports["firebox.IGNITION_EXT_IN"], 1); meter.Run(10);
            double fuel = meter.FuelLitresUsed; g.Fuse("fiveATFuse.MAIN", false); meter.Run(.2f);
            check(meter.FuelLitresUsed == fuel && g.Read("firebox.FIRE_ON") == 0 && g.Read("oilValve.PUMP_WATTS") == 0,
                "MAIN off stops pump, isolates fuel and extinguishes firing");
            meter.Run(3);
            check(g.Read("oilValve.FAN_SPEED") < .001f && g.Read("oilValve.FAN_WATTS") == 0,
                "unpowered fan winds down without powered airflow or electrical load");
        }

        using (var g = Burner098Graph(prefab))
        using (var meter = new Burner098Ledger(g)) {
            NativeSet(g.ports["fiveATOilSupply.MASTER"], 0); meter.Run(1);
            float charge = g.Read("fiveATCharge.AMOUNT"); NativeSet(g.ports["firebox.IGNITION_EXT_IN"], 1); meter.Tick(.1f);
            check(meter.FuelLitresUsed == 0 && g.Read("firebox.FIRE_ON") == 0 && g.Read("oilValve.PUMP_WATTS") >= 350,
                "denied start with tender master shut draws attempt power but admits no fuel");
            check(g.Read("fiveATCharge.AMOUNT") < charge, "denied ignition attempt debits the native electrical ledger");
        }

        using (var g = Burner098Graph(prefab, 1, 4.2f))
        using (var meter = new Burner098Ledger(g)) {
            meter.Run(1); NativeSet(g.ports["atomizerValve.EXT_IN"], 1); meter.Run(.5f);
            check(g.Read("fiveATAtomiserSteamFlow.MUL_OUT") > .02f && g.Read("oilBurner.STOKING_NORMALIZED") == 0,
                "opening atomising-steam valve consumes real steam with main fuel shut, allowing branch warming/purging");
            check(g.Read("fiveATSteamTotal.OUT") >= g.Read("fiveATAtomiserSteamFlow.MUL_OUT"),
                "atomiser steam is present in the single native boiler-consumption total");
            NativeSet(g.ports["atomizerValve.EXT_IN"], 0); meter.Run(.3f);
            check(g.Read("fiveATAtomiserSteamFlow.MUL_OUT") == 0, "closing steam valve stops atomising-steam demand");
        }
        using (var g = Burner098Graph(prefab))
        using (var meter = new Burner098Ledger(g)) {
            NativeSet(g.ports["atomizerValve.EXT_IN"], 1); meter.Run(1);
            check(g.Read("fiveATAtomiserSteamFlow.MUL_OUT") == 0 && g.Read("oilValve.MAIN_ENABLE") == 0,
                "atmospheric boiler supplies neither useful atomising steam nor main-burner permit");
        }
        using (var g = Burner098Graph(prefab, 1, 22))
        using (var meter = new Burner098Ledger(g)) {
            NativeSet(g.ports["firebox.COAL_CONTROL_EXT_IN"], BurnerBufferKg);
            NativeSet(g.ports["firebox.FIRE_ON"], 1);
            g.Fuse("fiveATFuse.MAIN", false);
            meter.Tick(.1f);
            check(g.Read("firebox.FIRE_ON") == 0 && g.Read("firebox.COAL_LEVEL") == 0 && meter.FuelLitresUsed == 0,
                "initial readout recovery cannot defer an explicit MAIN-off fuel isolation");
        }
    }

    static void Burner098Startup(GameObject prefab, float setting, Action<bool, string> check, StringBuilder report, StringBuilder csv)
    {
        const float dt = .1f, limit = 3600;
        using (var g = Burner098Graph(prefab, setting))
        using (var sharing = new NativeSharingBench(g, TenderBatteryMJ))
        using (var meter = new Burner098Ledger(g)) {
            meter.Run(1, dt, sharing);
            NativeSet(g.ports["firebox.IGNITION_EXT_IN"], 1);
            float handover = -1, starterStopped = -1, working = -1, mainProof = 0;
            bool mainHeld = true, finite = true; float peakMainSteam = 0;
            for (int i = 0; i < Mathf.RoundToInt(limit / dt); i++) {
                float time = i * dt, pressure = g.Read("boiler.PRESSURE");
                if (handover < 0 && pressure >= 4.2f) {
                    handover = time; NativeSet(g.ports["oilValve.EXT_IN"], .08f); NativeSet(g.ports["atomizerValve.EXT_IN"], 1);
                }
                if (handover >= 0 && starterStopped < 0) {
                    mainProof = g.Read("oilValve.MAIN_ENABLE") > 0 && g.Read("oilBurner.STOKING_NORMALIZED") > 0 ? mainProof + dt : 0;
                    if (mainProof >= 10) { NativeSet(g.ports["firebox.IGNITION_EXT_IN"], 1); starterStopped = time; }
                }
                meter.Tick(dt, sharing);
                pressure = g.Read("boiler.PRESSURE");
                finite &= !float.IsNaN(pressure) && !float.IsInfinity(pressure) && !float.IsNaN(g.Read("fiveATCharge.AMOUNT"));
                if (starterStopped >= 0 && time > starterStopped + 1 && time < starterStopped + 30)
                    mainHeld &= g.Read("oilValve.MAIN_ENABLE") > 0 && g.Read("firebox.FIRE_ON") == 1 && g.Read("oilValve.STARTER_RUN") == 0;
                peakMainSteam = Mathf.Max(peakMainSteam, g.Read("fiveATAtomiserSteamFlow.MUL_OUT"));
                if (i % 10 == 0) {
                    float[] row = { setting, time, pressure, g.Read("boiler.TEMPERATURE"), g.Read("oilValve.STATE"), g.Read("oilValve.STARTER_RUN"),
                        g.Read("oilValve.MAIN_ENABLE"), g.Read("oilValve.STARTUP_GAIN"), g.Read("firebox.HEAT"), g.Read("fiveATStartupBoilerHeat.MUL_OUT"),
                        (float)meter.FuelLitresUsed, g.Read("fiveATCharge.AMOUNT") + sharing.Amount, g.Read("fiveATPower.OUTPUT"),
                        g.Read("fiveATAtomiserSteamFlow.MUL_OUT"), g.Read("boiler.WATER_MASS") };
                    csv.AppendLine(string.Join(",", row.Select(v => v.ToString("G9", CultureInfo.InvariantCulture))));
                }
                if (pressure >= 21.8f) { working = time; break; }
                if (!g.FuseState("fiveATFuse.MAIN")) break;
            }
            string label = "startup setting " + setting.ToString(CultureInfo.InvariantCulture);
            report.AppendLine("PROFILE " + label + ": handover=" + handover + " s; starter off=" + starterStopped + " s; 21.8 bar abs=" + working +
                " s; final=" + g.Read("boiler.PRESSURE") + " bar abs; fuel=" + meter.FuelLitresUsed + " L; combined charge=" +
                (g.Read("fiveATCharge.AMOUNT") + sharing.Amount) + " MJ; atomising steam peak=" + peakMainSteam + " kg/s.");
            check(finite, label + " remains finite through the native startup profile");
            if (setting == 1) {
                check(handover > 0 && starterStopped > handover, label + " reaches steam handover and proves main flame before starter stop");
                check(starterStopped > 0 && mainHeld, label + " main flame continues after manual starter shutdown");
                check(working > 0, label + " reaches 21.8 bar absolute working-pressure threshold");
                check(working >= 240 && working <= 360, label + " reaches working pressure in approximately five minutes (four-to-six-minute acceptance band)");
                check(peakMainSteam > .02f, label + " consumes atomising steam during handover and main running");
            }
        }
    }

    static void Burner098StepChecks(GameObject prefab, Action<bool,string> check)
    {
        foreach (float dt in new[] { .005f, .02f, .1f })
        using (var g = Burner098Graph(prefab))
        using (var meter = new Burner098Ledger(g)) {
            meter.Run(1,dt);
            NativeSet(g.ports["firebox.IGNITION_EXT_IN"],1);
            meter.Run(10,dt);
            string label="native timestep "+dt+" s";
            check(g.Read("oilValve.STATE")==3 && g.Read("firebox.FIRE_ON")==1,label+" sustains the metered starting flame");
            check(meter.FuelLitresUsed>StartingFuelLitresPerSecond*7 && meter.FuelLitresUsed<StartingFuelLitresPerSecond*8.1f,label+" gives consistent metered fuel after purge");
            double used=meter.FuelLitresUsed;
            NativeSet(g.ports["fiveATOilSupply.MASTER"],0);
            meter.Tick(dt);
            check(meter.FuelLitresUsed==used && g.Read("firebox.FIRE_ON")==0 && g.Read("firebox.COAL_LEVEL")==0,label+" isolates fuel exactly on the next simulation tick");
        }
    }

    static void Burner098HotRegression(GameObject prefab, Action<bool,string> check, StringBuilder report)
    {
        // Established hot operation, with the existing 120 C feedwater balance.
        // Account for the new atomiser and existing dynamo within total demand.
        const float evaporation = 17487.45f / 3600f, step = .1f;
        float atomiser = RatedFuelLitresPerSecond * .85f * .2f;
        using (var g = Burner098Graph(prefab, 1, 22))
        using (var sharing = new NativeSharingBench(g, TenderBatteryMJ))
        using (var meter = new Burner098Ledger(g)) {
            NativeSet(g.ports["blower.EXT_IN"], 1);
            NativeSet(g.ports["oilValve.EXT_IN"], 1);
            NativeSet(g.ports["atomizerValve.EXT_IN"], 1);
            NativeSet(g.ports["dynamoControl.EXT_IN"], 1);
            NativeSet(g.ports["fiveATCylinderSteamMass.OUT"], evaporation - atomiser - .1f);
            NativeSet(g.ports["injector.EXT_IN"], evaporation / (17000f / 3600f * 1.5f));
            NativeSet(g.ports["firebox.COAL_CONTROL_EXT_IN"], BurnerBufferKg);
            NativeSet(g.ports["firebox.FIRE_ON"], 1);
            NativeSet(g.ports["firebox.TEMPERATURE"], 1400);
            SetField(g.sims["firebox"], "combustionRate", RatedFuelThermalWatts / 32000000f);
            var burner = g.sims["oilValve"];
            burner.GetType().GetMethod("SetSaveStateData").Invoke(burner, new[] {
                Burner098Json(burner,"{\"val\":1,\"burnerVersion\":1,\"phase\":0,\"warmupComplete\":true,\"mainProven\":true}") });
            double heat = 0; int samples = 0; bool noBoost = true, flame = true;
            for (int i = 0; i < 18000; i++) {
                meter.Tick(step, sharing);
                noBoost &= g.Read("oilValve.STARTUP_GAIN") == 1;
                if (i > 100) flame &= g.Read("firebox.FIRE_ON") == 1 && g.Read("oilValve.MAIN_ENABLE") > 0;
                if (i > 6000) { heat += g.Read("fiveATStartupBoilerHeat.MUL_OUT"); samples++; }
            }
            report.AppendLine("HOT PROFILE 30 min: pressure="+g.Read("boiler.PRESSURE")+" abs; water="+g.Read("boiler.WATER_MASS")+
                " kg; mean boiler heat="+(heat/samples)+" W; fuel="+meter.FuelLitresUsed+" L; combined charge="+(g.Read("fiveATCharge.AMOUNT")+sharing.Amount)+" MJ.");
            check(noBoost, "established hot main firing receives no startup heat assistance");
            check(flame && g.Read("oilValve.STARTER_RUN") == 0, "proven hot main operation remains stable for 30 minutes with electric starter off");
            check(Math.Abs(heat/samples-11158500) < 200000, "hot full-firing boiler heat retains the existing approximately 11.16 MW calibration");
            check(Math.Abs(meter.FuelLitresUsed/1800-RatedFuelLitresPerSecond) < .003, "hot metered fuel retains existing rated diesel consumption");
            check(Math.Abs(g.Read("boiler.PRESSURE")-22) < .4f, "matched hot steam demand retains working pressure within 0.4 bar");
            check(Math.Abs(g.Read("boiler.WATER_MASS")-5000) < 50, "hot matched feedwater balance retains boiler water without material safety-valve waste");
            check(g.Read("fiveATCharge.AMOUNT")+sharing.Amount > 3.9f, "native dynamo replenishes coupled batteries with full fan load");
        }
    }

    public static void CheckBurner098()
    {
        string dir = Environment.GetEnvironmentVariable("PROTO_CHECK_OUT") ?? OutPath("build_out/burner098-checks");
        Directory.CreateDirectory(dir);
        string managed = @"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed";
        string ccl = @"B:\SteamLibrary\steamapps\common\Derail Valley\Mods\DVCustomCarLoader";
        string runtime = Path.GetDirectoryName(Environment.GetEnvironmentVariable("PROTO_BURNER_RUNTIME") ?? OutPath("runtime/build100_pre5/Wardale5ATPaints.dll"));
        var report = new StringBuilder();
        var csv = new StringBuilder("startup_setting,time_s,pressure_abs_bar,temperature_C,state,starter_run,main_permit,startup_gain,fire_heat_W,boiler_heat_W,fuel_L,combined_charge_MJ,power_W,atomiser_steam_kg_s,water_kg\n");
        int count = 0, failures = 0;
        Action<bool, string> check = (ok, message) => { count++; if (!ok) failures++; report.AppendLine((ok ? "PASS " : "FAIL ") + message); };
        ResolveEventHandler resolve = (sender, args) => {
            foreach (string folder in new[] { managed, ccl, runtime, Path.Combine(managed, "UnityModManager") }) {
                string path = Path.Combine(folder, new AssemblyName(args.Name).Name + ".dll");
                if (File.Exists(path)) return Assembly.LoadFrom(path);
            }
            return null;
        };
        AppDomain.CurrentDomain.AssemblyResolve += resolve;
        try {
            Assembly.LoadFrom(Path.Combine(managed, "Assembly-CSharp.dll"));
            Assembly.LoadFrom(Path.Combine(managed, "DV.Simulation.dll"));
            Assembly.LoadFrom(Path.Combine(ccl, "CCL.Importer.dll"));
            Assembly.LoadFrom(Path.Combine(runtime, "Wardale5ATPaints.dll"));
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_CCL_CARS/PROTO 5AT/PROTO5AT_template.prefab");
            check(prefab != null, "0.9.8 synchronized authoring prefab is available");
            if (!prefab) throw new InvalidOperationException("Missing locomotive prefab.");
            Burner098Integration(prefab, check);
            Burner098StepChecks(prefab, check);
            foreach (float setting in new[] { 1f, .25f, 2f }) Burner098Startup(prefab, setting, check, report, csv);
            Burner098HotRegression(prefab, check, report);
            ReviewBurnerAssets098(check, dir);
        }
        catch (Exception error) { failures++; report.AppendLine(error.ToString()); }
        finally { AppDomain.CurrentDomain.AssemblyResolve -= resolve; }
        report.AppendLine("Checks: " + count + "; failures: " + failures + ". Actual installed native/CCL components and 0.9.8 native burner extension; isolated saturated-boiler graph, not an in-game acceptance test.");
        File.WriteAllText(Path.Combine(dir, "burner098-checks.txt"), report.ToString());
        File.WriteAllText(Path.Combine(dir, "burner098-startup.csv"), csv.ToString());
        EditorApplication.Exit(failures == 0 ? 0 : 1);
    }
}

