using System;
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    const string LightsPrefix = "CCL.Types.Proxies.Headlights.";
    static Material LampMaterial(string name, Color colour, float emission)
    {
        const string folder = "Assets/5AT/Electrical"; Folder(folder);
        string path = folder + "/" + name + ".mat";
        var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
        if (!mat) { mat = new Material(Shader.Find("Standard")); AssetDatabase.CreateAsset(mat, path); }
        mat.color = colour; mat.SetFloat("_Metallic", .15f); mat.SetFloat("_Glossiness", .7f);
        mat.SetColor("_EmissionColor", colour * emission);
        if (emission > 0) mat.EnableKeyword("_EMISSION"); else mat.DisableKeyword("_EMISSION");
        EditorUtility.SetDirty(mat); return mat;
    }

    static void BuildLighting(CarDef car, GameObject root, Transform sim)
    {
        var conn = sim.GetComponent(T(SimPrefix + "SimConnectionsDefinitionProxy"));
        if (car.Tender)
        {
            // TickingOutput.OUTPUT is GENERIC, and native broadcast compatibility
            // requires exact value-type equality (STATE silently refused power).
            var bridge = Ports(sim, "fiveATLights", ("REAR", 2, 50, 0), ("POWER", 2, 0, 0), ("FRONT_OFF", 3, 50, 0), ("PRESENT", 3, 51, 1));
            Broadcast(bridge.gameObject, true, "fiveATLights.PRESENT", "FIVE_AT_TENDER_PRESENT", true);
            Broadcast(bridge.gameObject, false, "fiveATLights.REAR", "FIVE_AT_REAR_LAMPS", true);
            Broadcast(bridge.gameObject, false, "fiveATLights.POWER", "FIVE_AT_LAMP_POWER", true);
            var f = NewDefinition(sim, "fiveATLightFuse", SimPrefix + "IndependentFusesDefinitionProxy");
            SetArraySize(f, "fuses", 1); Set(f, "fuses.Array.data[0].id", "POWER"); Set(f, "saveState", false); SerializeDefinition(f);
            var c = NewDefinition(sim, "fiveATLightFuseControl", "CCL.Types.Proxies.Simulation.FuseControllerDefinitionProxy");
            Set(c, "fuseId", "fiveATLightFuse.POWER"); Reference(conn, "fiveATLightFuseControl.CONTROLLING_PORT", "fiveATLights.POWER"); SerializeDefinition(c);
        }
        else
        {
            var p = Ports(sim, "fiveATLightSupply", ("TENDER_PRESENT", 2, 51, 0));
            Broadcast(p.gameObject, false, "fiveATLightSupply.TENDER_PRESENT", "FIVE_AT_TENDER_PRESENT", false);
            Broadcast(p.gameObject, true, "fiveATLightSignal.OUTPUT", "FIVE_AT_LAMP_POWER", false);
            Broadcast(p.gameObject, true, "fiveATLightSelector.REAR_HEADLIGHTS_EXT_IN", "FIVE_AT_REAR_LAMPS", false);
        }
        SerializeDefinition(conn);
        var lighting = Child(root.transform, "5AT lighting", Vector3.zero);
        var optimizer = Add(lighting.gameObject, LightsPrefix + "CarLightsOptimizerProxy");
        Set(optimizer, "positionCheckTransform", lighting); Set(optimizer, "headLightGlassDisableDistance", 200f);
        var main = Add(lighting.gameObject, LightsPrefix + "HeadlightsMainControllerProxy");
        Set(main, "headlightControlFrontId", car.Tender ? "fiveATLights.FRONT_OFF" : "fiveATLightSelector.FRONT_HEADLIGHTS_EXT_IN");
        Set(main, "headlightControlRearId", car.Tender ? "fiveATLights.REAR" : "fiveATLightSelector.REAR_HEADLIGHTS_EXT_IN");
        Set(main, "powerFuseId", car.Tender ? "fiveATLightFuse.POWER" : "fiveATLighting.OUT");
        var beam = Add(lighting.gameObject, LightsPrefix + "HeadlightBeamControllerProxy");
        Set(beam, "headlightsMainController", main); Set(optimizer, "beamController", beam);
        var unlit = LampMaterial("lens_unlit", new Color(.16f, .18f, .19f), 0);
        var white = LampMaterial("lens_white", new Color(1f, .93f, .76f), 2.5f);
        var red = LampMaterial("lens_red", new Color(1f, .025f, .012f), 2.5f);
        string prefix = car.Tender ? "lamp_T_" : "lamp_F_";
        var originals = root.GetComponentsInChildren<MeshRenderer>(true).Where(x => x.name.StartsWith(prefix)).ToArray();
        var direction = car.Tender ? Vector3.back : Vector3.forward;
        var groups = new Dictionary<string, Component>();
        foreach (string group in new[] { "Red", "Markers", "Dipped", "Full" })
        {
            var sub = Add(Child(lighting, group, Vector3.zero).gameObject, LightsPrefix + "HeadlightsSubControllerStandardProxy");
            Set(sub, "isFront", !car.Tender); Set(sub, "multipleUnityDependent", 0);
            var lamps = new List<Object>(); var spots = new List<Object>();
            foreach (var original in originals)
            {
                bool isRed = original.name.Contains("_red"), isHead = original.name.Contains("_head_");
                bool selected = group == "Red" ? isRed : !isRed && (group != "Markers" || !isHead);
                if (!selected) continue;
                // Front markers use a common aperture. Active optics are overlays outside the dark base lens;
                // native glare switching hides the entire inactive optic, so white cannot occlude red.
                var source = original;
                if (!car.Tender && isRed) source = originals.Single(x => x.name == original.name.Replace("_red_", "_white_"));
                var mount = Child(sub.transform, group + " " + original.name, Vector3.zero);
                mount.position = source.bounds.center + direction * .002f;
                mount.rotation = Quaternion.LookRotation(direction, Vector3.up);
                var head = Add(mount.gameObject, LightsPrefix + "HeadlightProxy");
                head.GetType().GetMethod("CreateDefaultGlare", BF).Invoke(head, null);
                var glare = new SerializedObject(head).FindProperty("glare").objectReferenceValue as GameObject;
                var visible = Child(mount, "Active optic", Vector3.zero);
                var copy = Object.Instantiate(source.gameObject, visible);
                copy.name = "Lens"; copy.transform.SetPositionAndRotation(source.transform.position + direction * .003f, source.transform.rotation);
                copy.transform.localScale = source.transform.lossyScale;
                glare.transform.SetParent(visible, true); glare.SetActive(true);
                var renderer = copy.GetComponent<MeshRenderer>(); renderer.sharedMaterial = isRed ? red : white;
                renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                Set(head, "headlightRenderer", renderer); Set(head, "emissionMaterialLit", isRed ? red : white); Set(head, "emissionMaterialUnlit", unlit);
                Set(head, "glare", visible.gameObject);
                if (isHead && group != "Red")
                {
                    head.GetType().GetMethod("CreateDefaultBeam", BF).Invoke(head, null);
                    // The CCL helper only recognises "High" in the object name. Our
                    // "Full" group needs the high-beam data explicitly.
                    var beamData = NativeField(head, "beamData");
                    SetField(beamData, "intensityOutsideMax", group == "Full" ? .04f : .01f);
                    ((Component)NativeField(beamData, "beam")).transform.localEulerAngles = new Vector3(group == "Full" ? 1 : 8, 0, 0);
                    var spot = Child(mount, "Road light", Vector3.zero).gameObject.AddComponent<Light>();
                    spot.type = LightType.Spot; spot.color = new Color(1f, .94f, .8f); spot.range = group == "Full" ? 180 : 85;
                    spot.spotAngle = group == "Full" ? 32 : 55; spot.intensity = group == "Full" ? 4 : 1.5f;
                    spot.shadows = LightShadows.None; spot.transform.localEulerAngles = new Vector3(group == "Full" ? 2 : 7, 0, 0);
                    spot.enabled = false; spots.Add(spot);
                }
                SerializeDefinition(head); lamps.Add(head);
            }
            Set(sub, "headlights", lamps); Set(sub, "lightSources", spots); groups.Add(group, sub);
        }
        foreach (var r in originals) r.sharedMaterial = unlit;
        // Red front lenses were behind the shared white aperture; remove their redundant static surface.
        if (!car.Tender) foreach (var r in originals.Where(x => x.name.Contains("_red"))) Object.DestroyImmediate(r.gameObject);
        foreach (bool front in new[] { true, false })
        {
            var setups = new List<Object>();
            bool activeEnd = front != car.Tender;
            foreach (int i in Enumerable.Range(0, activeEnd ? 5 : 1))
            {
                var setup = Add(Child(lighting, (front ? "Front " : "Rear ") + i, Vector3.zero).gameObject, LightsPrefix + "HeadlightSetup");
                // Setup index selects the optic group; setting selects native
                // Standard-controller behaviour. Only native 02/03 enable glare,
                // which also reveals our active optic. Native 04 is OFF in that
                // controller. Red/markers have no beam or road light to enable.
                Set(setup, "setting", i == 0 ? 0 : i == 4 ? 3 : 2); Set(setup, "mainOffSetup", i == 0);
                if (i > 0) Set(setup, "subControllers", new List<Object> { groups[new[] { "", "Red", "Markers", "Dipped", "Full" }[i]] });
                setups.Add(setup);
            }
            Set(main, front ? "headlightSetupsFront" : "headlightSetupsRear", setups);
        }
        if (!car.Tender)
        {
            // Match native DE2/S060: distance optimization gates an ancestor,
            // while the electrical controller switches the light underneath it.
            // Sharing the same object lets proximity activate an unpowered lamp.
            var cabDistanceGate = Child(lighting, "Cab light distance gate", Vector3.zero);
            var cab = Child(cabDistanceGate, "Cab light", new Vector3(0, 3.61f, -4.45f));
            var light = cab.gameObject.AddComponent<Light>(); light.type = LightType.Point; light.range = 3.6f; light.intensity = .85f;
            light.color = new Color(1f, .82f, .58f); light.shadows = LightShadows.None;
            // Native CabLightsController toggles the GameObject, not Light.enabled.
            // An enabled Light on an initially inactive object can actually turn on.
            cab.gameObject.SetActive(false);
            Set(Add(cab.gameObject,"CCL.Types.Proxies.VFX.ItemLightProxy"),"light",light);
            // Skin the existing modelled roof fitting with a separately controlled lens.
            // Its mount and brass housing remain in the imported cab geometry.
            var lens = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            lens.name = "Cab lamp live lens"; lens.transform.SetParent(cabDistanceGate, false);
            lens.transform.localPosition = new Vector3(0, 3.67f, -4.45f);
            lens.transform.localScale = new Vector3(.153f, .031f, .153f);
            Object.DestroyImmediate(lens.GetComponent<Collider>());
            var lensRenderer = lens.GetComponent<Renderer>(); lensRenderer.sharedMaterial = unlit;
            var cabLit = LampMaterial("cab_lens_lit", new Color(1f, .82f, .58f), 1.7f);
            var c = Add(lighting.gameObject, "CCL.Types.Proxies.Controllers.CabLightsControllerProxy");
            Set(c, "controlId", "fiveATCabLight.EXT_IN"); Set(c, "powerFuseId", "fiveATLighting.OUT");
            Set(c, "lights", new List<Object> { cab.gameObject }); Set(c, "lightsLit", cabLit); Set(c, "lightsUnlit", unlit);
            Set(c, "lightRenderers", new List<Object> { lensRenderer });
            Set(optimizer, "cabLights", new List<Object> { cabDistanceGate.gameObject });
        }
        Line("native lamps: off / red / white markers / dipped / full; separate active optics, beams and coupled tender control");
    }
}
