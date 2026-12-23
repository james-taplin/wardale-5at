"""Retain installed Editor Standard pass implementation; add only GI AO input.

Native DE2 shader is verified Standard5557. A surface-wrapper pilot failed
highlight equality, so this candidate uses the exact StandardCore functions.
"""
from pathlib import Path
import hashlib,json
R=Path(r'B:\GitHub repo\ccl_5AT');D=R/'reference/cp100_geometry_ao/shaders';C=Path(r'B:\Games\Unity 2019.4.40f1\Editor\Data\CGIncludes');dest=R/'PROTO 5AT/Assets/5AT/AO100'
s=(C/'UnityStandardInput.cginc').read_text();s=s.replace('#if defined(DYNAMICLIGHTMAP_ON) || defined(UNITY_PASS_META)\n    float2 uv2      : TEXCOORD2;\n#endif','    float3 uv2      : TEXCOORD2;')
assert 'float3 uv2' in s
(D/'5ATStandardInputAO.cginc').write_text(s)
s=(C/'UnityStandardCore.cginc').read_text();s=s.replace('#include "UnityStandardInput.cginc"','#include "5ATStandardInputAO.cginc"');s=s.replace('v.uv2 *','v.uv2.xy *')
for name in ['VertexOutputForwardBase','VertexOutputDeferred']:
 start=s.index('struct '+name);end=s.index('\n};',start);s=s[:end]+'\n    float3 geometryAO : TEXCOORD9;'+s[end:]
 marker='UNITY_INITIALIZE_OUTPUT('+name+', o);';assert marker in s;s=s.replace(marker,marker+'\n    o.geometryAO=v.uv2.xyz;')
