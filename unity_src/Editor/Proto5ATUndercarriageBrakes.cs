// Presentation-only tread brakes. Native DV cylinder readers move the shoes;
// CCL's ExtraBrakeRenderers registers them with the stock brake-overheat controller.
// No brake simulation definition, braking force or heat-rate value is modified here.
using System;
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;

public static partial class Proto5ATBuild
{
    const float UnderBrakeSlack = .008f;
    const float UnderBrakeTreadProfileMargin = .0015f; // coned tread + polygon-face clearance.
    const float UnderBrakeReleasePressure = 1f; // DV stores absolute bar.
    const float UnderBrakeContactPressure = 1.5f; // native braking force begins above this.

    static Material UndercarriageBrakeShoeMaterial()
    {
        Folder(Work + "/Undercarriage");
        const string name = "5AT_brake_shoe_native";
        string path = Work + "/Undercarriage/" + name + ".mat";
        var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
        if (!mat)
        {
            mat = new Material(Shader.Find("Standard"));
            mat.name = name;
            AssetDatabase.CreateAsset(mat, path);
        }
        mat.shader = Shader.Find("Standard");
        mat.SetColor("_Color", new Color(.105f, .095f, .08f, 1f));
        mat.SetFloat("_Metallic", 0f);
        mat.SetFloat("_Glossiness", .08f);
        mat.SetColor("_EmissionColor", Color.black);
        mat.EnableKeyword("_EMISSION");
        mat.EnableKeyword("_SPECULARHIGHLIGHTS_OFF");
        mat.EnableKeyword("_GLOSSYREFLECTIONS_OFF");
        mat.SetFloat("_SpecularHighlights", 0f);
        mat.SetFloat("_GlossyReflections", 0f);
        // The cold shoes remain dark; native HDR emission is supplied per renderer.
        // Standard's white texture defaults require no authored UV coordinates.
        mat.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None;
        EditorUtility.SetDirty(mat);
        return mat;
    }

    static void BuildUndercarriageBrakes(CarDef car, GameObject root)
    {
        Section(car.Name + ": native moving tread brakes");
        var shoes = new List<Renderer>();
        var material = UndercarriageBrakeShoeMaterial();
        if (car.Tender)
        {
            foreach (string bogie in new[] { "BogieF", "BogieR" })
            {
                var parent = root.transform.Find(bogie + "/bogie_car");
                if (!parent) throw new InvalidOperationException("Missing tender brake parent " + bogie);
                var assembly = Child(parent, "[5AT brakes] " + bogie, Vector3.zero);
                for (int axle = 0; axle < 2; axle++)
                {
                    float z = axle == 0 ? .9225f : -.9225f;
                    AddUnderBrakeWheel(assembly, bogie + " axle " + axle, z, .525f, .525f,
                        .085f, .065f, .90f, false, true, material, shoes);
                }
                AddUnderBrakePullRods(assembly, bogie, -1.505f, 1.505f, .40f, .70f);
            }
        }
        else
        {
            var coupled = Child(root.transform, "[5AT brakes] coupled", Vector3.zero);
            float[] axleZ = { 2.134f, 0f, -2.578f };
            for (int axle = 0; axle < axleZ.Length; axle++)
                AddUnderBrakeWheel(coupled, "coupled axle " + axle, axleZ[axle], .94f, .94f,
                    .085f, .062f, 1.45f, true, true, material, shoes);
            AddUnderBrakePullRods(coupled, "coupled", -3.643f, 3.199f, .655f, .645f);

            var bogie = root.transform.Find("BogieF/bogie_car");
            if (!bogie) throw new InvalidOperationException("Missing leading brake parent");
            var leading = Child(bogie, "[5AT brakes] leading", Vector3.zero);
            // Wardale's 5AT brake layout uses clasp blocks, except the rear
            // leading-bogie axle: its rear-side shoe would foul the cylinder envelope.
            AddUnderBrakeWheel(leading, "leading front axle", .9525f, .457f, .457f,
                .085f, .058f, .80f, false, true, material, shoes);
            AddUnderBrakeWheel(leading, "leading rear axle", -.9525f, .457f, .457f,
                .085f, .058f, .68f, false, false, material, shoes);
            AddUnderBrakePullRods(leading, "leading", -.435f, 1.480f, .315f, .60f);
        }

        var type = T("CCL.Types.Components.ExtraBrakeRenderers");
        var extra = root.GetComponent(type) ?? Add(root, type.FullName);
        // Preserve any supported authoring targets, avoiding duplicate registrations.
        var field = type.GetField("Renderers");
        var existing = (Renderer[])field.GetValue(extra) ?? new Renderer[0];
        field.SetValue(extra, existing.Concat(shoes).Where(r => r).Distinct().ToArray());
        EditorUtility.SetDirty(extra);
        Line("Tread brakes: " + shoes.Count + " heated shoe renderers, native cylinder slack take-up 1.0–1.5 bar absolute; stock DV heat gradient.");
        Line("Brake presentation retains the existing cylinder simulation, Wardale force stage and native heat generation.");
    }

