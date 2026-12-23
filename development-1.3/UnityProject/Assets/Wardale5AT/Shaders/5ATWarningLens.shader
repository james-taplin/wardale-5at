Shader "5AT/Warning Lens"
{
    Properties
    {
        _Color ("Lens colour", Color) = (0.15,0.006,0.003,1)
        _EmissionColor ("Native indicator emission", Color) = (0,0,0,1)
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" }
        CGPROGRAM
        #pragma surface surf Standard fullforwardshadows
        #pragma target 3.0
        fixed4 _Color;
        half4 _EmissionColor;
        struct Input { float3 worldPos; };
        void surf(Input IN, inout SurfaceOutputStandard o)
        {
            o.Albedo=_Color.rgb; o.Alpha=1;
            o.Metallic=0; o.Smoothness=.42;
            // Always compiled: native IndicatorEmission supplies a property block.
            o.Emission=_EmissionColor.rgb;
        }
        ENDCG
    }
    Fallback "Diffuse"
}
