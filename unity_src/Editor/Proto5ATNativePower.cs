using System;
using System.Collections.Generic;
using UnityEngine;

public static partial class Proto5ATBuild
{
    // All of these are stock CCL definitions. No runtime assembly is shipped.
    static string NativeScale(Transform sim, Component conn, string id, string input, float scale, float exponent = 1)
    {
        var c = NewDefinition(sim, id, SimPrefix + "PowerFunctionDefinitionProxy");
        Set(c, "multiplier", scale); Set(c, "exponent", exponent); Set(c, "output.valueType", 100);
        Reference(conn, id + ".IN", input); SerializeDefinition(c); return id + ".OUT";
    }
    static string NativeProduct(Transform sim, Component conn, string id, string a, string b)
    {
        var c = NewDefinition(sim, id, SimPrefix + "ConfigurableMultiplierDefinitionProxy");
        Set(c, "mulReadOut.valueType", 100); Reference(conn, id + ".A", a); Reference(conn, id + ".B", b);
        SerializeDefinition(c); return id + ".MUL_OUT";
    }
    static string NativeSum(Transform sim, Component conn, string id, params string[] inputs)
    {
        var c = NewDefinition(sim, id, SimPrefix + "MultiplePortSumDefinitionProxy"); SetArraySize(c, "inputs", inputs.Length);
        for (int i = 0; i < inputs.Length; i++)
        {
            Set(c, $"inputs.Array.data[{i}].ID", "P" + i);
            Reference(conn, id + ".P" + i, inputs[i]);
        }
        Set(c, "output.valueType", 100); SerializeDefinition(c); return id + ".OUT";
    }
    static string NativeFuseGate(Transform sim, Component conn, string id, string input, string fuse)
    {
        var c = NewDefinition(sim, id, "CCL.Types.Components.Simulation.TickingOutputDefinition");
        Set(c, "TickingTime", 0f); Set(c, "PowerFuseId", fuse);
        Reference(conn, id + ".INPUT", input); SerializeDefinition(c); return id + ".OUTPUT";
    }
    static string BuildNativeLoads(Transform sim, Component conn)
    {
        BuildAncillarySignals(sim,conn);
        var front = NativeScale(sim, conn, "fiveATFrontLampLoad", "fiveATLightSelector.FRONT_HEADLIGHTS_EXT_IN", 250, 2);
        var rear = NativeScale(sim, conn, "fiveATRearLampLoad", "fiveATLightSelector.REAR_HEADLIGHTS_EXT_IN", 250, 2);
        rear = NativeProduct(sim, conn, "fiveATTenderLampLoad", rear, "fiveATLightSupply.TENDER_PRESENT");
        var cab = NativeScale(sim, conn, "fiveATCabLoad", "fiveATCabLight.EXT_IN", 30);
        var lighting = NativeSum(sim, conn, "fiveATLampLoad", front, rear, cab);
        lighting = NativeFuseGate(sim, conn, "fiveATPoweredLampLoad", lighting, "fiveATLighting.OUT");
        var wipers = NativeScale(sim, conn, "fiveATWiperLoad", "fiveATWipers.EXT_IN", 90);
        var buzzer = NativeScale(sim, conn, "fiveATBuzzerLoad", "bell.BELL_NORMALIZED", 80);
        // PowerFunction is event-driven; a constant ONE never changes after connection.
        // Use the native ticking affine operator so the 15 W standing load exists from startup.
        var idle = PhysicsAffine(sim, conn, "fiveATIdleLoad", "fiveATBus.ONE", 15, 0);
        var auxiliaries = NativeSum(sim, conn, "fiveATAuxLoad", wipers, idle);
        auxiliaries = NativeFuseGate(sim, conn, "fiveATPoweredAuxLoad", auxiliaries, "fiveATAux.OUT");
        var fuelCutLamp = PhysicsAffine(sim, conn, "fiveATFuelCutLoad", "fiveATFuelCutState.OUT", .5f, 0);
        var sum = NativeSum(sim, conn, "fiveATPowerSum", lighting, auxiliaries, buzzer, fuelCutLamp);
        NativeFuseGate(sim, conn, "fiveATLightSignal", "fiveATBus.ONE", "fiveATLighting.OUT");
        NativeFuseGate(sim, conn, "fiveATFuelCutSignal", "fiveATFuelCutState.OUT", "fiveATFuse.MAIN");
        return NativeFuseGate(sim, conn, "fiveATPower", sum, "fiveATFuse.MAIN");
    }
    static void BuildNativeCharger(Transform sim, Component conn)
    {
        // CCL's stoker is a bounded, delta-scaled transfer operator. Its inherited coal/firebox
        // port names do not change the destination: a native ElectricCharge container in MJ.
        // The real dynamo already consumes steam; this transfer adds no second steam demand.
        var charger = NewDefinition(sim, "fiveATDynamoCharger", "CCL.Types.Components.Simulation.SteamMechanicalStokerDefinition");
        Set(charger, "MaxTransferRate", .005f); Set(charger, "MaxSteamConsumption", 0f);
        Set(charger, "MaxWorkingPressure", 10f); Set(charger, "SmoothTime", 0f);
        Set(charger, "FireboxCoalConsumptionMultiplier", 1f);
        foreach (var r in new[] {
            ("CONTROL", "dynamo.DYNAMO_FLOW_NORMALIZED"), ("STEAM_PRESSURE", "fiveATBus.TRANSFER_PRESSURE"),
            ("FIREBOX_COAL_LEVEL", "fiveATCharge.AMOUNT"), ("FIREBOX_COAL_CAPACITY", "fiveATCharge.CAPACITY"),
            ("FIREBOX_COAL_CONTROL", "fiveATCharge.REFILL_EXT_IN"), ("COAL_AMOUNT", "fiveATCharge.CAPACITY"),
            ("COAL_CONSUMPTION", "fiveATBus.GENERATED_ENERGY_EXT_IN") })
            Reference(conn, "fiveATDynamoCharger." + r.Item1, r.Item2);
        SerializeDefinition(charger);
    }
}
