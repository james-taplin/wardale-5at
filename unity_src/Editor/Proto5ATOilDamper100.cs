using System;
using System.Collections;
using System.Linq;
using UnityEngine;

public static partial class Proto5ATBuild
{
    const string ActualCombustionAirPort100 = "fiveATActualCombustionAir.MUL_OUT";
    static readonly string[] OilDamperNodes100 = { "fiveATDamperRatio", "fiveATActualCombustionAir" };

    // Native exhaust already includes the inherited 10% closed-damper opening.
    // The fan allowance used the same factor, then MAX selected the larger air
    // supply. Apply D/(.1+.9D) AFTER that selection: both real sources shut at
    // D=0, while D=1 is exactly the existing calibrated combustion-air path.
    // Two stock multipliers suffice because ConfigurableMultiplier supports
    // reciprocal inputs; no custom simulation, added oxygen or vent change.
    static void BuildOilDamperCutoff100(Transform sim)
    {
        var conn = sim.GetComponent(T(SimPrefix + "SimConnectionsDefinitionProxy"));
        var legacyDamper = Named(sim, "fiveATBurnerDamper", "CCL.Types.Components.Simulation.ConstantMultiplierOffsetDefinition");
        if (Get<float>(legacyDamper, "Multiplier") != .9f || Get<float>(legacyDamper, "Offset") != .1f)
            throw new InvalidOperationException("Oil damper cutoff requires the existing .1 + .9D native airflow factor.");
        if (sim.Find("fiveATCombustionAir") == null || sim.Find("firebox") == null)
            throw new InvalidOperationException("Oil damper cutoff requires the existing native final-air and firebox components.");

        string ratio = NativeProduct(sim, conn, OilDamperNodes100[0], "damper.EXT_IN", "fiveATBurnerDamper.OUT");
        var ratioDefinition = sim.Find(OilDamperNodes100[0]).GetComponent(T(SimPrefix + "ConfigurableMultiplierDefinitionProxy"));
        Set(ratioDefinition, "invertB", true);
        SerializeDefinition(ratioDefinition);
        string actual = NativeProduct(sim, conn, OilDamperNodes100[1], "fiveATCombustionAir.OUT", ratio);
        if (actual != ActualCombustionAirPort100)
            throw new InvalidOperationException("Oil damper output identity changed.");
        ReplacePhysicsReference(conn, "firebox.AIR_FLOW", actual);

        var order = (IList)NativeField(conn, "executionOrder");
        var nodes = OilDamperNodes100.Select(id => sim.Find(id).GetComponent(T(SimPrefix + "SimComponentDefinitionProxy"))).ToArray();
        foreach (var node in nodes) order.Remove(node);
        int afterLegacyAir = order.IndexOf(sim.Find("fiveATCombustionAir").GetComponent(T(SimPrefix + "SimComponentDefinitionProxy"))) + 1;
        int fireboxAt = order.IndexOf(sim.Find("firebox").GetComponent(T(SimPrefix + "SimComponentDefinitionProxy")));
        if (afterLegacyAir <= 0 || fireboxAt < afterLegacyAir)
            throw new InvalidOperationException("Oil damper correction must follow native airflow and precede firebox combustion.");
        foreach (var node in nodes) order.Insert(afterLegacyAir++, node);
        SerializeDefinition(conn);
        Line("Oil damper: native final air is fully shut at closed, unchanged at fully open; exhaust simulation and fan demand remain intact.");
    }
}
