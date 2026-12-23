using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    static void ValidatePrototype()
    {
        Section("Prototype validation gates");
        var failures = new List<string>();
        var details = new StringBuilder();
        int checks = 0;
        Action<bool, string> check = (ok, message) => { checks++; details.AppendLine((ok ? "PASS " : "FAIL ") + message); if (!ok) failures.Add(message); };
        foreach (var car in new[] { Loco, Tender })
        {
            carFolder = car.Folder;
            var variant = FindAsset("CustomCarVariant");
            foreach (string field in new[] { "FrontBogie", "RearBogie", "BufferType" })
                check(Get<int>(variant, field) == 10000, car.Id + " " + field + " is Custom (10000)");
            var root = PrefabUtility.LoadPrefabContents(car.Folder + "/" + car.Id + "_template.prefab");
            var extra = PrefabUtility.LoadPrefabContents(car.Folder + "/" + car.Id + "_interactables.prefab");
            GameObject interior = null;
            try
            {
                var definitions = root.GetComponentsInChildren(T("CCL.Types.Proxies.Ports.SimComponentDefinitionProxy"), true);
                var ports = new HashSet<string>(); var portRefs = new HashSet<string>(); var fuses = new HashSet<string>();
                foreach (var definition in definitions)
                {
                    string id = Get<string>(definition, "ID");
                    foreach (var tuple in new[] { ("ExposedPorts", ports), ("ExposedPortReferences", portRefs) })
                    {
                        var values = (IEnumerable)definition.GetType().GetProperty(tuple.Item1).GetValue(definition, null);
                        foreach (var value in values) tuple.Item2.Add(id + "." + value.GetType().GetField("ID").GetValue(value));
                    }
                    foreach (var value in (IEnumerable)definition.GetType().GetProperty("ExposedFuses").GetValue(definition, null))
                        fuses.Add(id + "." + value.GetType().GetField("id").GetValue(value));
                }
                details.AppendLine("PORTS " + car.Id + " " + string.Join(", ", ports.OrderBy(x => x)));
                check(definitions.Select(x => Get<string>(x, "ID")).Distinct().Count() == definitions.Length, car.Id + " simulation IDs unique");
                check(extra.GetComponentsInChildren(T("CCL.Types.Proxies.Controls.HandbrakeFeederProxy"), true).Length == 1, car.Id + " exactly one handbrake feeder");
                var panels = extra.GetComponentsInChildren<Transform>(true).Where(x => x.name.StartsWith("Openable ")).ToArray();
                check(panels.Length == (car.Tender ? 6 : 7), car.Id + " expected number of openable panels");
                ValidateServiceSockets(car, root, extra, check);
                ValidateNativeServiceAccess(car, root, check);
                ValidateAccessSafety(car,root,extra,check);
                ValidateLods(root, check); ValidateLods(extra, check);
                if(car.Tender) {
                    ValidateTenderSides(root,check);
                    var fuelMaster=root.transform.Find("[sim]/fiveATOilMaster").GetComponent(T("CCL.Types.Proxies.Controls.ExternalControlDefinitionProxy"));
                    check(Get<float>(fuelMaster,"defaultValue")==0f && Get<bool>(fuelMaster,"saveState"),
                        "cold tender master starts shut and preserves explicitly saved valve state");
                }
                foreach (var slider in extra.GetComponentsInChildren(T("CCL.Types.Proxies.Controls.PullerProxy"), true))
                {
                    var anchor = new SerializedObject(slider).FindProperty("connectionAnchor").objectReferenceValue as Transform;
                    check(slider.transform.localPosition == Vector3.zero && slider.transform.localRotation == Quaternion.identity && anchor && Get<float>(slider, "linearLimit") > 0f, slider.name + " valid closed puller pose and anchor");
                }
                if (!car.Tender)
                {
                    var whistlePrefab=AssetDatabase.LoadAssetAtPath<GameObject>(car.Folder+"/"+car.Id+"_interior.prefab");
                    var whistleControl=whistlePrefab.transform.Find("Controls/Control whistle");
                    var whistleKey=whistleControl.GetComponent(T("CCL.Types.Proxies.Controls.PhysicsForceKeyboardInputProxy"));
                    check(whistleKey && !whistleControl.GetComponent(T("CCL.Types.Proxies.Controls.MouseScrollKeyboardInputProxy")) && !whistleControl.GetComponent(T("CCL.Types.Proxies.Controls.PhysicsTorqueKeyboardInputProxy")),"whistle keyboard uses native momentary grip force, without a latched scroll target or angular torque input");
                    if(whistleKey) {
                        var action=new SerializedObject(whistleKey).FindProperty("applyAction");
                        check(action.FindPropertyRelative("name").stringValue=="HornIncremental" && !action.FindPropertyRelative("flip").boolValue,"whistle momentary keyboard action is serialized and bound to HornIncremental");
                        var whistleSpec=whistleControl.GetComponent(T("CCL.Types.Proxies.Controls.LeverProxy"));
                        check(Get<Vector3>(whistleKey,"forceVector")==WhistleKeyForceVector095(Get<Vector3>(whistleSpec,"jointAxis"),whistleControl.Find("collider").localPosition) && Get<float>(whistleSpec,"rigidbodyMass")==WhistleBodyMass095 && Get<float>(whistleSpec,"jointSpring")==WhistleReturnSpring098 && Get<float>(whistleSpec,"jointDamper")==WhistleReturnDamper098,"whistle uses the physically tested full-travel zero-return calibration at its actual grip lever arm");
                    }
                }
                if (!car.Tender)
                    foreach (string side in new[] { "R", "L" })
                    {
                        var door = panels.Single(x => x.name == "Openable door_" + side);
                        var window = door.GetComponentsInChildren<Transform>(true).SingleOrDefault(x => x.name == "cab_door_window_" + side);
                        check(window != null && !window.GetComponent(T("CCL.Types.Proxies.Controls.PullerProxy")), "fixed glass belongs to moving door " + side);
                    }
                if (!car.Tender)
                {
                    ValidateRearDoorCollision(extra, check);
                    var type = FindAsset("CustomCarType");
                    var hud = new SerializedObject(type).FindProperty("HUDLayout").objectReferenceValue;
                    check(hud != null && Get<int>(hud, "HUDType") == 1000, "custom steam HUD uses oil/atomizer slots");
                    check(Get<int>(type,"brakes.brakeValveType")==1 && Get<int>(type,"brakes.TrainBrakeCurveType")==0,"engine uses native self-lapping brake with linear pressure selection");
                    check(Convert.ToInt32(NativeField(NativeField(NativeField(hud,"CustomHUDSettings"),"Braking"),"BrakeType"))==1,"F4 uses self-lapping brake control");
                    var cabHud = NativeField(NativeField(hud,"CustomHUDSettings"),"Cab");
                    check(Convert.ToInt32(NativeField(cabHud,"BellOrWater"))==2 && Convert.ToInt32(NativeField(cabHud,"Headlights2"))==3,"F4 retains tender water and uses rear-light slot for native bell slider");
                    var ip = new SerializedObject(variant).FindProperty("interiorPrefab").objectReferenceValue as GameObject;
                    check(ip != null, "livery has an interior prefab");
                    interior = PrefabUtility.LoadPrefabContents(AssetDatabase.GetAssetPath(ip));
                    ValidateLods(interior, check);
                    ValidateFireWindow(root, interior, check);
                    ValidateFuelIndicators(interior, check);
                    foreach(string waterName in new[]{"water_column_L","water_column_R"}) {
                        var waterHolder=interior.transform.Find("Indicator "+waterName);
                        ValidateNativeWaterGlass100(waterHolder,waterName,check);
                    }
                    check(interior.GetComponentsInChildren(T("CCL.Types.Proxies.Controls.InteractablePortFeederProxy"), true).Length == 22, "22 cab port feeders; obsolete firedoor removed");
                    ValidateCabRegressions(root, extra, interior, check, details);
                    var cr = interior.GetComponent(T("CCL.Types.Proxies.Controls.LocoControlsReaderProxy"));
                    foreach (string field in new[] { "cylCock", "injector", "blower", "damper", "blowdown", "lubricator", "gearboxA", "headlightsFront", "bell" })
                        check(new SerializedObject(cr).FindProperty(field).objectReferenceValue != null, "HUD control " + field + " assigned");
                    var ir = interior.GetComponent(T("CCL.Types.Proxies.Controls.LocoIndicatorReaderProxy"));
                    foreach (string field in new[] { "speed", "steam", "chestPressure", "brakePipe", "brakeCylinder", "mainReservoir", "locoWaterLevel", "locoCoalLevel", "fireTemperature", "tenderWaterLevel", "tenderCoalLevel", "sand", "oil", "transmissionOil" })
                        check(new SerializedObject(ir).FindProperty(field).objectReferenceValue != null, "HUD indicator " + field + " assigned");
                    var sound = AssetDatabase.LoadAssetAtPath<GameObject>(car.Folder + "/" + car.Id + "_Sound.prefab");
                    var systems = sound.GetComponentsInChildren(T("CCL.Types.Components.CopyVanillaAudioSystem"), true);
                    check(systems.Length == 17, "17 retained auxiliary sound aliases; donor whistle replaced and lubricator/priming squeaks omitted");
                    var hooter = sound.transform.Find("[sim] Engine/" + OriginalWhistleRootName098);
                    check(hooter != null && hooter.GetComponent(T("CCL.Types.Proxies.Audio.LayeredAudioPortReaderProxy")) != null,
                        "original single-bell hooter has its native steam-flow reader");
                    check(!systems.Any(s => Get<int>(s, "AudioSystem") == 3100),
                        "old S282 multi-chime whistle is absent, preventing duplicate playback");
                    foreach (var s in systems)
                    {
                        int id = Get<int>(s, "AudioSystem");
                        check(s.name == "Sand" ? id == 0 : id >= 3000, "sound selection " + s.name + "=" + id);
                    }
                    ValidatePortReaders(sound, ports, check);
                    var externalCopy = Object.Instantiate(extra, interior.transform);
                    externalCopy.transform.localPosition = Vector3.zero;
                    SweepControls(interior, check, details);
                    Object.DestroyImmediate(externalCopy);
                    ValidatePortReaders(interior, ports, check);
                    foreach (string field in new[] { "steam", "chestPressure", "brakePipe", "brakeCylinder", "mainReservoir" })
                    {
                        var gauge = new SerializedObject(ir).FindProperty(field).objectReferenceValue;
                        check(Mathf.Approximately(Get<float>(gauge, "minValue"), 1f), field + " gauge zero corresponds to atmospheric pressure");
                    }
                }
                ValidatePortReaders(root, ports, check);
                foreach (var obj in new[] { root, extra, interior }.Where(x => x != null))
                {
                    ValidateDeclaredIds(obj, ports, fuses, check);
                    check(obj.GetComponentsInChildren<Component>(true).All(x => x != null), obj.name + " no missing scripts");
                    foreach (var c in obj.GetComponentsInChildren<Component>(true).Where(x => x != null && x.GetType().Namespace != null && x.GetType().Namespace.StartsWith("CCL")))
                    {
                        var it = new SerializedObject(c).GetIterator();
                        while (it.Next(true)) if (it.propertyType == SerializedPropertyType.ObjectReference && it.objectReferenceValue == null && it.objectReferenceInstanceIDValue != 0)
                            check(false, obj.name + "/" + c.name + " broken reference " + it.propertyPath);
                    }
                }
                var sim = root.GetComponentInChildren(T("CCL.Types.Proxies.Ports.SimConnectionsDefinitionProxy"), true);
                var so = new SerializedObject(sim);
                var order = so.FindProperty("executionOrder");
                var listed = new HashSet<Object>();
                for (int i = 0; i < order.arraySize; i++) listed.Add(order.GetArrayElementAtIndex(i).objectReferenceValue);
                check(!listed.Contains(null) && listed.Count == definitions.Length && order.arraySize == definitions.Length, car.Id + " execution order covers every definition exactly once");
                var refs = so.FindProperty("portReferenceConnections");
                var referenceMap = new Dictionary<string, string>();
                for (int i = 0; i < refs.arraySize; i++)
                {
                    var r = refs.GetArrayElementAtIndex(i);
                    string reference = r.FindPropertyRelative("portReferenceId").stringValue, port = r.FindPropertyRelative("portId").stringValue;
                    check(portRefs.Contains(reference) && ports.Contains(port), car.Id + " connection " + reference + " <- " + port);
                    check(!referenceMap.ContainsKey(reference), car.Id + " reference assigned once: " + reference);
                    referenceMap[reference] = port;
                }
                ValidateOilSystem(car, root, referenceMap, check);
                ValidateFeedback(car, root, extra, interior, check, details);
                ValidateClimbing(car, root, check, details);
                ValidateElectrics(car, root, interior, check);
                ValidatePhysics(car, root, referenceMap, check);
                ValidateParticleImport(root,check);
            }
            finally
            {
                if (interior) PrefabUtility.UnloadPrefabContents(interior);
                PrefabUtility.UnloadPrefabContents(extra); PrefabUtility.UnloadPrefabContents(root);
            }
        }
        details.AppendLine("TOTAL " + checks + " checks; " + failures.Count + " failures");
        File.WriteAllText(Path.Combine(outDir, "validation.txt"), details.ToString());
        Line("validation: " + checks + " checks; " + failures.Count + " failures");
        if (failures.Count > 0) throw new InvalidOperationException("Validation failed: " + string.Join("; ", failures));
    }

    static void ValidateDeclaredIds(GameObject obj, HashSet<string> ports, HashSet<string> fuses, Action<bool, string> check)
    {
        foreach (var component in obj.GetComponentsInChildren<Component>(true).Where(x => x != null))
            foreach (var kind in new[] { ("ExposedPortIdFields", ports), ("ExposedFuseIdFields", fuses) })
            {
                var property = component.GetType().GetProperty(kind.Item1);
                if (property == null) continue;
                foreach (var field in (IEnumerable)property.GetValue(component, null))
                {
                    var ids = (string[])field.GetType().GetField("AssignedIds").GetValue(field);
                    bool required = (bool)field.GetType().GetField("Required").GetValue(field);
                    var label = component.name + "/" + field.GetType().GetField("FieldName").GetValue(field);
                    // DamageController declares arrays for powertrain types this car may not have.
                    bool emptyDamageArray = component.GetType().Name == "DamageControllerProxy" && ids.Length == 0;
                    check((emptyDamageArray || !required || ids.Length > 0) && ids.All(kind.Item2.Contains), label + " declared references resolve");
                }
            }
    }

    static void ValidateOilSystem(CarDef car, GameObject root, Dictionary<string, string> refs, Action<bool, string> check)
    {
        var sim = root.transform.Find("[sim]");
        if (car.Tender)
        {
            var fuel = Named(sim, "coal", "CCL.Types.Proxies.Resources.ResourceContainerProxy");
            check(Get<int>(fuel, "type") == 1 && Mathf.Approximately(Get<float>(fuel, "capacity"), FuelLitres), "tender stores Fuel in litres");
            var providers = root.GetComponentsInChildren(T(SimPrefix + "BroadcastPortValueProviderProxy"), true);
            check(providers.Any(x => Get<string>(x, "connectionTag") == "TENDER_COAL_AMOUNT" && Get<string>(x, "providerPortId") == "coal.AMOUNT" && Get<int>(x, "connection") == 0), "tender sends actual fuel amount, not capacity");
            var consumers = root.GetComponentsInChildren(T(SimPrefix + "BroadcastPortValueConsumerProxy"), true);
            check(consumers.Any(x => Get<string>(x, "connectionTag") == "TENDER_COAL_CONSUME" && Get<string>(x, "consumerPortId") == "coal.CONSUME_EXT_IN" && Get<bool>(x, "propagateConsumerValueChangeBackToProvider") && Get<int>(x, "connection") == 0), "tender receives fuel consumption with back propagation");
            check(root.transform.Cast<Transform>().Count(x => x.name == "[fuel de2]") == 2, "two native diesel hose sockets");
            check(!root.GetComponentsInChildren(T("CCL.Types.Proxies.Resources.LocoResourceReceiverProxy"), true).Any(x => Get<int>(x, "resourceType") == 21), "no coal tower receiver on fuel tender");
            check(Get<float>(fuel.GetComponent(T("CCL.Types.Proxies.Controllers.CoalPileSimControllerProxy")), "coalChunkMass") == 0f, "obsolete shovel fuel path is disabled; startup fuel is metered");
        }
        else
        {
            check(refs["oilBurner.COAL_AMOUNT"] == "fiveATMainFuelAvailable.MUL_OUT" && refs["fiveATMainFuelAvailable.B"] == "tenderCoal.AMOUNT" && refs["oilBurner.COAL_CONSUMPTION"] == "tenderCoal.CONSUME_EXT_IN", "burner withdraws from coupled tender through a hard fuel-isolation gate");
            var burner = Named(sim, "oilBurner", "CCL.Types.Components.Simulation.SteamMechanicalStokerDefinition");
            var firebox = root.GetComponentInChildren(T("CCL.Types.Proxies.Controllers.FireboxSimControllerProxy"), true);
            check(Mathf.Approximately(Get<float>(burner, "FireboxCoalConsumptionMultiplier"), Get<float>(firebox, "coalConsumptionMultiplier")), "burner and priming firebox multipliers match");
            check(Get<float>(burner, "MaxWorkingPressure") > 2f && refs["oilBurner.STEAM_PRESSURE"] == "atomizer.OUT" && refs["atomizer.IN"] == "fiveATAtomisingPressure.MUL_OUT", "main atomiser reads actual boiler pressure through steam valve");
            check(Get<float>(burner, "MaxSteamConsumption") == 0f && refs["fiveATSteamTotal.P1"] == "fiveATAtomiserSteamFlow.MUL_OUT" && Get<float>(burner, "SmoothTime") == 0f, "separate atomiser valve consumes steam once and fuel closes without a smoothed tail");
            var bridge = Named(sim, "tenderCoal", SimPrefix + "ConfigurablePortsDefinitionProxy");
            var ports = new SerializedObject(bridge).FindProperty("Ports");
            check(ports.arraySize == 4 && Enumerable.Range(0, ports.arraySize).All(i => ports.GetArrayElementAtIndex(i).FindPropertyRelative("Port.valueType").intValue == 200), "all four tender fuel bridge ports use FUEL");
            var consumers = bridge.GetComponents(T(SimPrefix + "BroadcastPortValueConsumerProxy"));
            check(consumers.Any(x => Get<string>(x, "consumerPortId") == "tenderCoal.AMOUNT" && Get<string>(x, "connectionTag") == "TENDER_COAL_AMOUNT" && Get<float>(x, "disconnectedValue") == 0f && Get<int>(x, "connection") == 1), "disconnected engine sees zero tender fuel");
            var order = (IList)sim.GetComponent(T(SimPrefix + "SimConnectionsDefinitionProxy")).GetType().GetField("executionOrder").GetValue(sim.GetComponent(T(SimPrefix + "SimConnectionsDefinitionProxy")));
            check(order.IndexOf(burner) < order.IndexOf(Named(sim, "firebox", "CCL.Types.Proxies.Simulation.Steam.FireboxDefinitionProxy")), "burner ticks before firebox");
        }
    }

    static void ValidatePortReaders(GameObject root, HashSet<string> ports, Action<bool, string> check)
    {
        foreach (var c in root.GetComponentsInChildren<Component>(true).Where(x => x != null && new[] { "IndicatorPortReaderProxy", "InteractablePortFeederProxy", "AnimatorPortReaderProxy", "CopyVanillaAudioSystem" }.Contains(x.GetType().Name)))
        {
            var so = new SerializedObject(c);
            foreach (string name in new[] { "portId", "indicatorRangeScalerPortId", "PortId1", "PortId2" })
            {
                var p = so.FindProperty(name);
                if (p != null && !string.IsNullOrEmpty(p.stringValue)) check(ports.Contains(p.stringValue), c.name + " resolves " + p.stringValue);
            }
        }
    }

    static void SweepControls(GameObject root, Action<bool, string> check, StringBuilder details)
    {
        var levers = root.GetComponentsInChildren(T("CCL.Types.Proxies.Controls.LeverProxy"), true)
            .Where(x => !x.name.StartsWith("Openable ")).ToArray();
        Physics.SyncTransforms();
        foreach (var lever in levers)
        {
            var tr = lever.transform;
            var col = tr.Find("collider").GetComponent<BoxCollider>();
            var axis = tr.TransformDirection(Get<Vector3>(lever, "jointAxis"));
            float min = Get<float>(lever, "jointLimitMin"), max = Get<float>(lever, "jointLimitMax");
            var hit = new HashSet<string>();
            foreach (var other in levers.Where(x => x != lever))
            {
                var otherCol = other.transform.Find("collider").GetComponent<BoxCollider>();
                for (int step = 0; step <= 24; step++)
                {
                    var rotation = Quaternion.AngleAxis(Mathf.Lerp(min, max, step / 24f), axis);
                    var pos = tr.position + rotation * (col.transform.position - tr.position);
                    if (Physics.ComputePenetration(col, pos, rotation * col.transform.rotation, otherCol, otherCol.transform.position, otherCol.transform.rotation, out _, out float depth) && depth > 0.002f) hit.Add(other.name);
                }
            }
            check(hit.Count == 0, lever.name + " collider sweep clear" + (hit.Count == 0 ? "" : " (" + string.Join(", ", hit) + ")"));
        }
    }
}
