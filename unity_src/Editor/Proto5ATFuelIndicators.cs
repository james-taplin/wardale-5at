using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    const string FuelFlowPort = "fiveATFuelFlow.MUL_OUT";
    const string FuelCutPort = "fiveATFuelCutSignal.OUTPUT";
    const string FuelCutStatePort = "fiveATFuelCutState.OUT";
    static void BuildFuelInstrumentSignals(Transform sim, Component conn)
    {
        PhysicsAffine(sim, conn, "fiveATFuelCutState", "fiveATOilSupply.MASTER", -1, 1);
        Ports(sim, "fiveATFuelMeter", ("ZERO", 3, 100, 0), ("ONE", 3, 100, 1));
        // CCL exposes the smoothed metering rate, not a delta-time-normalized
        // measured transfer. This dial explicitly reads METERED FEED.
        var available = PhysicsAffine(sim, conn, "fiveATFuelAvailable", "tenderCoal.AMOUNT", 1000, 0);
        available = PhysicsFunction(sim, conn, "fiveATFuelAvailableLimit", 1, available, "fiveATFuelMeter.ONE");
        available = PhysicsFunction(sim, conn, "fiveATFuelAvailablePositive", 0, available, "fiveATFuelMeter.ZERO");
        var rate = PhysicsAffine(sim, conn, "fiveATFuelMeterRate", "oilBurner.STOKING_NORMALIZED", RatedFuelLitresPerSecond * 60, 0);
        NativeProduct(sim, conn, "fiveATFuelFlow", rate, available);
    }
    static Material FuelFaceMaterial(string name)
    {
        string path = "Assets/5AT/Textures/" + name + ".png";
        File.Copy(OutPath("textures/" + name + ".png"), Path.Combine(Application.dataPath, "5AT/Textures/" + name + ".png"), true);
        AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
        var texture = SurfaceTexture(name, true, false, name == "5AT_fuel_flow" ? 1024 : 512);
        var material = new Material(Shader.Find("5AT/Dry Interior")) { name = name, mainTexture = texture, color = Color.white };
        material.SetFloat("_Metallic", 0); material.SetFloat("_Glossiness", .22f);
        AssetDatabase.CreateAsset(material, Work + "/" + name + ".mat");
        return material;
    }
    static Mesh FuelFlatMesh(string name, Vector3[] vertices, int[] triangles, Vector2[] uv = null)
    {
        var mesh = new Mesh { name = name, vertices = vertices, triangles = triangles };
        if (uv != null) mesh.uv = uv;
        mesh.RecalculateNormals(); mesh.RecalculateBounds();
        AssetDatabase.CreateAsset(mesh, Work + "/" + name + ".asset"); return mesh;
    }
    static void BuildFuelIndicators(GameObject interior)
    {
        var rim = LampMaterial("fuel_instrument_rim", new Color(.14f, .16f, .17f), 0);
        rim.SetFloat("_Metallic", .75f); rim.SetFloat("_Glossiness", .42f);
        var gaugeRoot = Child(interior.transform, "Fuel flow gauge", new Vector3(0, 2.84f, -2.80f));
        FirePart(gaugeRoot, "Bezel", FireWindowMesh("fuel_flow_bezel", new[] {
            new Vector2(.073f, 0), new Vector2(.073f, -.029f), new Vector2(.078f, -.032f), new Vector2(.083f, -.027f), new Vector2(.083f, .006f)
        }), rim);
        FirePart(gaugeRoot, "Dial", FireWindowMesh("fuel_flow_face", new[] { new Vector2(.073f, -.027f) }, true), FuelFaceMaterial("5AT_fuel_flow"));
        var needle = Child(gaugeRoot, "Needle", new Vector3(0, 0, -.031f));
        var black = LampMaterial("fuel_flow_needle", new Color(.035f, .04f, .045f), 0);
        FirePart(needle, "Pointer", FuelFlatMesh("fuel_flow_pointer", new[] {
            new Vector3(0, .061f, 0), new Vector3(.0025f, .008f, 0), new Vector3(.003f, -.012f, 0),
            new Vector3(-.003f, -.012f, 0), new Vector3(-.0025f, .008f, 0)
        }, new[] { 0, 1, 4, 1, 2, 4, 2, 3, 4 }), black);
        FirePart(gaugeRoot, "Spindle", FireWindowMesh("fuel_flow_spindle", new[] { new Vector2(.007f, -.033f) }, true), black);
        var gauge = Add(gaugeRoot.gameObject, "CCL.Types.Proxies.Indicators.IndicatorGaugeProxy");
        Set(gauge, "needle", needle); Set(gauge, "rotationAxis", Vector3.back);
        Set(gauge, "minValue", 0f); Set(gauge, "maxValue", 30f); Set(gauge, "minAngle", -135f); Set(gauge, "maxAngle", 135f);
        needle.localRotation = Quaternion.AngleAxis(-135, Vector3.back); PortRead(gaugeRoot.gameObject, FuelFlowPort);

        var lamp = Child(interior.transform, "Fuel cut warning", new Vector3(-.167f, 2.855f, -2.80f));
        FirePart(lamp, "Retaining ring", FireWindowMesh("fuel_cut_ring", new[] {
            new Vector2(.012f, 0), new Vector2(.012f, -.024f), new Vector2(.017f, -.024f), new Vector2(.020f, -.019f), new Vector2(.020f, .004f)
        }), rim);
        var red = LampMaterial("fuel_cut_lens", new Color(.15f, .006f, .003f), 0);
        red.shader = Shader.Find("5AT/Warning Lens");
        red.EnableKeyword("_EMISSION"); red.SetColor("_EmissionColor", Color.black);
        var lens = FirePart(lamp, "Red lens", FireWindowMesh("fuel_cut_lens", new[] { new Vector2(.012f, -.025f) }, true), red);
        // Keep a dark physical lens and let DV's native model switch show the
        // illuminated surface. No per-instance emission property block is needed.
        var lit = new Material(red) { name = "fuel_cut_lens_lit" };
        lit.SetColor("_EmissionColor", new Color(3f, .045f, .018f));
        AssetDatabase.CreateAsset(lit, Work + "/fuel_cut_lens_lit.mat");
        var off = Child(lens.transform, "Unlit state", Vector3.zero);
        var on = FirePart(lens.transform, "Illuminated lens", lens.GetComponent<MeshFilter>().sharedMesh, lit);
        on.transform.localPosition = new Vector3(0, 0, -.0005f);
        off.gameObject.SetActive(false); on.gameObject.SetActive(false);
        var indicator = Add(lens.gameObject, "CCL.Types.Proxies.Indicators.IndicatorModelChangerProxy");
        Set(indicator, "minValue", 0f); Set(indicator, "maxValue", 1f);
        Set(indicator, "indicatorModels", new List<Object> { off.gameObject, on.gameObject });
        Set(indicator, "switchPercentage", new[] { .5f });
        // Native reader listens to both the tender-cut state and MAIN fuse;
        // battery demand still uses the existing ticked 0.5 W load ledger.
        PortRead(lens.gameObject, FuelCutStatePort);
        Set(lens.GetComponent(T("CCL.Types.Proxies.Indicators.IndicatorPortReaderProxy")), "fuseId", "fiveATFuse.MAIN");
        var plaque = Child(lamp, "FUEL CUT plaque", new Vector3(0, -.043f, -.026f));
        FirePart(plaque, "Label", FuelFlatMesh("fuel_cut_label", new[] {
            new Vector3(-.051f, -.016f, 0), new Vector3(-.051f, .016f, 0), new Vector3(.051f, .016f, 0), new Vector3(.051f, -.016f, 0)
        }, new[] { 0, 1, 2, 0, 2, 3 }, new[] { new Vector2(0, 0), new Vector2(0, 1), new Vector2(1, 1), new Vector2(1, 0) }), FuelFaceMaterial("5AT_fuel_cut_label"));
        Line("Backhead: MAIN-powered 0.5 W FUEL CUT warning; mechanical 0..30 L/min metered-feed gauge.");
    }
    static void ValidateFuelIndicators(GameObject interior, Action<bool,string> check)
    {
        var lubricator = interior.transform.Find("Controls/Control lubricator");
        var toggle = lubricator.GetComponent(T("CCL.Types.Proxies.Controls.ToggleSwitchProxy"));
        check(toggle && Get<float>(toggle, "jointLimitMin") == 0 && Get<float>(toggle, "jointLimitMax") == 90, "lubricator is a quarter-turn 0/1 toggle");
        check(!lubricator.GetComponent(T("CCL.Types.Components.Controls.Screw")), "lubricator has no multi-turn screw axis");
        check(lubricator.GetComponent(T("CCL.Types.Proxies.Controls.ToggleSwitchUseKeyboardInputProxy")), "lubricator uses the native toggle keyboard input");
        var gauge = interior.transform.Find("Fuel flow gauge").GetComponent(T("CCL.Types.Proxies.Indicators.IndicatorGaugeProxy"));
        check(Get<float>(gauge, "minValue") == 0 && Get<float>(gauge, "maxValue") == 30 && (Transform)NativeField(gauge, "needle") != gauge.transform, "fuel gauge has independent moving needle and 0..30 L/min scale");
        var warning = interior.transform.Find("Fuel cut warning/Red lens");
        var cutReader=warning.GetComponent(T("CCL.Types.Proxies.Indicators.IndicatorPortReaderProxy"));
        check(Get<string>(cutReader,"portId")==FuelCutStatePort && Get<string>(cutReader,"fuseId")=="fiveATFuse.MAIN", "fuel-cut display reads tender shutoff with native MAIN fuse gating");
        check(warning.GetComponent(T("CCL.Types.Proxies.Indicators.IndicatorModelChangerProxy")) && !warning.GetComponent(T("CCL.Types.Proxies.Indicators.IndicatorEmissionProxy")), "fuel-cut display switches native lit model without runtime emission blocks");
        var litLens=warning.Find("Illuminated lens");
        check(litLens && !litLens.gameObject.activeSelf,"warning's lit surface starts hidden");
        if(litLens) {
            var color=litLens.GetComponent<Renderer>().sharedMaterial.GetColor("_EmissionColor");
            check(Mathf.Abs(color.r-3f)<.0001f,"warning's static HDR emission is "+color);
        }
    }
}
