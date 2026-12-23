using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    const string ElectricPrefix = "CCL.Types.Proxies.Simulation.Electric.";
    static void SerializeDefinition(Component c) => c.GetType().GetMethod("OnValidate", BF)?.Invoke(c, null);

    static Component Ports(Transform sim, string id, params (string name, int type, int valueType, float initial)[] entries)
    {
        var c = NewDefinition(sim, id, SimPrefix + "ConfigurablePortsDefinitionProxy");
        SetArraySize(c, "Ports", entries.Length);
        for (int i = 0; i < entries.Length; i++)
        {
            string p = $"Ports.Array.data[{i}]";
            Set(c, p + ".Port.ID", entries[i].name); Set(c, p + ".Port.type", entries[i].type);
            Set(c, p + ".Port.valueType", entries[i].valueType); Set(c, p + ".StartingValue", entries[i].initial);
        }
        SerializeDefinition(c); return c;
    }

    static void RemoveReference(Component conn, Func<string, string, bool> remove)
    {
        var so = new SerializedObject(conn); var rows = so.FindProperty("portReferenceConnections");
        for (int i = rows.arraySize - 1; i >= 0; i--)
        {
            var r = rows.GetArrayElementAtIndex(i);
            if (remove(r.FindPropertyRelative("portReferenceId").stringValue, r.FindPropertyRelative("portId").stringValue))
                rows.DeleteArrayElementAtIndex(i);
        }
        so.ApplyModifiedPropertiesWithoutUndo();
    }

    static Component ReplaceDefinition(Transform sim, string id, string type)
    {
        var old = sim.Find(id).GetComponent(T(SimPrefix + "SimComponentDefinitionProxy"));
        var conn = sim.GetComponent(T(SimPrefix + "SimConnectionsDefinitionProxy"));
        var order = (IList)conn.GetType().GetField("executionOrder").GetValue(conn);
        int index = order.IndexOf(old); var go = old.gameObject;
        order.Remove(old); Object.DestroyImmediate(old);
        var c = Add(go, type); Set(c, "ID", id);
        order = (IList)conn.GetType().GetField("executionOrder").GetValue(conn);
        order.Remove(c); order.Insert(index, c); EditorUtility.SetDirty(conn);
        RemoveReference(conn, (r, p) => r.StartsWith(id + "."));
        return c;
    }

    static Component ElectricControl(Transform sim, string id, float initial = 0)
    {
        var c = NewDefinition(sim, id, "CCL.Types.Proxies.Controls.ExternalControlDefinitionProxy");
        Set(c, "defaultValue", initial); Set(c, "saveState", id != "fiveATPrimer"); return c;
    }

    static Component AndFuses(Transform sim, string id, params string[] fuses)
    {
        var c = NewDefinition(sim, id, "CCL.Types.Components.Simulation.MultipleFuseLogicDefinition");
        Set(c, "Fuses", fuses); Set(c, "Logic", 0); SerializeDefinition(c); return c;
    }

    // Gameplay-sized banks (James, 10 Oct 2026): about 2.3 h of the 480 W worst-case load when coupled,
    // so a long run without the GENERATOR goes flat. Formerly 10 + 30 MJ.
    const float LocoBatteryMJ = 1f, TenderBatteryMJ = 3f;

    static void BuildElectrics(CarDef car, GameObject root, Transform sim)
    {
        Section(car.Name + ": finite hybrid electrics");
        var conn = sim.GetComponent(T(SimPrefix + "SimConnectionsDefinitionProxy"));
        var charge = NewDefinition(sim, "fiveATCharge", "CCL.Types.Proxies.Resources.ResourceContainerProxy");
        Set(charge, "type", 5); Set(charge, "capacity", car.Tender ? TenderBatteryMJ : LocoBatteryMJ);
        Set(charge, "defaultValue", car.Tender ? TenderBatteryMJ : LocoBatteryMJ);
        var sharer = Add(charge.gameObject, "CCL.Types.Components.Controllers.ResourceSharerController");
        Set(sharer, "Type", 5); Set(sharer, "MaxTransfer", .10f); Set(sharer, "MinTransfer", .02f);
        Set(sharer, "AllowSharingToFront", car.Tender); Set(sharer, "AllowSharingToRear", !car.Tender);
        foreach (var r in new[] { ("CapacityPortId", "CAPACITY"), ("AmountPortId", "AMOUNT"), ("ConsumePortId", "CONSUME_EXT_IN"), ("RefillPortId", "REFILL_EXT_IN") })
            Set(sharer, r.Item1, "fiveATCharge." + r.Item2);
        if (car.Tender) { SerializeDefinition(conn); return; }

        var fuse = NewDefinition(sim, "fiveATFuse", SimPrefix + "IndependentFusesDefinitionProxy");
        // Native fuse saves use an indexed array. Keep the retired fifth slot so old
        // five-entry saves cannot overrun the new array; nothing consumes this slot.
        var fuseNames = new[] { "MAIN", "LIGHTS", "AUX", "BUZZER", "RESERVED" };
        SetArraySize(fuse, "fuses", fuseNames.Length);
        for (int i = 0; i < fuseNames.Length; i++)
        {
            Set(fuse, $"fuses.Array.data[{i}].id", fuseNames[i]);
            Set(fuse, $"fuses.Array.data[{i}].initialState", i > 0 && i < 4);
            Set(fuse, $"fuses.Array.data[{i}].offValue", 0f);
        }
        Set(fuse, "saveState", true); SerializeDefinition(fuse);
        // cp92 (James): MAIN is the only switchable fuse. The LIGHTS/AUX/BUZZER slots stay
        // in the saved array for old saves, but no circuit reads them and they have no control.
        var lights = AndFuses(sim, "fiveATLighting", "fiveATFuse.MAIN");
        var auxFuse = AndFuses(sim, "fiveATAux", "fiveATFuse.MAIN");
        var buzzerFuse = AndFuses(sim, "fiveATBuzzer", "fiveATFuse.MAIN");
        Ports(sim, "fiveATBus", ("ONE", 3, 0, 1), ("TRANSFER_PRESSURE", 3, 0, 10),
            ("GENERATED_ENERGY_EXT_IN", 2, 0, 0), ("ZERO_STEAM", 3, 0, 0));
        foreach (var id in new[] { "fiveATCabLight", "fiveATWipers" }) ElectricControl(sim, id);

        // Retain the wizard's native steam machine, governor and boiler consumption link.
        var compressor = Named(sim, "compressor", "CCL.Types.Proxies.Simulation.Steam.SteamCompressorDefinitionProxy");
        Set(compressor, "maxProductionRate", 20f); Set(compressor, "maxSteamConsumption", .12f);
        Set(compressor, "pressureForMaxProduction", 22f); Set(compressor, "smoothTime", 0f);
        Set(compressor, "mainReservoirVolume", 1000f); Set(compressor, "activationPressureThreshold", 8.3f);
        // Zero smoothing prevents useful production after steam admission closes.
        var dynamo = Named(sim, "dynamo", "CCL.Types.Proxies.Simulation.Steam.DynamoDefinitionProxy");
        Set(dynamo, "steamConsumption", .1f); Set(dynamo, "minOperatingPressure", 2f); Set(dynamo, "smoothTime", 0f);
        var bell = ReplaceDefinition(sim, "bell", ElectricPrefix + "ElectricBellDefinitionProxy");
        Set(bell, "powerFuseId", "fiveATBuzzer.OUT"); Set(bell, "smoothDownTime", .1f);
        Reference(conn, "bell.CONTROL", "bellControl.EXT_IN");
        RemoveReference(conn, (r, p) => p == "bell.STEAM_CONSUMPTION");
        Reference(conn, "steamConsumptionCalculator.BELL", "fiveATBus.ZERO_STEAM");

        var power = BuildNativeLoads(sim, conn);
        var battery = NewDefinition(sim, "fiveATBattery", ElectricPrefix + "BatteryDefinitionProxy");
        Set(battery, "numSeriesCells", 36); Set(battery, "baseConsumptionMultiplier", 1f); Set(battery, "powerFuseId", "fiveATFuse.MAIN");
        Reference(conn, "fiveATBattery.NORMALIZED_CHARGE", "fiveATCharge.NORMALIZED");
        Reference(conn, "fiveATBattery.CHARGE_CONSUMPTION", "fiveATCharge.CONSUME_EXT_IN");
        Reference(conn, "fiveATBattery.POWER", power);
        BuildNativeCharger(sim, conn);

        // Fuse logic must run before its consumers; power sum and battery run after the compressor.
        var order = (IList)conn.GetType().GetField("executionOrder").GetValue(conn);
        foreach (var d in new[] { fuse, lights, auxFuse, buzzerFuse }.Reverse()) { order.Remove(d); order.Insert(0, d); }
        SerializeDefinition(conn);
        Line($"CCL ONLY: {LocoBatteryMJ} MJ loco / {TenderBatteryMJ} MJ tender; 72 V nominal; 5 kW / 0.1 kg/s dynamo; STEAM compressor 20 bar-L/s / 0.12 kg/s maximum at 22 bar absolute, 1000 L, native 8.3/9 bar absolute governor; AUX protects wipers/control load");
    }

    static void BuildElectricalControls(CarDef car, GameObject interior, Transform body, ControlsFile data, Component controls)
    {
        var parent = interior.transform.Find("Controls");
        foreach (var row in new[] {
            ("headlight_front", "fiveATLightSelector.HEADLIGHTS_EXT_IN", 10, "headlightsFront", 7),
            ("cab_light", "fiveATCabLight.EXT_IN", 12, "cabLight", 2),
            ("warning_buzzer", "bellControl.EXT_IN", 15, "bell", 2),
            ("wipers", "fiveATWipers.EXT_IN", 16, "wipers", 4) })
        {
            var d = data.controls.First(x => x.name == row.Item1); d.notches = row.Item5;
            var go = CreateControl(parent, body, d, car, row.Item2, row.Item3, false, false, false);
            Set(controls, row.Item4, go);
        }
        // Branch fuse switch models remain in the cab as static fittings (no control or animation).
        foreach (var row in new[] { ("battery_breaker", "MAIN") })
        {
            var d = data.controls.First(x => x.name == row.Item1); d.notches = 2;
            var go = CreateControl(parent, body, d, car, null, -1, false, false, false);
            Set(Add(go, "CCL.Types.Proxies.Controls.InteractableFuseFeederProxy"), "fuseId", "fiveATFuse." + row.Item2);
        }
        var primer = data.controls.First(x => x.name == "ignition_spray");
        var frame = controlFrames[primer.@object];
        var button = Child(parent, "Control ignition_spray", Vec(frame.position));
        // Button moves along -local Z; preserve the authored 14 mm push along its metadata axis.
        button.rotation = Quaternion.FromToRotation(Vector3.back, Vec(frame.linearAxis).normalized);
        var visual = MoveVisual(body, primer.@object, button, car, false);
        var mesh = visual.GetComponentInChildren<MeshFilter>();
        var points = mesh.sharedMesh.vertices.Select(v => button.InverseTransformPoint(mesh.transform.TransformPoint(v))).ToArray();
        var bounds = new Bounds(points[0], Vector3.zero); foreach (var p in points) bounds.Encapsulate(p);
        var col = Child(button, "collider", bounds.center).gameObject.AddComponent<BoxCollider>(); col.size = Vector3.Max(bounds.size, Vector3.one * .025f);
        var proxy = Add(button.gameObject, "CCL.Types.Proxies.Controls.ButtonProxy");
        Set(proxy, "useJoints", false); Set(proxy, "pushLocalOffset", Vector3.back * .014f);
        Set(proxy, "colliderGameObjects", new List<Object> { col.gameObject });
        Set(Add(button.gameObject, "CCL.Types.Proxies.Controls.InteractablePortFeederProxy"), "portId", "firebox.IGNITION_EXT_IN");
        var release = Child(parent,"Control brake_release",new Vector3(-.30f,2.125f,-3.23f));
        var cap = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
        cap.name="Brake release button"; cap.transform.SetParent(release,false);
        cap.transform.localScale=new Vector3(.045f,.012f,.045f);
        Object.DestroyImmediate(cap.GetComponent<Collider>());
        cap.GetComponent<MeshRenderer>().sharedMaterial=LampMaterial("brake_release_blue",new Color(.08f,.28f,.65f),0);
        var releaseCol=Child(release,"collider",Vector3.zero).gameObject.AddComponent<BoxCollider>();
        releaseCol.size=new Vector3(.06f,.035f,.06f);
        var releaseButton=Add(release.gameObject,"CCL.Types.Proxies.Controls.ButtonProxy");
        Set(releaseButton,"useJoints",false); Set(releaseButton,"pushLocalOffset",Vector3.down*.01f);
        Set(releaseButton,"colliderGameObjects",new List<Object>{releaseCol.gameObject});
        Add(release.gameObject,"CCL.Types.Proxies.Controls.BrakeCylinderReleaseButtonFeederProxy");
        T("CCL.Creator.Wizards.ControlControlsWizard").GetMethod("AddInput",BF).Invoke(null,new object[]{release.gameObject,
            Enum.ToObject(T("CCL.Creator.Wizards.ControlControlsWizard+ControlType"),7),
            Enum.ToObject(T("CCL.Creator.Wizards.ControlControlsWizard+InputType"),2),false,false});
    }

    static void BuildDoorVoltmeter(Transform external)
    {
        var needle = external.GetComponentsInChildren<Transform>(true).Single(x => x.name == "needle_battery_volts");
        var holder = Child(needle.parent, "Indicator battery volts", needle.localPosition);
        holder.rotation = needle.parent.rotation; needle.SetParent(holder, true);
        // Rear-facing cabinet dial: authored +60-degree rest, clockwise as viewed from the cab.
        var gauge = Gauge(holder, controlFrames["needle_battery_volts"], 0, 90, 0, -120);
        Set(gauge, "rotationAxis", holder.InverseTransformDirection(Vec(controlFrames["needle_battery_volts"].axis)).normalized);
        PortRead(holder.gameObject, "fiveATBattery.VOLTAGE");
    }

    static void ValidateElectrics(CarDef car, GameObject root, GameObject interior, Action<bool, string> check)
    {
        var sim = root.transform.Find("[sim]");
        var charge = Named(sim, "fiveATCharge", "CCL.Types.Proxies.Resources.ResourceContainerProxy");
        check(Get<int>(charge, "type") == 5 && Get<float>(charge, "capacity") == (car.Tender ? TenderBatteryMJ : LocoBatteryMJ), car.Id + " finite battery capacity");
        var share = charge.GetComponent(T("CCL.Types.Components.Controllers.ResourceSharerController"));
        check(Get<bool>(share, "AllowSharingToFront") == car.Tender && Get<bool>(share, "AllowSharingToRear") != car.Tender, car.Id + " battery shares only towards paired vehicle");
        if (car.Tender) return;
        var comp = Named(sim, "compressor", "CCL.Types.Proxies.Simulation.Steam.SteamCompressorDefinitionProxy");
        check(comp && Get<float>(comp, "mainReservoirVolume") == 1000 && Get<float>(comp, "activationPressureThreshold") == 8.3f, "steam compressor retains native reservoir settings");
        check(Get<float>(comp, "maxSteamConsumption") == .12f && Get<float>(comp, "pressureForMaxProduction") == 22f, "steam compressor has calibrated steam cost and pressure response");
        check(interior.GetComponentsInChildren(T("CCL.Types.Proxies.Controls.InteractableFuseFeederProxy"), true).Length == 1, "MAIN is the only live electrical breaker");
        check(interior.GetComponentsInChildren(T("CCL.Types.Proxies.Controls.ButtonProxy"), true).Length == 2, "physical ignition and brake-release buttons");
        var wipers = root.GetComponentsInChildren(T("CCL.Types.Proxies.Weather.RotaryWiperDriverProxy"), true);
        check(wipers.Length == 2 && wipers.All(x => Get<float>(x, "maxAngle") == 22f), "two correctly limited native wiper drivers");
        foreach (var w in root.GetComponentsInChildren(T("CCL.Types.Proxies.Weather.WindowProxy"), true))
        {
            var so = new SerializedObject(w);
            var renderer = so.FindProperty("visuals").GetArrayElementAtIndex(0).objectReferenceValue as MeshRenderer;
            check(renderer && renderer.GetComponent<MeshFilter>().sharedMesh.subMeshCount == 1 && renderer.name.StartsWith("Rain glass"), w.name + " weather material only affects glass");
            check(so.FindProperty("wipers").arraySize == 1 && so.FindProperty("windowEdges").arraySize == 4, w.name + " has a blade and four rain boundaries");
        }
        var order = (IList)sim.GetComponent(T(SimPrefix + "SimConnectionsDefinitionProxy")).GetType().GetField("executionOrder").GetValue(sim.GetComponent(T(SimPrefix + "SimConnectionsDefinitionProxy")));
        check(!root.GetComponentsInChildren(T(ElectricPrefix+"ElectricCompressorDefinitionProxy"),true).Any(), "no electric compressor remains");
    }
}