s=s.replace('half occlusion = Occlusion(i.tex.xy);','half occlusion = Occlusion(i.tex.xy) * GeometryOcclusion(i.geometryAO);')
factor='''\nsampler2D _GeometryAOMap; half _GeometryAOStrength;
half GeometryOcclusion(float3 coord)
{
    half3 data=tex2D(_GeometryAOMap,coord.xy).rgb;
    half value=coord.z<1.5?data.g:(coord.z<2.5?data.r:data.b);
    return lerp(1,value,_GeometryAOStrength*step(.5,coord.z));
}
'''
s=s.replace('#define UNITY_STANDARD_CORE_INCLUDED','#define UNITY_STANDARD_CORE_INCLUDED'+factor,1)
(D/'5ATStandardCoreAO.cginc').write_text(s)
old=(D/'5ATStandardGeometryAO.shader').read_text();end=old.index('    CGINCLUDE') if '    CGINCLUDE' in old else old.index('    SubShader');properties=old[old.index('    Properties'):end]
features='''
        #pragma shader_feature _NORMALMAP
        #pragma shader_feature _METALLICGLOSSMAP
        #pragma shader_feature _EMISSION
        #pragma shader_feature _DETAIL_MULX2
        #pragma shader_feature _SMOOTHNESS_TEXTURE_ALBEDO_CHANNEL_A
        #pragma shader_feature _SPECULARHIGHLIGHTS_OFF
        #pragma shader_feature _GLOSSYREFLECTIONS_OFF
        #pragma multi_compile_instancing
'''
shader='''// Exact Unity2019 StandardCore pass functions plus independent geometry AO.
Shader "5AT/Standard Geometry AO"
{
'''+properties+'''
    CGINCLUDE
    #define UNITY_SETUP_BRDF_INPUT MetallicSetup
    ENDCG
    SubShader
    {
        Tags { "RenderType"="Opaque" "PerformanceChecks"="False" }
        LOD300
        Pass
        {
            Name "FORWARD"
            Tags { "LightMode"="ForwardBase" }
            Blend [_SrcBlend] [_DstBlend]
            ZWrite [_ZWrite]
            CGPROGRAM
            #pragma target3.0
            #pragma vertex vertForwardBase
            #pragma fragment fragForwardBase
            #pragma multi_compile_fwdbase
            // Installed DE2 Standard strips SHADOWS_SCREEN in its forward
            // fallback. Retain that response; real deferred shadows remain.
            #pragma skip_variants SHADOWS_SCREEN
            #pragma multi_compile_fog
'''+features+'''
            #include "5ATStandardCoreAO.cginc"
            ENDCG
        }
        Pass
        {
            Name "FORWARD_DELTA"
            Tags { "LightMode"="ForwardAdd" }
            Blend [_SrcBlend] One
            Fog { Color(0,0,0,0) }
            ZWrite Off
            ZTest LEqual
            CGPROGRAM
            #pragma target3.0
            #pragma vertex vertForwardAdd
            #pragma fragment fragForwardAdd
            #pragma multi_compile_fwdadd_fullshadows
            #pragma multi_compile_fog
'''+features+'''
            #include "5ATStandardCoreAO.cginc"
            ENDCG
        }
        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode"="ShadowCaster" }
            ZWrite On ZTest LEqual
            CGPROGRAM
            #pragma target3.0
            #pragma vertex vertShadowCaster
            #pragma fragment fragShadowCaster
            #pragma multi_compile_shadowcaster
            #pragma multi_compile_instancing
            #include "UnityStandardShadow.cginc"
            ENDCG
        }
        Pass
        {
            Name "DEFERRED"
            Tags { "LightMode"="Deferred" }
            CGPROGRAM
            #pragma target3.0
            #pragma exclude_renderers nomrt
            #pragma vertex vertDeferred
            #pragma fragment fragDeferred
            #pragma multi_compile_prepassfinal
'''+features+'''
            #include "5ATStandardCoreAO.cginc"
            ENDCG
        }
        Pass
        {
            Name "META"
            Tags { "LightMode"="Meta" }
            Cull Off
            CGPROGRAM
            #pragma vertex vert_meta
            #pragma fragment frag_meta
            #pragma shader_feature _EMISSION
            #pragma shader_feature _METALLICGLOSSMAP
            #pragma shader_feature _DETAIL_MULX2
            #pragma shader_feature _SMOOTHNESS_TEXTURE_ALBEDO_CHANNEL_A
            #pragma shader_feature EDITOR_VISUALIZATION
            #include "UnityStandardMeta.cginc"
            ENDCG
        }
    }
    FallBack Off
}
'''
shader=shader.replace('LOD300','LOD 300').replace('target3.0','target 3.0')
(D/'5ATStandardGeometryAO.shader').write_text(shader)
for path in D.glob('*'):
 if path.name in ['5ATDryGeometryAO.shader','5ATMatteGeometryAO.shader']:
  text=path.read_text().replace('o.Occlusion=lerp(1,tex2D(_GeometryAOMap,IN.geometryAO.xy).g,_GeometryAOStrength*saturate(IN.geometryAO.z));','half3 data=tex2D(_GeometryAOMap,IN.geometryAO.xy).rgb;\n            half value=IN.geometryAO.z<1.5?data.g:(IN.geometryAO.z<2.5?data.r:data.b);\n            o.Occlusion=lerp(1,value,_GeometryAOStrength*step(.5,IN.geometryAO.z));')
  path.write_text(text)
 if path.suffix in ['.shader','.cginc']:(dest/path.name).write_bytes(path.read_bytes())
(D/'native-core-provenance.json').write_text(json.dumps(dict(source_editor=str(C),files={n:hashlib.sha256((C/n).read_bytes()).hexdigest() for n in ['UnityStandardInput.cginc','UnityStandardCore.cginc']},changes=['Always carry UVchannel2 xyz, retained original UV0/UV1','One independent interpolator in base and deferred only','Multiply existing Occlusion by private linear green factor in GI paths','Forward additive direct lighting and native HDR emission unmodified'],baseline_off_gate='Required before acceptance'),indent=2))
