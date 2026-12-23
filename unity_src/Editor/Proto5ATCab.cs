using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    // LLW's light native whistle body/spring, with damping adapted to the 5AT
    // grip's 260-mm lever arm. Tested at DV's enforced 1/60-s physics cadence.
    const float WhistleKeyForce095 = .1f, WhistleBodyMass095 = .005f,
        WhistleReturnSpring098 = 500f, WhistleReturnDamper098 = .1f;

    static Vector3 WhistleKeyForceVector095(Vector3 axis, Vector3 gripCentre)
    {
        Vector3 direction = Vector3.Cross(axis, Vector3.ProjectOnPlane(gripCentre, axis));
        if (direction.sqrMagnitude < .000001f)
            throw new InvalidOperationException("Whistle keyboard needs the actual offset grip lever arm.");
        return direction.normalized * WhistleKeyForce095;
    }
    [Serializable] class FrameData { public string name, parent; public float[] position, axis, linearAxis; }
    [Serializable] class FramesFile { public FrameData[] frames; }
    [Serializable] class ControlShape { public string name, @object, kind; public float[] travel; public int notches; }
    [Serializable] class ControlData : ControlShape { public ControlShape proxy; }
    [Serializable] class ControlsFile { public ControlData[] controls, animated; }
    static Dictionary<string, FrameData> controlFrames;
    static Vector3 Vec(float[] v) => new Vector3(v[0], v[1], v[2]);

    static void BuildCabFoundation(CarDef car)
    {
        Section(car.Name + ": cab/handbrake foundation");
        controlFrames = JsonUtility.FromJson<FramesFile>(File.ReadAllText(OutPath("export/control_frames.json"))).frames.ToDictionary(x => x.name);
        string folder = car.Folder, path = folder + "/" + car.Id + "_template.prefab";
        var exterior = PrefabUtility.LoadPrefabContents(path);
        var external = PrefabUtility.LoadPrefabContents(folder + "/" + car.Id + "_interactables.prefab");
        var interior = car.Tender ? null : new GameObject(car.Id + "_interior");
        try
        {
            // Wizard brake markers are replaced with stock wheels at runtime.
            // This car has its own handbrake, so discard the whole donor fitting set.
            foreach (var marker in external.transform.Cast<Transform>().Where(x => x.name.StartsWith("[brake ")).ToArray())
                Object.DestroyImmediate(marker.gameObject);
            var data = JsonUtility.FromJson<ControlsFile>(File.ReadAllText(OutPath("renders/finish_v1/" + (car.Tender ? "tender.json" : "controls.json"))));
            if(!car.Tender)RelocateFiringFrames();
            var body = exterior.transform.Find("Model/5AT/" + (car.Tender ? "tender" : "engine"));
            var hand = data.controls.First(x => x.name.EndsWith("handbrake"));
            CreateControl(external.transform, body, hand, car, null, 6, false, false, true);
            if (car.Tender)
                CreateControl(external.transform, body, data.controls.Single(x => x.name == "oil_master"), car, "fiveATOilMaster.EXT_IN", -1, false, false, false);
            if (!car.Tender) BuildRodOilCups(exterior, external, body);
            if (!car.Tender)
            {
                var manager = Add(interior, "CCL.Types.Proxies.Controls.InteriorControlsManagerProxy");
                Set(manager, "electricsFuseAffectsIndicators", false); // mechanical steam/air gauges work with MAIN off
                var controls = Add(interior, "CCL.Types.Proxies.Controls.LocoControlsReaderProxy");
                var indicators = Add(interior, "CCL.Types.Proxies.Controls.LocoIndicatorReaderProxy");
                var parent = Child(interior.transform, "Controls", Vector3.zero);
                RelocateCompressorValve(body, data);
                RespaceWallSwitches(body);
                var maps = new[] {
                    ("regulator", "throttle.EXT_IN", 0, "", false),
                    ("reverser", "reverser.CONTROL_EXT_IN", 1, "", false),
                    ("train_brake", "brake.EXT_IN", 2, "", false),
                    ("independent_brake", "indBrake.EXT_IN", 3, "", false),
                    ("brake_cutout", "brakeCutout.EXT_IN", 5, "", false),
                    ("whistle", "whistle.EXT_IN", 14, "", true),
                    ("cylinder_cocks", "cylinderCock.EXT_IN", 22, "cylCock", false),
                    ("sander", "sander.CONTROL_EXT_IN", 13, "", false),
                    ("blower", "blower.EXT_IN", 19, "blower", false),
                    ("feed_pump", "injector.EXT_IN", 17, "injector", false),
                    ("lubricator", "lubricatorControl.EXT_IN", 25, "lubricator", false),
                    ("dynamo", "dynamoControl.EXT_IN", 24, "", false),
                    ("compressor", "compressorControl.EXT_IN", 23, "", false),
                    ("damper", "damper.EXT_IN", 20, "damper", false),
                    ("blowdown", "blowdown.EXT_IN", 18, "blowdown", false),
                    ("oil_burner", "oilValve.EXT_IN", 4, "", false),
                    ("atomiser", "atomizerValve.EXT_IN", 8, "gearboxA", false)
                };
                foreach (var map in maps)
                {
                    var d = data.controls.First(x => x.name == map.Item1);
                    var go = CreateControl(parent, body, d, car, map.Item2, map.Item3, map.Item5, false, false);
                    if (map.Item4.Length > 0) Set(controls, map.Item4, go);
                }
                BuildElectricalControls(car, interior, body, data, controls);
                BuildCabIndicators(interior, body, indicators, car);
                BuildFuelIndicators(interior);
                BuildAncillaryIndicators(interior);
                BuildFireWindow(interior);
                var prefab = PrefabUtility.SaveAsPrefabAsset(interior, folder + "/" + car.Id + "_interior.prefab");
                carFolder = folder;
                Set(FindAsset("CustomCarVariant"), "interiorPrefab", prefab);
                // Render-only duplicates appear when the runtime interior is unloaded.
                Kill(exterior.transform.Find("[interior LOD]"));
                var lod = Object.Instantiate(interior, exterior.transform); lod.name = "[interior LOD]";
                foreach (var comp in lod.GetComponentsInChildren<Component>(true).Where(x => x != null && !(x is Transform) && !(x is MeshFilter) && !(x is MeshRenderer) && !KeepWaterGlassBinding100(x)).ToArray())
                    Object.DestroyImmediate(comp);
                foreach (var renderer in lod.GetComponentsInChildren<MeshRenderer>())
                    renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                Line("cab: 23 port feeders, four electrical fuse feeders, physical cab/tender handbrakes and live gauges/HUD");
            }
            BuildOpenables(car, body, external.transform, data);
            if (!car.Tender) BuildDoorVoltmeter(external.transform);
            PrefabUtility.SaveAsPrefabAsset(exterior, path);
            PrefabUtility.SaveAsPrefabAsset(external, folder + "/" + car.Id + "_interactables.prefab");
        }
        finally
        {
            if (interior) Object.DestroyImmediate(interior);
            PrefabUtility.UnloadPrefabContents(exterior);
            PrefabUtility.UnloadPrefabContents(external);
        }
    }

    // cp92: the compressor is steam-driven, so its control is a steam isolating
    // handwheel on the top manifold beside LUBRICATOR and DYNAMO, not the old
    // electrical wall switch. Keep the ctl_compressor name (LODs, checks, saves);
    // replace its geometry with a copy of the lubricator wheel 260 mm to the left.
    static readonly Vector3 CompressorValveShift = new Vector3(-.26f, 0, 0);
    static void RelocateCompressorValve(Transform body, ControlsFile data)
    {
        var comp = data.controls.Single(x => x.name == "compressor");
        var lub = data.controls.Single(x => x.name == "lubricator");
        var parts = body.GetComponentsInChildren<Transform>(true);
        var oldVisual = parts.Single(x => x.name == comp.@object);
        var wheel = parts.Single(x => x.name == lub.@object);
        var copy = Object.Instantiate(wheel.gameObject, wheel.parent).transform;
        copy.SetPositionAndRotation(wheel.position + CompressorValveShift, wheel.rotation);
        copy.localScale = wheel.localScale;
        Object.DestroyImmediate(oldVisual.gameObject);
        copy.name = comp.@object;
        var frame = controlFrames[lub.@object];
        var position = Vec(frame.position) + CompressorValveShift;
        controlFrames[comp.@object] = new FrameData { name = comp.@object, parent = frame.parent,
            position = new[] { position.x, position.y, position.z }, axis = frame.axis, linearAxis = frame.linearAxis };
        comp.kind = lub.kind; comp.travel = lub.travel; comp.notches = lub.notches; comp.proxy = lub.proxy;
        Line("Compressor control: steam isolating handwheel on the top manifold at " + V(position) + " (was the electrical wall switch)");
    }

    // cp92: with the compressor moved to the manifold, the four remaining wall
    // switches are spread evenly along the switch panel so one row of labels fits beneath.
    // Matching label anchors are literal values in Proto5ATBurnerLabels.cs (static init order).
    static readonly float[] WallSwitchZ = { -4.030f, -3.910f, -3.790f, -3.670f };
    static void RespaceWallSwitches(Transform body)
    {
        var parts = body.GetComponentsInChildren<Transform>(true);
        string[] names = { "ctl_headlight_front", "ctl_cab_light", "ctl_warning_buzzer", "ctl_wipers" };
        for (int i = 0; i < names.Length; i++)
        {
            var frame = controlFrames[names[i]];
            float dz = WallSwitchZ[i] - frame.position[2];
            frame.position = new[] { frame.position[0], frame.position[1], WallSwitchZ[i] };
            var visual = parts.Single(x => x.name == names[i]);
            visual.position += new Vector3(0, 0, dz);
        }
        Line("Wall switches respaced to z " + string.Join(", ", WallSwitchZ.Select(z => z.ToString("F3"))) + " (labels in one row beneath)");
    }

    static Transform MoveVisual(Transform body, string name, Transform dest, CarDef car, bool wrapper)
    {
        var src = body.GetComponentsInChildren<Transform>(true).FirstOrDefault(x => x.name == name);
        if (!src) throw new InvalidOperationException("Missing model part: " + name);
        // Copy across preview scenes; then remove the source to avoid a frozen duplicate.
        var copy = Object.Instantiate(src.gameObject, dest).transform;
        copy.name = name; copy.SetPositionAndRotation(src.position, src.rotation); copy.localScale = src.lossyScale;
        Object.DestroyImmediate(src.gameObject);
        if (!wrapper) return copy;
        var holder = Child(dest, "Indicator " + name, copy.position);
        copy.SetParent(holder, true);
        return holder;
    }

    static GameObject CreateControl(Transform parent, Transform body, ControlData data, CarDef car,
        string port, int keyboard, bool springReturn, bool hidden, bool handbrake)
    {
        var frame = controlFrames[data.@object];
        var t = Child(parent, "Control " + data.name, Vec(frame.position) - car.Origin);
        
        var axis = Vec(frame.axis).normalized;
        bool binary = data.kind == "switch" || data.name == "cab_light" || data.name == "battery_breaker" || data.name.StartsWith("fuse_") || data.name == "compressor" || data.name == "cylinder_cocks" || data.name == "lubricator" || data.name == "warning_buzzer" || data.name == "dynamo" || data.name == "sander";
        if (springReturn) binary = false;
        bool screw = data.kind == "wheel" && !handbrake && !binary;
        float low = data.travel[0], high = data.travel[1];
        // Retain the lubricator wheel as a quarter-turn, two-position isolator.
        if (data.name == "lubricator" || data.name == "dynamo" || data.name == "compressor") { low = 0; high = 90; }
        if (high < low) { axis = -axis; low = -low; high = -high; }
        if(data.name=="headlight_front")axis=-axis; // Physical forward throw selects positive/front decoder positions.
        if(data.name=="brake_cutout")axis=-axis; // cp92: swing away from the brake stand instead of into it.
        if (screw) t.rotation = Quaternion.FromToRotation(Vector3.forward, axis);
        var visual = MoveVisual(body, data.@object, t, car, false);
        var points = visual.GetComponentsInChildren<MeshFilter>().SelectMany(m => m.sharedMesh.vertices.Select(v => t.InverseTransformPoint(m.transform.TransformPoint(v)))).ToArray();
        var localAxis = t.InverseTransformDirection(axis);
        Func<Vector3,float> arm = p => Vector3.ProjectOnPlane(p, localAxis).magnitude;
        float far = points.Max(arm);
        var end = screw || binary ? points : points.Where(p => arm(p) > far - .06f).ToArray();
        var grip = new Bounds(end[0], Vector3.zero); foreach (var point in end) grip.Encapsulate(point);
        var col = Child(t, "collider", grip.center);
        col.gameObject.AddComponent<BoxCollider>().size = Vector3.Max(grip.size, Vector3.one * .035f);
        Component spec;
        if (handbrake)
        {
            // Handbrakes are continuous native wheels. A stepped lever makes
            // every VR movement fight a 21-position holding spring.
            spec = Add(t.gameObject,"CCL.Types.Proxies.Controls.WheelProxy");
            Set(spec,"jointAxis",localAxis); Set(spec,"useLimits",true);
            Set(spec,"jointLimitMin",low); Set(spec,"jointLimitMax",high);
            Set(spec,"mass",1f); Set(spec,"angularDrag",1f);
            Set(spec,"useSpring",false); Set(spec,"jointSpring",5f); Set(spec,"springDamper",2f);
            Set(spec,"invertDirection",false); Set(spec,"scrollWheelHoverScroll",1f);
            Set(spec,"rotatorMaxForceMagnitude",.1f); Set(spec,"useHaptics",false);
        }
        else if (screw)
        {
            spec = Add(t.gameObject, "CCL.Types.Components.Controls.Screw");
            Set(spec,"Revolutions", Mathf.RoundToInt((high-low)/360)); Set(spec,"InvertDirection",false); Set(spec,"Travel",0f);
            // CCL 3.1.9 calls IsGrabbed from base Awake before ScrewNonVR creates
            // its grab handler when ZeroCenterOfMass is enabled. Use collider CoM.
            Set(spec,"Mass",.3f); Set(spec,"AngularDrag",2f); Set(spec,"ZeroCenterOfMass",false);
            Set(spec,"Spring",5f); Set(spec,"Damper",.15f); Set(spec,"ScrollWheelHoverScroll",.04f);
            Set(spec,"RotatorMaxForceMagnitude",.3f); Set(spec,"RotatorForceMultiplier",1f);
        }
        else if (binary)
        {
            spec = Add(t.gameObject,"CCL.Types.Proxies.Controls.ToggleSwitchProxy");
            Set(spec,"jointAxis",localAxis);
            // Breaker meshes are drawn in their ON position except the main isolator.
            bool fuse = data.name.StartsWith("fuse_");
            Set(spec,"jointLimitMin",fuse ? high : low); Set(spec,"jointLimitMax",fuse ? low : high);
        }
        else
        {
            if (high-low>354 || low < -177 || high>177) throw new InvalidOperationException("Unsafe lever " + data.name);
            spec=Add(t.gameObject,"CCL.Types.Proxies.Controls.LeverProxy");
            Set(spec,"jointAxis",localAxis); Set(spec,"useLimits",true);
            Set(spec,"jointLimitMin",low); Set(spec,"jointLimitMax",high);
            Set(spec,"useSteppedJoint",!springReturn); Set(spec,"steppedValueUpdate",!springReturn);
            Set(spec,"notches",data.notches>0 ? data.notches : handbrake ? 21 : 11);
            Set(spec,"useSpring",true); Set(spec,"jointSpring",springReturn ? WhistleReturnSpring098 : 30f); Set(spec,"jointDamper",springReturn ? WhistleReturnDamper098 : .5f);
            Set(spec,"rigidbodyMass",springReturn ? WhistleBodyMass095 : .5f); Set(spec,"rigidbodyDrag",0f); Set(spec,"rigidbodyAngularDrag",0f);
            Set(spec,"scrollWheelHoverScroll",springReturn ? high-low : 1f); Set(spec,"scrollWheelSpring",springReturn ? 30f : 0f);
            Set(spec,"pullingForceMultiplier",2f);
        }
        Set(spec,"colliderGameObjects",new List<Object>{col.gameObject});
        if(data.name=="regulator"||data.name=="reverser") {
            var names=Add(t.gameObject,"CCL.Types.Proxies.Controls.PercentageControlNamesProxy");
            Set(names,"minMaxPercentages",data.name=="reverser"?new Vector2(-100,100):new Vector2(0,100));
        }
        var area=Object.Instantiate(col.gameObject,t); area.name="Interaction " + data.name;
        area.GetComponent<BoxCollider>().isTrigger=true; area.SetActive(false);
        Set(spec,"nonVrStaticInteractionArea",Add(area,"CCL.Types.Proxies.Controls.StaticInteractionAreaProxy"));
        if (!screw && !binary && !handbrake) Set(spec,"interactionPoint",area.transform);
        if (port!=null) Set(Add(t.gameObject,"CCL.Types.Proxies.Controls.InteractablePortFeederProxy"),"portId",port);
        if (handbrake) Add(t.gameObject,"CCL.Types.Proxies.Controls.HandbrakeFeederProxy");
        if (keyboard>=0) {
            if (data.name=="whistle") {
                // Pull at the real grip CoM with the existing native linear-force
                // keyboard input. Direct torque failed to hold full application
                // with this responsive light body; the native grip pull did.
                // No positive target is latched; key release leaves the native
                // spring free to return to zero without the scroll release timer.
                var input=Add(t.gameObject,"CCL.Types.Proxies.Controls.PhysicsForceKeyboardInputProxy");
                Set(input,"forceVector",WhistleKeyForceVector095(Get<Vector3>(spec,"jointAxis"),grip.center));
                SetField(input,"applyAction",Activator.CreateInstance(T("CCL.Types.Proxies.Controls.AKeyboardInputProxy+ActionReference"),new object[]{"HornIncremental",false}));
                input.GetType().GetMethod("OnValidate").Invoke(input,null);
                Line("Whistle feel: native 0.1-N grip pull, 0.005-kg body, 500 spring / 0.1 damping; native zero-neutral and 30-degree throw retained.");
            }
            else T("CCL.Creator.Wizards.ControlControlsWizard").GetMethod("AddInput",BF).Invoke(null,new object[]{t.gameObject,
                Enum.ToObject(T("CCL.Creator.Wizards.ControlControlsWizard+ControlType"),keyboard),
                Enum.ToObject(T("CCL.Creator.Wizards.ControlControlsWizard+InputType"),binary ? 4 : 0),!springReturn,false});
        }
        Line($"  {data.name}: {spec.GetType().Name}, physical collider on visible control; {port ?? "handbrake"}");
        return t.gameObject;
    }

    static Component Gauge(Transform holder, FrameData frame, float min, float max, float a0 = 0, float a1 = 270)
    {
        var gauge = Add(holder.gameObject, "CCL.Types.Proxies.Indicators.IndicatorGaugeProxy");
        Set(gauge, "needle", holder); Set(gauge, "rotationAxis", Vec(frame.axis).normalized);
        Set(gauge, "minValue", min); Set(gauge, "maxValue", max); Set(gauge, "minAngle", a0); Set(gauge, "maxAngle", a1);
        return gauge;
    }
    static void PortRead(GameObject obj, string port, string range = "")
    {
        var reader = Add(obj, "CCL.Types.Proxies.Indicators.IndicatorPortReaderProxy");
        Set(reader, "portId", port); Set(reader, "valueMultiplier", 1f);
        if (range.Length > 0) Set(reader, "indicatorRangeScalerPortId", range);
    }
    static void BuildCabIndicators(GameObject interior, Transform body, Component reader, CarDef car)
    {
        var temperature = MoveVisual(body, "needle_steam_temp", interior.transform, car, true);
        Gauge(temperature, controlFrames["needle_steam_temp"], 0, 500);
        PortRead(temperature.gameObject, "boiler.TEMPERATURE");
        foreach (var row in new[] {
            ("needle_boiler_pressure", "steam", "boiler.PRESSURE", 24.132f, ""),
            ("needle_steam_chest", "chestPressure", "steamEngine.STEAM_CHEST_PRESSURE", 24.132f, ""),
            ("needle_speedometer", "speed", "traction.WHEEL_SPEED_KMH_EXT_IN", 200f, ""),
            ("needle_brake_duplex", "brakePipe", "", 10f, "IndicatorBrakePipeReaderProxy"),
            ("needle_brake_cylinder", "brakeCylinder", "", 6f, "IndicatorBrakeCylinderReaderProxy")
        })
        {
            var needle = MoveVisual(body, row.Item1, interior.transform, car, true);
            // Native steam/brake pressure values are absolute bar. The drawn dials read gauge pressure.
            float atmosphere = row.Item2 == "speed" ? 0f : 1f;
            var gauge = Gauge(needle, controlFrames[row.Item1], atmosphere, row.Item4 + atmosphere);
            if (row.Item3.Length > 0) PortRead(needle.gameObject, row.Item3);
            else Add(needle.gameObject, "CCL.Types.Proxies.Indicators." + row.Item5);
            Set(reader, row.Item2, gauge);
        }
        // Duplex dial: a second needle is required to distinguish reservoir from pipe.
        var fuelNeedle = MoveVisual(body, "needle_oil_level", interior.transform, car, true);
        Gauge(fuelNeedle, controlFrames["needle_oil_level"], 0, 1);
        PortRead(fuelNeedle.gameObject, "tenderCoal.NORMALIZED");
        var pipe = interior.transform.Find("Indicator needle_brake_duplex");
        var main = Child(interior.transform, "Indicator main reservoir", pipe.localPosition + new Vector3(0, 0, -0.004f));
        var second = Object.Instantiate(pipe.GetChild(0).gameObject, main); second.name = "needle_main_reservoir";
        var reservoir = Gauge(main, controlFrames["needle_brake_duplex"], 1, 11);
        var dark = AssetDatabase.LoadAssetAtPath<Material>("Assets/5AT/Models/Materials/cast_iron.mat");
        foreach (var mr in second.GetComponentsInChildren<MeshRenderer>()) mr.sharedMaterials = mr.sharedMaterials.Select(_ => dark).ToArray();
        Add(main.gameObject, "CCL.Types.Proxies.Indicators.IndicatorBrakeReservoirReaderProxy"); Set(reader, "mainReservoir", reservoir);
        foreach (string name in new[] { "water_column_L", "water_column_R" })
        {
            var water = MoveVisual(body, name, interior.transform, car, true);
            var indicator = BuildNativeWaterGlass100(water, body, name);
            if (name.EndsWith("L")) Set(reader, "locoWaterLevel", indicator);
        }
        foreach (var row in new[] {
            ("fireTemperature", "firebox.TEMPERATURE", "", 2000f),
            ("locoCoalLevel", "firebox.COAL_LEVEL_NORMALIZED", "", 1f),
            ("tenderWaterLevel", "tenderWater.NORMALIZED", "tenderWater.CAPACITY", 1f),
            ("tenderCoalLevel", "tenderCoal.NORMALIZED", "tenderCoal.CAPACITY", 1f),
            ("sand", "sand.NORMALIZED", "sand.CAPACITY", 1f),
            ("oil", "oil.NORMALIZED", "oil.CAPACITY", 1f),
            ("battery", "fiveATCharge.NORMALIZED", "fiveATCharge.CAPACITY", 1f),
            ("voltage", "fiveATBattery.VOLTAGE", "", 90f),
            ("transmissionOil", "lubricator.LUBRICATION_NORMALIZED", "", 1f)
        })
        {
            var obj = Child(interior.transform, "HUD " + row.Item1, Vector3.zero);
            var dummy = Child(obj, "value", Vector3.zero);
            var scale = Add(obj.gameObject, "CCL.Types.Proxies.Indicators.IndicatorScalerProxy");
            Set(scale, "indicatorToScale", dummy); Set(scale, "minValue", 0f); Set(scale, "maxValue", row.Item4);
            Set(scale, "startScale", Vector3.one); Set(scale, "endScale", Vector3.one); Set(scale, "scaleFromModel", false);
            PortRead(obj.gameObject, row.Item2, row.Item3); Set(reader, row.Item1, scale);
        }
    }
}
