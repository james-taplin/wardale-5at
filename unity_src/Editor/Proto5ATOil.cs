using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    // Drawing metadata: 7 tonnes of light oil at 0.85 kg/L; CCL Fuel capacity is litres.
    const float FuelLitres = 7000f / 0.85f;
    // Litres of diesel per native 32 MJ coal-equivalent kilogram.
    const float BurnerMultiplier = 32f / (43f * .85f);
    const string SimPrefix = "CCL.Types.Proxies.Ports.";
    static Component Named(Transform sim, string id, string type)
        => sim.Find(id).GetComponent(T(type));

    static Component NewDefinition(Transform sim, string id, string type)
    {
        var def = Add(Child(sim, id, Vector3.zero).gameObject, type);
        Set(def, "ID", id);
        var conn = sim.GetComponent(T(SimPrefix + "SimConnectionsDefinitionProxy"));
        var order = (IList)conn.GetType().GetField("executionOrder").GetValue(conn);
        if (!order.Contains(def)) order.Add(def);
        EditorUtility.SetDirty(conn);
        return def;
    }

    static void Reference(Component conn, string reference, string port)
    {
        var so = new SerializedObject(conn); var refs = so.FindProperty("portReferenceConnections");
        for (int i = 0; i < refs.arraySize; i++)
            if (refs.GetArrayElementAtIndex(i).FindPropertyRelative("portReferenceId").stringValue == reference)
                throw new InvalidOperationException("Duplicate simulation reference: " + reference);
        int n = refs.arraySize++; var row = refs.GetArrayElementAtIndex(n);
        row.FindPropertyRelative("portReferenceId").stringValue = reference;
        row.FindPropertyRelative("portId").stringValue = port;
        so.ApplyModifiedPropertiesWithoutUndo();
    }

    static Component Broadcast(GameObject obj, bool provider, string port, string tag, bool front, bool writeBack = false)
    {
        var c = Add(obj, SimPrefix + (provider ? "BroadcastPortValueProviderProxy" : "BroadcastPortValueConsumerProxy"));
        Set(c, provider ? "providerPortId" : "consumerPortId", port);
        Set(c, "connection", front ? 0 : 1); Set(c, "connectionTag", tag);
        if (!provider) { Set(c, "disconnectedValue", 0f); Set(c, "propagateConsumerValueChangeBackToProvider", writeBack); }
        return c;
    }

    static void Neutral(Component overrider, string port)
    {
        var so = new SerializedObject(overrider); var refs = so.FindProperty("neutralStateSetters");
        int n = refs.arraySize++; var row = refs.GetArrayElementAtIndex(n);
        row.FindPropertyRelative("portId").stringValue = port; row.FindPropertyRelative("value").floatValue = 0;
        so.ApplyModifiedPropertiesWithoutUndo();
    }

    static void BuildOilFiring(CarDef car, GameObject root, Transform sim)
    {
        Section(car.Name + ": oil fuel system");
        if (car.Tender)
        {
            // A cold tender is shut off until the operator opens its fuel wheel.
            // ExternalControl still restores explicitly saved valve states.
            var master = ElectricControl(sim, "fiveATOilMaster", 0f);
            Broadcast(master.gameObject, true, "fiveATOilMaster.EXT_IN", "FIVE_AT_OIL_MASTER", true);
            var fuel = Named(sim, "coal", "CCL.Types.Proxies.Resources.ResourceContainerProxy");
            Set(fuel, "type", 1); Set(fuel, "capacity", FuelLitres); Set(fuel, "defaultValue", FuelLitres);
            // Keep the port ID for native tender/HUD compatibility. The resource is Fuel, not Coal or lubricating Oil.
            Broadcast(fuel.gameObject, true, "coal.AMOUNT", "TENDER_COAL_AMOUNT", true);
            Broadcast(fuel.gameObject, false, "coal.CONSUME_EXT_IN", "TENDER_COAL_CONSUME", true, true);
            // 0.9.8 has one metered starting burner. The obsolete shovel route
            // must not withdraw a charge independently of its interlocks.
            var prime = fuel.GetComponent(T("CCL.Types.Proxies.Controllers.CoalPileSimControllerProxy"));
            Set(prime, "coalChunkMass", 0f);
            foreach (var receiver in root.GetComponentsInChildren(T("CCL.Types.Proxies.Resources.LocoResourceReceiverProxy"), true))
                if (Get<int>(receiver, "resourceType") == 21) Object.DestroyImmediate(receiver);
            foreach (int side in new[] { -1, 1 })
            {
                // Authored pocket centre: x +/-1.26 m, u -5.9 m, z 1.56 m. Native cap orientation follows ALCo.
                var cap = Child(root.transform, "[fuel de2]", new Vector3(side * 1.26f, 1.56f, -5.9f) - car.Origin);
                cap.localRotation = new Quaternion(-.5f, -.5f * side, -.5f * side, .5f);
            }
            Line($"Fuel container: {FuelLitres:F1} L; actual AMOUNT broadcast; consume bridge; shovel charge disabled; two diesel hose sockets");
            return;
        }

        var conn = sim.GetComponent(T(SimPrefix + "SimConnectionsDefinitionProxy"));
        var shutoff = Ports(sim, "fiveATOilSupply", ("MASTER", 2, 50, 0));
        Broadcast(shutoff.gameObject, false, "fiveATOilSupply.MASTER", "FIVE_AT_OIL_MASTER", false);
        var bridge = Named(sim, "tenderCoal", SimPrefix + "ConfigurablePortsDefinitionProxy");
        SetArraySize(bridge, "Ports", 4);
        var names = new[] { "NORMALIZED", "CAPACITY", "AMOUNT", "CONSUME_EXT_IN" };
        for (int i = 0; i < names.Length; i++)
        {
            string p = $"Ports.Array.data[{i}]";
            Set(bridge, p + ".Port.ID", names[i]); Set(bridge, p + ".Port.type", i == 3 ? 2 : 3);
            Set(bridge, p + ".Port.valueType", 200); Set(bridge, p + ".StartingValue", i == 1 ? FuelLitres : 0f);
        }
        bridge.GetType().GetMethod("OnValidate", BF).Invoke(bridge, null);
        Broadcast(bridge.gameObject, false, "tenderCoal.AMOUNT", "TENDER_COAL_AMOUNT", false);
        Broadcast(bridge.gameObject, true, "tenderCoal.CONSUME_EXT_IN", "TENDER_COAL_CONSUME", false);

        foreach (string id in new[] { "oilValve", "atomizerValve" })
        {
            // oilValve is a fail-closed authoring placeholder. The pack's loader
            // replaces it with the narrowly scoped native SimComponent before
            // spawning; its existing EXT_IN / saved val identity is retained.
            var control = id == "oilValve" ? BurnerPlaceholder(sim) :
                NewDefinition(sim, id, "CCL.Types.Proxies.Controls.ExternalControlDefinitionProxy");
            if (id != "oilValve") { Set(control, "defaultValue", 0f); Set(control, "saveState", true); }
            if (id == "oilValve")
            {
                var oc = Add(control.gameObject, "CCL.Types.Proxies.Controls.OverridableControlProxy");
                Set(oc, "ControlType", 14); Set(oc, "portId", "oilValve.EXT_IN");
            }
            Neutral(root.GetComponentInChildren(T("CCL.Types.Proxies.Controls.BaseControlsOverriderProxy"), true), id + ".EXT_IN");
        }
        var atomizer = NewDefinition(sim, "atomizer", "CCL.Types.Components.Simulation.ConstantMultiplierOffsetDefinition");
        Set(atomizer, "Multiplier", 1f); Set(atomizer, "Offset", 0f);
        var steamAdmission = NativeProduct(sim, conn, "fiveATAtomisingPressure", "boiler.PRESSURE", "atomizerValve.EXT_IN");
        Reference(conn, "atomizer.IN", steamAdmission);
        var gatedFeed = NativeProduct(sim, conn, "fiveATGatedOilFeed", "oilValve.EXT_IN", "fiveATOilSupply.MASTER");
        gatedFeed = NativeProduct(sim, conn, "fiveATProvedMainFeed", gatedFeed, "oilValve.MAIN_ENABLE");
        var availableFuel = NativeProduct(sim, conn, "fiveATMainFuelAvailable", gatedFeed, "tenderCoal.AMOUNT");
        var burner = NewDefinition(sim, "oilBurner", "CCL.Types.Components.Simulation.SteamMechanicalStokerDefinition");
        Set(burner, "MaxTransferRate", RatedFuelLitresPerSecond); Set(burner, "MaxSteamConsumption", 0f);
        Set(burner, "MaxWorkingPressure", 5f); Set(burner, "SmoothTime", 0f);
        Set(burner, "FireboxCoalConsumptionMultiplier", BurnerMultiplier);
        foreach (var r in new[] {
            ("CONTROL", gatedFeed), ("STEAM_PRESSURE", "atomizer.OUT"),
            ("FIREBOX_COAL_LEVEL", "firebox.COAL_LEVEL"), ("FIREBOX_COAL_CAPACITY", "firebox.COAL_CAPACITY"),
            ("FIREBOX_COAL_CONTROL", "firebox.COAL_CONTROL_EXT_IN"),
            ("COAL_AMOUNT", availableFuel), ("COAL_CONSUMPTION", "tenderCoal.CONSUME_EXT_IN") })
            Reference(conn, "oilBurner." + r.Item1, r.Item2);
        Set(root.GetComponentInChildren(T("CCL.Types.Proxies.Controllers.FireboxSimControllerProxy"), true), "coalConsumptionMultiplier", BurnerMultiplier);
        // Initial order; BuildPhysicalPrimer completes the full burner/fan
        // dependency order after the native physics graph has been authored.
        var order = (IList)conn.GetType().GetField("executionOrder").GetValue(conn);
        var upstream = new[] { sim.Find("fiveATOilSupply"), sim.Find("oilValve"), sim.Find("atomizerValve"), sim.Find("atomizer"), sim.Find("fiveATGatedOilFeed"), sim.Find("oilBurner") }
            .Select(x => x.GetComponent(T(SimPrefix + "SimComponentDefinitionProxy"))).ToArray();
        foreach (var def in upstream) order.Remove(def);
        int at = order.IndexOf(sim.Find("firebox").GetComponent(T(SimPrefix + "SimComponentDefinitionProxy")));
        foreach (var def in upstream) order.Insert(at++, def);
        EditorUtility.SetDirty(conn);
        conn.GetType().GetMethod("OnValidate", BF)?.Invoke(conn, null);
        BuildFuelInstrumentSignals(sim, conn);
        BuildFireViewSignal(sim);
        Line($"Main oil feed: {RatedFuelLitresPerSecond:F5} L/s maximum; real steam admission and proved burner permit; native resource accounting");
    }

    static void ConfigureOilHUD(Object hud)
    {
        Set(hud, "HUDType", 1000);
        var settings = hud.GetType().GetField("CustomHUDSettings").GetValue(hud);
        settings.GetType().GetMethod("SetToS").Invoke(settings, null);
        settings.GetType().GetMethod("SelfLappingBrakeSetup").Invoke(settings, null);
        foreach (var field in new[] { ("BasicControls.GearboxA", 1), ("BasicControls.Speedometer",1), ("BasicControls.Sander",1), ("Steam.Firedoor",0), ("Braking.DynamicBrake", 1), ("Steam.Shovel", 0),
            ("Steam.FuelDump", 0), ("Cab.TenderCoal", 1), ("Cab.BellOrWater", 2), ("Cab.Headlights2", 3), ("Cab.SandLevel", 1), ("Cab.HornStyle", 2) })
        {
            var parts = field.Item1.Split('.'); var section = settings.GetType().GetField(parts[0]).GetValue(settings);
            SetField(section, parts[1], field.Item2);
        }
        hud.GetType().GetMethod("OnValidate").Invoke(hud, null);
    }
}
