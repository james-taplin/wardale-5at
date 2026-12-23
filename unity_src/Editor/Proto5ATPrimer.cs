using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using System.IO;
using UnityEditor;
using UnityEngine;

public static partial class Proto5ATBuild
{
    const float StartingBurnerWatts = 1000000f;
    const float StartingFuelLitresPerSecond = StartingBurnerWatts / (43000000f * .85f);
    static readonly string[] BurnerOutputNames = { "STARTER_RUN", "STARTER_SOUND", "FAN_SPEED", "FAN_WATTS", "PUMP_WATTS", "MAIN_ENABLE", "IGNITION", "EXTINGUISH", "STARTUP_GAIN", "STATE" };

    [Serializable] class BurnerModInfo {
        public string Id = "PROTO5AT", DisplayName = "Wardale 5AT", Version = Proto5ATBuild.Version,
            Author = "JimTaplin", ManagerVersion = "0.27.3", AssemblyName = "Wardale5ATPaints.dll",
            EntryMethod = "Wardale5AT.Paints.Load", HomePage = "https://www.nexusmods.com/derailvalley/mods/1770";
        public string[] Requirements = { "DVCustomCarLoader", "DVCustomLicenses" };
        public string[] LoadAfter = { "SkinManagerMod" };
    }
    static void ExportBurnerRuntime(string directory)
    {
        string source = Environment.GetEnvironmentVariable("PROTO_BURNER_RUNTIME") ?? OutPath("runtime/build100_pre5/Wardale5ATPaints.dll");
        if (!File.Exists(source)) throw new InvalidOperationException("Compile runtime/Build.ps1 -OutputDirectory build100_pre5 before exporting this candidate.");
        File.Copy(source, Path.Combine(directory, "Wardale5ATPaints.dll"), true);
        File.WriteAllText(Path.Combine(directory, "Info.json"), JsonUtility.ToJson(new BurnerModInfo(), true));
        // Bundle export is a local test output, not a release ZIP.
        foreach (string name in new[] { "UNLICENSE", "PERMISSIONS.txt" })
            File.Copy(OutPath("build_out/release097_cubby/Wardale 5AT/" + name), Path.Combine(directory, name), true);
    }

    static Component BurnerPlaceholder(Transform sim)
    {
        var values = new List<(string, int, int, float)> { ("EXT_IN", 2, 50, 0) };
        values.AddRange(BurnerOutputNames.Select(n => (n, 3, 100, n == "STARTUP_GAIN" ? 1f : 0f)));
        return Ports(sim, "oilValve", values.ToArray());
    }

