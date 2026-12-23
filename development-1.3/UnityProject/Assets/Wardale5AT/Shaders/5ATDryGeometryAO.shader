Shader "5AT/Dry Interior Geometry AO"
{
    Properties
    {
        [NoScaleOffset] _GeometryAOMap ("Geometry AO", 2D) = "white" {}
        _GeometryAOStrength ("Geometry AO strength", Range(0,1)) = 0
        _Color ("Tint", Color) = (1,1,1,1)
        _MainTex ("Albedo", 2D) = "white" {}
        _MetallicGlossMap ("Metal and smoothness", 2D) = "black" {}
        // Standard texture tooling may query this alongside metallic maps.
        // Keep it available without changing the cab's existing shading.
        [HideInInspector] _OcclusionMap ("Texture-tool compatibility", 2D) = "white" {}
        _BumpMap ("Normal", 2D) = "bump" {}
        _BumpScale ("Normal strength", Float) = 1
        _Glossiness ("Smoothness", Range(0,1)) = 0.2
        _SmoothnessLimit ("Maximum smoothness", Range(0,1)) = 0.28
        _CabDetailMask ("Cab fabric R and carpet G", 2D) = "black" {}
        _CabMicrodetail ("Cab height RG and tint BA", 2D) = "gray" {}
        _CabDetailScale ("Cab detail repeats per metre", Float) = 6.25
        _CabDetailStrength ("Cab detail strength", Range(0,1)) = 0.75
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" }
        LOD 200
        CGPROGRAM
        #pragma surface surf Standard fullforwardshadows vertex:GeometryVertex
        #pragma target 3.0
        #include "UnityStandardUtils.cginc"
        sampler2D _MainTex, _MetallicGlossMap, _BumpMap;
        sampler2D _CabDetailMask, _CabMicrodetail;
        fixed4 _Color;
        half _Glossiness, _BumpScale, _SmoothnessLimit;
        float _CabDetailScale, _CabDetailStrength;
        struct Input { float3 geometryAO; float2 uv_MainTex; float3 worldPos; float3 worldNormal; INTERNAL_DATA };
        half4 CabDetail(float3 p, float3 weights)
        {
            return tex2D(_CabMicrodetail,p.yz*_CabDetailScale)*weights.x
                 + tex2D(_CabMicrodetail,p.xz*_CabDetailScale)*weights.y
                 + tex2D(_CabMicrodetail,p.xy*_CabDetailScale)*weights.z;
        }
        float CabHeight(float3 p, float3 weights, half2 mask)
        {
            half2 h=CabDetail(p,weights).rg-.5;
            return dot(h,mask*float2(.00050,.00016))*_CabDetailStrength;
        }
        sampler2D _GeometryAOMap; half _GeometryAOStrength;
        void GeometryVertex(inout appdata_full v, out Input o) { UNITY_INITIALIZE_OUTPUT(Input,o); o.geometryAO=v.texcoord2.xyz; }
        void surf(Input IN, inout SurfaceOutputStandard o)
        {
            fixed4 c=tex2D(_MainTex,IN.uv_MainTex)*_Color;
            fixed4 m=tex2D(_MetallicGlossMap,IN.uv_MainTex);
            half3 data=tex2D(_GeometryAOMap,IN.geometryAO.xy).rgb;
            half value=IN.geometryAO.z<1.5?data.g:(IN.geometryAO.z<2.5?data.r:(IN.geometryAO.z<3.5?data.b:saturate(IN.geometryAO.x)));
            o.Occlusion=lerp(1,value,_GeometryAOStrength*step(.5,IN.geometryAO.z));
            o.Albedo=c.rgb; o.Alpha=1;
            o.Metallic=m.r;
            o.Smoothness=min(m.a,_SmoothnessLimit);
            o.Normal=UnpackScaleNormal(tex2D(_BumpMap,IN.uv_MainTex),_BumpScale);
            half2 detailMask=tex2D(_CabDetailMask,IN.uv_MainTex).rg;
            if(detailMask.r+detailMask.g>.01)
            {
                // Small seat UV islands cannot carry millimetre-scale yarns.
                // Project a periodic data tile in metres and perturb the actual
                // mesh tangent frame; colour/wear still come from the atlas.
                float3 rawN=WorldNormalVector(IN,float3(0,0,1));
                float3 rawT=WorldNormalVector(IN,float3(1,0,0));
                float3 rawB=WorldNormalVector(IN,float3(0,1,0));
                float3 wn=normalize(rawN),wt=normalize(rawT),wb=normalize(rawB);
                // Metre-scale object coordinates stay attached to the train.
                float3 p=mul(unity_WorldToObject,float4(IN.worldPos,1)).xyz;
                float3 on=normalize(mul((float3x3)unity_WorldToObject,wn));
                float3 weights=pow(abs(on),4);weights/=max(dot(weights,1),.0001);
                half4 d=CabDetail(p,weights);
                o.Albedo*=1+dot(d.ba-.5,detailMask*half2(.32,.30))*_CabDetailStrength;
                const float eps=.00045;
                float3 tu=mul((float3x3)unity_WorldToObject,wt);
                float3 tv=mul((float3x3)unity_WorldToObject,wb);
                float du=(CabHeight(p+tu*eps,weights,detailMask)-CabHeight(p-tu*eps,weights,detailMask))/(2*eps);
                float dv=(CabHeight(p+tv*eps,weights,detailMask)-CabHeight(p-tv*eps,weights,detailMask))/(2*eps);
                o.Normal=BlendNormals(o.Normal,normalize(float3(-du,-dv,1)));
            }
        }
        ENDCG
    }
    FallBack "Diffuse"
}

