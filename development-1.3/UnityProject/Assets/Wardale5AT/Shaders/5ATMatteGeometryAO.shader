Shader "5AT/Matte Underframe Geometry AO"
{
    Properties
    {
        [NoScaleOffset] _GeometryAOMap ("Geometry AO", 2D) = "white" {}
        _GeometryAOStrength ("Geometry AO strength", Range(0,1)) = 0
        _Color ("Dirty dark steel", Color) = (0.070,0.073,0.069,1)
        _RustColor ("Sparse old rust", Color) = (0.150,0.075,0.035,1)
        _RustAmount ("Rust fleck strength", Range(0,1)) = 0.50
        _GrainScale ("Grain per metre", Float) = 180
        _Metallic ("Metallic", Range(0,1)) = 0.05
        _Glossiness ("Smoothness", Range(0,1)) = 0
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry" "DisableBatching"="True" }
        LOD 200
        CGPROGRAM
        #pragma surface surf Standard fullforwardshadows vertex:vert addshadow
        #pragma target 3.0
        struct Input { float3 framePos; float3 geometryAO; };
        sampler2D _GeometryAOMap; half _GeometryAOStrength;
        fixed4 _Color,_RustColor;
        half _RustAmount,_Metallic,_Glossiness;
        float _GrainScale;
        void vert(inout appdata_full v,out Input o)
        {
            UNITY_INITIALIZE_OUTPUT(Input,o);
            // Metre-space mesh coordinates keep flecks attached to the steel
            // when the train moves, and need no UV or texture atlas.
            o.framePos=v.vertex.xyz; o.geometryAO=v.texcoord2.xyz;
        }
        float hash3(float3 p)
        {
            p=frac(p*0.1031);p+=dot(p,p.yzx+33.33);
            return frac((p.x+p.y)*p.z);
        }
        float noise3(float3 p)
        {
            float3 i=floor(p),f=frac(p);f=f*f*(3-2*f);
            return lerp(lerp(lerp(hash3(i),hash3(i+float3(1,0,0)),f.x),
                             lerp(hash3(i+float3(0,1,0)),hash3(i+float3(1,1,0)),f.x),f.y),
                        lerp(lerp(hash3(i+float3(0,0,1)),hash3(i+float3(1,0,1)),f.x),
                             lerp(hash3(i+float3(0,1,1)),hash3(i+float3(1,1,1)),f.x),f.y),f.z);
        }
        void surf(Input IN,inout SurfaceOutputStandard o)
        {
            float coarse=noise3(IN.framePos*7.0);
            float grain=noise3(IN.framePos*_GrainScale);
            float3 footprint=fwidth(IN.framePos*_GrainScale);
            grain=lerp(grain,0.5,saturate((max(footprint.x,max(footprint.y,footprint.z))-0.4)/1.2));
            float rust=smoothstep(0.63,0.80,grain)*smoothstep(0.28,0.66,coarse)*_RustAmount;
            o.Albedo=lerp(_Color.rgb*(0.94+0.12*grain),_RustColor.rgb,rust);
            half3 data=tex2D(_GeometryAOMap,IN.geometryAO.xy).rgb;
            half value=IN.geometryAO.z<1.5?data.g:(IN.geometryAO.z<2.5?data.r:(IN.geometryAO.z<3.5?data.b:saturate(IN.geometryAO.x)));
            o.Occlusion=lerp(1,value,_GeometryAOStrength*step(.5,IN.geometryAO.z));
            o.Metallic=_Metallic;o.Smoothness=_Glossiness;o.Alpha=1;
        }
        ENDCG
    }
    FallBack "Diffuse"
}