    // Resource transfer, airflow, power and heat use existing DV/CCL components.
    // Only bounded sequencing comes from the pack's oilValve SimComponent.
    static void BuildPhysicalPrimer(Transform sim)
    {
        var conn = sim.GetComponent(T(SimPrefix + "SimConnectionsDefinitionProxy"));
        Ports(sim, "fiveATStarterConstants", ("PRESSURE", 3, 0, 5));
        var starterFuel = NativeProduct(sim, conn, "fiveATStarterFuelAvailable", "oilValve.STARTER_RUN", "tenderCoal.AMOUNT");
        var starter = NewDefinition(sim, "fiveATStartingBurner", "CCL.Types.Components.Simulation.SteamMechanicalStokerDefinition");
        Set(starter, "MaxTransferRate", StartingFuelLitresPerSecond);
        Set(starter, "MaxSteamConsumption", 0f); Set(starter, "MaxWorkingPressure", 5f);
        Set(starter, "SmoothTime", 0f); Set(starter, "FireboxCoalConsumptionMultiplier", BurnerMultiplier);
        foreach (var r in new[] {
            ("CONTROL", "oilValve.STARTER_RUN"), ("STEAM_PRESSURE", "fiveATStarterConstants.PRESSURE"),
            ("FIREBOX_COAL_LEVEL", "firebox.COAL_LEVEL"), ("FIREBOX_COAL_CAPACITY", "firebox.COAL_CAPACITY"),
            ("FIREBOX_COAL_CONTROL", "firebox.COAL_CONTROL_EXT_IN"), ("COAL_AMOUNT", starterFuel),
            ("COAL_CONSUMPTION", "tenderCoal.CONSUME_EXT_IN") })
            Reference(conn, "fiveATStartingBurner." + r.Item1, r.Item2);
        SerializeDefinition(starter);

        var main = Named(sim, "oilBurner", "CCL.Types.Components.Simulation.SteamMechanicalStokerDefinition");
        // The steam valve can warm/purge its branch even with MAIN FUEL shut.
        // Account for that flow independently of the native fuel-transfer rate.
        Set(main, "MaxSteamConsumption", 0f);
        SerializeDefinition(main);
        var pressure = PhysicsAffine(sim, conn, "fiveATAtomiserPressureRatio", "boiler.PRESSURE", 1f / 21f, -1f / 21f);
        pressure = PhysicsFunction(sim, conn, "fiveATAtomiserPositivePressure", 0, pressure, "fiveATPhysics.ZERO");
        pressure = PhysicsFunction(sim, conn, "fiveATAtomiserLimitedPressure", 1, pressure, "fiveATPhysics.ONE");
        var capacity = NativeScale(sim, conn, "fiveATAtomiserSteamCapacity", pressure, RatedFuelLitresPerSecond * .85f * .2f, .5f);
        var atomisingSteam = NativeProduct(sim, conn, "fiveATAtomiserSteamFlow", capacity, "atomizerValve.EXT_IN");
        var steam = NativeSum(sim, conn, "fiveATSteamTotal", "steamConsumptionCalculator.OUT", atomisingSteam);
        ReplacePhysicsReference(conn, "boiler.STEAM_CONSUMPTION", steam);

        // Remove only steam-blower admission; retain exhaust draught and whistle.
        var exhaust = sim.Find("exhaust").GetComponents<Component>().Single(c => c.GetType().Name == "SteamExhaustDefinitionProxy");
        Set(exhaust, "maxBlowerFlow", 0f); SerializeDefinition(exhaust);
        PhysicsAffine(sim, conn, "fiveATFanSpeed", "oilValve.FAN_SPEED", 1, 0);
        PhysicsAffine(sim, conn, "fiveATStarterSound", "oilValve.STARTER_SOUND", 1, 0);
        ReplacePhysicsReference(conn, "fiveATBurnerAir.IN", "fiveATFanSpeed.OUT");

        // Explicit gameplay time compression; ordinary hot calibration is intact.
        var accelerated = NativeProduct(sim, conn, "fiveATStartupBoilerHeat", "fiveATBoilerHeat.OUT", "oilValve.STARTUP_GAIN");
        ReplacePhysicsReference(conn, "boiler.HEAT", accelerated);
        var sum = sim.Find("fiveATPowerSum").GetComponent(T(SimPrefix + "MultiplePortSumDefinitionProxy"));
        int n = new SerializedObject(sum).FindProperty("inputs").arraySize;
        SetArraySize(sum, "inputs", n + 2);
        foreach (string port in new[] { "FAN_WATTS", "PUMP_WATTS" }) {
            Set(sum, $"inputs.Array.data[{n}].ID", "P" + n);
            Reference(conn, "fiveATPowerSum.P" + n, "oilValve." + port); n++;
        }
        SerializeDefinition(sum);
        var starterFlow = PhysicsAffine(sim, conn, "fiveATStarterMeter", "fiveATStartingBurner.STOKING_NORMALIZED", StartingFuelLitresPerSecond * 60, 0);
        var combinedFlow = NativeSum(sim, conn, "fiveATCombinedFuelMeter", "fiveATFuelMeterRate.OUT", starterFlow);
        ReplacePhysicsReference(conn, "fiveATFuelFlow.A", combinedFlow);

        // Physical button and native F4 ignition share the intercepted request.
        // The obsolete shovel action is disabled at its tender source and HUD.
        var order = (IList)NativeField(conn, "executionOrder");
        foreach (string id in new[] { "fiveATOilSupply", "oilValve", "atomizerValve", "fiveATAtomisingPressure", "atomizer", "fiveATGatedOilFeed", "fiveATProvedMainFeed", "fiveATMainFuelAvailable", "oilBurner", "fiveATStarterConstants", "fiveATStarterFuelAvailable", "fiveATStartingBurner", "fiveATFanSpeed", "fiveATStarterSound", "fiveATBurnerAir", "fiveATBurnerDamper", "fiveATDampedBurnerAir", "fiveATCombustionAir" }) {
            var def = sim.Find(id).GetComponent(T(SimPrefix + "SimComponentDefinitionProxy"));
            order.Remove(def); order.Insert(order.IndexOf(sim.Find("firebox").GetComponent(T(SimPrefix + "SimComponentDefinitionProxy"))), def);
        }
        foreach (string id in new[] { "fiveATBoilerHeat", "fiveATStartupBoilerHeat", "steamConsumptionCalculator", "fiveATAtomiserPressureRatio", "fiveATAtomiserPositivePressure", "fiveATAtomiserLimitedPressure", "fiveATAtomiserSteamCapacity", "fiveATAtomiserSteamFlow", "fiveATSteamTotal" }) {
            var def = sim.Find(id).GetComponent(T(SimPrefix + "SimComponentDefinitionProxy"));
            order.Remove(def); order.Insert(order.IndexOf(sim.Find("boiler").GetComponent(T(SimPrefix + "SimComponentDefinitionProxy"))), def);
        }
        BuildOilDamperCutoff100(sim);
        SerializeDefinition(conn);
        Line("0.9.8: 1 MW electric starter, real main atomising steam, powered fan, native resource/electrical ledger and difficulty-aware startup heat.");
    }
}