    static void AddUnderBrakeWheel(Transform parent, string label, float wheelZ, float wheelY,
        float radius, float width, float thickness, float hangerTop, bool doubleBlocks,
        bool rearShoe, Material shoeMaterial, List<Renderer> heated)
    {
        foreach (int side in new[] { -1, 1 })
            foreach (int foreAft in rearShoe ? new[] { 1, -1 } : new[] { 1 })
            {
                string name = label + (side < 0 ? " L" : " R") + (foreAft > 0 ? " front" : " rear");
                var holder = Child(parent, name, Vector3.zero);
                var slider = Child(holder, "Native cylinder shoe carrier", Vector3.zero);
                float centreAngle = foreAft > 0 ? -8f : 188f;
                float angularHalf = radius > .7f ? 11f : 13f;
                float splitHalfAngle = .0065f / (radius + UnderBrakeSlack) * Mathf.Rad2Deg;
                float a0 = centreAngle - angularHalf, a1 = centreAngle + angularHalf;
                // Actual tyre tread is x=.724..815/820; x<.724 belongs to the
                // flange. The old broad blocks crossed that boundary.
                float x = side * .7675f;
                float innerRadius = radius + .001f + UnderBrakeTreadProfileMargin + UnderBrakeSlack;
                float taper = radius > .7f ? -.00465f : -.00374f;
                var shoeMesh = new UFrameMesh();
                if (doubleBlocks)
                {
                    shoeMesh.ArcShoe(x, width, wheelZ, wheelY, innerRadius,
                        innerRadius + thickness, a0, centreAngle - splitHalfAngle, 5, taper);
                    shoeMesh.ArcShoe(x, width, wheelZ, wheelY, innerRadius,
                        innerRadius + thickness, centreAngle + splitHalfAngle, a1, 5, taper);
                }
                else shoeMesh.ArcShoe(x, width, wheelZ, wheelY, innerRadius,
                    innerRadius + thickness, a0, a1, 8, taper);
                var shoe = SaveUnderFrameMesh(slider, name + " brake blocks", shoeMesh.Mesh(name + "_shoe"), shoeMaterial);
                heated.Add(shoe.GetComponent<Renderer>());

                float a = centreAngle * Mathf.Deg2Rad;
                var radial = new Vector3(0, Mathf.Sin(a), Mathf.Cos(a));
                Vector3 back = new Vector3(x, wheelY, wheelZ) + radial * (radius + UnderBrakeSlack + thickness + .025f);
                float hangerX = side * (radius > .7f ? .626f : .755f);
                float hangerZ = wheelZ + foreAft * (radius + thickness + .065f);
                float mountTop = radius > .7f && wheelZ < -2f && foreAft < 0 ? 1.28f :
                    radius < .5f && wheelZ > .5f && foreAft < 0 ? .66f : hangerTop;
                var rig = new UFrameMesh();
                rig.ArcShoe(x, width + .010f, wheelZ, wheelY, innerRadius + thickness - .002f,
                    innerRadius + thickness + .024f, a0, a1, 8, taper);
                rig.Box(back, new Vector3(width + .015f, .064f, .035f));
                rig.Cylinder(new Vector3(hangerX, back.y, back.z), new Vector3(hangerX, mountTop, hangerZ), .019f, 6);
                rig.Cylinder(new Vector3(side * .615f, back.y, back.z), new Vector3(side * .83f, back.y, back.z), .021f, 8);
                rig.Cylinder(new Vector3(hangerX, mountTop, hangerZ) - Vector3.right * .032f,
                    new Vector3(hangerX, mountTop, hangerZ) + Vector3.right * .032f, .035f, 10);
                float rodX = side * (radius > .7f ? .645f : radius < .5f ? .60f : .70f);
                float rodY = radius > .7f ? .655f : radius < .5f ? .315f : .40f;
                var rodJoint = new Vector3(rodX, rodY, back.z);
                rig.Cylinder(new Vector3(hangerX, back.y, back.z), rodJoint, .020f, 6);
                rig.Cylinder(rodJoint - Vector3.right * .026f, rodJoint + Vector3.right * .026f, .033f, 8);
                var carrier = SaveUnderFrameMesh(slider, name + " hanger and carrier", rig.Mesh(name + "_carrier"), UndercarriageMaterial());

                // A fixed substantial pin and frame bracket covers the millimetre-scale
                // hanger slack at the top; the wheel's existing suspension remains native.
                var anchors = new UFrameMesh();
                anchors.Box(new Vector3(hangerX, mountTop + .023f, hangerZ), new Vector3(.095f, .08f, .075f));
                anchors.Cylinder(new Vector3(hangerX - .047f, mountTop, hangerZ),
                    new Vector3(hangerX + .047f, mountTop, hangerZ), .023f, 10);
                float frameX = side * (radius > .7f ? .578f : radius < .5f ? .418f : .945f);
                anchors.Box(new Vector3((frameX + hangerX) * .5f, mountTop + .045f, hangerZ),
                    new Vector3(Mathf.Abs(frameX - hangerX) + .075f, .055f, .080f));
                // The outer bogie shoe hangs beyond its wheel. Carry that top
                // mounting back to the existing frame end instead of floating it.
                if (radius < .7f)
                {
                    float end = radius < .5f ? 1.16f : 1.40f;
                    float frameZ = Mathf.Clamp(hangerZ, -end, end);
                    if (Mathf.Abs(hangerZ - frameZ) > .005f)
                        anchors.Box(new Vector3(frameX, mountTop + .045f, (hangerZ + frameZ) * .5f),
                            new Vector3(.070f, .065f, Mathf.Abs(hangerZ - frameZ) + .10f));
                }
                var anchor = SaveUnderFrameMesh(holder, name + " frame anchor", anchors.Mesh(name + "_anchor"), UndercarriageMaterial());
                // Reuse the actual native-driven renderers. Dropping fine
                // fittings with distance does not replace a shoe material or
                // disable its pressure reader/heat-controller registration.
                UnderBrakeVisualLods(holder, shoe.GetComponent<Renderer>(),
                    carrier.GetComponent<Renderer>(), anchor.GetComponent<Renderer>());

                var indicator = Add(holder.gameObject, "CCL.Types.Proxies.Indicators.IndicatorSliderProxy");
                Set(indicator, "pointer", slider);
                Set(indicator, "minValue", UnderBrakeReleasePressure);
                Set(indicator, "maxValue", UnderBrakeContactPressure);
                Set(indicator, "startPosition", Vector3.zero);
                Set(indicator, "endPosition", -radial * UnderBrakeSlack);
                Add(holder.gameObject, "CCL.Types.Proxies.Indicators.IndicatorBrakeCylinderReaderProxy");
            }
    }

