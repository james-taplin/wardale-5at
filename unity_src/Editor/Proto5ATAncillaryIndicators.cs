using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    static readonly string[] AncillaryNames={"AIR ON","DYNO ON","LUBE ON"};
    static readonly string[] AncillaryControls={"compressorControl.EXT_IN","dynamoControl.EXT_IN","lubricatorControl.EXT_IN"};
    static string AncillaryPort(int i)=>"fiveATAncillaryLamp"+i+".OUTPUT";
    static void BuildAncillarySignals(Transform sim,Component conn)
    {
        for(int i=0;i<3;i++)NativeFuseGate(sim,conn,"fiveATAncillaryLamp"+i,AncillaryControls[i],"fiveATFuse.MAIN");
    }
    static void BuildAncillaryIndicators(GameObject interior)
    {
        var assembly=Child(interior.transform,"Ancillary status",Vector3.zero);
        var rim=LampMaterial("ancillary_lamp_rim",new Color(.12f,.14f,.15f),0);
        // Never alter the shared built-in font material: its GUI shader ignores depth.
        var font=Resources.GetBuiltinResource<Font>("Arial.ttf");
        var labelMaterial=new Material(font.material){name="ancillary_label_depth_tested"};
        labelMaterial.shader=Shader.Find("5AT/Depth Tested Label");
        AssetDatabase.CreateAsset(labelMaterial,Work+"/ancillary_label_depth_tested.mat");
        for(int i=0;i<3;i++)
        {
            var lamp=Child(assembly,AncillaryNames[i],new Vector3(.43f+i*.17f,2.15f,-2.80f));
            FirePart(lamp,"Ring",FireWindowMesh("ancillary_ring_"+i,new[]{new Vector2(.018f,.054f),new Vector2(.018f,-.023f),new Vector2(.023f,-.023f),new Vector2(.027f,-.017f),new Vector2(.027f,.054f)}),rim);
            var mat=LampMaterial("ancillary_green_"+i,new Color(.005f,.065f,.01f),0);
            mat.shader=Shader.Find("5AT/Warning Lens");mat.SetColor("_EmissionColor",Color.black);EditorUtility.SetDirty(mat);
            var lens=FirePart(lamp,"Lens",FireWindowMesh("ancillary_lens_"+i,new[]{new Vector2(.018f,-.025f)},true),mat);
            var indicator=Add(lens.gameObject,"CCL.Types.Proxies.Indicators.IndicatorEmissionProxy");
            Set(indicator,"binary",true);Set(indicator,"minValue",0f);Set(indicator,"maxValue",1f);Set(indicator,"lag",0f);
            Set(indicator,"emissionColor",AncillaryEmission102);Set(indicator,"renderers",new List<Object>{lens});
            PortRead(lens.gameObject,AncillaryPort(i));
            // Lamp captions are standoff plates from ConfigureBurnerLabels (COMP ON / DYNAMO ON / LUBE ON).
        }
        Line("Lower-right backhead: MAIN-powered AIR ON, DYNO ON and LUBE ON indicators of selected control state.");
    }
}
