Shader "5AT/Matte Underframe Geometry AO"
{
    Properties
    {
        [NoScaleOffset] _GeometryAOMap ("Geometry AO", 2D) = "white" {}
        _GeometryAOStrength ("Geometry AO strength", Range(0,1)) = 0
        _Color ("Dirty dark steel", Color) = (0.070,0.073,0.069,1)
        _DustColor ("Track dust", Color) = (0.330,0.305,0.262,1)
        _DustAmount ("Dust on what faces up", Range(0,1)) = 0.60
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
        struct Input { float3 framePos; float3 geometryAO; float3 worldNormal; };
        sampler2D _GeometryAOMap; half _GeometryAOStrength;
        fixed4 _Color,_RustColor,_DustColor;
        half _RustAmount,_DustAmount,_Metallic,_Glossiness;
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
            float3 p=IN.framePos;
            float coarse=noise3(p*5.3),middle=noise3(p*19.0+3.7);
            float grain=noise3(p*_GrainScale);
            float3 footprint=fwidth(p*_GrainScale);
            grain=lerp(grain,0.5,saturate((max(footprint.x,max(footprint.y,footprint.z))-0.4)/1.2));
            half3 data=tex2D(_GeometryAOMap,IN.geometryAO.xy).rgb;
            half value=IN.geometryAO.z<1.5?data.g:(IN.geometryAO.z<2.5?data.r:(IN.geometryAO.z<3.5?data.b:saturate(IN.geometryAO.x)));
            value=lerp(1,value,_GeometryAOStrength*step(.5,IN.geometryAO.z));
            // Uneven old black, dust where it can lie, a little rust: nothing on this loco is one flat colour.
            float3 c=_Color.rgb*(0.66+0.38*coarse+0.22*middle+0.12*grain)*lerp(0.60,1,value);
            float up=IN.worldNormal.y;
            float dust=smoothstep(0.10,0.95,up+0.40*(middle-0.5))*(0.50+0.50*coarse)*lerp(0.35,1,value)+0.16*middle*smoothstep(-0.5,0.4,up);
            c=lerp(c,_DustColor.rgb*(0.82+0.36*grain),saturate(dust*_DustAmount));
            float rust=smoothstep(0.63,0.80,grain)*smoothstep(0.28,0.66,coarse)+0.55*smoothstep(0.60,0.80,noise3(p*11.0+7.1))*smoothstep(0.42,0.70,middle);
            c=lerp(c,_RustColor.rgb*(0.75+0.5*grain),saturate(rust*_RustAmount));
            o.Albedo=c;
            o.Occlusion=value;
            o.Metallic=_Metallic;o.Smoothness=_Glossiness*(0.7+0.6*middle);o.Alpha=1;
        }
        ENDCG
    }
    FallBack "Diffuse"
}