    static void AddUnderBrakePullRods(Transform parent, string name, float z0, float z1, float y, float x)
    {
        // Compensated rigging is represented by two straight pull rods between
        // the frames. Keeping these fixed avoids an invented linkage animation.
        var mesh = new UFrameMesh();
        foreach (int side in new[] { -1, 1 })
        {
            mesh.Cylinder(new Vector3(side * x, y, z0), new Vector3(side * x, y, z1), .018f, 8);
            foreach (float z in new[] { z0, z1 })
                mesh.Box(new Vector3(side * x, y, z), new Vector3(.060f, .072f, .065f));
        }
        var rods = SaveUnderFrameMesh(parent, name + " compensated double pull rods", mesh.Mesh(name + "_pull_rods"), UndercarriageMaterial());
        // Long rods have a much larger reference bound than an individual
        // shoe. The higher final cutoff keeps them from outlasting the body.
        UnderBrakeVisualLods(rods, rods.GetComponent<Renderer>(), null, null, .008f);
    }

    static void UnderBrakeVisualLods(Transform owner, Renderer shoe, Renderer carrier = null,
        Renderer anchor = null, float farCutoff = .0035f)
    {
        var close = new[] { shoe, carrier, anchor }.Where(r => r).ToArray();
        var middle = new[] { shoe, carrier }.Where(r => r).ToArray();
        var group = owner.gameObject.AddComponent<LODGroup>();
        group.fadeMode = LODFadeMode.None;
        group.animateCrossFading = false;
        group.SetLODs(new[] { new LOD(.04f, close), new LOD(.015f, middle), new LOD(farCutoff, new[] { shoe }) });
        group.RecalculateBounds();
        // Include both ends of the tiny native pressure stroke in the
        // distance estimate without touching mesh, physics or pivot bounds.
        group.size += UnderBrakeSlack * 2f;
    }
}
