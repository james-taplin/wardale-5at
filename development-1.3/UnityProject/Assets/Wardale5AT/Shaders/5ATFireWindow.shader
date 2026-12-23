Shader "5AT/Sealed Fire Window"
{
    Properties
    {
        _EmissionColor ("Native combustion indication", Color) = (0,0,0,1)
        _PreviewTime ("Editor preview time (-1 = live)", Float) = -1
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" }
        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #include "UnityCG.cginc"
            float4 _EmissionColor;
            float _PreviewTime;
            struct appdata { float4 vertex : POSITION; float2 uv : TEXCOORD0; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct v2f { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; UNITY_VERTEX_OUTPUT_STEREO };
            v2f vert(appdata v) { v2f o; UNITY_SETUP_INSTANCE_ID(v); UNITY_INITIALIZE_OUTPUT(v2f,o); UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o); o.pos=UnityObjectToClipPos(v.vertex); o.uv=v.uv; return o; }
            fixed4 frag(v2f i) : SV_Target
            {
                float signal=saturate(_EmissionColor.r);
                float quality=saturate((signal-.05)/.95);
                float t=_PreviewTime>=0 ? _PreviewTime : _Time.y;
                float2 p=i.uv*2-1;
                float ripple=(sin(t*8.7+p.x*5)+sin(t*13.1-p.y*7)+sin(t*5.3+p.x*3+p.y*4))/3;
                float flicker=1+lerp(.42,.025,quality)*ripple;
                float swirl=.86+.14*sin(p.x*9+sin(p.y*8-t*2.2)*1.7+t*1.3);
                float edge=1-.5*smoothstep(.35,1,length(p));
                float3 ember=lerp(float3(.9,.055,.005),float3(1,.49,.035),smoothstep(0,.55,quality));
                float3 flame=lerp(ember,float3(1,.96,.70),smoothstep(.5,1,quality));
                float brightness=lerp(.30,1.25,quality)*flicker*lerp(swirl,1,quality)*edge;
                float lit=saturate(signal/.045);
                return float4(lerp(float3(.013,.016,.018),flame*brightness,lit),1);
            }
            ENDCG
        }
    }
    Fallback Off
}
