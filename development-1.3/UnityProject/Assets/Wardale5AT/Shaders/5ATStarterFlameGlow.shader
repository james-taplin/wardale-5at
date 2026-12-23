Shader "5AT/Starter Flame Glow"
{
    // Additive glow in front of the fire-window flame. _EmissionColor.r is the
    // native starter signal: 0 off, about .6 electric starter running (low blue
    // flame with yellow tongues), 1 ignition trial (bright blue-white flash).
    Properties
    {
        _EmissionColor ("Native starter signal", Color) = (0,0,0,1)
        _PreviewTime ("Editor preview time (-1 = live)", Float) = -1
    }
    SubShader
    {
        Tags { "Queue"="Transparent-1" "RenderType"="Transparent" "IgnoreProjector"="True" }
        Pass
        {
            ZWrite Off
            ZTest LEqual
            Cull Back
            Blend One One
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
                float s=saturate(_EmissionColor.r);
                if(s<.005) return 0;
                float t=_PreviewTime>=0 ? _PreviewTime : _Time.y;
                float2 p=i.uv*2-1;
                float r=length(p);
                float a=atan2(p.y,p.x);
                float run=smoothstep(.02,.6,s);
                float flash=smoothstep(.72,1,s);
                float flick=.72+.28*sin(t*17.3+sin(t*5.1)*2.3)*sin(t*9.7+1.3);
                float tongues=saturate(.5+.5*sin(a*5+t*6.3+sin(t*2.7+r*6)*1.8));
                float core=exp(-r*r*5.5);
                float ring=smoothstep(.15,.7,r)*(1-smoothstep(.8,1,r))*tongues;
                float3 blue=float3(.20,.42,1.0), yellow=float3(1.0,.70,.20);
                float3 c=(blue*core*1.4+yellow*ring*.75)*run*flick;
                c+=float3(.85,.92,1.0)*exp(-r*r*2.2)*flash*(1.1+.25*sin(t*41.0));
                return fixed4(c*(1-smoothstep(.9,1,r)),1);
            }
            ENDCG
        }
    }
    Fallback Off
}
